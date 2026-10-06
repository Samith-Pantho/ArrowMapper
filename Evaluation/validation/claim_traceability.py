#!/usr/bin/env python3
"""Generate the RQ-to-evidence traceability matrix and coverage metrics."""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import uuid
from pathlib import Path
from typing import Any

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import sha256_file, write_json_atomic, write_text_atomic  # noqa: E402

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
# How much a verdict claims. A claim in claims.yaml may never assert more than
# the weakest evidence file it rests on; "out_of_scope" is a scope decision
# rather than a strength and is excluded from the comparison.
VERDICT_STRENGTH = {"not_supported": 0, "pending": 1, "partially_supported": 2, "supported": 3}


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
        verdict_owner = claim.get("verdict_owner")
        if verdict_owner is not None:
            if not isinstance(verdict_owner, list) or not verdict_owner:
                errors.append(f"{claim_id} verdict_owner must be a non-empty list")
            elif not set(verdict_owner).issubset(set(claim["ro"])):
                errors.append(f"{claim_id} verdict_owner must be a subset of ro")
        if not isinstance(claim["rq_clause_ids"], list):
            errors.append(f"{claim_id} rq_clause_ids must be a list")
        # An empty cell reads as an omission. A claim that deliberately answers no
        # RQ clause, or carries no requirement identifier, has to say so in its own
        # entry, so a reader cannot mistake the blank for an oversight.
        elif not claim["rq_clause_ids"] and not str(claim.get("rq_clause_note", "")).strip():
            errors.append(f"{claim_id} has no rq_clause_ids and no rq_clause_note explaining why")
        if not claim["requirements"] and not str(claim.get("requirements_note", "")).strip():
            errors.append(f"{claim_id} has no requirements and no requirements_note explaining why")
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


def validate_evidence_study_ids(
    claim_config: dict[str, Any],
    preregistration: dict[str, Any],
    evidence_root: Path,
) -> list[str]:
    """Tie each existing JSON evidence file to its registered study.

    Missing files remain a normal ``pending`` condition. An existing file with
    no study identifier, an unknown identifier, or an identifier that does not
    own that claim/output is a configuration error and must fail every run.
    """
    studies = preregistration.get("studies", [])
    registered = {str(study["id"]) for study in studies if isinstance(study, dict) and "id" in study}
    planned = {
        str(study["id"]): {str(path) for path in study.get("planned_outputs", [])}
        for study in studies
        if isinstance(study, dict) and "id" in study
    }
    allowed_by_path: dict[str, set[str]] = {}
    for claim in claim_config.get("claims", []):
        claim_studies = {str(value) for value in claim.get("evaluations", [])}
        for relative_path in claim.get("evidence_files", []):
            relative_path = str(relative_path)
            if Path(relative_path).suffix.lower() != ".json":
                continue
            if relative_path in allowed_by_path:
                allowed_by_path[relative_path].intersection_update(claim_studies)
            else:
                allowed_by_path[relative_path] = set(claim_studies)

    errors: list[str] = []
    resolved_root = evidence_root.resolve()
    for relative_path, allowed in sorted(allowed_by_path.items()):
        path = (evidence_root / relative_path).resolve()
        try:
            path.relative_to(resolved_root)
        except ValueError:
            errors.append(f"evidence path escapes output root: {relative_path}")
            continue
        if not path.is_file():
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{relative_path} cannot be checked for study ownership: {exc}")
            continue
        if not isinstance(payload, dict):
            errors.append(f"{relative_path} is not a JSON evidence object")
            continue
        study_id = payload.get("study_id")
        if not isinstance(study_id, str) or not study_id:
            errors.append(f"{relative_path} has no study_id")
            continue
        if study_id not in registered:
            errors.append(f"{relative_path} references unknown study_id {study_id!r}")
            continue
        if study_id not in allowed:
            errors.append(
                f"{relative_path} reports study_id {study_id!r}, expected one of {sorted(allowed)}"
            )
        if relative_path not in planned.get(study_id, set()):
            errors.append(
                f"{relative_path} is not a planned output of study_id {study_id!r}"
            )
    return errors


