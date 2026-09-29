"""External-tool execution and provenance capture for RO1."""

from __future__ import annotations

import csv
import hashlib
import os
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
    Ro1Error,
    graph_restrictions,
    parse_turtle,
    precision_recall,
)
from validation.common.rdl_oracle import graph_digest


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
            return [str(java), "-jar", str(Path(jar).resolve())]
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


def compare_robot_conversion(original: Path, converted: Path) -> dict[str, Any]:
    """Compare logical RDF after ignoring declarations added by OWLAPI."""
    from rdflib import Graph, URIRef
    from rdflib.namespace import OWL, RDF

    comparison = "logical_axioms_without_declarations_and_ontology_header"
    try:
        original_graph = parse_turtle(original.read_bytes())
        converted_graph = Graph().parse(converted, format="xml")
        declaration_types = {
            OWL.Class,
            OWL.ObjectProperty,
            OWL.DatatypeProperty,
            OWL.AnnotationProperty,
            OWL.NamedIndividual,
        }
        for graph in (original_graph, converted_graph):
            graph.remove((None, RDF.type, OWL.Ontology))
            for subject, object_type in list(graph.subject_objects(RDF.type)):
                if isinstance(subject, URIRef) and object_type in declaration_types:
                    graph.remove((subject, RDF.type, object_type))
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


def mutate_turtle(
    source: Path,
    destination: Path,
    mutation: str,
    *,
    replacement_uri: str | None = None,
) -> Path:
    """Create a copied mutation without modifying the production output.

    Every mutation is written to ``destination``; ``source`` is the preserved
    ArrowMapper artefact and is never rewritten.
    """
    from rdflib import URIRef
    from rdflib.namespace import OWL, RDF, RDFS

    destination.parent.mkdir(parents=True, exist_ok=True)

    if mutation == "malformed_iri":
        # Applied to the serialised text because the defect is the IRI itself.
        # A lenient parser resolves a relative reference against the document
        # base instead of failing, so the filler silently leaves the registered
        # PCA RDL namespace; a strict loader rejects the document outright.
        # Either outcome counts as detection and both are recorded.
        text = source.read_text(encoding="utf-8")
        marker = "owl:someValuesFrom <"
        index = text.find(marker)
        if index < 0:
            raise Ro1Error("cannot create malformed_iri mutation: no someValuesFrom filler")
        end = text.index(">", index + len(marker))
        mutated = text[: index + len(marker)] + "../not a registered iri" + text[end:]
        destination.write_text(mutated, encoding="utf-8")
        return destination

    graph = parse_turtle(source.read_bytes())
    if mutation == "wrong_property":
        restriction = next(graph.subjects(RDF.type, OWL.Restriction), None)
        old_property = graph.value(restriction, OWL.onProperty) if restriction is not None else None
        if restriction is None or old_property is None:
            raise Ro1Error("cannot create wrong_property mutation: no restriction")
        graph.remove((restriction, OWL.onProperty, old_property))
        graph.add((restriction, OWL.onProperty, URIRef("urn:arrowmapper:validation:wrong-property")))
    elif mutation == "wrong_filler_category":
        # The quality restriction is always the mutation target so that the
        # injected defect is the same in every case: an activity URI placed
        # where the registered signature requires a PhysicalQuantity. Selecting
        # "whatever restriction comes first" would depend on serialisation
        # order and would sometimes mutate an activity restriction instead.
        if not replacement_uri:
            raise Ro1Error("wrong_filler_category mutation requires replacement_uri")
        target = None
        for restriction in graph.subjects(OWL.onProperty, URIRef(HAS_QUALITY)):
            if graph.value(restriction, OWL.someValuesFrom) is not None:
                target = restriction
                break
        if target is None:
            raise Ro1Error("cannot create wrong_filler_category mutation: no filled quality restriction")
        graph.remove((target, OWL.someValuesFrom, None))
        graph.add((target, OWL.someValuesFrom, URIRef(replacement_uri)))
    elif mutation == "missing_filler":
        restriction = next(graph.subjects(RDF.type, OWL.Restriction), None)
        target_property = graph.value(restriction, OWL.onProperty) if restriction is not None else None
        targets = (
            list(graph.subjects(OWL.onProperty, target_property))
            if target_property is not None
            else []
        )
        if restriction is None or not targets:
            raise Ro1Error("cannot create missing_filler mutation: no restriction")
        for target in targets:
            graph.remove((target, OWL.someValuesFrom, None))
    elif mutation == "unsatisfiable_class":
        subject = next(graph.subjects(RDFS.subClassOf, None), None)
        if subject is None:
            raise Ro1Error("cannot create unsatisfiable_class mutation: no generated class")
        graph.add((subject, OWL.disjointWith, subject))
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


def inspect_reasoned_graph(
    path: Path, *, class_uri: str, expected: set[tuple[str, str]]
) -> dict[str, Any]:
    """Summarise expected entailments and named classes equivalent to owl:Nothing."""
    if not path.is_file():
        return {"status": "incomplete", "reason": "reasoned output is missing"}
    from rdflib import Graph, URIRef
    from rdflib.namespace import OWL, RDF, RDFS

    graph = Graph()
    errors = []
    for rdf_format in ("xml", "turtle"):
        try:
            graph.parse(path, format=rdf_format)
            break
        except Exception as exc:
            errors.append(f"{rdf_format}: {type(exc).__name__}: {exc}")
            graph = Graph()
    else:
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
