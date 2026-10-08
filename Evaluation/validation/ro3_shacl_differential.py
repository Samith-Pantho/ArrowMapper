#!/usr/bin/env python3
"""Run the registered SHACL differential over stored RO3 documents."""

from __future__ import annotations

import csv
import json
import os
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable, Sequence

from rdflib import Graph

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import write_csv_evidence, write_evidence
from validation.common.ro1 import load_population, registered_seed_book
from validation.common.ro3 import (
    ViolationTuple,
    cap_partial,
    document_reductions,
    load_catalogue,
    reduce_to_fixpoint,
    seed_set_complete,
    triage_disagreement,
)
from validation.common.ro3_oracle import OracleContext, evaluate_document
from validation.common.ro3_shacl import (
    GraphFacts,
    generated_shapes,
    planted_controls,
    validate_document_shacl,
    write_shapes,
)


OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro3"
CATALOGUE_PATH = PACKAGE_ROOT / "config" / "ro3_fault_catalogue.yaml"
# Decision D4 on the page: a reader of the table sees which layers SHACL checked
# independently and which it checked only as constraint logic over graph facts.
INDEPENDENCE_NOTE = "layers 1-2 independent; layers 3-4 constraint logic over graph-read facts (D4)"
MAX_REDUCED_DISAGREEMENTS = 20
REDUCTION_BUDGET = 150
PROGRESS_INTERVAL = 100
REDUCTION_PROGRESS_INTERVAL = 25
# The share of the cores available to this process that the pool of workers uses. The count is
# worked out from the machine at run time, so a larger or smaller host needs no change.
WORKER_CPU_FRACTION = 0.8
FIELDS = (
    "case_id", "tier", "operator", "condition", "expected_count", "production_count",
    "shacl_count", "missing_count", "unexpected_count", "tuple_agreement",
    "shacl_matches_production", "conforms", "classification", "failure",
    "independence_note", "sampled_for", "minimal_reproducer", "reduction", "result_excerpt",
)
# Rows whose primary comparison found a disagreement are triaged here too, so
# every disagreement of the primary study has a third verdict. These tiers hold
# registered boundary or control behaviour and are classified elsewhere.
UNTRIAGED_TIERS = {"boundary", "availability_down"}


def _log(message: str) -> None:
    """Emit progress immediately, including when the runner redirects stdout."""
    print(f"RO3 SHACL differential: {message}", flush=True)


def should_report_progress(completed: int, total: int, interval: int = PROGRESS_INTERVAL) -> bool:
    """Report promptly, periodically, and once more when the sample is complete."""
    return completed == 1 or completed == total or completed % interval == 0


def progress_line(
    completed: int, total: int, agreements: int, disagreements: int, failures: int,
    reductions: int, elapsed_seconds: float,
) -> str:
    rate = completed / elapsed_seconds if elapsed_seconds > 0 else 0.0
    return (
        f"{completed}/{total} cases processed; {agreements} exact, "
        f"{disagreements} disagreements, {failures} failures, {reductions} reduced "
        f"({rate:.1f} cases/s)"
    )


class CachedFacts(GraphFacts):
    """SPARQL facts, memoised: the same IRI is asked about thousands of times."""

    def __init__(self, graph: Graph) -> None:
        super().__init__(graph)
        self._mentioned: dict[str, bool] = {}
        self._applicable: dict[tuple[str, str, str], bool] = {}

    def mentioned(self, value: str) -> bool:
        if value not in self._mentioned:
            self._mentioned[value] = super().mentioned(value)
        return self._mentioned[value]

    def applicable(self, class_uri: str, value: str, row_type: str) -> bool:
        key = (class_uri, value, row_type)
        if key not in self._applicable:
            self._applicable[key] = super().applicable(class_uri, value, row_type)
        return self._applicable[key]


def _tuples(value: str) -> set[ViolationTuple]:
    return {ViolationTuple(**item) for item in json.loads(value or "[]")}