def evidence_details(
    relative_paths: list[str], evidence_root: Path, claim_id: str | None = None
) -> list[dict[str, Any]]:
    """Describe each evidence file for one claim.

    A file that assigns separate verdicts to several claims (``metrics.claim_verdicts``)
    contributes the verdict for ``claim_id``. If it assigns verdicts but names no
    verdict for this claim, it is context for the claim and contributes none, so a
    claim is never held to a verdict that was written for another (RO3's
    ``metrics.json`` speaks for its own claims, not for ``C-RQ-SAVE-GATE``). A file
    with no per-claim verdicts contributes its own verdict.
    """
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
            "verdict": None,
        }
        if path.is_file() and path.suffix.lower() == ".json":
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                entry["verdict"] = payload.get("verdict")
                per_claim = (payload.get("metrics") or {}).get("claim_verdicts")
                if claim_id and isinstance(per_claim, dict):
                    entry["verdict"] = per_claim.get(claim_id)
            except (json.JSONDecodeError, AttributeError):
                entry["read_error"] = "JSON evidence is not a valid evidence object"
        details.append(entry)
    return details


def compute_verdicts(claim_config: dict[str, Any], evidence_root: Path) -> dict[str, str]:
    """Recompute every non-"out_of_scope" claim's verdict from its own evidence.

    A claim's verdict is never hand-maintained: it is the weakest verdict
    among its evidence files when every one of them exists and reports a
    machine-readable verdict, or "pending" otherwise — not yet run, cleared
    before a fresh run (see ``clear_ro_outputs.py``), or resting only on
    evidence with no verdict field (e.g. ``semantics.csv``). "out_of_scope" is
    a pre-registered scope decision, not an evidence outcome, and is left
    untouched. Mutates ``claim_config`` in place and returns the claims whose
    verdict changed, as ``{claim_id: new_verdict}``.
    """
    updates: dict[str, str] = {}
    for claim in claim_config["claims"]:
        if claim.get("verdict") == "out_of_scope":
            continue
        evidence = evidence_details(claim["evidence_files"], evidence_root, claim["id"])
        complete = bool(evidence) and all(item["exists"] for item in evidence)
        recorded = [item["verdict"] for item in evidence if item["verdict"] in VERDICT_STRENGTH]
        computed = (
            min(recorded, key=lambda value: VERDICT_STRENGTH[value])
            if complete and recorded
            else "pending"
        )
        if computed != claim.get("verdict"):
            updates[claim["id"]] = computed
            claim["verdict"] = computed
    return updates


def persist_verdicts(path: Path, updates: dict[str, str]) -> None:
    """Patch only the changed ``"verdict"`` fields of ``path`` in place.

    ``claims.yaml`` is a pre-registered document that may be cited by its
    exact formatting (e.g. compact single-line arrays), so this edits the raw
    text surgically instead of round-tripping it through a generic JSON dump,
    which would reformat the whole file.
    """
    text = path.read_text(encoding="utf-8")
    for claim_id, verdict in updates.items():
        pattern = re.compile(
            r'("id":\s*"' + re.escape(claim_id) + r'".*?"verdict":\s*")[a-z_]+(")',
            re.DOTALL,
        )
        text, count = pattern.subn(rf"\g<1>{verdict}\2", text, count=1)
        if count != 1:
            raise ValueError(f"could not locate verdict field for claim {claim_id!r}")
    temporary_path = path.parent / f".{path.name}.{uuid.uuid4().hex}.tmp"
    try:
        with temporary_path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_path, path)
    except BaseException:
        try:
            temporary_path.unlink()
        except FileNotFoundError:
            pass
        raise


def scope_rows(
    rows: list[dict[str, Any]], scope: list[str] | None, claims: list[str] | None = None
) -> list[dict[str, Any]]:
    """Narrow the strict checks to the objectives, or claims, that were actually run.

    The matrix always covers every claim, because that is what makes it a
    traceability matrix. The pass/fail decision is a different question: after
    ``run_validations.sh RO1`` the RO2-RO5 claims are pending because nobody
    ran them, which says nothing about whether RO1's evidence is citable. The
    same holds one level down: the two supporting studies own one claim each and
    run in stacks of their own, so a run of one of them is judged on its claim.
    """
    selected = rows
    if scope:
        wanted = {value.upper() for value in scope}
        selected = [
            row for row in selected
            if wanted & {
                str(value).upper()
                for value in row.get("verdict_owner", row["ro"])
            }
        ]
    if claims:
        named = {value.upper() for value in claims}
        selected = [row for row in selected if str(row["claim_id"]).upper() in named]
    return selected


