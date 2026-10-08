"""External-tool execution and provenance capture for RO1."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import time
import urllib.parse
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from validation.common.evidence import sha256_file
from validation.common.ro1 import (
    HAS_QUALITY,
    PARTICIPANT_IN,
    OntologyPopulation,
    Ro1Error,
    TemplateCase,
    graph_restrictions,
    parse_turtle,
    precision_recall,
)
from validation.common.rdl_oracle import graph_digest

# The malformed IRI RO1's filler mutation writes into a generated template. RO3's
# oracle corpus carries the same value, so both import this one definition.
RO1_MALFORMED_IRI = "../not a registered iri"


def load_json_config(path: Path) -> Any:
    """Read the JSON-compatible YAML used throughout ``validation/config``."""
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def parse_robot_report_tsv(path: Path) -> dict[str, int]:
    """Return ``{check_name: violation_count}`` from a ``report --format tsv`` file.

    The TSV already carries the violated check name in its ``Rule Name`` column
    (``Level, Rule Name, Subject, Property, Value``), so a per-check
    classification does not require the YAML output format.
    """
    if not path.is_file():
        return {}
    counts: dict[str, int] = {}
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle, delimiter="\t")
        header = next(reader, None)
        if header is None:
            return {}
        for row in reader:
            if not row or not any(cell.strip() for cell in row):
                continue
            check_name = row[1].strip() if len(row) > 1 else ""
            if check_name:
                counts[check_name] = counts.get(check_name, 0) + 1
    return counts


def _command_text(command: Sequence[str]) -> str:
    return " ".join(shlex.quote(str(item)) for item in command)


def run_command(command: Sequence[str], *, cwd: Path, timeout: float = 600.0) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        process = subprocess.run(
            [str(item) for item in command],
            cwd=cwd,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
        return {
            "command": _command_text(command),
            "exit_code": process.returncode,
            "stdout": process.stdout,
            "stderr": process.stderr,
            "elapsed_seconds": time.perf_counter() - started,
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "command": _command_text(command),
            "exit_code": None,
            "stdout": exc.stdout or "",
            "stderr": exc.stderr or "",
            "elapsed_seconds": time.perf_counter() - started,
            "timed_out": True,
        }


# Several ROBOT/HermiT processes run side by side once the sampled cases are sharded. With the default
# JVM each one starts 15 G1 threads and 12 JIT compiler threads, so six of them oversubscribe a
# 20-core host: `robot report` took 25.7 s with six at once against 6.2 s alone, and the six-case wave
# took 12.4 min. One serial GC thread and C1-only compilation took the same wave to 5.1 min with
# identical results. ARROWMAPPER_ROBOT_JVM_FLAGS replaces the flags; an empty value restores the
# JVM defaults.
DEFAULT_ROBOT_JVM_FLAGS = ("-XX:+UseSerialGC", "-XX:TieredStopAtLevel=1")


def robot_jvm_flags(environment: dict[str, str] | None = None) -> list[str]:
    values = os.environ if environment is None else environment
    raw = values.get("ARROWMAPPER_ROBOT_JVM_FLAGS")
    if raw is None:
        return list(DEFAULT_ROBOT_JVM_FLAGS)
    return shlex.split(raw)


def robot_command(environment: dict[str, str] | None = None) -> list[str] | None:
    values = os.environ if environment is None else environment
    executable = values.get("ARROWMAPPER_ROBOT_COMMAND")
    if executable:
        resolved = shutil.which(executable) if len(Path(executable).parts) == 1 else executable
        if resolved and Path(resolved).exists():
            return [str(resolved)]
    jar = values.get("ARROWMAPPER_ROBOT_JAR")
    if jar and Path(jar).is_file():
        java = values.get("ARROWMAPPER_JAVA_COMMAND") or shutil.which("java")
        if java:
            return [str(java), *robot_jvm_flags(values), "-jar", str(Path(jar).resolve())]
    discovered = shutil.which("robot")
    return [discovered] if discovered else None


def tool_version(command: Sequence[str], *, cwd: Path) -> dict[str, Any]:
    for argument in ("--version", "version"):
        result = run_command([*command, argument], cwd=cwd, timeout=30)
        if result["exit_code"] == 0:
            return result
    return result


def tool_provenance(command: Sequence[str], *, cwd: Path) -> dict[str, Any]:
    java = os.environ.get("ARROWMAPPER_JAVA_COMMAND") or shutil.which("java")
    command_files = [Path(item) for item in command if Path(item).is_file()]
    return {
        "robot_version": tool_version(command, cwd=cwd),
        "java_version": (
            run_command([java, "-version"], cwd=cwd, timeout=30) if java else None
        ),
        "command_files": [file_record(path) for path in command_files],
        "configured_image_digest": os.environ.get("ARROWMAPPER_ROBOT_IMAGE_DIGEST"),
    }


def read_verify_violations(output_dir: Path) -> dict[str, int]:
    """Return one violation-row count per ROBOT ``verify`` rule.

    ``robot verify`` writes one CSV per query, named after the query file, and a
    non-zero exit code only tells us that *some* rule matched.  Reading the row
    counts is what lets a positive control assert that the rule assigned to a
    mutation is the rule that fired.
    """
    counts: dict[str, int] = {}
    for path in sorted(Path(output_dir).glob("*.csv")):
        try:
            with path.open("r", encoding="utf-8", newline="") as handle:
                rows = [row for row in csv.reader(handle) if any(cell.strip() for cell in row)]
        except OSError:
            continue
        counts[path.stem] = max(0, len(rows) - 1)
    return counts


def file_record(path: Path) -> dict[str, Any]:
    return {
        "path": str(path),
        "exists": path.is_file(),
        "size": path.stat().st_size if path.is_file() else None,
        "sha256": sha256_file(path) if path.is_file() else None,
    }


def materialize_offline_inputs(
    sources: Sequence[Path], output_dir: Path
) -> tuple[list[Path], list[dict[str, Any]]]:
    """Copy pinned ontologies without remote import declarations.

    Every ontology needed by this study is supplied explicitly. Removing only
    ``owl:imports`` prevents OWLAPI from replacing that registered input set
    with mutable network content while preserving all local axioms.
    """
    from rdflib import Graph
    from rdflib.namespace import OWL

    output_dir.mkdir(parents=True, exist_ok=True)
    prepared: list[Path] = []
    records: list[dict[str, Any]] = []
    for index, source in enumerate(sources, 1):
        source = Path(source).resolve()
        graph = Graph().parse(source, format="turtle")
        imports = sorted(str(value) for value in graph.objects(None, OWL.imports))
        graph.remove((None, OWL.imports, None))
        destination = output_dir / f"{index:02d}-{source.name}"
        graph.serialize(destination=destination, format="turtle")
        prepared.append(destination)
        records.append(
            {
                "source": file_record(source),
                "prepared": file_record(destination),
                "removed_imports": imports,
            }
        )
    return prepared, records


CONVERSION_COMPARISON = "logical_axioms_without_declarations_and_ontology_header"


def _strip_owlapi_declarations(graph: "Any") -> None:
    """Remove the owl:Ontology header and entity declarations OWLAPI's
    ``convert`` adds on serialisation, in place, so a stripped graph is
    comparable to the minimal Turtle ArrowMapper writes."""
    from rdflib.namespace import OWL, RDF

    declaration_types = {
        OWL.Class,
        OWL.ObjectProperty,
        OWL.DatatypeProperty,
        OWL.AnnotationProperty,
        OWL.NamedIndividual,
    }
    graph.remove((None, RDF.type, OWL.Ontology))
    for subject, object_type in list(graph.subject_objects(RDF.type)):
        from rdflib import URIRef

        if isinstance(subject, URIRef) and object_type in declaration_types:
            graph.remove((subject, RDF.type, object_type))


def normalized_conversion_graphs(original: Path, converted: Path) -> tuple["Any", "Any"]:
    """Return (original, converted) graphs with OWLAPI's added declarations
    stripped, so both a raw isomorphism check and a second ``robot diff``
    oracle (W6) compare the same normalised content."""
    from rdflib import Graph

    original_graph = parse_turtle(original.read_bytes())
    converted_graph = Graph().parse(converted, format="xml")
    _strip_owlapi_declarations(original_graph)
    _strip_owlapi_declarations(converted_graph)
    return original_graph, converted_graph


def compare_robot_conversion(original: Path, converted: Path) -> dict[str, Any]:
    """Compare logical RDF after ignoring declarations added by OWLAPI."""
    comparison = CONVERSION_COMPARISON
    try:
        original_graph, converted_graph = normalized_conversion_graphs(original, converted)
        return {
            "isomorphic": graph_digest(original_graph) == graph_digest(converted_graph),
            "comparison": comparison,
            "error": None,
        }
    except Exception as exc:
        return {
            "isomorphic": None,
            "comparison": comparison,
            "error": f"{type(exc).__name__}: {exc}",
        }


def run_robot_pipeline(
    *,
    generated_file: Path,
    pinned_inputs: Sequence[Path],
    output_dir: Path,
    rules: Sequence[Path],
    timeout: float = 600.0,
) -> dict[str, Any]:
    """Run merge, reason, verify, report and convert, keeping each verdict apart.

    The workflow status, the HermiT logical result, the SPARQL-rule result and
    the serialisation result are reported separately because the registered
    evaluation design gives them different roles: only the logical and
    serialisation results bear on an RO1 core claim.
    """
    command = robot_command()
    if command is None:
        return {
            "status": "incomplete",
            "reason": "ROBOT executable not configured; set ARROWMAPPER_ROBOT_COMMAND or ARROWMAPPER_ROBOT_JAR",
            "steps": [],
            "reasoning": {"status": "incomplete", "reason": "ROBOT is not configured"},
            "verification": {"status": "incomplete", "reason": "ROBOT is not configured"},
            "conversion_isomorphic": None,
        }
    output_dir.mkdir(parents=True, exist_ok=True)
    merged = output_dir / "merged.owl"
    reasoned = output_dir / "reasoned.owl"
    verify_dir = output_dir / "verify"
    report = output_dir / "report.tsv"
    converted = output_dir / "generated.rdf"
    verify_dir.mkdir(exist_ok=True)

    def named(step: str, result: dict[str, Any]) -> dict[str, Any]:
        return {"step": step, **result}

    merge_args: list[str] = [*command, "merge"]
    for path in [*pinned_inputs, generated_file]:
        merge_args.extend(["--input", str(path.resolve())])
    merge_args.extend(["--output", str(merged.resolve())])
    steps = [named("merge", run_command(merge_args, cwd=output_dir, timeout=timeout))]
    if steps[-1]["exit_code"] == 0:
        steps.append(
            named(
                "reason",
                run_command(
                    [
                        *command,
                        "reason",
                        "--reasoner",
                        "hermit",
                        "--equivalent-classes-allowed",
                        "none",
                        "--input",
                        str(merged.resolve()),
                        "--output",
                        str(reasoned.resolve()),
                    ],
                    cwd=output_dir,
                    timeout=timeout,
                ),
            )
        )
    if steps[-1]["exit_code"] == 0:
        verify_command = [
            *command,
            "verify",
            "--input",
            str(generated_file.resolve()),
            "--queries",
            *(str(path.resolve()) for path in rules),
            "--output-dir",
            str(verify_dir.resolve()),
        ]
        steps.append(named("verify", run_command(verify_command, cwd=output_dir, timeout=timeout)))
    if steps[-1]["exit_code"] == 0:
        steps.append(
            named(
                "report",
                run_command(
                    [
                        *command,
                        "report",
                        "--input",
                        str(merged.resolve()),
                        "--fail-on",
                        "none",
                        "--output",
                        str(report.resolve()),
                    ],
                    cwd=output_dir,
                    timeout=timeout,
                ),
            )
        )
    if steps[-1]["exit_code"] == 0:
        steps.append(
            named(
                "convert",
                run_command(
                    [
                        *command,
                        "convert",
                        "--input",
                        str(generated_file.resolve()),
                        "--format",
                        "owl",
                        "--output",
                        str(converted.resolve()),
                    ],
                    cwd=output_dir,
                    timeout=timeout,
                ),
            )
        )

    by_step = {step["step"]: step for step in steps}
    timed_out = any(step["timed_out"] for step in steps)

    reason_step = by_step.get("reason")
    if reason_step is None:
        reasoning = {"status": "not_run", "reason": "merge did not complete"}
    elif reason_step["timed_out"]:
        reasoning = {"status": "incomplete", "reason": "HermiT timed out", "exit_code": None}
    elif reason_step["exit_code"] == 0:
        reasoning = {"status": "consistent", "exit_code": 0}
    else:
        reasoning = {
            "status": "rejected",
            "exit_code": reason_step["exit_code"],
            "detail": (reason_step["stderr"] or reason_step["stdout"])[-2000:],
        }

    verify_step = by_step.get("verify")
    rule_violations = read_verify_violations(verify_dir)
    if verify_step is None:
        verification = {"status": "not_run", "rule_violations": {}}
    elif verify_step["timed_out"]:
        verification = {"status": "incomplete", "reason": "ROBOT verify timed out", "rule_violations": {}}
    elif verify_step["exit_code"] == 0:
        verification = {"status": "no_violations", "rule_violations": rule_violations}
    elif rule_violations and any(count > 0 for count in rule_violations.values()):
        verification = {"status": "violations_detected", "rule_violations": rule_violations}
    else:
        verification = {
            "status": "tool_error",
            "rule_violations": rule_violations,
            "detail": (verify_step["stderr"] or verify_step["stdout"])[-2000:],
        }

    conversion = (
        compare_robot_conversion(generated_file, converted)
        if converted.is_file()
        else {
            "isomorphic": None,
            "comparison": "logical_axioms_without_declarations_and_ontology_header",
            "error": "converted output is missing",
        }
    )

    workflow_complete = len(steps) == 5 and all(step["exit_code"] == 0 for step in steps)
    if workflow_complete:
        status = "complete"
    elif timed_out:
        status = "incomplete"
    else:
        status = "failed"
    return {
        "status": status,
        "workflow_complete": workflow_complete,
        "failed_step": next(
            (step["step"] for step in steps if step["exit_code"] != 0),
            None if workflow_complete else "not_started",
        ),
        "tool_provenance": tool_provenance(command, cwd=output_dir),
        "steps": steps,
        "reasoning": reasoning,
        "verification": verification,
        "inputs": [file_record(path) for path in [*pinned_inputs, generated_file]],
        "outputs": [file_record(path) for path in (merged, reasoned, report, converted)],
        "verify_outputs": [file_record(path) for path in sorted(verify_dir.glob("*"))],
        "conversion_isomorphic": conversion["isomorphic"],
        "conversion_comparison": conversion["comparison"],
        "conversion_error": conversion["error"],
    }


_SLOT_PROPERTY = {"quality": HAS_QUALITY, "activity": PARTICIPANT_IN}
_SLOT_CURIE = {"quality": "lis:hasQuality", "activity": "lis:participantIn"}
_OTHER_SLOT = {"quality": "activity", "activity": "quality"}

# W3 (full single-fault enumeration, per the exhaustive-operator
# decision): every kind below is applied once per restriction slot (the module's
# grammar has exactly two: the hasQuality restriction and the participantIn
# restriction), giving one mutant per (kind, slot) pair. Two kinds are applied to
# the whole class-level graph rather than to a single slot.
_SLOTTED_KINDS = {
    "wrong_property_to_unregistered",
    "wrong_property_to_other_registered",
    "malformed_property_iri",
    "missing_filler",
    "wrong_filler_category",
    "malformed_filler_iri",
    "wrong_quantifier",
    "duplicate_filler",
    "duplicate_property",
    "restriction_type_missing",
    "restriction_not_blank",
    "subclassof_edge_removed",
    "subclassof_to_equivalentclass",
    "subject_wrong_class",
}
_TEXT_KINDS = {"malformed_property_iri", "malformed_filler_iri"}


def _split_mutation_id(mutation: str) -> tuple[str, str | None]:
    """Return ``(kind, slot)`` for a mutation id such as ``wrong_quantifier_quality``."""
    for slot in ("quality", "activity"):
        suffix = f"_{slot}"
        if mutation.endswith(suffix) and mutation[: -len(suffix)] in _SLOTTED_KINDS:
            return mutation[: -len(suffix)], slot
    return mutation, None


def _find_restriction(graph: "Any", property_uri: str) -> "Any":
    """First restriction blank node on ``property_uri`` that carries a filler."""
    from rdflib.namespace import OWL
    from rdflib import URIRef

    for restriction in graph.subjects(OWL.onProperty, URIRef(property_uri)):
        if graph.value(restriction, OWL.someValuesFrom) is not None:
            return restriction
    return None


def _restriction_class(graph: "Any", restriction: "Any") -> "Any":
    from rdflib.namespace import RDFS

    return next(graph.subjects(RDFS.subClassOf, restriction), None)


def _mutate_property_text(source: Path, destination: Path, kind: str, slot: str) -> Path:
    """Text-level mutations of an IRI: a lenient parser resolves the relative
    reference against the document base instead of failing, while a strict
    loader rejects the document outright; either outcome counts as detection
    and both are recorded (mirrors the original single ``malformed_iri``
    operator, now applied to either the property or the filler position, on
    either registered slot)."""
    text = source.read_text(encoding="utf-8")
    curie = _SLOT_CURIE[slot]
    if kind == "malformed_property_iri":
        marker = f"owl:onProperty {curie}"
        index = text.find(marker)
        if index < 0:
            raise Ro1Error(f"cannot create {kind}_{slot} mutation: no {curie} restriction")
        mutated = (
            text[:index] + "owl:onProperty <../not a registered property>" + text[index + len(marker) :]
        )
    elif kind == "malformed_filler_iri":
        property_marker = f"owl:onProperty {curie}"
        property_index = text.find(property_marker)
        if property_index < 0:
            raise Ro1Error(f"cannot create {kind}_{slot} mutation: no {curie} restriction")
        filler_marker = "owl:someValuesFrom <"
        filler_index = text.index(filler_marker, property_index)
        end = text.index(">", filler_index + len(filler_marker))
        mutated = (
            text[: filler_index + len(filler_marker)] + RO1_MALFORMED_IRI + text[end:]
        )
    else:  # pragma: no cover - guarded by _TEXT_KINDS
        raise Ro1Error(f"unknown RO1 text mutation: {kind}")
    destination.write_text(mutated, encoding="utf-8")
    return destination


def mutate_turtle(
    source: Path,
    destination: Path,
    mutation: str,
    *,
    case: "TemplateCase | None" = None,
    population: "OntologyPopulation | None" = None,
) -> Path:
    """Create a copied mutation without modifying the production output.

    Every mutation is written to ``destination``; ``source`` is the preserved
    ArrowMapper artefact and is never rewritten. ``mutation`` names one of the
    30 registered operators in ``mutation_operators.yaml``: either
    ``<kind>_quality``/``<kind>_activity`` (a single-fault perturbation of the
    hasQuality or participantIn restriction) or one of the two class-level
    operators (``unsatisfiable_class``, ``unexpected_predicate_added``).
    """
    from rdflib import Literal, URIRef
    from rdflib.namespace import OWL, RDF, RDFS

    destination.parent.mkdir(parents=True, exist_ok=True)
    kind, slot = _split_mutation_id(mutation)

    if kind in _TEXT_KINDS:
        if slot is None:
            raise Ro1Error(f"unknown RO1 mutation: {mutation}")
        return _mutate_property_text(source, destination, kind, slot)

    graph = parse_turtle(source.read_bytes())

    if kind == "unsatisfiable_class":
        subject = next(graph.subjects(RDFS.subClassOf, None), None)
        if subject is None:
            raise Ro1Error("cannot create unsatisfiable_class mutation: no generated class")
        graph.add((subject, OWL.disjointWith, subject))
        graph.serialize(destination=destination, format="turtle")
        return destination

    if kind == "unexpected_predicate_added":
        restriction = next(graph.subjects(RDF.type, OWL.Restriction), None)
        if restriction is None:
            raise Ro1Error("cannot create unexpected_predicate_added mutation: no restriction")
        graph.add((restriction, RDFS.comment, Literal("validation-injected annotation")))
        graph.serialize(destination=destination, format="turtle")
        return destination

    if slot is None:
        raise Ro1Error(f"unknown RO1 mutation: {mutation}")

    property_uri = _SLOT_PROPERTY[slot]
    other_property_uri = _SLOT_PROPERTY[_OTHER_SLOT[slot]]
    restriction = _find_restriction(graph, property_uri)
    if restriction is None:
        raise Ro1Error(f"cannot create {mutation} mutation: no filled {slot} restriction")

    if kind == "wrong_property_to_unregistered":
        graph.remove((restriction, OWL.onProperty, URIRef(property_uri)))
        graph.add((restriction, OWL.onProperty, URIRef("urn:arrowmapper:validation:wrong-property")))
    elif kind == "wrong_property_to_other_registered":
        # Filler is left unchanged, so the restriction keeps a registered
        # property but the filler no longer matches its category -- a
        # different single-fault edit from wrong_filler_category, which
        # perturbs the filler instead of the property.
        graph.remove((restriction, OWL.onProperty, URIRef(property_uri)))
        graph.add((restriction, OWL.onProperty, URIRef(other_property_uri)))
    elif kind == "missing_filler":
        graph.remove((restriction, OWL.someValuesFrom, None))
    elif kind == "wrong_filler_category":
        if case is None:
            raise Ro1Error(f"{mutation} mutation requires case")
        replacement = case.activities[0].uri if slot == "quality" else case.qualities[0].uri
        graph.remove((restriction, OWL.someValuesFrom, None))
        graph.add((restriction, OWL.someValuesFrom, URIRef(replacement)))
    elif kind == "wrong_quantifier":
        filler = graph.value(restriction, OWL.someValuesFrom)
        graph.remove((restriction, OWL.someValuesFrom, filler))
        graph.add((restriction, OWL.allValuesFrom, filler))
    elif kind == "duplicate_filler":
        if population is None:
            raise Ro1Error(f"{mutation} mutation requires population")
        current = graph.value(restriction, OWL.someValuesFrom)
        pool = population.qualities if slot == "quality" else population.activities
        other = next((term for term in pool if term.uri != str(current)), None)
        if other is None:
            raise Ro1Error(f"cannot create {mutation} mutation: no alternate {slot} filler")
        graph.add((restriction, OWL.someValuesFrom, URIRef(other.uri)))
    elif kind == "duplicate_property":
        graph.add((restriction, OWL.onProperty, URIRef(other_property_uri)))
    elif kind == "restriction_type_missing":
        graph.remove((restriction, RDF.type, OWL.Restriction))
    elif kind == "restriction_not_blank":
        named = URIRef(f"urn:arrowmapper:validation:non-blank-restriction-{slot}")
        for triple in list(graph.triples((restriction, None, None))):
            graph.remove(triple)
            graph.add((named, triple[1], triple[2]))
        for triple in list(graph.triples((None, None, restriction))):
            graph.remove(triple)
            graph.add((triple[0], triple[1], named))
    elif kind == "subclassof_edge_removed":
        class_subject = _restriction_class(graph, restriction)
        if class_subject is None:
            raise Ro1Error(f"cannot create {mutation} mutation: restriction has no class")
        graph.remove((class_subject, RDFS.subClassOf, restriction))
    elif kind == "subclassof_to_equivalentclass":
        class_subject = _restriction_class(graph, restriction)
        if class_subject is None:
            raise Ro1Error(f"cannot create {mutation} mutation: restriction has no class")
        graph.remove((class_subject, RDFS.subClassOf, restriction))
        graph.add((class_subject, OWL.equivalentClass, restriction))
    elif kind == "subject_wrong_class":
        if case is None:
            raise Ro1Error(f"{mutation} mutation requires case")
        class_subject = _restriction_class(graph, restriction)
        if class_subject is None:
            raise Ro1Error(f"cannot create {mutation} mutation: restriction has no class")
        graph.remove((class_subject, RDFS.subClassOf, restriction))
        graph.add((URIRef(case.qualities[0].uri), RDFS.subClassOf, restriction))
    else:
        raise Ro1Error(f"unknown RO1 mutation: {mutation}")
    graph.serialize(destination=destination, format="turtle")
    return destination


def run_robot_verify(
    *, source: Path, rules: Sequence[Path], output_dir: Path, timeout: float = 180.0
) -> dict[str, Any]:
    """Run the registered SPARQL rules and report which rule produced rows.

    A non-zero ROBOT exit code alone cannot distinguish a detected violation
    from a tool or input-loading error, so the per-rule CSV row counts decide
    the status and a timeout is reported as incomplete rather than as a clean
    or a detected result.
    """
    command = robot_command()
    if command is None:
        return {"status": "incomplete", "reason": "ROBOT is not configured", "rule_violations": {}}
    output_dir.mkdir(parents=True, exist_ok=True)
    result = run_command(
        [
            *command,
            "verify",
            "--input",
            str(source.resolve()),
            "--queries",
            *(str(path.resolve()) for path in rules),
            "--output-dir",
            str(output_dir.resolve()),
        ],
        cwd=output_dir,
        timeout=timeout,
    )
    rule_violations = read_verify_violations(output_dir)
    triggered = sorted(name for name, count in rule_violations.items() if count > 0)
    if result["timed_out"]:
        status = "incomplete"
    elif result["exit_code"] == 0:
        status = "no_violations"
    elif triggered:
        status = "violations_detected"
    else:
        status = "tool_error"
    return {
        "status": status,
        "rule_violations": rule_violations,
        "triggered_rules": triggered,
        "result": result,
        "outputs": [file_record(path) for path in sorted(output_dir.glob("*"))],
    }


def run_robot_report(
    *, source: Path, output_path: Path, profile: Path | None = None, timeout: float = 300.0
) -> dict[str, Any]:
    """Run ``robot report`` and parse its TSV output into ``{check_name: count}``.

    W1: the TSV's ``Rule Name`` column already carries the check name per row
    (confirmed against the pinned jar; see tools.yaml's ``robot_commands``), so
    this is the sole machine-parsed entry point for classification. ``profile``
    lets the same function run either the default OBO profile or the derived
    custom profile the classification table produces, for the W1 consistency
    check between the two.
    """
    command = robot_command()
    if command is None:
        return {"status": "incomplete", "reason": "ROBOT is not configured", "counts": {}}
    output_path.parent.mkdir(parents=True, exist_ok=True)
    report_args = [*command, "report", "--input", str(source.resolve()), "--fail-on", "none"]
    if profile is not None:
        report_args.extend(["--profile", str(profile.resolve())])
    report_args.extend(["--output", str(output_path.resolve())])
    result = run_command(report_args, cwd=output_path.parent, timeout=timeout)
    if result["timed_out"]:
        status = "incomplete"
    elif result["exit_code"] == 0:
        status = "complete"
    else:
        status = "tool_error"
    return {
        "status": status,
        "counts": parse_robot_report_tsv(output_path) if status == "complete" else {},
        "result": result,
        "output": file_record(output_path),
    }


_DIFF_AXIOM_COUNT = re.compile(
    r"(\d+) axioms? in (left|right) ontology but not in (?:the )?(?:left|right) ontology"
)
_DIFF_SECTION_HEADER = re.compile(
    r"^\d+ axioms? in (left|right) ontology but not in (?:the )?(?:left|right) ontology:$"
)


def _parse_diff_axiom_lines(report_text: str) -> dict[str, list[str]]:
    """Extract the literal ``- <axiom>`` lines robot diff lists under each
    ``N axioms in <side> ontology but not in <other> ontology:`` header, keyed
    by side. Used by W7 to tell which specific axioms reduce removed (the
    counts alone cannot say whether a redundant axiom matches the module's own
    fixed grammar or something else)."""
    lines_by_side: dict[str, list[str]] = {"left": [], "right": []}
    current_side: str | None = None
    for raw_line in report_text.splitlines():
        stripped = raw_line.strip()
        header = _DIFF_SECTION_HEADER.match(stripped)
        if header:
            current_side = header.group(1)
            continue
        if current_side and stripped.startswith("- "):
            lines_by_side[current_side].append(stripped[2:].strip())
    return lines_by_side


def run_robot_diff(
    *, left: Path, right: Path, output_path: Path, timeout: float = 120.0
) -> dict[str, Any]:
    """Run ``robot diff`` as a second comparison oracle alongside rdflib (W6).

    ``robot diff`` always exits 0 whether or not the two ontologies differ
    (confirmed against the pinned jar; see tools.yaml's ``robot_commands.diff``
    finding), so the status is decided from the report text: the literal
    sentence ``Ontologies are identical`` for no difference, otherwise the
    ``N axioms in left/right ontology but not in the other`` counts are parsed
    out so a caller can tell which side changed and by how much (used by W7 to
    turn a reduce comparison into a redundant-axiom count).
    """
    command = robot_command()
    if command is None:
        return {"status": "not_run", "reason": "ROBOT is not configured", "identical": None}
    output_path.parent.mkdir(parents=True, exist_ok=True)
    result = run_command(
        [
            *command,
            "diff",
            "--left",
            str(left.resolve()),
            "--right",
            str(right.resolve()),
            "--output",
            str(output_path.resolve()),
        ],
        cwd=output_path.parent,
        timeout=timeout,
    )
    if result["timed_out"]:
        return {"status": "incomplete", "reason": "ROBOT diff timed out", "identical": None}
    if result["exit_code"] != 0:
        return {
            "status": "tool_error",
            "identical": None,
            "detail": (result["stderr"] or result["stdout"])[-2000:],
        }
    report_text = output_path.read_text(encoding="utf-8") if output_path.is_file() else ""
    identical = report_text.strip() == "Ontologies are identical"
    counts = {"left_only": 0, "right_only": 0}
    for count, side in _DIFF_AXIOM_COUNT.findall(report_text):
        counts["left_only" if side == "left" else "right_only"] += int(count)
    axiom_lines = _parse_diff_axiom_lines(report_text)
    return {
        "status": "identical" if identical else "different",
        "identical": identical,
        "left_only_axioms": counts["left_only"],
        "right_only_axioms": counts["right_only"],
        "left_only_axiom_lines": axiom_lines["left"],
        "right_only_axiom_lines": axiom_lines["right"],
        "output": file_record(output_path),
    }


def run_robot_reduce(
    *, source: Path, reasoner: str = "ELK", output_path: Path, timeout: float = 300.0
) -> dict[str, Any]:
    """Run ``robot reduce`` (W7). ``reduce`` never reports what it removed

    (confirmed against the pinned jar: only a timing line is logged, even at
    ``-vv``), so the caller must compare the input and output with
    ``run_robot_diff`` to learn how many axioms were redundant.
    """
    command = robot_command()
    if command is None:
        return {"status": "incomplete", "reason": "ROBOT is not configured"}
    output_path.parent.mkdir(parents=True, exist_ok=True)
    result = run_command(
        [
            *command,
            "reduce",
            "--reasoner",
            reasoner,
            "--input",
            str(source.resolve()),
            "--output",
            str(output_path.resolve()),
        ],
        cwd=output_path.parent,
        timeout=timeout,
    )
    if result["timed_out"]:
        status = "incomplete"
    elif result["exit_code"] == 0:
        status = "complete"
    else:
        status = "tool_error"
    return {
        "status": status,
        "result": result,
        "output": file_record(output_path) if status == "complete" else None,
    }


_EQUIVALENT_CLASS_GUARD_MARKER = "equivalent class axioms are allowed"


def filter_to_el_profile(source: Path, output_path: Path) -> dict[str, Any]:
    """Strip every ``owl:allValuesFrom`` restriction subgraph, so the closure
    fed to ELK contains only the OWL 2 EL fragment both reasoners are complete
    for (W5).

    Confirmed empirically against the pinned jar: an ``owl:allValuesFrom``
    restriction is outside OWL 2 EL, and ELK carries it through silently with
    exit 0 and no skipped-axiom warning, so a raw ELK/HermiT diff over the
    unfiltered merged closure would report every such axiom as a spurious
    'divergence' rather than a defect either reasoner actually found.
    Pre-filtering the input (the plan's second, 'cleaner agreement number'
    option -- Implementation Plan section 8 point 2, section 13 decision 2)
    lets the resulting comparison be a real, unrestricted axiom diff instead
    of one scoped down to the ``C ⊑ ∃p.D`` shape.
    """
    from rdflib.namespace import OWL, RDFS

    graph, errors = parse_owl_or_turtle(source)
    if errors:
        return {"status": "tool_error", "detail": "; ".join(errors), "axioms_removed": None}
    removed = 0
    for restriction in list(graph.subjects(OWL.allValuesFrom, None)):
        for class_subject in list(graph.subjects(RDFS.subClassOf, restriction)):
            graph.remove((class_subject, RDFS.subClassOf, restriction))
        for triple in list(graph.triples((restriction, None, None))):
            graph.remove(triple)
        removed += 1
    output_path.parent.mkdir(parents=True, exist_ok=True)
    graph.serialize(destination=output_path, format="xml")
    return {"status": "complete", "axioms_removed": removed, "output": file_record(output_path)}


def run_elk_reasoning(
    *, merged: Path, output_dir: Path, timeout: float = 600.0
) -> dict[str, Any]:
    """Run ELK through ROBOT on an already EL-filtered ontology (W5).

    ``merged`` is expected to already be the output of ``filter_to_el_profile``
    (the caller's naming keeps the parameter stable for existing call sites).
    ``--axiom-generators SubClass`` restricts materialisation to entailed
    subclass axioms on both this run and the comparison HermiT run
    (``run_hermit_reason_only``), so the two outputs can be compared with one
    literal ``robot diff`` instead of a restriction-shape extraction.
    ``SubClass`` is the confirmed generator name for the pinned jar (its own
    error message rejects the plausible-looking ``SubClassOfAxiomGenerator``
    as "not a valid inferred axiom generator"); see tools.yaml.
    """
    command = robot_command()
    if command is None:
        return {"status": "incomplete", "reason": "ROBOT/ELK is not configured"}
    output_dir.mkdir(parents=True, exist_ok=True)
    reasoned = output_dir / "reasoned_elk.owl"
    result = run_command(
        [
            *command,
            "reason",
            "--reasoner",
            "ELK",
            "--axiom-generators",
            "SubClass",
            "--input",
            str(merged.resolve()),
            "--output",
            str(reasoned.resolve()),
        ],
        cwd=output_dir,
        timeout=timeout,
    )
    if result["timed_out"]:
        status = "incomplete"
    elif result["exit_code"] == 0:
        status = "complete"
    else:
        status = "rejected"
    return {
        "status": status,
        "detail": (result["stderr"] or result["stdout"])[-2000:] if status != "complete" else None,
        "output": file_record(reasoned) if status == "complete" else None,
    }


def run_hermit_reason_only(
    *, source: Path, output_path: Path, timeout: float = 600.0
) -> dict[str, Any]:
    """Run HermiT's ``reason`` step alone, with no merge, on an already-merged
    ontology (W5's comparison run, over the same EL-filtered input ELK reasons
    over). Distinct from ``run_hermit_reasoning``, which merges the pinned
    inputs itself and is used for the mutation-control HermiT checks."""
    command = robot_command()
    if command is None:
        return {"status": "incomplete", "reason": "ROBOT/HermiT is not configured"}
    output_path.parent.mkdir(parents=True, exist_ok=True)
    result = run_command(
        [
            *command,
            "reason",
            "--reasoner",
            "hermit",
            "--axiom-generators",
            "SubClass",
            "--input",
            str(source.resolve()),
            "--output",
            str(output_path.resolve()),
        ],
        cwd=output_path.parent,
        timeout=timeout,
    )
    if result["timed_out"]:
        status = "incomplete"
    elif result["exit_code"] == 0:
        status = "complete"
    else:
        status = "rejected"
    return {
        "status": status,
        "detail": (result["stderr"] or result["stdout"])[-2000:] if status != "complete" else None,
        "output": file_record(output_path) if status == "complete" else None,
    }


def is_equivalent_class_guard_violation(reasoning_detail: str | None) -> bool:
    """Whether a HermiT reasoning rejection is the ``-e none`` equivalence guard.

    Confirmed empirically against the pinned jar: ROBOT logs exactly
    ``ERROR ... No equivalent class axioms are allowed`` (plus the offending
    pair) when this guard trips, distinct from an unsatisfiable-class
    rejection (``... unsatisfiable classes in the ontology``).
    """
    return bool(reasoning_detail) and _EQUIVALENT_CLASS_GUARD_MARKER in reasoning_detail.lower()


def run_hermit_reasoning(
    *, source: Path, pinned_inputs: Sequence[Path], output_dir: Path, timeout: float = 600.0
) -> dict[str, Any]:
    """Run HermiT through ROBOT and keep merge and reason as distinct steps.

    ``reasoning_rejected`` is reserved for a reasoner that ran and refused the
    closure.  A merge failure, a timeout or a missing tool is reported as
    ``failed`` or ``incomplete`` so that infrastructure trouble is never counted
    as a successful contradiction control.
    """
    command = robot_command()
    if command is None:
        return {"status": "incomplete", "reason": "ROBOT/HermiT is not configured", "steps": []}
    output_dir.mkdir(parents=True, exist_ok=True)
    merged = output_dir / "merged.owl"
    reasoned = output_dir / "reasoned.owl"
    merge_command: list[str] = [*command, "merge"]
    for path in [*pinned_inputs, source]:
        merge_command.extend(["--input", str(path.resolve())])
    merge_command.extend(["--output", str(merged.resolve())])
    merge = run_command(merge_command, cwd=output_dir, timeout=timeout)
    steps = [{"step": "merge", **merge}]
    reason: dict[str, Any] | None = None
    if merge["exit_code"] == 0:
        reason = run_command(
            [
                *command,
                "reason",
                "--reasoner",
                "hermit",
                "--equivalent-classes-allowed",
                "none",
                "--input",
                str(merged.resolve()),
                "--output",
                str(reasoned.resolve()),
            ],
            cwd=output_dir,
            timeout=timeout,
        )
        steps.append({"step": "reason", **reason})

    if merge["timed_out"] or (reason is not None and reason["timed_out"]):
        status = "incomplete"
    elif reason is None:
        status = "failed"
    elif reason["exit_code"] == 0:
        status = "complete"
    else:
        status = "reasoning_rejected"
    return {
        "status": status,
        "reasoner_detail": (
            ((reason["stderr"] or reason["stdout"])[-2000:]) if reason is not None else None
        ),
        "tool_provenance": tool_provenance(command, cwd=output_dir),
        "steps": steps,
        "outputs": [file_record(path) for path in (merged, reasoned)],
    }


def scan_oops(source: Path, output_path: Path, *, timeout: float = 120.0) -> dict[str, Any]:
    """Submit one synthetic module to OOPS! only when explicitly enabled."""
    if os.environ.get("ARROWMAPPER_RO1_OOPS") != "1":
        return {"status": "not_run", "reason": "ARROWMAPPER_RO1_OOPS is not 1"}
    endpoint = os.environ.get("ARROWMAPPER_OOPS_URL", "https://oops.linkeddata.es/rest")
    parsed = urllib.parse.urlparse(endpoint)
    if parsed.scheme != "https" or parsed.hostname != "oops.linkeddata.es":
        raise Ro1Error("OOPS endpoint must use HTTPS on oops.linkeddata.es")
    from rdflib import Graph

    submitted_graph = Graph().parse(source, format="turtle")
    serialized = submitted_graph.serialize(format="xml")
    ontology = str(serialized).replace("]]>", "]]]]><![CDATA[>")
    payload = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<OOPSRequest>\n"
        "<OntologyUrl></OntologyUrl>\n"
        f"<OntologyContent><![CDATA[{ontology}]]></OntologyContent>\n"
        "<Pitfalls></Pitfalls>\n"
        "<OutputFormat>XML</OutputFormat>\n"
        "</OOPSRequest>\n"
    ).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=payload,
        headers={
            "Content-Type": "application/xml; charset=UTF-8",
            "Accept": "application/xml",
            "User-Agent": "ArrowMapper-Validation/1.0",
        },
        method="POST",
    )
    requested_at = datetime.now(timezone.utc).isoformat()
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            content = response.read()
            status_code = response.status
            content_type = response.headers.get("content-type")
    except urllib.error.HTTPError as exc:
        content = exc.read()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(content)
        return {
            "status": "incomplete",
            "endpoint": endpoint,
            "requested_at_utc": requested_at,
            "requested_pitfall_set": "all",
            "response_format": "xml",
            "http_status": exc.code,
            "elapsed_seconds": time.perf_counter() - started,
            "error": f"HTTPError: HTTP {exc.code}: {content.decode('utf-8', errors='replace')[:500]}",
            "response": file_record(output_path),
        }
    except Exception as exc:
        return {
            "status": "incomplete",
            "endpoint": endpoint,
            "requested_at_utc": requested_at,
            "requested_pitfall_set": "all",
            "response_format": "xml",
            "elapsed_seconds": time.perf_counter() - started,
            "error": f"{type(exc).__name__}: {exc}",
        }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(content)
    try:
        root = ET.fromstring(content)
    except ET.ParseError as exc:
        return {
            "status": "incomplete",
            "endpoint": endpoint,
            "requested_at_utc": requested_at,
            "requested_pitfall_set": "all",
            "response_format": "xml",
            "http_status": status_code,
            "content_type": content_type,
            "elapsed_seconds": time.perf_counter() - started,
            "error": f"invalid XML response: {exc}",
            "response": file_record(output_path),
        }
    service_error = any(
        "unexpected_error" in str(value)
        for element in root.iter()
        for value in element.attrib.values()
    ) or "oops! something went wrong" in " ".join(root.itertext()).lower()
    if service_error:
        return {
            "status": "incomplete",
            "endpoint": endpoint,
            "requested_at_utc": requested_at,
            "requested_pitfall_set": "all",
            "response_format": "xml",
            "http_status": status_code,
            "content_type": content_type,
            "elapsed_seconds": time.perf_counter() - started,
            "error": "OOPS returned its unexpected_error response",
            "source": file_record(source),
            "submitted_serialization": "rdfxml",
            "submitted_triple_count": len(submitted_graph),
            "response": file_record(output_path),
        }
    codes = sorted(
        {
            (element.text or "").strip()
            for element in root.iter()
            if element.tag.rsplit("}", 1)[-1].lower() == "code"
            and (element.text or "").strip().startswith("P")
        }
    )
    return {
        "status": "complete",
        "endpoint": endpoint,
        "requested_at_utc": requested_at,
        "requested_pitfall_set": "all",
        "response_format": "xml",
        "http_status": status_code,
        "content_type": content_type,
        "elapsed_seconds": time.perf_counter() - started,
        "source": file_record(source),
        "submitted_serialization": "rdfxml",
        "submitted_triple_count": len(submitted_graph),
        "response": file_record(output_path),
        "pitfall_codes": codes,
        "pitfall_count_lower_bound": len(codes),
        "manual_disposition_required": True,
    }


def parse_owl_or_turtle(path: Path) -> tuple["Any", list[str]]:
    """Parse a ROBOT-produced file that may be OWL/XML or Turtle.

    ``reason``/``reduce`` write OWL/XML by default regardless of the input
    format, but a caller should not have to know that. Returns an empty graph
    and the list of parser errors when neither format works.
    """
    from rdflib import Graph

    graph = Graph()
    errors: list[str] = []
    for rdf_format in ("xml", "turtle"):
        try:
            graph.parse(path, format=rdf_format)
            return graph, []
        except Exception as exc:
            errors.append(f"{rdf_format}: {type(exc).__name__}: {exc}")
            graph = Graph()
    return graph, errors


def inspect_reasoned_graph(
    path: Path, *, class_uri: str, expected: set[tuple[str, str]]
) -> dict[str, Any]:
    """Summarise expected entailments and named classes equivalent to owl:Nothing."""
    if not path.is_file():
        return {"status": "incomplete", "reason": "reasoned output is missing"}
    from rdflib import URIRef
    from rdflib.namespace import OWL, RDF, RDFS

    graph, errors = parse_owl_or_turtle(path)
    if errors:
        return {"status": "failed", "errors": errors}

    actual = graph_restrictions(graph, class_uri)
    entailment = precision_recall(expected, actual)
    unsatisfiable = {
        str(subject)
        for subject in graph.subjects(OWL.equivalentClass, OWL.Nothing)
        if isinstance(subject, URIRef)
    }
    unsatisfiable.update(
        str(subject)
        for subject in graph.subjects(RDFS.subClassOf, OWL.Nothing)
        if isinstance(subject, URIRef) and (subject, RDF.type, OWL.Class) in graph
    )
    return {
        "status": "complete",
        "triple_count": len(graph),
        "expected_entailments": len(expected),
        "entailment": entailment,
        "unsatisfiable_named_classes": sorted(unsatisfiable),
    }


def content_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()