def _row(
    case_id: str, tier: str, operator: str, condition: str, *, expected: set[ViolationTuple],
    production: set[ViolationTuple] | None, actual: set[ViolationTuple], conforms: bool,
    failure: str, text: str, classification: str,
) -> dict[str, Any]:
    return {
        "case_id": case_id, "tier": tier, "operator": operator, "condition": condition,
        "expected_count": len(expected),
        "production_count": "" if production is None else len(production),
        "shacl_count": len(actual), "missing_count": len(expected - actual),
        "unexpected_count": len(actual - expected),
        "tuple_agreement": not failure and expected == actual,
        "shacl_matches_production": "" if production is None else (not failure and production == actual),
        "conforms": conforms, "classification": classification, "failure": failure,
        "independence_note": INDEPENDENCE_NOTE, "sampled_for": "", "minimal_reproducer": "", "reduction": "",
        "result_excerpt": text.replace("\n", " ")[:300],
    }


def _run_controls(catalogue: dict[str, Any], shapes: Graph) -> list[dict[str, Any]]:
    rows = []
    for control in planted_controls(catalogue):
        facts = CachedFacts(control["graph"])
        try:
            actual, conforms, text = validate_document_shacl(
                control["document"], facts, catalogue, shapes=shapes, meta_shacl=False
            )
            failure = ""
        except Exception as exc:
            actual, conforms, text = set(), False, ""
            failure = f"{type(exc).__name__}: {exc}"
        expected = control["expected"]
        classification = "" if not failure and expected == actual else (
            "engine_failure" if failure else "control_failure"
        )
        rows.append(_row(
            control["id"], "planted_control", control["id"], "control", expected=expected,
            production=None, actual=actual, conforms=conforms, failure=failure, text=text,
            classification=classification,
        ))
    return rows


def assert_pinned_engine() -> str:
    """Refuse to run against a SHACL engine other than the one registered in tools.yaml."""
    import importlib.metadata

    pinned = json.loads((PACKAGE_ROOT / "config" / "tools.yaml").read_text(encoding="utf-8"))
    expected = pinned["python_packages"]["pyshacl"]
    installed = importlib.metadata.version("pyshacl")
    if installed != expected:
        raise RuntimeError(f"pyshacl {installed} is installed but {expected} is registered")
    return installed


def shacl_verdict(rows: list[dict[str, Any]], primary_disagreements: int) -> tuple[str, dict[str, Any]]:
    """The differential's own verdict and the counts behind it.

    ``not_supported`` when SHACL could not run or a case shows the application
    differing from two agreeing opinions; ``partially_supported`` while a
    disagreement is open, unclassified or has no third verdict; ``supported``
    otherwise. A table with no rows is ``pending``.
    """
    classes = [str(row.get("classification", "")) for row in rows]
    failures = sum(value in {"engine_failure", "control_failure"} for value in classes)
    defects = classes.count("production_defect")
    open_questions = classes.count("unregistered_policy_question") + classes.count("oracle_defect")
    unclassified = sum(
        str(row.get("tuple_agreement", "")).lower() != "true" and not row.get("classification") for row in rows
    )
    triaged = [row for row in rows if "primary_disagreement" in str(row.get("sampled_for", ""))]
    untriaged = max(0, primary_disagreements - len(triaged))
    triage: dict[str, int] = {}
    for row in triaged:
        label = str(row.get("classification") or "agreed_on_review")
        triage[label] = triage.get(label, 0) + 1
    if failures or defects:
        verdict = "not_supported"
    elif not rows:
        verdict = "pending"
    elif open_questions or unclassified or untriaged:
        verdict = "partially_supported"
    else:
        verdict = "supported"
    return verdict, {
        "cases": len(rows), "engine_or_control_failures": failures, "production_defects": defects,
        "open_policy_questions_or_oracle_defects": open_questions, "unclassified_disagreements": unclassified,
        "shacl_encoding_differences": classes.count("shacl_encoding_difference"),
        "primary_disagreements": primary_disagreements, "primary_disagreements_triaged": len(triaged),
        "primary_disagreement_triage": triage,
    }


