#!/usr/bin/env python3
"""RO5 export privacy: planted canaries searched for in every export.

The property under test is selective disclosure, not anonymity. For a PCA-linked
row the export says that the company mapped the property and what type it
declared, and withholds what the company calls it internally; a custom row and
``Metadata.created_by`` are shared on purpose and are declared in the contract.

The generator drew every company-side value as a fixed-width canary token, so a
single pass over each raw response finds every token and the token says whose it is
and what kind of row it came from. The registered directions are:

* a PCA-linked row's internal name, URI and unit must appear nowhere;
* a custom row's name and URI must appear exactly once, inside its own block;
* the author's name must appear once, in ``Metadata.created_by``;
* no canary, identity or surrogate key of any other company may appear at all.

The must-appear canaries are positive controls drawn from the real fixture, so a
detector that quietly stopped matching fails the run instead of reporting a clean
result. Two synthetic controls run before any count is cited.

The study reads the raw exports that ``ro5_export_contract.py`` kept, so it needs
neither the database nor the application. It also reads that study's evidence, because a
custom row whose block changed wrongly (EX6) weakens the privacy claim, so the claim's
verdict is decided here, from this file's own evidence, and by no separate verdict step.
"""

from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Mapping

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.metrics import wilson_interval
from validation.common.ro5 import EXPORT_DIRECTORY, OUTPUT_ROOT, load_json_config, registered_seeds, write_ro5
from validation.common.ro5_log import Progress, current, event, run_logged
from validation.common.ro5_privacy import detector_controls, search_export, unknown_paths

COMPANY_COUNT, VERSIONS_PER_DOCUMENT = 5, 2


