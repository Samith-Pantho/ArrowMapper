"""SHACL differential for RO3.

Layers 1 and 2 are executed as SHACL constraints. For layers 3 and 4 the
reference facts -- is this IRI mentioned, is this filler licensed for this
class -- are read from the source and condition graphs by SPARQL, and SHACL
checks the constraint logic over them. That matches the independence boundary
registered as decision D4: the facts come from the graphs, never from the
primary oracle's verdict, so the SHACL result can disagree with the oracle.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, SH, XSD

from validation.common.evidence import sha256_file, write_text_atomic
from validation.common.ro1 import HAS_QUALITY, PARTICIPANT_IN
from validation.common.ro3 import ViolationTuple, layer_severity_map
from validation.common.ro3_oracle import (
    APPLICABILITY_FIELDS, EXISTENCE_FIELDS, is_rfc3987_iri, iri_variants,
)


EX = Namespace("urn:arrowmapper:validation:ro3:")
IRI_ENVELOPE_PATTERN = r"^[A-Za-z][A-Za-z0-9+.-]*:[^ <>\"{}|\\^`]*$"


class GraphFacts:
    """Layer 3 and 4 reference facts read from a graph with SPARQL.

    This is a second implementation of the two reference questions the oracle
    answers with triple walks. The queries follow the registered readings --
    mention as subject or object with the http/https and trailing-slash variants,
    and a restriction reached through ``rdfs:subClassOf*`` -- so a disagreement
    between the two means one of them transcribed a reading wrongly.
    """

    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self._named: dict[tuple[str, str], bool] = {}

    def mentioned(self, value: str) -> bool:
        for variant in iri_variants(value):
            query = f"ASK {{ {{ <{variant}> ?p ?o }} UNION {{ ?s ?p <{variant}> }} }}"
            if bool(self.graph.query(query).askAnswer):
                return True
        return False

    def applicable(self, class_uri: str, value: str, row_type: str) -> bool:
        predicate = HAS_QUALITY if row_type == "quality" else PARTICIPANT_IN
        query = (
            "ASK { "
            f"<{class_uri}> <http://www.w3.org/2000/01/rdf-schema#subClassOf>* ?ancestor . "
            "?ancestor <http://www.w3.org/2000/01/rdf-schema#subClassOf> ?restriction . "
            "?restriction a <http://www.w3.org/2002/07/owl#Restriction> ; "
            f"<http://www.w3.org/2002/07/owl#onProperty> <{predicate}> ; "
            f"<http://www.w3.org/2002/07/owl#someValuesFrom> <{value}> . }}"
        )
        if bool(self.graph.query(query).askAnswer):
            return True
        # A declared filler that is a subclass of the submitted one licenses it, provided some
        # restriction on the same property in the graph names the submitted filler. The two
        # conditions share no variable, so the registered reading is their conjunction; they
        # are asked separately because the cheap one usually ends the question and, evaluated
        # inside one pattern, it made each lookup on a graph with many restrictions cost seconds.
        if not self._some_restriction_names(predicate, value):
            return False
        query = (
            "ASK { "
            f"<{class_uri}> <http://www.w3.org/2000/01/rdf-schema#subClassOf>* ?ancestor . "
            "?ancestor <http://www.w3.org/2000/01/rdf-schema#subClassOf> ?restriction . "
            "?restriction a <http://www.w3.org/2002/07/owl#Restriction> ; "
            f"<http://www.w3.org/2002/07/owl#onProperty> <{predicate}> ; "
            "<http://www.w3.org/2002/07/owl#someValuesFrom> ?declared . "
            f"?declared <http://www.w3.org/2000/01/rdf-schema#subClassOf>* <{value}> . }}"
        )
        return bool(self.graph.query(query).askAnswer)

    def _some_restriction_names(self, predicate: str, value: str) -> bool:
        """Whether any restriction on ``predicate`` in the graph has ``value`` as its filler."""
        key = (predicate, value)
        if key not in self._named:
            query = (
                "ASK { ?other a <http://www.w3.org/2002/07/owl#Restriction> ; "
                f"<http://www.w3.org/2002/07/owl#onProperty> <{predicate}> ; "
                f"<http://www.w3.org/2002/07/owl#someValuesFrom> <{value}> . }}"
            )
            self._named[key] = bool(self.graph.query(query).askAnswer)
        return self._named[key]


def generated_shapes(catalogue: Mapping[str, Any]) -> Graph:
    """Generate the shapes graph; every severity is read from the catalogue."""
    severities = layer_severity_map(catalogue)
    sh_severity = {"warning": SH.Warning, "error": SH.Violation}
    severity_of = {layer: sh_severity[value] for layer, value in severities.items()}
    graph = Graph()
    graph.bind("sh", SH)
    graph.bind("ro3", EX)

    def min_count_shape(
        name: str, target_class: URIRef, path: URIRef, severity: URIRef, layer: str
    ) -> None:
        shape = EX[name]
        graph.add((shape, RDF.type, SH.NodeShape))
        graph.add((shape, SH.targetClass, target_class))
        prop = BNode()
        graph.add((shape, SH.property, prop))
        graph.add((prop, SH.path, path))
        graph.add((prop, SH.minCount, Literal(1, datatype=XSD.integer)))
        graph.add((prop, SH.severity, severity))
        graph.add((prop, EX.layer, Literal(layer)))

    def sparql_shape(
        name: str, target_class: URIRef, predicate: URIRef, severity: URIRef, layer: str
    ) -> None:
        shape = EX[name]
        graph.add((shape, RDF.type, SH.NodeShape))
        graph.add((shape, SH.targetClass, target_class))
        graph.add((shape, SH.severity, severity))
        graph.add((shape, EX.layer, Literal(layer)))
        constraint = BNode()
        graph.add((shape, SH.sparql, constraint))
        graph.add((constraint, EX.layer, Literal(layer)))
        graph.add((constraint, SH.message, Literal(f"RO3 {layer} constraint failed")))
        graph.add((constraint, SH.select, Literal(
            "SELECT $this WHERE { FILTER NOT EXISTS { "
            f"$this <{predicate}> true . "
            "} }"
        )))

    # These are deliberately different implementations of the registered
    # rules: SHACL Core cardinality for layer 1 and SHACL-SPARQL constraints
    # over oracle-materialised reference facts for layers 3 and 4.
    min_count_shape(
        "CompletenessShape", EX.CompletenessField, EX.present, severity_of["completeness"], "completeness"
    )
    sparql_shape(
        "ExistenceShape", EX.ExistenceField, EX.exists, severity_of["term_existence"], "term_existence"
    )
    sparql_shape(
        "ApplicabilityShape", EX.ApplicabilityField, EX.applicable, severity_of["applicability"], "applicability"
    )

    iri_shape = EX.IriShape
    graph.add((iri_shape, RDF.type, SH.NodeShape))
    graph.add((iri_shape, SH.targetClass, EX.IriField))
    iri_prop = BNode()
    graph.add((iri_shape, SH.property, iri_prop))
    graph.add((iri_prop, SH.path, EX.value))
    # XPath/SPARQL regex. This deliberately checks the absolute-IRI envelope;
    # the recursive RFC recogniser remains the primary oracle and every
    # disagreement is retained rather than silently voted away.
    graph.add((iri_prop, SH.pattern, Literal(IRI_ENVELOPE_PATTERN)))
    graph.add((iri_prop, SH.severity, severity_of["iri_syntax"]))
    graph.add((iri_prop, EX.layer, Literal("iri_syntax")))

    for operator in catalogue.get("operators", []):
        graph.add((EX[f"operator-{operator['id']}"], EX.layer, Literal(operator["layer"])))
        graph.add((EX[f"operator-{operator['id']}"], EX.severity, Literal(operator["severity"])))
    return graph


def write_shapes(path: Path | str, catalogue: Mapping[str, Any]) -> Path:
    destination = Path(path)
    write_text_atomic(destination, generated_shapes(catalogue).serialize(format="turtle"))
    write_text_atomic(
        destination.with_suffix(destination.suffix + ".sha256"),
        f"{sha256_file(destination)}  {destination.name}\n",
    )
    return destination


def render_document(document: Mapping[str, Any], context: Any) -> Graph:
    graph = Graph()
    graph.bind("ro3", EX)
    serial = 0

    def field_node(layer: str, section_id: str, row_id: str, field: str) -> URIRef:
        nonlocal serial
        serial += 1
        node = EX[f"field-{serial}"]
        graph.add((node, EX.layer, Literal(layer)))
        graph.add((node, EX.sectionId, Literal(section_id)))
        graph.add((node, EX.rowId, Literal(row_id)))
        graph.add((node, EX.field, Literal(field)))
        return node

    for section in document.get("sections", []):
        section_id = str(section.get("id", ""))
        class_uri = str((section.get("pcaClass") or {}).get("pcaUri", ""))
        if class_uri and is_rfc3987_iri(class_uri):
            node = field_node("term_existence", section_id, "", "pcaUri")
            graph.add((node, RDF.type, EX.ExistenceField))
            graph.add((node, EX.exists, Literal(context.mentioned(class_uri))))

        for row_type, plural, required, iri_fields in (
            ("quality", "qualities", ("internalName", "internalUri", "internalUnit", "dataType"), ("internalUri", "pcaUri", "uom")),
            ("activity", "activities", ("internalName", "internalUri", "returnType"), ("internalUri", "pcaUri")),
        ):
            existence_fields = EXISTENCE_FIELDS[row_type]
            for row in section.get(plural, []):
                row_id = str(row.get("id", ""))
                mapped = bool(row.get("internalName") or is_rfc3987_iri(str(row.get("internalUri", ""))))
                if mapped:
                    for field in required:
                        node = field_node("completeness", section_id, row_id, field)
                        graph.add((node, RDF.type, EX.CompletenessField))
                        if row.get(field):
                            graph.add((node, EX.present, Literal(True)))
                else:
                    node = field_node("completeness", section_id, row_id, "row")
                    graph.add((node, RDF.type, EX.CompletenessField))

                for field in iri_fields:
                    value = str(row.get(field, ""))
                    if not value or value == "-":
                        continue
                    iri_node = field_node("iri_syntax", section_id, row_id, field)
                    graph.add((iri_node, RDF.type, EX.IriField))
                    graph.add((iri_node, EX.value, Literal(value)))
                    if field in existence_fields and is_rfc3987_iri(value):
                        exists_node = field_node("term_existence", section_id, row_id, field)
                        graph.add((exists_node, RDF.type, EX.ExistenceField))
                        graph.add((exists_node, EX.exists, Literal(context.mentioned(value))))

                for field in APPLICABILITY_FIELDS[row_type]:
                    value = str(row.get(field, ""))
                    if class_uri and value and value != "-" and is_rfc3987_iri(value):
                        node = field_node("applicability", section_id, row_id, field)
                        graph.add((node, RDF.type, EX.ApplicabilityField))
                        graph.add((node, EX.applicable, Literal(context.applicable(class_uri, value, row_type))))
    return graph


def validate_document_shacl(
    document: Mapping[str, Any], context: Any, catalogue: Mapping[str, Any],
    *, shapes: Graph | None = None, meta_shacl: bool = True,
) -> tuple[set[ViolationTuple], bool, str]:
    """Validate one document. ``context`` answers ``mentioned`` and ``applicable``.

    ``shapes`` lets a caller that validates thousands of documents build the
    shapes once; ``meta_shacl`` lets it check them against the SHACL-SHACL
    shapes on the first call only, since the shapes never change.
    """
    try:
        from pyshacl import validate
    except ImportError as exc:  # pragma: no cover - environment guard
        raise RuntimeError("pyshacl is required for the RO3 SHACL differential") from exc

    data_graph = render_document(document, context)
    shapes = shapes if shapes is not None else generated_shapes(catalogue)
    conforms, results_graph, results_text = validate(
        data_graph,
        shacl_graph=shapes,
        inference="none",
        abort_on_first=False,
        meta_shacl=meta_shacl,
        advanced=True,
    )
    findings: set[ViolationTuple] = set()
    components: dict[ViolationTuple, set[Any]] = {}
    severity_map = {SH.Warning: "warning", SH.Violation: "error", SH.Info: "info"}
    for result in results_graph.subjects(RDF.type, SH.ValidationResult):
        focus = results_graph.value(result, SH.focusNode)
        source_shape = results_graph.value(result, SH.sourceShape)
        layer = data_graph.value(focus, EX.layer)
        if layer is None and source_shape is not None:
            layer = shapes.value(source_shape, EX.layer)
        severity = results_graph.value(result, SH.resultSeverity)
        found = ViolationTuple(
            layer=str(layer or "unknown"),
            section_id=str(data_graph.value(focus, EX.sectionId) or ""),
            row_id=str(data_graph.value(focus, EX.rowId) or ""),
            field=str(data_graph.value(focus, EX.field) or ""),
            severity=severity_map.get(severity, "error"),
        )
        findings.add(found)
        components.setdefault(found, set()).add(results_graph.value(result, SH.sourceConstraintComponent))
    # The comparison key omits the constraint component. If two components ever
    # fired on one focus node at one severity they would collapse into a single
    # tuple, so the collapse is refused rather than compared.
    collapsed = [item for item, names in components.items() if len(names) > 1]
    if collapsed:
        raise RuntimeError(f"two SHACL constraint components reported the same tuple: {collapsed[:3]}")
    return findings, bool(conforms), str(results_text)


def planted_controls(catalogue: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Return documents with one known fault each, over a small hand-written graph.

    Each control states its expected tuples literally, so the check does not
    depend on the oracle and cannot be satisfied by shapes that flag nothing:
    the clean control must stay silent and every planted fault must fire in its
    own layer. The graph licenses the template terms for the class and mentions
    one further term that nothing licenses.
    """
    from rdflib.namespace import OWL, RDFS

    class_uri = "https://control.example.test/class/pump"
    template_quality = "https://control.example.test/quality/flow"
    company_quality = "https://control.example.test/company/flow"
    unlicensed = "https://control.example.test/company/other"
    absent = "https://control.example.test/company/absent"

    graph = Graph()
    for filler in (template_quality, company_quality):
        restriction = BNode()
        graph.add((URIRef(class_uri), RDFS.subClassOf, restriction))
        graph.add((restriction, RDF.type, OWL.Restriction))
        graph.add((restriction, OWL.onProperty, URIRef(HAS_QUALITY)))
        graph.add((restriction, OWL.someValuesFrom, URIRef(filler)))
        graph.add((URIRef(filler), RDF.type, RDFS.Resource))
    graph.add((URIRef(unlicensed), RDF.type, RDFS.Resource))

    def document(**overrides: str) -> dict[str, Any]:
        row = {
            "id": "q1", "pcaName": "Flow", "pcaUri": template_quality, "uom": "-",
            "internalName": "Flow", "internalUri": company_quality, "internalUnit": "L/s",
            "dataType": "xsd:decimal",
        }
        row.update(overrides)
        return {"sections": [{
            "id": "s1", "pcaClass": {"pcaUri": class_uri, "pcaName": "Pump"},
            "qualities": [row], "activities": [],
        }]}

    severities = layer_severity_map(catalogue)

    def tuple_for(layer: str, field: str) -> ViolationTuple:
        return ViolationTuple(layer, "s1", "q1", field, severities[layer])

    return [
        {"id": "CONTROL-CLEAN", "document": document(), "graph": graph, "expected": set()},
        {
            "id": "CONTROL-COMPLETENESS", "document": document(internalUnit=""), "graph": graph,
            "expected": {tuple_for("completeness", "internalUnit")},
        },
        {
            "id": "CONTROL-IRI-SYNTAX", "document": document(internalUri="not an iri"), "graph": graph,
            "expected": {tuple_for("iri_syntax", "internalUri")},
        },
        {
            "id": "CONTROL-TERM-EXISTENCE", "document": document(pcaUri=absent), "graph": graph,
            "expected": {
                tuple_for("term_existence", "pcaUri"), tuple_for("applicability", "pcaUri"),
            },
        },
        {
            "id": "CONTROL-APPLICABILITY", "document": document(pcaUri=unlicensed), "graph": graph,
            "expected": {tuple_for("applicability", "pcaUri")},
        },
        {
            # The company's own term is neither looked up nor checked for licensing.
            "id": "CONTROL-INTERNAL-SILENT", "document": document(internalUri=absent), "graph": graph,
            "expected": set(),
        },
    ]