def strict_failures(rows: list[dict[str, Any]]) -> dict[str, int]:
    missing_planned_outputs = {
        path
        for row in rows
        for path in row.get("planned_outputs_not_produced", [])
    }
    return {
        "claims": len(rows),
        "unresolved": sum(row["verdict"] == "pending" for row in rows),
        "incomplete_evidence": sum(not row["evidence_complete"] for row in rows),
        "missing_planned_outputs": len(missing_planned_outputs),
        "without_machine_readable_verdict": sum(
            row["verdict_agrees_with_evidence"] is None for row in rows
        ),
    }


def build_report(
    claim_config: dict[str, Any],
    evidence_root: Path,
    strict_scope: list[str] | None = None,
    planned_outputs: dict[str, set[str]] | None = None,
    strict_claims: list[str] | None = None,
) -> dict[str, Any]:
    """Build the traceability report.

    ``planned_outputs`` maps each study to the outputs it registered. A claim
    reports the planned outputs of its studies that were never produced, so a
    study that skipped a registered file cannot hide behind a claim whose own
    evidence files are all present.
    """
    rows: list[dict[str, Any]] = []
    for claim in claim_config["claims"]:
        evidence = evidence_details(claim["evidence_files"], evidence_root, claim["id"])
        recorded = [item["verdict"] for item in evidence if item["verdict"] in VERDICT_STRENGTH]
        weakest = (
            min(recorded, key=lambda value: VERDICT_STRENGTH[value]) if recorded else None
        )
        claim_verdict = claim["verdict"]
        if claim_verdict == "out_of_scope" or weakest is None:
            # Nothing to compare against yet: a claim with no machine-readable
            # evidence verdict is reported as unverified rather than agreeing.
            verdict_agrees = None if weakest is None else True
        else:
            verdict_agrees = (
                VERDICT_STRENGTH[claim_verdict] <= VERDICT_STRENGTH[weakest]
            )
        rows.append(
            {
                "claim_id": claim["id"],
                "rq_clause_ids": claim["rq_clause_ids"],
                "rq_clause_note": claim.get("rq_clause_note", ""),
                "requirements_note": claim.get("requirements_note", ""),
                "test_scale": claim["test_scale"],
                "rq_clause": claim["rq_clause"],
                "ro": claim["ro"],
                "verdict_owner": claim.get("verdict_owner", claim["ro"]),
                "requirements": claim["requirements"],
                "components": claim["components"],
                "evaluations": claim["evaluations"],
                "independent_oracle": claim["independent_oracle"],
                "evidence": evidence,
                "evidence_complete": bool(evidence) and all(item["exists"] for item in evidence),
                "planned_outputs_not_produced": sorted(
                    path
                    for study in claim["evaluations"]
                    for path in (planned_outputs or {}).get(str(study), set())
                    if not (evidence_root / path).is_file()
                ),
                "verdict": claim["verdict"],
                "evidence_verdicts": recorded,
                "weakest_evidence_verdict": weakest,
                "verdict_agrees_with_evidence": verdict_agrees,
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
    missing_planned_outputs = sorted({
        path for row in rows for path in row["planned_outputs_not_produced"]
    })
    overstated = [row for row in rows if row["verdict_agrees_with_evidence"] is False]
    unverified = [row for row in rows if row["verdict_agrees_with_evidence"] is None]
    scoped = scope_rows(rows, strict_scope, strict_claims)
    return {
        "schema_version": 1,
        "research_question": claim_config["research_question"],
        "metrics": {
            "rq_clause_count": clause_count,
            "claim_count": len(rows),
            "clauses_with_evaluation": evaluated_count,
            "evaluation_coverage": evaluated_count / clause_count if clause_count else None,
            "clauses_with_independent_oracle": independent_count,
            "independent_oracle_coverage": independent_count / clause_count if clause_count else None,
            "claims_with_complete_evidence": complete_evidence_count,
            "planned_outputs_not_produced": len(missing_planned_outputs),
            "unresolved_claims": unresolved_count,
            "claims_overstating_their_evidence": len(overstated),
            "claims_without_a_machine_readable_verdict": len(unverified),
        },
        "strict_scope": {
            "objectives": [value.upper() for value in strict_scope] if strict_scope else None,
            "claims": [value.upper() for value in strict_claims] if strict_claims else None,
            "scoped_claim_ids": [row["claim_id"] for row in scoped],
            "counts": strict_failures(scoped),
        },
        "verdict_mismatches": [
            {
                "claim_id": row["claim_id"],
                "claim_verdict": row["verdict"],
                "weakest_evidence_verdict": row["weakest_evidence_verdict"],
                "evidence_verdicts": row["evidence_verdicts"],
            }
            for row in overstated
        ],
        "missing_planned_outputs": missing_planned_outputs,
        "claims": rows,
    }


def write_csv(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "claim_id", "rq_clause_ids", "rq_clause_note", "rq_clause", "test_scale", "ro", "requirements",
        "requirements_note", "components", "evaluations",
        "independent_oracle", "evidence_files", "evidence_checksums",
        "evidence_complete", "planned_outputs_not_produced", "verdict", "weakest_evidence_verdict",
        "verdict_agrees_with_evidence",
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
                    "rq_clause_note": row["rq_clause_note"],
                    "rq_clause": row["rq_clause"],
                    "test_scale": row["test_scale"],
                    "ro": "; ".join(row["ro"]),
                    "requirements": "; ".join(row["requirements"]),
                    "requirements_note": row["requirements_note"],
                    "components": "; ".join(row["components"]),
                    "evaluations": "; ".join(row["evaluations"]),
                    "independent_oracle": row["independent_oracle"],
                    "evidence_files": "; ".join(item["path"] for item in evidence),
                    "evidence_checksums": "; ".join(item["sha256"] or "MISSING" for item in evidence),
                    "evidence_complete": row["evidence_complete"],
                    "planned_outputs_not_produced": "; ".join(row["planned_outputs_not_produced"]),
                    "verdict": row["verdict"],
                    "weakest_evidence_verdict": row["weakest_evidence_verdict"] or "UNRECORDED",
                    "verdict_agrees_with_evidence": (
                        "unverified"
                        if row["verdict_agrees_with_evidence"] is None
                        else row["verdict_agrees_with_evidence"]
                    ),
                }
            )


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    metrics = report["metrics"]
    lines = [
        "# ArrowMapper claim traceability",
        "",
        f"- RQ clauses registered: {metrics['rq_clause_count']}",
        f"- Detailed claims registered: {metrics['claim_count']}",
        f"- Evaluation coverage: {metrics['clauses_with_evaluation']}/{metrics['rq_clause_count']}",
        f"- Independent-oracle coverage: {metrics['clauses_with_independent_oracle']}/{metrics['rq_clause_count']}",
        f"- Claims with complete evidence: {metrics['claims_with_complete_evidence']}/{metrics['claim_count']}",
        f"- Planned outputs not produced: {metrics['planned_outputs_not_produced']}",
        f"- Unresolved claims: {metrics['unresolved_claims']}",
        f"- Claims asserting more than their evidence: {metrics['claims_overstating_their_evidence']}",
        f"- Claims with no machine-readable evidence verdict: {metrics['claims_without_a_machine_readable_verdict']}",
        "",
        "| Claim | RO | RQ clause | Test scale | Requirements | Evaluation | Evidence | Missing planned outputs | Verdict |",
        "|---|---|---|---|---|---|---|---|---|",
    ]

    def registered_or_note(values: list[str], note: str) -> str:
        """An empty cell reads as an omission, so print the registered reason instead."""
        return ", ".join(values) if values else (note or "—")

    for row in report["claims"]:
        evidence = ", ".join(
            f"`{item['path']}` ({'present' if item['exists'] else 'missing'})" for item in row["evidence"]
        )
        lines.append(
            "| {claim} | {ro} | {clauses} | {scale} | {requirements} | {evaluations} | {evidence} | "
            "{planned} | {verdict} |".format(
                claim=row["claim_id"],
                ro=", ".join(row["ro"]),
                clauses=registered_or_note(row["rq_clause_ids"], row["rq_clause_note"]).replace("|", "\\|"),
                scale=row["test_scale"].replace("|", "\\|"),
                requirements=registered_or_note(
                    row["requirements"], row["requirements_note"]
                ).replace("|", "\\|"),
                evaluations=", ".join(row["evaluations"]),
                evidence=evidence.replace("|", "\\|"),
                planned=(", ".join(row["planned_outputs_not_produced"]) or "—").replace("|", "\\|"),
                verdict=row["verdict"],
            )
        )
    write_text_atomic(path, "\n".join(lines) + "\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config-dir", type=Path, default=PACKAGE_ROOT / "config")
    parser.add_argument("--evidence-root", type=Path, default=PACKAGE_ROOT / "outputs")
    parser.add_argument("--output-dir", type=Path, default=PACKAGE_ROOT / "outputs" / "supporting")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="fail if a claim has a pending verdict, missing evidence, an unproduced planned "
        "output, or no machine-readable verdict",
    )
    parser.add_argument(
        "--strict-scope",
        action="append",
        metavar="RO",
        help="limit the --strict pass/fail decision to claims for this objective "
        "(repeatable). The generated matrix still covers every claim. Use it after a "
        "single-objective run, where the other objectives are pending simply because "
        "they were not executed.",
    )
    parser.add_argument(
        "--strict-claim",
        action="append",
        metavar="CLAIM",
        help="limit the --strict pass/fail decision further, to this claim id "
        "(repeatable). Use it after running one study of an objective that owns "
        "several claims, such as one of the two supporting studies.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        claims = load_config(args.config_dir / "claims.yaml")
        preregistration = load_config(args.config_dir / "preregistration.yaml")
        seeds = load_config(args.config_dir / "seeds.yaml")
        environment = load_config(args.config_dir / "environment.yaml")
        errors = validate_configs(claims, preregistration, seeds, environment)
        if not errors:
            errors.extend(
                validate_evidence_study_ids(claims, preregistration, args.evidence_root)
            )
        if errors:
            for error in errors:
                print(f"CONFIG ERROR: {error}", file=sys.stderr)
            return 2
        updates = compute_verdicts(claims, args.evidence_root)
        if updates:
            persist_verdicts(args.config_dir / "claims.yaml", updates)
            for claim_id, verdict in sorted(updates.items()):
                print(f"Verdict updated: {claim_id} -> {verdict}")
        report = build_report(
            claims, args.evidence_root, args.strict_scope,
            {
                str(study["id"]): {str(path) for path in study.get("planned_outputs", [])}
                for study in preregistration.get("studies", [])
                if isinstance(study, dict) and "id" in study
            },
            args.strict_claim,
        )
        if (args.strict_scope or args.strict_claim) and not report["strict_scope"]["scoped_claim_ids"]:
            print(
                f"CONFIG ERROR: --strict-scope {args.strict_scope} --strict-claim "
                f"{args.strict_claim} matches no claim in claims.yaml",
                file=sys.stderr,
            )
            return 2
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
    for mismatch in report["verdict_mismatches"]:
        print(
            f"VERDICT MISMATCH: {mismatch['claim_id']} is recorded as "
            f"{mismatch['claim_verdict']} but its evidence reports "
            f"{mismatch['weakest_evidence_verdict']}",
            file=sys.stderr,
        )
    # An overstated claim is always an error: it is the one failure mode a
    # traceability matrix exists to catch, so it does not wait for --strict.
    if report["verdict_mismatches"]:
        return 1

    if not args.strict:
        return 0

    scope = report["strict_scope"]
    counts = scope["counts"]
    label = ", ".join(
        [*(scope["objectives"] or []), *(scope["claims"] or [])]
    ) or "all objectives"
    reasons = [
        (counts["unresolved"], "still pending"),
        (counts["incomplete_evidence"], "missing an evidence file"),
        (counts["missing_planned_outputs"], "planned output(s) not produced"),
        (counts["without_machine_readable_verdict"], "without a machine-readable verdict"),
    ]
    failing = [(count, text) for count, text in reasons if count]
    if not failing:
        print(f"Strict traceability passed for {label}: {counts['claims']} claim(s) checked.")
        return 0
    print(f"STRICT TRACEABILITY FAILED for {label}:", file=sys.stderr)
    for count, text in failing:
        print(f"  {count} claim(s) {text}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
