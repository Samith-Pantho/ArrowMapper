"""Independent RO3 oracle derived from RFC 3987 and RDF source graphs."""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from rdflib import Graph, URIRef
from rdflib.namespace import OWL, RDF, RDFS

from validation.common.ro1 import HAS_QUALITY, PARTICIPANT_IN
from validation.common.ro3 import LAYERS, ViolationTuple, recompute_status


_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*$")
_HEX = frozenset("0123456789abcdefABCDEF")
_SUB_DELIMS = frozenset("!$&'()*+,;=")


def _ucschar(codepoint: int) -> bool:
    return (
        0x00A0 <= codepoint <= 0xD7FF
        or 0xF900 <= codepoint <= 0xFDCF
        or 0xFDF0 <= codepoint <= 0xFFEF
        or any(start <= codepoint <= start + 0xFFFD for start in range(0x10000, 0xE0000, 0x10000))
        or 0xE1000 <= codepoint <= 0xEFFFD
    )


def _iprivate(codepoint: int) -> bool:
    return (
        0xE000 <= codepoint <= 0xF8FF
        or 0xF0000 <= codepoint <= 0xFFFFD
        or 0x100000 <= codepoint <= 0x10FFFD
    )


def _iunreserved(character: str) -> bool:
    return character.isascii() and (character.isalnum() or character in "-._~") or _ucschar(ord(character))


def _scan_component(
    value: str, *, query: bool = False, allow_slash_question: bool = False,
    extra: str = ":@",
) -> bool:
    index = 0
    while index < len(value):
        character = value[index]
        if character == "%":
            if index + 2 >= len(value) or value[index + 1] not in _HEX or value[index + 2] not in _HEX:
                return False
            index += 3
            continue
        if _iunreserved(character) or character in _SUB_DELIMS or character in extra:
            index += 1
            continue
        if allow_slash_question and character in "/?":
            index += 1
            continue
        if query and _iprivate(ord(character)):
            index += 1
            continue
        return False
    return True


def _valid_authority(authority: str) -> bool:
    host_port = authority.rsplit("@", 1)[-1]
    if "@" in authority:
        userinfo = authority.rsplit("@", 1)[0]
        if not _scan_component(userinfo, extra=":"):
            return False
    host = host_port
    port = None
    if host_port.startswith("["):
        closing = host_port.find("]")
        if closing < 0:
            return False
        literal = host_port[1:closing]
        suffix = host_port[closing + 1 :]
        if suffix:
            if not suffix.startswith(":"):
                return False
            port = suffix[1:]
        try:
            if literal.startswith("v") and "." in literal:
                version, address = literal.split(".", 1)
                if len(version) < 2 or any(char not in _HEX for char in version[1:]) or not _scan_component(address, extra=":"):
                    return False
            else:
                ipaddress.IPv6Address(literal)
        except ValueError:
            return False
        return port is None or port == "" or (port.isascii() and port.isdigit())
    elif ":" in host_port:
        host, port = host_port.rsplit(":", 1)
    if port is not None and port != "" and (not port.isascii() or not port.isdigit()):
        return False
    if not host:
        return True
    try:
        ipaddress.IPv4Address(host)
        return True
    except ValueError:
        return _scan_component(host, extra="")


def is_rfc3987_iri(value: str) -> bool:
    """Recognise the absolute ``IRI`` production without using production code."""
    if not isinstance(value, str) or not value:
        return False
    colon = value.find(":")
    if colon <= 0 or not _SCHEME.fullmatch(value[:colon]):
        return False
    remainder = value[colon + 1 :]
    fragment = ""
    if "#" in remainder:
        remainder, fragment = remainder.split("#", 1)
        if "#" in fragment or not _scan_component(fragment, allow_slash_question=True):
            return False
    query = ""
    if "?" in remainder:
        remainder, query = remainder.split("?", 1)
        if not _scan_component(query, query=True, allow_slash_question=True):
            return False
    if remainder.startswith("//"):
        tail = remainder[2:]
        authority, separator, path = tail.partition("/")
        if not _valid_authority(authority):
            return False
        return not separator or _scan_component("/" + path, allow_slash_question=True)
    return _scan_component(remainder, allow_slash_question=True)


def iri_variants(value: str) -> set[str]:
    variants = {value}
    if value.startswith("http://"):
        variants.add("https://" + value[7:])
    elif value.startswith("https://"):
        variants.add("http://" + value[8:])
    for candidate in tuple(variants):
        variants.add(candidate[:-1] if candidate.endswith("/") else candidate + "/")
    return variants


