#!/usr/bin/env python3
"""Assign the RO3 claim verdicts and derive the objective verdict.

Runs after every other RO3 study. The effectiveness study leaves ``metrics.json``
provisional; this step reads the evidence the later studies wrote, assigns
``C-RQ-VALIDATE``, ``C-RQ-SEVERITY`` and ``C-RO3-LAYERS`` separately, and
rewrites ``metrics.json`` with the objective verdict derived from them.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import write_evidence
from validation.common.ro3 import CONDITIONS, LAYERS


OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro3"
RANK = {"not_supported": 0, "pending": 1, "partially_supported": 2, "supported": 3}


def _rows(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def weakest(*verdicts: str) -> str:
    return min(verdicts, key=lambda value: RANK[value])


def assign(
    provisional: dict[str, str], metrics: dict[str, Any], ablation: list[dict[str, str]],
    shacl: list[dict[str, str]], iri: dict[str, Any], metamorphic: dict[str, Any],
    primary_disagreements: int = 0,
) -> tuple[dict[str, str], str, dict[str, Any]]:
    ablation_complete = (
        sum(row.get("record_type") == "ablation" for row in ablation) == len(LAYERS) * len(CONDITIONS)
    )
    blind_spots_reported = bool(metrics.get("blind_spot_cases")) and (
        metrics.get("blind_spot_silence_rate") is not None
    )
    classes = [row.get("classification", "") for row in shacl]
    shacl_failures = sum(value in {"engine_failure", "control_failure"} for value in classes)
    shacl_defects = classes.count("production_defect")
    shacl_open = classes.count("unregistered_policy_question") + classes.count("oracle_defect")
    shacl_unclassified = sum(
        row.get("tuple_agreement", "").lower() != "true" and not row.get("classification")
        for row in shacl
    )
    # Every disagreement of the primary comparison is sent through SHACL as a third
    # verdict. One missing from that table has not been triaged.
    triaged = [row for row in shacl if "primary_disagreement" in row.get("sampled_for", "")]
    primary_triage: dict[str, int] = {}
    for row in triaged:
        label = row.get("classification") or "agreed_on_review"
        primary_triage[label] = primary_triage.get(label, 0) + 1
    primary_untriaged = max(0, primary_disagreements - len(triaged))
    iri_verdict = str(iri.get("verdict", "pending"))
    metamorphic_metrics = metamorphic.get("metrics") if isinstance(metamorphic, dict) else None
    metamorphic_complete = bool(metamorphic_metrics) and metamorphic.get("verdict") == "supported"
    determinism = (
        int(metamorphic_metrics.get("determinism_differences", 0) or 0)
        if metamorphic_complete else None
    )

    # C-RQ-VALIDATE: the primary study's verdict, bounded by the two differentials.
    validate = provisional["C-RQ-VALIDATE"]
    if shacl_defects or shacl_failures or iri_verdict == "not_supported":
        validate = "not_supported"
    elif validate == "supported" and (
        not shacl or shacl_open or shacl_unclassified or primary_untriaged
        or iri_verdict != "supported" or not metamorphic_complete
    ):
        validate = "partially_supported"

    severity = provisional["C-RQ-SEVERITY"]
    layers = "supported" if ablation_complete and blind_spots_reported else "pending"
    claims = {"C-RQ-VALIDATE": validate, "C-RQ-SEVERITY": severity, "C-RO3-LAYERS": layers}

    # The objective follows the claims; a pending claim keeps it from being supported.
    if "not_supported" in claims.values():
        objective = "not_supported"
    elif set(claims.values()) == {"supported"}:
        objective = "supported"
    elif weakest(*claims.values()) == "pending":
        objective = "pending"
    else:
        objective = "partially_supported"
    if determinism and objective == "supported":
        objective = "partially_supported"

    detail = {
        "ablation_complete": ablation_complete,
        "blind_spots_reported": blind_spots_reported,
        "shacl_cases": len(shacl),
        "shacl_engine_or_control_failures": shacl_failures,
        "shacl_production_defects": shacl_defects,
        "shacl_open_policy_questions": shacl_open,
        "shacl_unclassified_disagreements": shacl_unclassified,
        "primary_disagreements": primary_disagreements,
        "primary_disagreements_triaged": len(triaged),
        "primary_disagreement_triage": primary_triage,
        "iri_differential_verdict": iri_verdict,
        "metamorphic_complete": metamorphic_complete,
        "determinism_differences": determinism,
        "metamorphic_relation_violations": (
            metamorphic_metrics.get("relation_violations") if metamorphic_complete else None
        ),
        "supplemental_complete": (
            ablation_complete and bool(shacl) and iri_verdict == "supported" and metamorphic_complete
        ),
    }
    return claims, objective, detail


def execute() -> tuple[dict[str, str], str]:
    path = OUTPUT_ROOT / "metrics.json"
    payload = _json(path)
    if not payload:
        raise RuntimeError("RO3 metrics.json is required before the verdict")
    metrics = dict(payload.get("metrics", {}))
    provisional = dict(metrics.get("provisional_claim_verdicts") or metrics.get("claim_verdicts") or {})
    if not {"C-RQ-VALIDATE", "C-RQ-SEVERITY"} <= set(provisional):
        raise RuntimeError("RO3 metrics.json carries no provisional claim verdicts")
    observations = _rows(OUTPUT_ROOT / "observations.csv")
    primary_disagreements = sum(
        row["tier"] not in {"boundary", "availability_down"}
        and (row["missing_tuples"] != "[]" or row["unexpected_tuples"] != "[]")
        for row in observations
    )
    metamorphic = _json(OUTPUT_ROOT / "metamorphic.json")
    if not metamorphic:
        raise RuntimeError("RO3 metamorphic.json is required before the verdict")
    claims, objective, detail = assign(
        provisional, metrics, _rows(OUTPUT_ROOT / "ablation.csv"),
        _rows(OUTPUT_ROOT / "shacl_agreement.csv"), _json(OUTPUT_ROOT / "iri_differential.json"),
        metamorphic, primary_disagreements,
    )
    metrics["provisional_claim_verdicts"] = provisional
    metrics["claim_verdicts"] = claims
    metrics.update(detail)
    write_evidence(
        path, study_id="E-RO3", observations=payload.get("observations", {}), metrics=metrics,
        verdict_value=objective, seeds=payload.get("provenance", {}).get("seeds", []),
        limitations=[
            line for line in payload.get("limitations", []) if not line.startswith("Provisional:")
        ] + ["Final claim and objective verdicts assigned by ro3_verdict.py."],
    )
    return claims, objective


def main() -> int:
    claims, objective = execute()
    print(f"RO3 verdict: {objective} ({', '.join(f'{k}={v}' for k, v in claims.items())})")
    return 1 if objective == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(main())
