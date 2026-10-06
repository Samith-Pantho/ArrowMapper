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


# Layer 1's required fields, written independently of production. The study
# asserts that this table equals the one registered in the catalogue,
# so editing either side alone fails before a request is sent.
REQUIRED_FIELDS: dict[str, tuple[str, ...]] = {
    "quality": ("internalName", "internalUri", "internalUnit", "dataType"),
    "activity": ("internalName", "internalUri", "returnType"),
}

# The fields each graph-backed or syntactic layer examines, per row type. The
# company's own ``internalUri`` is read by layers 1 and 2 only: layers 3 and 4
# ask the PCA RDL repository, which holds no company terms, so they examine PCA
# URIs alone.
IRI_FIELDS: dict[str, tuple[str, ...]] = {
    "quality": ("internalUri", "pcaUri", "uom"),
    "activity": ("internalUri", "pcaUri"),
}
EXISTENCE_FIELDS: dict[str, tuple[str, ...]] = {
    "quality": ("pcaUri", "uom"),
    "activity": ("pcaUri",),
}
APPLICABILITY_FIELDS: dict[str, tuple[str, ...]] = {
    "quality": ("pcaUri",),
    "activity": ("pcaUri",),
}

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
        if "%" in literal:  # RFC 3987 defines no zone identifier (RFC 6874 does)
            return False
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
        for variant in iri_variants(value):
            ref = URIRef(variant)
            if (
                next(self.graph.triples((ref, RDF.type, None)), None) is not None
                or next(self.graph.triples((ref, RDFS.label, None)), None) is not None
            ):
                return True
        return False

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

    def generalisations(self, term: URIRef) -> set[URIRef]:
        """``term`` and every named class it is a subclass of."""
        pending = [term]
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

    def restriction_fillers(self, predicate: URIRef) -> set[URIRef]:
        """Every filler some ``someValuesFrom`` restriction on ``predicate`` names, whichever class holds it."""
        cache = self.__dict__.setdefault("_restriction_fillers", {})
        if predicate not in cache:
            fillers: set[URIRef] = set()
            for restriction in self.graph.subjects(OWL.onProperty, predicate):
                if (restriction, RDF.type, OWL.Restriction) in self.graph:
                    fillers.update(
                        value for value in self.graph.objects(restriction, OWL.someValuesFrom)
                        if isinstance(value, URIRef)
                    )
            cache[predicate] = fillers
        return cache[predicate]

    def applicable(self, class_uri: str, filler_uri: str, row_type: str) -> bool:
        """Is ``filler_uri`` licensed for the class by a someValuesFrom restriction?

        The reading is fixed from the installed graph before any request is sent. A
        class declares a filler F on the property, on itself or on a named
        superclass. The submitted filler G is licensed when G equals F, or when F
        is a subclass of G and some class in the graph holds a restriction on the
        same property whose filler is G.
        """
        predicate = URIRef(HAS_QUALITY if row_type == "quality" else PARTICIPANT_IN)
        filler = URIRef(filler_uri)
        reached = False
        for subject in self.superclasses(class_uri):
            for restriction in self.graph.objects(subject, RDFS.subClassOf):
                if (
                    (restriction, RDF.type, OWL.Restriction) not in self.graph
                    or (restriction, OWL.onProperty, predicate) not in self.graph
                ):
                    continue
                if (restriction, OWL.someValuesFrom, filler) in self.graph:
                    return True
                if not reached:
                    reached = any(
                        isinstance(declared, URIRef) and filler in self.generalisations(declared)
                        for declared in self.graph.objects(restriction, OWL.someValuesFrom)
                    )
        return reached and filler in self.restriction_fillers(predicate)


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
            ("quality", "qualities", REQUIRED_FIELDS["quality"]),
            ("activity", "activities", REQUIRED_FIELDS["activity"]),
        ):
            for row in section.get(plural, []):
                mapped = bool(row.get("internalName") or is_rfc3987_iri(str(row.get("internalUri", ""))))
                if mapped:
                    for field in required:
                        if not row.get(field):
                            _append(result, "completeness", section, row, field, "warning")
                else:
                    _append(result, "completeness", section, row, "row", "warning")

                for field in IRI_FIELDS[row_type]:
                    value = str(row.get(field, ""))
                    if value and value != "-" and not is_rfc3987_iri(value):
                        _append(result, "iri_syntax", section, row, field, "error")

        class_data = section.get("pcaClass") or {}
        existence: list[tuple[str, Mapping[str, Any] | None, str, str]] = []
        if class_data.get("pcaUri"):
            existence.append((str(class_data["pcaUri"]), None, "pcaUri", "section"))
        for row_type, plural in (("quality", "qualities"), ("activity", "activities")):
            for row in section.get(plural, []):
                for field in EXISTENCE_FIELDS[row_type]:
                    existence.append((str(row.get(field, "")), row, field, row_type))
        for value, row, field, _ in existence:
            if value and value != "-" and is_rfc3987_iri(value) and not context.mentioned(value):
                _append(result, "term_existence", section, row, field, "error")

        class_uri = str(class_data.get("pcaUri", ""))
        if class_uri:
            for row_type, plural in (("quality", "qualities"), ("activity", "activities")):
                for row in section.get(plural, []):
                    for field in APPLICABILITY_FIELDS[row_type]:
                        value = str(row.get(field, ""))
                        if value and value != "-" and is_rfc3987_iri(value) and not context.applicable(class_uri, value, row_type):
                            _append(result, "applicability", section, row, field, "warning")
    return result


def evaluate_document(
    document: Mapping[str, Any], context: OracleContext,
    availability: Mapping[str, bool] | None = None,
) -> dict[str, Any]:
    """Return the expected tuples and decision for one document.

    ``availability`` states which graph-backed layers the store can answer. A
    layer that cannot answer reports nothing, and the decision table then yields
    ``incomplete`` where no error outranks it.
    """
    tuples = expected_violations(document, context)
    down = {layer for layer, ok in (availability or {}).items() if not ok}
    if "term_existence" in down:
        down.add("applicability")
    tuples = {item for item in tuples if item.layer not in down}
    mention_only: set[str] = set()
    for section in document.get("sections", []):
        values = []
        class_data = section.get("pcaClass") or {}
        values.append(class_data.get("pcaUri", ""))
        for row in section.get("qualities", []) + section.get("activities", []):
            values.extend(row.get(field, "") for field in ("pcaUri", "uom"))
        # A malformed IRI is reported by layer 2 and is never looked up, so it is
        # skipped here instead of being handed to the graph as a URI it is not.
        mention_only.update(
            str(value) for value in values
            if value and value != "-" and is_rfc3987_iri(str(value))
            and context.mentioned(str(value)) and not context.declared(str(value))
        )
    return {
        "tuples": tuples,
        "overall_status": recompute_status(tuples, availability),
        "mention_only": mention_only,
        "layer_counts": {layer: sum(item.layer == layer for item in tuples) for layer in LAYERS},
    }
