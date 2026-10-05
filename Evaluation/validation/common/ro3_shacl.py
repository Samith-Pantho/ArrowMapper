"""SHACL differential for RO3.

Layers 1 and 2 are executed as SHACL constraints.  For layers 3 and 4 the
source/condition oracle materialises the graph facts and SHACL checks the
constraint logic, matching the independence boundary registered for Phase 6.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, SH, XSD

from validation.common.evidence import sha256_file, write_text_atomic
from validation.common.ro3 import ViolationTuple
from validation.common.ro3_oracle import OracleContext, is_rfc3987_iri


EX = Namespace("urn:arrowmapper:validation:ro3:")


def generated_shapes(catalogue: Mapping[str, Any]) -> Graph:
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
        "CompletenessShape", EX.CompletenessField, EX.present, SH.Warning, "completeness"
    )
    sparql_shape(
        "ExistenceShape", EX.ExistenceField, EX.exists, SH.Violation, "term_existence"
    )
    sparql_shape(
        "ApplicabilityShape", EX.ApplicabilityField, EX.applicable, SH.Warning, "applicability"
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
    graph.add((iri_prop, SH.pattern, Literal(r"^[A-Za-z][A-Za-z0-9+.-]*:[^ <>\"{}|\\^`]*$")))
    graph.add((iri_prop, SH.flags, Literal("s")))
    graph.add((iri_prop, SH.severity, SH.Violation))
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


def render_document(document: Mapping[str, Any], context: OracleContext) -> Graph:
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
                    if is_rfc3987_iri(value):
                        exists_node = field_node("term_existence", section_id, row_id, field)
                        graph.add((exists_node, RDF.type, EX.ExistenceField))
                        graph.add((exists_node, EX.exists, Literal(context.mentioned(value))))

                for field in ("pcaUri", "internalUri"):
                    value = str(row.get(field, ""))
                    if class_uri and value and value != "-" and is_rfc3987_iri(value):
                        node = field_node("applicability", section_id, row_id, field)
                        graph.add((node, RDF.type, EX.ApplicabilityField))
                        graph.add((node, EX.applicable, Literal(context.applicable(class_uri, value, row_type))))
    return graph


def validate_document_shacl(
    document: Mapping[str, Any], context: OracleContext, catalogue: Mapping[str, Any]
) -> tuple[set[ViolationTuple], bool, str]:
    try:
        from pyshacl import validate
    except ImportError as exc:  # pragma: no cover - environment guard
        raise RuntimeError("pyshacl is required for the RO3 SHACL differential") from exc

    data_graph = render_document(document, context)
    shapes = generated_shapes(catalogue)
    conforms, results_graph, results_text = validate(
        data_graph,
        shacl_graph=shapes,
        inference="none",
        abort_on_first=False,
        meta_shacl=True,
        advanced=True,
    )
    findings: set[ViolationTuple] = set()
    severity_map = {SH.Warning: "warning", SH.Violation: "error", SH.Info: "info"}
    for result in results_graph.subjects(RDF.type, SH.ValidationResult):
        focus = results_graph.value(result, SH.focusNode)
        source_shape = results_graph.value(result, SH.sourceShape)
        layer = data_graph.value(focus, EX.layer)
        if layer is None and source_shape is not None:
            layer = shapes.value(source_shape, EX.layer)
        severity = results_graph.value(result, SH.resultSeverity)
        findings.add(
            ViolationTuple(
                layer=str(layer or "unknown"),
                section_id=str(data_graph.value(focus, EX.sectionId) or ""),
                row_id=str(data_graph.value(focus, EX.rowId) or ""),
                field=str(data_graph.value(focus, EX.field) or ""),
                severity=severity_map.get(severity, "error"),
            )
        )
    return findings, bool(conforms), str(results_text)