@dataclass
class OracleContext:
    graph: Graph

    @classmethod
    def from_graphs(cls, *graphs: Graph) -> "OracleContext":
        union = Graph()
        for graph in graphs:
            for triple in graph:
                union.add(triple)
        return cls(union)

    def mentioned(self, value: str) -> bool:
        for variant in iri_variants(value):
            ref = URIRef(variant)
            if next(self.graph.triples((ref, None, None)), None) is not None:
                return True
            if next(self.graph.triples((None, None, ref)), None) is not None:
                return True
        return False

    def declared(self, value: str) -> bool:
        ref = URIRef(value)
        return (
            next(self.graph.triples((ref, RDF.type, None)), None) is not None
            or next(self.graph.triples((ref, RDFS.label, None)), None) is not None
        )

    def superclasses(self, class_uri: str) -> set[URIRef]:
        pending = [URIRef(class_uri)]
        visited: set[URIRef] = set()
        while pending:
            current = pending.pop()
            if current in visited:
                continue
            visited.add(current)
            for parent in self.graph.objects(current, RDFS.subClassOf):
                if isinstance(parent, URIRef) and parent not in visited:
                    pending.append(parent)
        return visited

    def applicable(self, class_uri: str, filler_uri: str, row_type: str) -> bool:
        predicate = URIRef(HAS_QUALITY if row_type == "quality" else PARTICIPANT_IN)
        filler = URIRef(filler_uri)
        for subject in self.superclasses(class_uri):
            for restriction in self.graph.objects(subject, RDFS.subClassOf):
                if (
                    (restriction, RDF.type, OWL.Restriction) in self.graph
                    and (restriction, OWL.onProperty, predicate) in self.graph
                    and (restriction, OWL.someValuesFrom, filler) in self.graph
                ):
                    return True
        return False


def _append(
    result: set[ViolationTuple], layer: str, section: Mapping[str, Any], row: Mapping[str, Any] | None,
    field: str, severity: str,
) -> None:
    result.add(
        ViolationTuple(
            layer=layer,
            section_id=str(section.get("id", "")),
            row_id=str(row.get("id", "")) if row else "",
            field=field,
            severity=severity,
        )
    )


def expected_violations(document: Mapping[str, Any], context: OracleContext) -> set[ViolationTuple]:
    result: set[ViolationTuple] = set()
    for section in document.get("sections", []):
        for row_type, plural, required in (
            ("quality", "qualities", ("internalName", "internalUri", "internalUnit", "dataType")),
            ("activity", "activities", ("internalName", "internalUri", "returnType")),
        ):
            for row in section.get(plural, []):
                mapped = bool(row.get("internalName") or is_rfc3987_iri(str(row.get("internalUri", ""))))
                if mapped:
                    for field in required:
                        if not row.get(field):
                            _append(result, "completeness", section, row, field, "warning")
                else:
                    _append(result, "completeness", section, row, "row", "warning")

                iri_fields = ("internalUri", "pcaUri", "uom") if row_type == "quality" else ("internalUri", "pcaUri")
                for field in iri_fields:
                    value = str(row.get(field, ""))
                    if value and value != "-" and not is_rfc3987_iri(value):
                        _append(result, "iri_syntax", section, row, field, "error")

        class_data = section.get("pcaClass") or {}
        existence: list[tuple[str, Mapping[str, Any] | None, str, str]] = []
        if class_data.get("pcaUri"):
            existence.append((str(class_data["pcaUri"]), None, "pcaUri", "section"))
        for row_type, plural in (("quality", "qualities"), ("activity", "activities")):
            for row in section.get(plural, []):
                fields = ("pcaUri", "uom", "internalUri") if row_type == "quality" else ("pcaUri", "internalUri")
                for field in fields:
                    existence.append((str(row.get(field, "")), row, field, row_type))
        for value, row, field, _ in existence:
            if value and value != "-" and is_rfc3987_iri(value) and not context.mentioned(value):
                _append(result, "term_existence", section, row, field, "error")

        class_uri = str(class_data.get("pcaUri", ""))
        if class_uri:
            for row_type, plural in (("quality", "qualities"), ("activity", "activities")):
                for row in section.get(plural, []):
                    for field in ("pcaUri", "internalUri"):
                        value = str(row.get(field, ""))
                        if value and value != "-" and is_rfc3987_iri(value) and not context.applicable(class_uri, value, row_type):
                            _append(result, "applicability", section, row, field, "warning")
    return result


def evaluate_document(document: Mapping[str, Any], context: OracleContext) -> dict[str, Any]:
    tuples = expected_violations(document, context)
    mention_only: set[str] = set()
    for section in document.get("sections", []):
        values = []
        class_data = section.get("pcaClass") or {}
        values.append(class_data.get("pcaUri", ""))
        for row in section.get("qualities", []) + section.get("activities", []):
            values.extend(row.get(field, "") for field in ("pcaUri", "internalUri", "uom"))
        mention_only.update(
            str(value) for value in values
            if value and value != "-" and context.mentioned(str(value)) and not context.declared(str(value))
        )
    return {
        "tuples": tuples,
        "overall_status": recompute_status(tuples),
        "mention_only": mention_only,
        "layer_counts": {layer: sum(item.layer == layer for item in tuples) for layer in LAYERS},
    }
