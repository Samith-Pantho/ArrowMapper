#!/usr/bin/env python3
"""Generate the RQ-to-evidence traceability matrix and coverage metrics."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import git_revision, sha256_file, write_json_atomic  # noqa: E402

REQUIRED_STUDY_FIELDS = {
    "id",
    "claim_ids",
    "ro",
    "population_or_sampling_rule",
    "inputs",
    "independent_oracle",
    "metrics",
    "acceptance_criteria",
    "expected_failures",
    "repetitions",
    "repetition_unit",
    "seed_group",
    "planned_outputs",
    "planned_figures_and_tables",
    "known_exclusions",
}
REQUIRED_CLAIM_FIELDS = {
    "id",
    "rq_clause_ids",
    "test_scale",
    "rq_clause",
    "ro",
    "requirements",
    "components",
    "evaluations",
    "independent_oracle",
    "evidence_files",
    "verdict",
}
ALLOWED_VERDICTS = {"supported", "partially_supported", "not_supported", "out_of_scope", "pending"}


def load_config(path: Path) -> dict[str, Any]:
    """Read the JSON-compatible YAML used by the foundation package."""
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"configuration root must be an object: {path}")
    return data


def validate_configs(
    claim_config: dict[str, Any],
    preregistration: dict[str, Any],
    seed_config: dict[str, Any],
    environment_config: dict[str, Any],
) -> list[str]:
    errors: list[str] = []
    studies = preregistration.get("studies")
    claims = claim_config.get("claims")
    groups = seed_config.get("groups")
    if not isinstance(studies, list):
        return ["preregistration studies must be a list"]
    if not isinstance(claims, list):
        return ["claims must be a list"]
    if not isinstance(groups, dict):
        return ["seed groups must be an object"]
    database = environment_config.get("database")
    if not isinstance(database, dict):
        errors.append("environment database configuration must be an object")
    else:
        suffix = database.get("required_name_suffix")
        name = database.get("name", "")
        if not suffix or not str(name).lower().endswith(str(suffix).lower()):
            errors.append("evaluation database name must match its required test suffix")
        if database.get("url_environment_variable") != "ARROWMAPPER_VALIDATION_DATABASE_URL":
            errors.append("evaluation database must use ARROWMAPPER_VALIDATION_DATABASE_URL")

    study_ids: set[str] = set()
    registered_claim_ids: set[str] = set()
    for index, study in enumerate(studies):
        missing = REQUIRED_STUDY_FIELDS - set(study)
        if missing:
            errors.append(f"study[{index}] missing: {', '.join(sorted(missing))}")
            continue
        study_id = study["id"]
        if study_id in study_ids:
            errors.append(f"duplicate study id: {study_id}")
        study_ids.add(study_id)
        registered_claim_ids.update(study["claim_ids"])
        if study["seed_group"] not in groups:
            errors.append(f"{study_id} references unknown seed group {study['seed_group']}")
        if not study["metrics"]:
            errors.append(f"{study_id} has no metrics")
        if not study["planned_figures_and_tables"]:
            errors.append(f"{study_id} has no planned figures or tables")
        if not study["acceptance_criteria"] and not study["expected_failures"]:
            errors.append(f"{study_id} needs an acceptance criterion or expected failure")

    claim_ids: set[str] = set()
    for index, claim in enumerate(claims):
        missing = REQUIRED_CLAIM_FIELDS - set(claim)
        if missing:
            errors.append(f"claim[{index}] missing: {', '.join(sorted(missing))}")
            continue
        claim_id = claim["id"]
        if claim_id in claim_ids:
            errors.append(f"duplicate claim id: {claim_id}")
        claim_ids.add(claim_id)
        unknown_studies = set(claim["evaluations"]) - study_ids
        if unknown_studies:
            errors.append(f"{claim_id} references unknown studies: {sorted(unknown_studies)}")
        if claim["verdict"] not in ALLOWED_VERDICTS:
            errors.append(f"{claim_id} has unsupported verdict {claim['verdict']!r}")
        if not isinstance(claim["rq_clause_ids"], list):
            errors.append(f"{claim_id} rq_clause_ids must be a list")
        if not claim["independent_oracle"].strip():
            errors.append(f"{claim_id} has no independent oracle")
        for component in claim["components"]:
            if not (REPO_ROOT / component).exists():
                errors.append(f"{claim_id} component does not exist: {component}")

    missing_claims = registered_claim_ids - claim_ids
    if missing_claims:
        errors.append(f"preregistered claim ids missing from claims.yaml: {sorted(missing_claims)}")
    unregistered_claims = claim_ids - registered_claim_ids
    if unregistered_claims:
        errors.append(f"claims not assigned to a preregistered study: {sorted(unregistered_claims)}")
    return errors


def evidence_details(relative_paths: list[str], evidence_root: Path) -> list[dict[str, Any]]:
    details: list[dict[str, Any]] = []
    resolved_root = evidence_root.resolve()
    for relative_path in relative_paths:
        path = (evidence_root / relative_path).resolve()
        try:
            path.relative_to(resolved_root)
        except ValueError as exc:
            raise ValueError(f"evidence path escapes output root: {relative_path}") from exc
        entry: dict[str, Any] = {
            "path": relative_path,
            "exists": path.is_file(),
            "sha256": sha256_file(path) if path.is_file() else None,
            "git_commit": None,
        }
        if path.is_file() and path.suffix.lower() == ".json":
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                entry["git_commit"] = payload.get("provenance", {}).get("git", {}).get("commit")
            except (json.JSONDecodeError, AttributeError):
                entry["read_error"] = "JSON evidence is not a valid evidence object"
        details.append(entry)
    return details


def build_report(claim_config: dict[str, Any], evidence_root: Path) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for claim in claim_config["claims"]:
        evidence = evidence_details(claim["evidence_files"], evidence_root)
        rows.append(
            {
                "claim_id": claim["id"],
                "rq_clause_ids": claim["rq_clause_ids"],
                "test_scale": claim["test_scale"],
                "rq_clause": claim["rq_clause"],
                "ro": claim["ro"],
                "requirements": claim["requirements"],
                "components": claim["components"],
                "evaluations": claim["evaluations"],
                "independent_oracle": claim["independent_oracle"],
                "evidence": evidence,
                "evidence_complete": bool(evidence) and all(item["exists"] for item in evidence),
                "verdict": claim["verdict"],
            }
        )

    clause_ids = sorted({clause_id for row in rows for clause_id in row["rq_clause_ids"]})
    evaluated_clause_ids = {
        clause_id
        for row in rows
        if row["evaluations"]
        for clause_id in row["rq_clause_ids"]
    }
    independent_clause_ids = {
        clause_id
        for row in rows
        if row["independent_oracle"].strip()
        for clause_id in row["rq_clause_ids"]
    }
    clause_count = len(clause_ids)
    evaluated_count = len(evaluated_clause_ids)
    independent_count = len(independent_clause_ids)
    unresolved_count = sum(row["verdict"] == "pending" for row in rows)
    complete_evidence_count = sum(row["evidence_complete"] for row in rows)
    return {
        "schema_version": 1,
        "research_question": claim_config["research_question"],
        "git": git_revision(REPO_ROOT),
        "metrics": {
            "rq_clause_count": clause_count,
            "claim_count": len(rows),
            "clauses_with_evaluation": evaluated_count,
            "evaluation_coverage": evaluated_count / clause_count if clause_count else None,
            "clauses_with_independent_oracle": independent_count,
            "independent_oracle_coverage": independent_count / clause_count if clause_count else None,
            "claims_with_complete_evidence": complete_evidence_count,
            "unresolved_claims": unresolved_count,
        },
        "claims": rows,
    }


def write_csv(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "claim_id", "rq_clause_ids", "rq_clause", "test_scale", "ro", "requirements", "components", "evaluations",
        "independent_oracle", "evidence_files", "evidence_checksums", "evidence_git_commits",
        "evidence_complete", "verdict",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in report["claims"]:
            evidence = row["evidence"]
            writer.writerow(
                {
                    "claim_id": row["claim_id"],
                    "rq_clause_ids": "; ".join(row["rq_clause_ids"]),
                    "rq_clause": row["rq_clause"],
                    "test_scale": row["test_scale"],
                    "ro": "; ".join(row["ro"]),
                    "requirements": "; ".join(row["requirements"]),
                    "components": "; ".join(row["components"]),
                    "evaluations": "; ".join(row["evaluations"]),
                    "independent_oracle": row["independent_oracle"],
                    "evidence_files": "; ".join(item["path"] for item in evidence),
                    "evidence_checksums": "; ".join(item["sha256"] or "MISSING" for item in evidence),
                    "evidence_git_commits": "; ".join(item["git_commit"] or "UNRECORDED" for item in evidence),
                    "evidence_complete": row["evidence_complete"],
                    "verdict": row["verdict"],
                }
            )


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    metrics = report["metrics"]
    lines = [
        "# ArrowMapper claim traceability",
        "",
        f"Git commit: `{report['git']['commit'] or 'unavailable'}`",
        "",
        f"- RQ clauses registered: {metrics['rq_clause_count']}",
        f"- Detailed claims registered: {metrics['claim_count']}",
        f"- Evaluation coverage: {metrics['clauses_with_evaluation']}/{metrics['rq_clause_count']}",
        f"- Independent-oracle coverage: {metrics['clauses_with_independent_oracle']}/{metrics['rq_clause_count']}",
        f"- Claims with complete evidence: {metrics['claims_with_complete_evidence']}/{metrics['claim_count']}",
        f"- Unresolved claims: {metrics['unresolved_claims']}",
        "",
        "| Claim | RO | Test scale | Requirements | Evaluation | Evidence | Verdict |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in report["claims"]:
        evidence = ", ".join(
            f"`{item['path']}` ({'present' if item['exists'] else 'missing'})" for item in row["evidence"]
        )
        lines.append(
            "| {claim} | {ro} | {scale} | {requirements} | {evaluations} | {evidence} | {verdict} |".format(
                claim=row["claim_id"],
                ro=", ".join(row["ro"]),
                scale=row["test_scale"].replace("|", "\\|"),
                requirements=", ".join(row["requirements"]) or "—",
                evaluations=", ".join(row["evaluations"]),
                evidence=evidence.replace("|", "\\|"),
                verdict=row["verdict"],
            )
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config-dir", type=Path, default=PACKAGE_ROOT / "config")
    parser.add_argument("--evidence-root", type=Path, default=PACKAGE_ROOT / "outputs")
    parser.add_argument("--output-dir", type=Path, default=PACKAGE_ROOT / "outputs" / "supporting")
    parser.add_argument("--strict", action="store_true", help="fail if any claim has a pending verdict or missing evidence")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        claims = load_config(args.config_dir / "claims.yaml")
        preregistration = load_config(args.config_dir / "preregistration.yaml")
        seeds = load_config(args.config_dir / "seeds.yaml")
        environment = load_config(args.config_dir / "environment.yaml")
        errors = validate_configs(claims, preregistration, seeds, environment)
        if errors:
            for error in errors:
                print(f"CONFIG ERROR: {error}", file=sys.stderr)
            return 2
        report = build_report(claims, args.evidence_root)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        write_json_atomic(args.output_dir / "claim_traceability.json", report)
        write_csv(args.output_dir / "claim_traceability.csv", report)
        write_markdown(args.output_dir / "claim_traceability.md", report)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    metrics = report["metrics"]
    print(
        "Traceability generated: "
        f"{metrics['clauses_with_evaluation']}/{metrics['rq_clause_count']} RQ clauses mapped; "
        f"{metrics['unresolved_claims']} unresolved."
    )
    if args.strict and (
        metrics["unresolved_claims"] > 0
        or metrics["claims_with_complete_evidence"] != metrics["claim_count"]
    ):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
