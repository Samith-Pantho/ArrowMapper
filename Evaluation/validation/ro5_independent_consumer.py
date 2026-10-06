#!/usr/bin/env python3
"""RO5 independent consumer: answers five questions from an export and its contract alone.

The consumer is a separate process. It imports nothing from the backend and nothing
from this evaluation's model: it receives the bytes of an export and the contract
file and nothing else, finds the fields it needs by reading the contract's own path
list, and answers

1. which PCA RDL classes does this export contain;
2. for class C, which PCA quality URIs does it list;
3. for class C, which PCA activity URIs does it list;
4. what data type is recorded for quality Q;
5. which document version and ontology version was it exported from.

Each answer is compared with the oracle taken from the saved fixture. The questions
are about the contract's public content: the consumer is not asked whether a
property was mapped, because the export cannot tell selected-but-unmapped from
mapped-without-type (fact 9).

The consumer is written by the author of the evaluation, so its independence is
that of separate code and a separate process, not of a separate mind.

    python ro5_independent_consumer.py --consume <directory> <contract file>

prints the consumer's answers as JSON. Without arguments the study runs it and
grades it.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any


# ---- the consumer: standard library only ------------------------------------

def _all(node: Any, path: str) -> list[Any]:
    """Every value at a contract path; ``name[]`` iterates a list."""
    current = [node]
    for segment in path.split("."):
        iterate = segment.endswith("[]")
        key = segment[:-2] if iterate else segment
        following: list[Any] = []
        for item in current:
            if not isinstance(item, dict) or key not in item:
                continue
            value = item[key]
            if iterate:
                following.extend(value if isinstance(value, list) else [])
            else:
                following.append(value)
        current = following
    return current


def _relative(path: str, prefix: str) -> str:
    return path[len(prefix) + 1:] if path.startswith(prefix + ".") else path


def consume_one(document: Any, contract: dict[str, Any]) -> dict[str, Any]:
    required = contract["paths"]["required"]

    def find(suffix: str) -> str:
        return next(path for path in required if path.endswith(suffix))

    class_prefix = "Ontologydata[]"
    class_uri = _relative(find("PCA_RDL_Class_URI"), class_prefix)
    quality_uri_path = find("pca_rdl_quality_uri")
    quality_rows = quality_uri_path.rsplit(".", 1)[0]
    quality_uri_key = quality_uri_path.rsplit(".", 1)[1]
    quality_type_key = find("data_type").rsplit(".", 1)[1]
    activity_uri_path = find("pca_rdl_function_uri")
    activity_rows = activity_uri_path.rsplit(".", 1)[0]
    activity_uri_key = activity_uri_path.rsplit(".", 1)[1]
    version_path = next(path for path in required if path == "Version")
    ontology_path = find("Metadata.ontology_version")

    classes: list[str] = []
    quality_uris: dict[str, list[str]] = {}
    activity_uris: dict[str, list[str]] = {}
    data_types: dict[str, Any] = {}
    for item in _all(document, class_prefix):
        uri = (_all(item, class_uri) or [None])[0]
        if uri is None:
            continue
        classes.append(uri)
        qualities = [row for row in _all(item, _relative(quality_rows, class_prefix)) if isinstance(row, dict)]
        activities = [row for row in _all(item, _relative(activity_rows, class_prefix)) if isinstance(row, dict)]
        quality_uris[uri] = sorted(str(row[quality_uri_key]) for row in qualities if row.get(quality_uri_key))
        activity_uris[uri] = sorted(str(row[activity_uri_key]) for row in activities if row.get(activity_uri_key))
        for row in qualities:
            if row.get(quality_uri_key):
                data_types[f"{uri}|{row[quality_uri_key]}"] = row.get(quality_type_key)
    return {
        "parsed": True, "classes": sorted(classes), "quality_uris": quality_uris, "activity_uris": activity_uris,
        "data_types": data_types,
        "version": (_all(document, version_path) or [None])[0],
        "ontology_version": (_all(document, ontology_path) or [None])[0],
    }


def consume_directory(directory: Path, contract_file: Path) -> dict[str, Any]:
    contract = json.loads(contract_file.read_text(encoding="utf-8"))
    answers: dict[str, Any] = {}
    for path in sorted(directory.glob("*.json")):
        if path.name in {"index.json", "oracle.json"}:
            continue
        try:
            answers[path.name] = consume_one(json.loads(path.read_bytes().decode("utf-8")), contract)
        except (ValueError, StopIteration, KeyError, TypeError) as error:
            answers[path.name] = {"parsed": False, "error": type(error).__name__}
    loaded = sorted(name for name in sys.modules if name.split(".")[0] in {"validation", "app", "backend"})
    return {"answers": answers, "project_modules_loaded": loaded}


# ---- the study: grades the consumer against the fixture oracle ---------------------

def run_consumer(directory: Path, contract_file: Path) -> dict[str, Any]:
    completed = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--consume", str(directory), str(contract_file)],
        capture_output=True, text=True, check=False, timeout=600, stdin=subprocess.DEVNULL,
    )
    if completed.returncode != 0:
        raise RuntimeError(f"the independent consumer failed: {completed.stderr[-500:]}")
    return json.loads(completed.stdout)


def agree(answer: dict[str, Any], expected: dict[str, Any]) -> dict[str, bool]:
    return {
        "classes": answer.get("classes") == expected["classes"],
        "quality_uris": answer.get("quality_uris") == expected["quality_uris"],
        "activity_uris": answer.get("activity_uris") == expected["activity_uris"],
        "data_types": answer.get("data_types") == expected["data_types"],
        "versions": answer.get("version") == expected["version"] and answer.get("ontology_version") == expected["ontology_version"],
    }


def study() -> int:
    # The logging import is deferred: the consumer half of this file, which runs in its own
    # process, must keep a standard-library-only import list.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from validation.common.ro5_log import run_logged

    return run_logged("ro5_independent_consumer", _study)


def _study() -> int:
    import shutil
    import tempfile

    from validation.common.ro5 import CONFIG_ROOT, EXPORT_DIRECTORY, write_ro5
    from validation.common.ro5_log import current, event

    log = current()
    log.stage("loading_oracle")
    oracle_path = EXPORT_DIRECTORY / "oracle.json"
    if not oracle_path.is_file():
        raise RuntimeError("RO5 consumer needs the exports kept by ro5_export_contract.py")
    oracle = json.loads(oracle_path.read_text(encoding="utf-8"))
    contract_file = CONFIG_ROOT / "ro5_export_contract.yaml"
    log.stage("running_consumer", exports=len(oracle))
    event("starting the consumer subprocess over every kept export")
    result = run_consumer(EXPORT_DIRECTORY, contract_file)
    answers = result["answers"]
    event(f"the consumer answered for {len(answers)} export(s)")

    rows = []
    for name, expected in sorted(oracle.items()):
        answer = answers.get(name, {"parsed": False})
        questions = agree(answer, expected) if answer.get("parsed") else {key: False for key in
                                                                          ("classes", "quality_uris", "activity_uris", "data_types", "versions")}
        rows.append({"export": name, "parsed": bool(answer.get("parsed")), **questions, "all_agree": all(questions.values())})

    # Controls: the consumer must be able to fail.
    log.stage("consumer_controls")
    with tempfile.TemporaryDirectory() as folder:
        control_dir = Path(folder)
        sample_name = next(iter(sorted(oracle)))
        original = (EXPORT_DIRECTORY / sample_name).read_text(encoding="utf-8")
        (control_dir / "truncated.json").write_text(original[: len(original) // 2], encoding="utf-8")
        altered = json.loads(original)
        altered["Ontologydata"][0]["Mapped_Data"]["Quality"][0]["pca_rdl_quality_uri"] = "http://altered.example.test/q"
        (control_dir / "altered.json").write_text(json.dumps(altered), encoding="utf-8")
        shutil.copy(EXPORT_DIRECTORY / sample_name, control_dir / "untouched.json")
        control = run_consumer(control_dir, contract_file)["answers"]
    expected_sample = oracle[sample_name]
    controls = {
        "truncated_fails_to_parse": control["truncated.json"].get("parsed") is False,
        "altered_disagrees": not agree(control["altered.json"], expected_sample)["quality_uris"],
        "untouched_agrees": all(agree(control["untouched.json"], expected_sample).values()),
    }
    controls["pass"] = all(controls.values())

    parsed = sum(row["parsed"] for row in rows)
    agreeing = sum(row["all_agree"] for row in rows)
    metrics = {
        "exports": len(rows), "parse_success": parsed / len(rows) if rows else None,
        "answer_agreement": agreeing / len(rows) if rows else None,
        "per_question_agreement": {
            key: sum(row[key] for row in rows) / len(rows) if rows else None
            for key in ("classes", "quality_uris", "activity_uris", "data_types", "versions")
        },
        "project_modules_loaded_by_consumer": result["project_modules_loaded"],
        "controls": controls,
        "questions": ["classes", "quality URIs of a class", "activity URIs of a class", "data type of a quality",
                      "document version and ontology version"],
    }
    if not rows or not controls["pass"] or result["project_modules_loaded"]:
        verdict = "pending"
    elif parsed < len(rows) or agreeing < len(rows):
        verdict = "not_supported"
    else:
        verdict = "supported"
    log.stage("writing_evidence")
    write_ro5("independent_consumer.json", rows, metrics, verdict, [
        "The consumer is written by the author of the evaluation: it is independent code in a separate process, not a separate mind.",
        "The questions cover the contract's public content and do not ask whether a property was mapped.",
    ])
    event(f"independent consumer: {parsed}/{len(rows)} parsed, {agreeing}/{len(rows)} agree, verdict {verdict}")
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--consume":
        print(json.dumps(consume_directory(Path(sys.argv[2]), Path(sys.argv[3])), ensure_ascii=False))
        raise SystemExit(0)
    raise SystemExit(study())