def available_cores() -> int:
    """The cores this process may run on: its affinity mask where the platform has one."""
    try:
        return max(1, len(os.sched_getaffinity(0)))
    except AttributeError:
        pass
    counter = getattr(os, "process_cpu_count", None)
    return max(1, (counter() if counter else None) or os.cpu_count() or 1)


def worker_count(groups: int, cores: int | None = None, fraction: float = WORKER_CPU_FRACTION) -> int:
    """``fraction`` of the available cores, at least one and never more than there are groups."""
    cores = available_cores() if cores is None else cores
    return max(1, min(groups, int(cores * fraction)))


# State of one worker process. A group of cases shares one condition graph, so a worker keeps the
# graph it built for the group it is working on and builds another only when the group changes.
_STATE: dict[str, Any] = {}


def _init_worker(catalogue_path: str, repo_root: str | None, conditions_root: str) -> None:
    catalogue = load_catalogue(catalogue_path)
    if repo_root is None:
        source_graph = Graph()
    else:
        _, oracle = load_population(repo_root)
        source_graph = oracle.graph
    _STATE.clear()
    _STATE.update(
        catalogue=catalogue, shapes=generated_shapes(catalogue), source=source_graph,
        conditions_root=Path(conditions_root), key=None,
    )


def _group_context(seed: str, condition: str) -> tuple[CachedFacts, OracleContext]:
    key = (seed, condition)
    if _STATE["key"] != key:
        condition_graph = Graph()
        condition_graph.parse(_STATE["conditions_root"] / f"{seed}-{condition}.ttl", format="turtle")
        union = Graph()
        for triple in _STATE["source"]:
            union.add(triple)
        for triple in condition_graph:
            union.add(triple)
        _STATE.update(key=key, facts=CachedFacts(union), context=OracleContext(union),
                      sizes=(len(condition_graph), len(union)))
    return _STATE["facts"], _STATE["context"]


def _evaluate_group(rows: Sequence[dict[str, str]]) -> tuple[list[dict[str, Any]], tuple[int, int]]:
    """Check every case of one seed and condition against that condition's graph."""
    facts, context = _group_context(rows[0]["seed"], rows[0]["condition"])
    catalogue, shapes = _STATE["catalogue"], _STATE["shapes"]
    records = []
    for row in rows:
        document = json.loads(row["document_json"])
        expected = _tuples(row["expected_tuples"])
        production = _tuples(row["actual_tuples"])
        try:
            actual, conforms, text = validate_document_shacl(
                document, facts, catalogue, shapes=shapes, meta_shacl=False
            )
            failure = ""
        except Exception as exc:
            actual, conforms, text = set(), False, ""
            failure = f"{type(exc).__name__}: {exc}"
        if failure:
            classification = "engine_failure"
        else:
            classification = triage_disagreement(expected, production, actual)
        record = _row(
            row["case_id"], row["tier"], row["operator"], row["condition"], expected=expected,
            production=production, actual=actual, conforms=conforms, failure=failure, text=text,
            classification=classification,
        )
        record["sampled_for"] = row["sampled_for"]
        records.append(record)
    return records, _STATE["sizes"]


def _reduce_case(row: dict[str, str]) -> tuple[str, str, int]:
    """Shrink one disagreeing document while the disagreement lasts."""
    facts, context = _group_context(row["seed"], row["condition"])
    catalogue, shapes = _STATE["catalogue"], _STATE["shapes"]
    evaluations = 0

    def still_disagrees(candidate: dict[str, Any]) -> bool:
        nonlocal evaluations
        evaluations += 1
        try:
            found, _, _ = validate_document_shacl(candidate, facts, catalogue, shapes=shapes, meta_shacl=False)
        except Exception:
            return False
        return found != evaluate_document(candidate, context)["tuples"]

    smallest, summary = reduce_to_fixpoint(
        json.loads(row["document_json"]), document_reductions(), still_disagrees, max_evaluations=REDUCTION_BUDGET
    )
    return json.dumps(smallest, sort_keys=True, ensure_ascii=False), json.dumps(summary, sort_keys=True), evaluations


def _is_disagreement(record: dict[str, Any]) -> bool:
    return not record["failure"] and not record["tuple_agreement"]