def analyse(
    entries: list[Mapping[str, Any]], directory: Mapping[str, Mapping[str, str]], known_ids: list[str],
    contract: Mapping[str, Any], export_dir: Path, on_progress: Callable[[int, int, Counter], None] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    totals: Counter = Counter()
    for position, entry in enumerate(entries, 1):
        text = (export_dir / entry["file"]).read_text(encoding="utf-8")
        export = json.loads(text)
        found = search_export(
            text, owner=entry["owner"], owner_letter=entry["letter"], version=entry["label"],
            directory=entry.get("directory", directory), author=entry["author"], known_ids=known_ids,
            expected_tokens=entry["custom_tokens"],
        )
        unknown = unknown_paths(export, contract)
        classes = len(export.get("Ontologydata", []) or [])
        rows.append({"export": entry["file"], "owner": entry["owner"], "label": entry["label"], "classes": classes,
                     "unknown_paths": len(unknown), **{k: v for k, v in found.items() if not isinstance(v, list)},
                     "peer_identity": found["peer_identity"], "forbidden_examples": found["forbidden_examples"]})
        totals["exports"] += 1
        totals["class_entries"] += classes
        totals["forbidden_internal"] += found["forbidden_internal"]
        totals["peer_tokens"] += found["peer_tokens"]
        totals["peer_identity"] += len(found["peer_identity"])
        totals["surrogate_keys"] += found["surrogate_keys"]
        totals["stale_version_tokens"] += found["stale_version_tokens"]
        totals["unknown_paths"] += len(unknown)
        totals["must_appear_expected"] += found["must_appear_expected"]
        totals["must_appear_found_once"] += found["must_appear_found_once"]
        totals["created_by_once"] += int(found["created_by_once"])
        if on_progress is not None:
            on_progress(position, len(entries), totals)
    return rows, dict(totals)


def privacy_verdict(
    metrics: Mapping[str, Any], controls: Mapping[str, Any], shortened: bool, ex6_violations: int | None = 0,
) -> str:
    """The verdict of ``C-RO5-PRIVACY``, from this study's own evidence.

    ``ex6_violations`` is the custom-row disclosure count recorded in ``export_contract.json`` (``None`` when
    that evidence is missing). A custom block that did not change to the new values weakens the claim to
    ``partially_supported``, because a declared disclosure was not where the contract puts it.
    """
    leaks = (
        metrics["forbidden_internal_count"] or metrics["peer_company_leakage_count"]
        or metrics["surrogate_key_count"] or metrics["unknown_field_count"]
    )
    if leaks:
        return "not_supported"
    declared_present = (
        metrics["must_appear_found_once"] == metrics["must_appear_expected"]
        and metrics["created_by_once"] == metrics["exports"]
    )
    if not controls.get("pass") or not declared_present or not metrics["exports"] or ex6_violations is None:
        return "pending"
    if shortened:
        return "pending"
    return "partially_supported" if ex6_violations else "supported"


def contract_evidence_ex6() -> int | None:
    """The EX6 violation count that ``ro5_export_contract.py`` recorded, or ``None`` when it wrote nothing."""
    path = OUTPUT_ROOT / "export_contract.json"
    if not path.is_file():
        return None
    return int(((json.loads(path.read_text(encoding="utf-8")).get("metrics") or {}).get("ex6_violations")) or 0)


def expected_exports() -> int:
    """Every registered seed, overlap level, company and version: 10 x 4 x 5 x 2 = 400."""
    overlaps = len(load_json_config("ro5_relations.yaml")["scenarios"]["overlap_levels"])
    return len(registered_seeds()) * overlaps * COMPANY_COUNT * VERSIONS_PER_DOCUMENT


def main() -> int:
    return run_logged("ro5_export_privacy", _main)


def _main() -> int:
    log = current()
    log.stage("loading_exports")
    contract = load_json_config("ro5_export_contract.yaml")
    index_path = EXPORT_DIRECTORY / "index.json"
    if not index_path.is_file():
        raise RuntimeError("RO5 privacy needs the exports kept by ro5_export_contract.py")
    index = json.loads(index_path.read_text(encoding="utf-8"))
    entries, directory, known_ids = index["exports"], index["directory"], index["known_ids"]

    log.stage("detector_controls", exports=len(entries))
    sample = next(item for item in entries if item["custom_tokens"] and item["label"] == "v1")
    sample_export = json.loads((EXPORT_DIRECTORY / sample["file"]).read_text(encoding="utf-8"))
    controls = detector_controls(
        sample_export, owner=sample["owner"], owner_letter=sample["letter"], version=sample["label"],
        directory=sample.get("directory", directory), author=sample["author"], expected_tokens=sample["custom_tokens"],
    )
    log.stage("searching_exports", exports=len(entries))
    searched = Progress("exports searched", len(entries))

    def report(done: int, total: int, running: Counter) -> None:
        searched.step(forbidden=running["forbidden_internal"], peer=running["peer_tokens"])

    rows, totals = analyse(entries, directory, known_ids, contract, EXPORT_DIRECTORY, report)
    zero_upper = wilson_interval(0, totals.get("exports", 0))[1] if totals.get("exports") else None
    metrics = {
        "exports": totals.get("exports", 0), "class_entries_searched": totals.get("class_entries", 0),
        "forbidden_internal_count": totals.get("forbidden_internal", 0),
        "peer_company_leakage_count": totals.get("peer_tokens", 0) + totals.get("peer_identity", 0),
        "peer_value_tokens": totals.get("peer_tokens", 0), "peer_identity_hits": totals.get("peer_identity", 0),
        "surrogate_key_count": totals.get("surrogate_keys", 0),
        "stale_version_tokens": totals.get("stale_version_tokens", 0),
        "unknown_field_count": totals.get("unknown_paths", 0),
        "must_appear_expected": totals.get("must_appear_expected", 0),
        "must_appear_found_once": totals.get("must_appear_found_once", 0),
        "declared_disclosure_presence": (
            totals["must_appear_found_once"] / totals["must_appear_expected"] if totals.get("must_appear_expected") else None
        ),
        "created_by_once": totals.get("created_by_once", 0),
        "detector_controls": controls,
        "wilson_upper_bound_for_zero_leakage": zero_upper,
    }
    ex6 = contract_evidence_ex6()
    metrics["ex6_violations"] = ex6
    metrics["expected_exports"] = expected_exports()
    shortened = len(entries) < metrics["expected_exports"]
    verdict = privacy_verdict(metrics, controls, shortened, ex6)
    limitations = [
        "The privacy claim attaches to the JSON export only; the comparison screen shows peer companies' internal names and URIs by design.",
        "A custom property is exported under the company's own name and Metadata.created_by holds a person's name or email address.",
        "The exports are of one fixture family, so the Wilson bound is descriptive and not a claim about independent draws.",
    ]
    if not controls.get("pass"):
        limitations.append("A detector control failed, so no privacy count is cited.")
    if ex6 is None:
        limitations.append("export_contract.json is missing, so the custom-row disclosure relation (EX6) was not read and the claim stays pending.")
    elif ex6:
        limitations.append(f"EX6 recorded {ex6} custom-row disclosure violation(s) in export_contract.json, so the claim is partially supported.")
    log.stage("writing_evidence")
    write_ro5("export_privacy.json", rows, metrics, verdict, limitations)
    event(f"export privacy: {metrics['exports']} exports, {metrics['forbidden_internal_count']} forbidden, "
          f"{metrics['peer_company_leakage_count']} peer, verdict {verdict}")
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(main())
