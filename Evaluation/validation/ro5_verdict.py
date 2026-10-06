#!/usr/bin/env python3
"""Assign the three RO5 claim verdicts and derive the objective verdict.

Follows the pattern RO3 and RO4 settled on. Every study writes its own provisional
verdict about its own evidence; this step reads those files, applies the registered
verdict logic of plan section 10.12 to each claim separately, and writes
``verdict.json`` carrying a verdict per claim under ``metrics.claim_verdicts`` so a
claim is never held to a verdict written for another.

* ``C-RQ-COMPARE`` -- supported only when every comparison relation has zero
  violations on both surfaces, the gap, key, cell and surface-agreement metrics are
  1.0 and every core relation is diagnostic against the seeded faults;
  ``partially_supported`` when the alignment metrics are 1.0 but a relation is
  non-diagnostic or an edge-case expectation failed.
* ``C-RO5-EXPORT`` -- supported when required-field recall, determinism, parse
  success and answer agreement are all 1.0 and the unknown-field count is 0.
* ``C-RO5-PRIVACY`` -- supported when the forbidden-value, peer-leakage and
  unknown-field counts are 0, every declared disclosure is present where the
  contract puts it, and both detector controls passed. A detector that failed a
  control, or a must-appear canary that went missing, gives ``pending``, because
  the search cannot be trusted to have found anything.

The objective verdict is the weakest of the three. A claim may not assert more than
its files report, and a shortened run is pending, not passing.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Mapping

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.ro5 import OUTPUT_ROOT, write_ro5
from validation.common.ro5_runner import compare_verdict

RANK = {"not_supported": 0, "pending": 1, "partially_supported": 2, "supported": 3}
EVIDENCE = {
    "comparison": "comparison_metamorphic.json",
    "contract": "export_contract.json",
    "privacy": "export_privacy.json",
    "consumer": "independent_consumer.json",
}


def weakest(*verdicts: str) -> str:
    return min(verdicts, key=lambda value: RANK.get(value, 1))


def read_evidence(root: Path) -> dict[str, dict[str, Any] | None]:
    result: dict[str, dict[str, Any] | None] = {}
    for key, name in EVIDENCE.items():
        path = root / name
        result[key] = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    return result


def _metrics(item: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return (item or {}).get("metrics", {}) or {}


def derive_verdicts(evidence: Mapping[str, Mapping[str, Any] | None]) -> tuple[dict[str, str], dict[str, Any]]:
    present = {key: item is not None for key, item in evidence.items()}
    comparison, contract = _metrics(evidence["comparison"]), _metrics(evidence["contract"])
    privacy, consumer = _metrics(evidence["privacy"]), _metrics(evidence["consumer"])

    # C-RQ-COMPARE ------------------------------------------------------------
    compare = compare_verdict(comparison) if present["comparison"] else "pending"

    # C-RO5-EXPORT ------------------------------------------------------------
    recall = contract.get("required_field_recall")
    determinism = contract.get("deterministic_export_agreement")
    parse = consumer.get("parse_success")
    agreement = consumer.get("answer_agreement")
    if present["contract"] and (
        (recall is not None and recall < 1.0) or contract.get("unknown_field_count")
        or (determinism is not None and determinism < 1.0) or contract.get("relation_violations")
        or contract.get("export_status_failures")
    ):
        export = "not_supported"
    elif present["consumer"] and ((parse is not None and parse < 1.0) or (agreement is not None and agreement < 1.0)):
        export = "not_supported"
    elif not (present["contract"] and present["consumer"]):
        export = "pending"
    else:
        export = weakest(evidence["contract"]["verdict"], evidence["consumer"]["verdict"])

    # C-RO5-PRIVACY -----------------------------------------------------------
    if present["privacy"] and (
        privacy.get("forbidden_internal_count") or privacy.get("peer_company_leakage_count")
        or privacy.get("surrogate_key_count") or privacy.get("unknown_field_count")
    ):
        privacy_verdict = "not_supported"
    elif not present["privacy"] or not present["contract"]:
        privacy_verdict = "pending"
    else:
        privacy_verdict = evidence["privacy"]["verdict"]
        if privacy_verdict == "supported" and contract.get("ex6_violations"):
            privacy_verdict = "partially_supported"

    claims = {"C-RQ-COMPARE": compare, "C-RO5-EXPORT": export, "C-RO5-PRIVACY": privacy_verdict}
    values = list(claims.values())
    if "not_supported" in values:
        objective = "not_supported"
    elif all(value == "supported" for value in values):
        objective = "supported"
    elif "pending" in values:
        objective = "pending"
    else:
        objective = "partially_supported"
    metrics = {
        "claim_verdicts": claims, "objective_verdict": objective,
        "evidence_verdicts": {key: (item or {}).get("verdict", "missing") for key, item in evidence.items()},
        "comparison_scenarios": comparison.get("scenarios"),
        "core_relation_violations": comparison.get("core_relation_violations"),
        "sensitivity_mutation_score": comparison.get("sensitivity_mutation_score"),
        "non_diagnostic_relations": comparison.get("non_diagnostic_relations"),
        "edge_expectation_failures": comparison.get("edge_expectation_failures"),
        "exports": contract.get("exports"), "required_field_recall": recall,
        "unknown_field_count": contract.get("unknown_field_count"),
        "consumer_parse_success": parse, "consumer_answer_agreement": agreement,
        "forbidden_internal_count": privacy.get("forbidden_internal_count"),
        "peer_company_leakage_count": privacy.get("peer_company_leakage_count"),
        "declared_disclosure_presence": privacy.get("declared_disclosure_presence"),
        "browser_check_performed": bool((comparison.get("browser_check") or {}).get("performed")),
    }
    return claims, metrics


def main() -> int:
    evidence = read_evidence(OUTPUT_ROOT)
    claims, metrics = derive_verdicts(evidence)
    objective = metrics["objective_verdict"]
    limitations = [
        "The evaluation uses generated company mappings; it says nothing about whether engineers find gaps faster.",
        "A successful comparison or export shows a technical precondition for interoperability, not interoperability.",
        "The privacy claim attaches to the JSON export only; the comparison screen shows peers' internal names by design.",
    ]
    if not metrics["browser_check_performed"]:
        limitations.append("The browser join of the comparison screen was not checked in this run, so it is untested.")
    if objective == "pending":
        limitations.append("A claim is pending until every RO5 study has run over its registered population.")
    write_ro5("verdict.json", {"claims": claims, "evidence": {k: bool(v) for k, v in evidence.items()}}, metrics, objective, limitations)
    print("RO5 verdict: " + ", ".join(f"{claim}={verdict}" for claim, verdict in claims.items()) + f"; objective {objective}")
    return 1 if objective == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(main())