def run_cases(
    samples: Sequence[dict[str, str]], *, workers: int, catalogue_path: Path | str, repo_root: Path | str | None,
    conditions_root: Path | str, log: Callable[[str], None] = _log,
) -> list[dict[str, Any]]:
    """One record per sample, in sample order, whatever the number of workers.

    The cases are grouped by seed and condition and each group is checked on its own condition graph.
    A group's answers do not depend on any other group, so the groups can run in separate processes.
    The first ``MAX_REDUCED_DISAGREEMENTS`` disagreements, in sample order, are then shrunk, so which
    cases are reduced is the same as when everything runs in one process.
    """
    started = time.monotonic()
    groups: dict[tuple[str, str], list[int]] = defaultdict(list)
    for index, row in enumerate(samples):
        groups[(row["seed"], row["condition"])].append(index)
    # The slowest groups (most restrictions installed) go first so the workers finish together.
    order = sorted(groups, key=lambda key: (key[1], key[0]), reverse=True)
    arguments = (str(catalogue_path), None if repo_root is None else str(repo_root), str(conditions_root))
    records: list[dict[str, Any] | None] = [None] * len(samples)
    counts = {"agree": 0, "disagree": 0, "fail": 0, "done": 0}

    def absorb(key: tuple[str, str], group_records: list[dict[str, Any]], sizes: tuple[int, int]) -> None:
        for index, record in zip(groups[key], group_records):
            records[index] = record
            counts["done"] += 1
            counts["fail"] += bool(record["failure"])
            counts["disagree"] += _is_disagreement(record)
            counts["agree"] += bool(record["tuple_agreement"])
        log(f"condition graph {key[0]}/{key[1]} checked ({sizes[0]} condition triples; {sizes[1]} union triples)")
        log(progress_line(counts["done"], len(samples), counts["agree"], counts["disagree"], counts["fail"], 0,
                          time.monotonic() - started))

    def reduction_targets() -> list[int]:
        found = [i for i, record in enumerate(records) if record is not None and _is_disagreement(record)]
        return found[:MAX_REDUCED_DISAGREEMENTS]

    def apply_reduction(index: int, number: int, result: tuple[str, str, int]) -> None:
        records[index]["minimal_reproducer"], records[index]["reduction"] = result[0], result[1]
        log(f"reduction {number}/{MAX_REDUCED_DISAGREEMENTS} for {samples[index]['case_id']} "
            f"complete after {result[2]} evaluations (budget {REDUCTION_BUDGET})")

    if workers <= 1 or len(groups) <= 1:
        _init_worker(*arguments)
        for key in order:
            group_records, sizes = _evaluate_group([dict(samples[i]) for i in groups[key]])
            absorb(key, group_records, sizes)
        for number, index in enumerate(reduction_targets(), start=1):
            apply_reduction(index, number, _reduce_case(samples[index]))
    else:
        log(f"checking {len(groups)} condition graphs on {workers} worker processes")
        with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker, initargs=arguments) as pool:
            futures = {pool.submit(_evaluate_group, [samples[i] for i in groups[key]]): key for key in order}
            for future in as_completed(futures):
                group_records, sizes = future.result()
                absorb(futures[future], group_records, sizes)
            targets = reduction_targets()
            # The targets are submitted grouped by condition graph, so a worker builds as few graphs as it can.
            by_group = sorted(range(len(targets)), key=lambda n: (samples[targets[n]]["seed"], samples[targets[n]]["condition"]))
            pending = {pool.submit(_reduce_case, samples[targets[n]]): n for n in by_group}
            for future in as_completed(pending):
                number = pending[future]
                apply_reduction(targets[number], number + 1, future.result())
    return [record for record in records if record is not None]


def execute() -> list[dict[str, Any]]:
    _log("starting; checking the pinned pySHACL engine")
    assert_pinned_engine()
    source = OUTPUT_ROOT / "observations.csv"
    if not source.is_file():
        raise RuntimeError("RO3 observations.csv is required before the SHACL differential")
    _log("loading the fault catalogue, generated shapes, and observations")
    catalogue = load_catalogue(CATALOGUE_PATH)
    write_shapes(OUTPUT_ROOT / "artifacts" / "shapes.ttl", catalogue)
    shapes = generated_shapes(catalogue)
    with source.open(encoding="utf-8", newline="") as handle:
        observations = list(csv.DictReader(handle))

    groups: dict[tuple[str, str, str, str], list[dict[str, str]]] = defaultdict(list)
    samples: list[dict[str, str]] = []
    for row in observations:
        if row["tier"] == "clean":
            samples.append(row)
        elif row["tier"] == "single_fault":
            groups[(row["operator"], row["row_type"], row["document_shape"], row["condition"])].append(row)
    limit = int(catalogue["sampling"]["shacl_cases_per_cell_condition"])
    for key in sorted(groups):
        samples.extend(sorted(groups[key], key=lambda row: row["case_id"])[:limit])
    reasons: dict[str, set[str]] = defaultdict(set)
    for row in samples:
        reasons[row["case_id"]].add("sample")
    chosen = {row["case_id"]: row for row in samples}
    for row in observations:
        if (
            row["tier"] not in UNTRIAGED_TIERS and row["condition"] != "ALL"
            and (row["missing_tuples"] != "[]" or row["unexpected_tuples"] != "[]")
        ):
            chosen.setdefault(row["case_id"], row)
            reasons[row["case_id"]].add("primary_disagreement")
    samples = sorted(chosen.values(), key=lambda row: (row["seed"], row["condition"], row["case_id"]))

    _log(f"selected {len(samples)} study cases")
    controls = planted_controls(catalogue)
    _log(f"running {len(controls)} planted controls")
    output = _run_controls(catalogue, shapes)
    control_failures = sum(bool(row["classification"]) for row in output)
    _log(f"planted controls complete; {control_failures} failures")
    # The generated shapes never change, so they are checked against the SHACL-SHACL shapes once, here,
    # and the workers validate documents without repeating it. A shape that does not conform stops the run.
    control = controls[0]
    validate_document_shacl(
        control["document"], CachedFacts(control["graph"]), catalogue, shapes=shapes, meta_shacl=True
    )
    for row in samples:
        row["sampled_for"] = "+".join(sorted(reasons[row["case_id"]]))
    workers = worker_count(len({(row["seed"], row["condition"]) for row in samples}))
    _log(f"{available_cores()} cores available; using {workers} worker(s) ({WORKER_CPU_FRACTION:.0%} of them)")
    output.extend(run_cases(
        samples, workers=workers, catalogue_path=CATALOGUE_PATH, repo_root=REPO_ROOT,
        conditions_root=OUTPUT_ROOT / "artifacts" / "conditions",
    ))

    _log(f"writing {len(output)} rows to shacl_agreement.csv")
    write_csv_evidence(OUTPUT_ROOT / "shacl_agreement.csv", FIELDS, output)
    primary = sum(
        row["tier"] not in UNTRIAGED_TIERS and row["condition"] != "ALL"
        and (row["missing_tuples"] != "[]" or row["unexpected_tuples"] != "[]")
        for row in observations
    )
    verdict, metrics = shacl_verdict(output, primary)
    verdict = cap_partial(verdict, seed_set_complete(OUTPUT_ROOT))
    write_evidence(
        OUTPUT_ROOT / "shacl_differential.json", study_id="E-RO3",
        observations={"cases": len(output)}, metrics=metrics, verdict_value=verdict,
        seeds=registered_seed_book(PACKAGE_ROOT).for_group("ro3"),
        limitations=[INDEPENDENCE_NOTE],
    )
    return output


def main() -> int:
    rows = execute()
    failures = sum(row["classification"] in {"engine_failure", "control_failure"} for row in rows)
    agreements = sum(bool(row["tuple_agreement"]) for row in rows)
    print(f"RO3 SHACL differential: {agreements}/{len(rows)} exact, {failures} engine or control failures")
    return 1 if failures else 0


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    raise SystemExit(run_logged("ro3_shacl_differential", main))
