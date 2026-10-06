#!/usr/bin/env python3
"""Generate and download registered RO1 cases through the existing HTTP API."""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
from pathlib import Path
from typing import Any

EVALUATION_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EVALUATION_ROOT.parent
PACKAGE_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.run_log import event, track
from validation.common.evidence import write_evidence
from validation.common.ro1 import (
    Ro1Error,
    TemplateCase,
    build_registered_cases,
    evaluate_generated_graph,
    load_population,
    parse_turtle,
    registered_seed_book,
    save_case_manifest,
)
from validation.common.ro1_api import Ro1ApiClient, write_download
from validation.seed_test_data import load_fixture_config


OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro1"
ARTIFACT_ROOT = OUTPUT_ROOT / "artifacts" / "generated"
CASE_MANIFEST = OUTPUT_ROOT / "case_manifest.json"


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def run_boundary_controls(client: Ro1ApiClient, population, cases) -> dict[str, Any]:
    """Record registered API boundaries separately from the positive-case denominator."""
    boundary_root = OUTPUT_ROOT / "artifacts" / "boundary"
    before = client.list_files(limit=1)
    empty = client.observe_generate(name="validation-ro1-empty-selection", mapped_classes=[])
    after = client.list_files(limit=1)
    empty_selection = {
        **empty,
        "rows_before": before.get("total"),
        "rows_after": after.get("total"),
        "pass": (
            empty["status_code"] == 400
            and before.get("total") == after.get("total")
        ),
        "verdict_role": "boundary control; excluded from positive fidelity denominators",
    }

    template = cases[0]
    no_fillers = TemplateCase(
        case_id="boundary-no-fillers",
        seed=template.seed,
        class_uri=template.class_uri,
        class_label=template.class_label,
        qualities=(),
        activities=(),
    )
    no_filler_result = client.generate(
        name="validation-ro1-no-fillers", mapped_classes=[no_fillers.as_api_mapping()]
    )
    no_filler_content, _ = client.download(str(no_filler_result["file_id"]))
    no_filler_path = write_download(boundary_root / "no_fillers.ttl", no_filler_content)
    no_filler_graph = parse_turtle(no_filler_content)
    no_filler_control = {
        "status_code": 200,
        "file_id": str(no_filler_result["file_id"]),
        "artifact": str(no_filler_path.relative_to(REPO_ROOT)).replace(os.sep, "/"),
        "sha256": sha256_bytes(no_filler_content),
        "triple_count": len(no_filler_graph),
        "pass": len(no_filler_graph) == 0,
        "verdict_role": "boundary diagnostic; excluded from positive fidelity denominators",
    }

    duplicate = TemplateCase(
        case_id="boundary-duplicate-filler",
        seed=template.seed,
        class_uri=template.class_uri,
        class_label=template.class_label,
        qualities=(template.qualities[0], template.qualities[0]),
        activities=(),
    )
    duplicate_result = client.generate(
        name="validation-ro1-duplicate-filler", mapped_classes=[duplicate.as_api_mapping()]
    )
    duplicate_content, _ = client.download(str(duplicate_result["file_id"]))
    duplicate_path = write_download(boundary_root / "duplicate_filler.ttl", duplicate_content)
    duplicate_graph = parse_turtle(duplicate_content)
    from rdflib.namespace import OWL, RDF

    # The logical filler count is read from the returned graph rather than
    # asserted: the point of the control is to show that two identical
    # selections collapse to one distinct (property, filler) pair even though
    # the serialisation repeats the restriction node.
    duplicate_pairs = {
        (str(prop), str(filler))
        for node in duplicate_graph.subjects(RDF.type, OWL.Restriction)
        for prop in duplicate_graph.objects(node, OWL.onProperty)
        for filler in duplicate_graph.objects(node, OWL.someValuesFrom)
    }
    duplicate_control = {
        "status_code": 200,
        "file_id": str(duplicate_result["file_id"]),
        "artifact": str(duplicate_path.relative_to(REPO_ROOT)).replace(os.sep, "/"),
        "sha256": sha256_bytes(duplicate_content),
        "restriction_node_count": len(set(duplicate_graph.subjects(RDF.type, OWL.Restriction))),
        "logical_filler_count": len(duplicate_pairs),
        "logical_fillers": sorted(duplicate_pairs),
        "pass": len(duplicate_pairs) == 1,
        "verdict_role": "API robustness diagnostic; the React builder uses set-valued selections",
    }

    category_controls = []
    for seed_index, seed in enumerate(sorted({case.seed for case in cases}), 1):
        base = next(case for case in cases if case.seed == seed)
        controls = (
            TemplateCase(
                case_id=f"boundary-s{seed_index:02d}-quality-only",
                seed=seed,
                class_uri=base.class_uri,
                class_label=base.class_label,
                qualities=(base.qualities[0],),
                activities=(),
            ),
            TemplateCase(
                case_id=f"boundary-s{seed_index:02d}-activity-only",
                seed=seed,
                class_uri=base.class_uri,
                class_label=base.class_label,
                qualities=(),
                activities=(base.activities[0],),
            ),
        )
        for control in controls:
            generated = client.generate(
                name=f"validation-ro1-{control.case_id}",
                mapped_classes=[control.as_api_mapping()],
            )
            content, _ = client.download(str(generated["file_id"]))
            artifact = write_download(boundary_root / f"{control.case_id}.ttl", content)
            graph_result = evaluate_generated_graph(control, parse_turtle(content), population)
            category_controls.append(
                {
                    "case_id": control.case_id,
                    "file_id": str(generated["file_id"]),
                    "artifact": str(artifact.relative_to(REPO_ROOT)).replace(os.sep, "/"),
                    "graph": graph_result,
                    "pass": graph_result["pass"],
                }
            )

    unicode_terms = [
        {"uri": term.uri, "label": term.label}
        for term in (
            *population.equipment_classes,
            *population.qualities,
            *population.activities,
        )
        if any(ord(character) > 127 for character in term.label)
    ]
    return {
        "empty_class_selection": empty_selection,
        "class_with_no_fillers": no_filler_control,
        "duplicate_filler_payload": duplicate_control,
        "single_category_controls": category_controls,
        "unicode_source_labels": unicode_terms,
        "single_category_pass_count": sum(item["pass"] for item in category_controls),
        "single_category_control_count": len(category_controls),
    }


def run_disk_download_agreement(observations, *, sample_size: int = 30) -> dict[str, Any]:
    """Compare what the server stored on disk with what the API returned.

    ``/ontology/download`` streams the file the generator wrote, so the two
    should be byte-identical. Reading the container copy is the only way to
    show that from outside the application, and it needs a Docker CLI that can
    reach the validation backend. When that is unavailable the check reports
    ``incomplete``; it is never silently treated as a pass.
    """
    import shutil
    import subprocess

    container = os.environ.get(
        "ARROWMAPPER_VALIDATION_BACKEND_CONTAINER", "arrow_mapper_validation_test_backend"
    )
    storage_dir = os.environ.get(
        "ARROWMAPPER_VALIDATION_ONTOLOGY_DIR", "/app/storage/ontology_files"
    )
    docker = shutil.which("docker")
    candidates = [
        item for item in observations if item.get("file_name") and item.get("sha256")
    ]
    if docker is None:
        return {
            "status": "incomplete",
            "reason": "docker CLI is not available to read the backend storage volume",
            "comparisons": [],
        }
    if not candidates:
        return {"status": "incomplete", "reason": "no downloaded artefact to compare", "comparisons": []}

    # A deterministic evenly spaced sample: the check is a cross-boundary
    # agreement control, not a per-case metric, and hashing 2,340 files through
    # docker exec would dominate the run time.
    step = max(1, len(candidates) // sample_size)
    sample = candidates[::step][:sample_size]
    comparisons: list[dict[str, Any]] = []
    for item in sample:
        remote = f"{storage_dir.rstrip('/')}/{item['file_name']}"
        try:
            completed = subprocess.run(
                [docker, "exec", container, "sha256sum", remote],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
        except (OSError, subprocess.SubprocessError) as error:
            return {
                "status": "incomplete",
                "reason": f"docker exec failed: {type(error).__name__}: {error}",
                "comparisons": comparisons,
            }
        if completed.returncode != 0:
            return {
                "status": "incomplete",
                "reason": f"sha256sum in {container} exited {completed.returncode}: "
                f"{(completed.stderr or completed.stdout).strip()[:300]}",
                "comparisons": comparisons,
            }
        disk_hash = completed.stdout.split()[0] if completed.stdout.split() else ""
        comparisons.append(
            {
                "case_id": item["case_id"],
                "file_name": item["file_name"],
                "download_sha256": item["sha256"],
                "disk_sha256": disk_hash,
                "agree": disk_hash == item["sha256"],
            }
        )
    agreeing = sum(1 for item in comparisons if item["agree"])
    return {
        "status": "complete" if comparisons and agreeing == len(comparisons) else "failed",
        "sampled": len(comparisons),
        "agreeing": agreeing,
        "container": container,
        "storage_dir": storage_dir,
        "comparisons": comparisons,
    }


def run_browser_smoke(cases, *, frontend_url: str) -> dict[str, Any]:
    """Exercise one existing browser workflow per registered seed.

    The full runner enables this after verifying Playwright and Chromium.
    Direct development runs may leave it disabled; absence is recorded as
    incomplete evidence rather than a pass.
    """
    if os.environ.get("ARROWMAPPER_RO1_BROWSER") != "1":
        return {"status": "not_run", "reason": "ARROWMAPPER_RO1_BROWSER is not 1", "runs": []}
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        return {"status": "incomplete", "reason": f"Playwright unavailable: {exc}", "runs": []}

    fixture = load_fixture_config()
    account = next(
        item
        for company in fixture["companies"]
        for item in company["accounts"]
        if company["company_name"] == "Company A" and item["role"] == "admin"
    )
    selected = []
    seen_seeds = set()
    for case in cases:
        if case.seed not in seen_seeds:
            selected.append(case)
            seen_seeds.add(case.seed)

    runs: list[dict[str, Any]] = []
    screenshot_dir = OUTPUT_ROOT / "artifacts" / "browser"
    screenshot_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        for case in selected:
            page = browser.new_page(accept_downloads=True)
            record: dict[str, Any] = {"case_id": case.case_id, "seed": case.seed, "pass": False}
            try:
                page.goto(f"{frontend_url.rstrip('/')}/login", wait_until="networkidle")
                page.get_by_label("Email Address").first.fill(account["email"])
                page.get_by_label("Password").first.fill(account["password"])
                page.get_by_role("button", name="Sign In").click()
                page.wait_for_url(lambda url: "/login" not in url, timeout=30000)
                page.goto(
                    f"{frontend_url.rstrip('/')}/admin/ontology-builder", wait_until="networkidle"
                )
                page.get_by_placeholder("Search classes...").fill(case.class_label)
                page.get_by_text(case.class_label, exact=True).first.click()
                page.get_by_text(case.qualities[0].label, exact=True).last.click()
                page.get_by_text("Activities", exact=True).click()
                page.get_by_text(case.activities[0].label, exact=True).last.click()
                page.get_by_role("button", name="Save to Mapping").click()
                page.get_by_role("button", name="Generate Ontology").click()
                ontology_name = f"validation-browser-{case.case_id}"
                page.get_by_label("Ontology Name").fill(ontology_name)
                page.get_by_role("button", name="Process", exact=True).click()
                page.get_by_text("File saved as", exact=False).wait_for(timeout=30000)
                screenshot = screenshot_dir / f"{case.case_id}.png"
                page.screenshot(path=str(screenshot), full_page=True)
                record.update(
                    {"pass": True, "screenshot": str(screenshot.relative_to(REPO_ROOT))}
                )
            except Exception as exc:  # Playwright errors are evidence, not hidden.
                record["error"] = f"{type(exc).__name__}: {exc}"
            finally:
                page.close()
            runs.append(record)
        browser.close()
    return {
        "status": "complete" if runs and all(item["pass"] for item in runs) else "failed",
        "runs": runs,
    }


def execute(limit: int | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    population, _ = load_population(REPO_ROOT)
    population.assert_registered_counts()
    seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
    all_cases = build_registered_cases(population, seeds)
    save_case_manifest(CASE_MANIFEST, all_cases)
    cases = all_cases[:limit] if limit is not None else all_cases

    client = Ro1ApiClient.from_environment()
    actor = client.login_fixture_admin()
    observations: list[dict[str, Any]] = []
    generated_ids: set[str] = set()
    quality_coverage: set[str] = set()
    activity_coverage: set[str] = set()

    for index, case in enumerate(track(cases, "generation and download cases"), 1):
        record: dict[str, Any] = {
            "case_id": case.case_id,
            "seed": case.seed,
            "class_uri": case.class_uri,
            "pass": False,
        }
        try:
            result = client.generate(
                name=f"validation-ro1-{case.case_id}", mapped_classes=[case.as_api_mapping()]
            )
            file_id = str(result["file_id"])
            content, headers = client.download(file_id)
            artifact_path = write_download(ARTIFACT_ROOT / f"{case.case_id}.ttl", content)
            graph_result = evaluate_generated_graph(case, parse_turtle(content), population)
            record.update(
                {
                    "file_id": file_id,
                    "file_name": result.get("file_name"),
                    "content_type": headers.get("content-type"),
                    "sha256": sha256_bytes(content),
                    "artifact": str(artifact_path.relative_to(REPO_ROOT)).replace(os.sep, "/"),
                    "graph": graph_result,
                    "pass": graph_result["pass"],
                }
            )
            generated_ids.add(file_id)
            quality_coverage.update(term.uri for term in case.qualities)
            activity_coverage.update(term.uri for term in case.activities)
        except Exception as exc:
            record["error"] = f"{type(exc).__name__}: {exc}"
        observations.append(record)

    # Everything below this point is a separate study that reuses the same
    # session. None of it may discard the case observations already collected,
    # so each stage is guarded and records its own status instead of raising
    # out of execute().
    try:
        boundary_controls = run_boundary_controls(client, population, all_cases)
        boundary_controls["status"] = "complete"
    except Exception as exc:
        boundary_controls = {
            "status": "incomplete",
            "error": f"{type(exc).__name__}: {exc}",
            "empty_class_selection": {"pass": False},
            "single_category_pass_count": 0,
            "single_category_control_count": 0,
        }

    try:
        listed = client.list_files(limit=max(10000, len(generated_ids) + 50))
        listed_ids = {str(item["file_id"]) for item in listed.get("files", [])}
        missing_metadata = sorted(generated_ids - listed_ids)
        metadata_status = "complete"
    except Exception as exc:
        missing_metadata = []
        metadata_status = "incomplete"
        print(f"RO1 metadata listing unavailable: {type(exc).__name__}: {exc}", file=sys.stderr)

    try:
        disk_agreement = run_disk_download_agreement(observations)
    except Exception as exc:
        disk_agreement = {
            "status": "incomplete",
            "reason": f"{type(exc).__name__}: {exc}",
            "comparisons": [],
        }

    try:
        browser = run_browser_smoke(
            cases,
            frontend_url=os.environ.get(
                "ARROWMAPPER_VALIDATION_FRONTEND_URL", "http://localhost:5100"
            ),
        )
    except Exception as exc:
        browser = {
            "status": "incomplete",
            "reason": f"{type(exc).__name__}: {exc}",
            "runs": [],
        }

    completed_full_population = len(cases) == len(all_cases)
    passed = sum(1 for item in observations if item["pass"])
    metrics = {
        "registered_case_count": len(all_cases),
        "executed_case_count": len(cases),
        "passed_case_count": passed,
        "case_pass_rate": passed / len(cases) if cases else 0.0,
        "equipment_classes_registered": len(population.equipment_classes),
        "equipment_classes_observed": len({item["class_uri"] for item in observations}),
        "quality_coverage": len(quality_coverage),
        "quality_population": len(population.qualities),
        "activity_coverage": len(activity_coverage),
        "activity_population": len(population.activities),
        "metadata_listing_status": metadata_status,
        "metadata_rows_missing": len(missing_metadata),
        "disk_download_agreement_status": disk_agreement["status"],
        "disk_download_sampled": disk_agreement.get("sampled", 0),
        "disk_download_agreeing": disk_agreement.get("agreeing", 0),
        "boundary_control_status": boundary_controls.get("status", "incomplete"),
        "browser_status": browser["status"],
        "empty_selection_rejected_without_row": boundary_controls["empty_class_selection"]["pass"],
        "single_category_control_count": boundary_controls["single_category_control_count"],
        "single_category_pass_count": boundary_controls["single_category_pass_count"],
        "api_login_count": client.login_count,
        "api_token_refresh_count": client.token_refresh_count,
        "api_reauthentication_count": client.reauthentication_count,
        "api_failed_token_refresh_count": client.failed_token_refresh_count,
        "api_unexpected_401_count": client.unexpected_401_count,
    }

    # A failure that was actually observed outranks an incomplete run. Running
    # with --limit shortens the evidence; it must never turn a real failure
    # into "pending".
    observed_failure = (
        passed != len(cases)
        or bool(missing_metadata)
        or browser["status"] == "failed"
        or disk_agreement["status"] == "failed"
        or (
            boundary_controls.get("status") == "complete"
            and (
                not boundary_controls["empty_class_selection"]["pass"]
                or boundary_controls["single_category_pass_count"]
                != boundary_controls["single_category_control_count"]
            )
        )
    )
    core_pass = (
        completed_full_population
        and passed == len(cases)
        and metadata_status == "complete"
        and not missing_metadata
        and len(quality_coverage) == len(population.qualities)
        and len(activity_coverage) == len(population.activities)
        and boundary_controls.get("status") == "complete"
        and boundary_controls["empty_class_selection"]["pass"]
        and boundary_controls["single_category_pass_count"]
        == boundary_controls["single_category_control_count"]
        and disk_agreement["status"] == "complete"
    )
    verdict = (
        "not_supported"
        if observed_failure
        else "supported"
        if core_pass and browser["status"] == "complete"
        else "partially_supported"
        if core_pass
        else "pending"
    )
    builder_payload = {
        "actor": actor,
        "browser": browser,
        "boundary_controls": boundary_controls,
        "disk_download_agreement": disk_agreement,
        "metadata_listing_status": metadata_status,
        "missing_metadata_file_ids": missing_metadata,
        "cases": observations,
    }
    selection_payload = {
        "cases": [item["graph"] for item in observations if "graph" in item],
        "coverage": {
            "qualities": sorted(quality_coverage),
            "activities": sorted(activity_coverage),
        },
    }
    write_evidence(
        OUTPUT_ROOT / "builder_workflow.json",
        study_id="E-RO1",
        observations=builder_payload,
        metrics=metrics,
        verdict_value=verdict,
        seeds=seeds,
        limitations=[
            "Synthetic administrator selections do not establish domain-expert agreement.",
            "Browser evidence is incomplete unless ARROWMAPPER_RO1_BROWSER=1 and Playwright is available.",
            "Disk/download agreement is checked on an evenly spaced sample of generated files and requires a Docker CLI that can reach the validation backend container; it is reported incomplete rather than passed when that is unavailable.",
            "A --limit run reports 'pending' only when nothing failed; an observed failure is reported as not_supported regardless of how much of the population ran.",
        ],
    )
    write_evidence(
        OUTPUT_ROOT / "selection_fidelity.json",
        study_id="E-RO1",
        observations=selection_payload,
        metrics=metrics,
        verdict_value=verdict,
        seeds=seeds,
        limitations=["The registered selections are synthetic."],
    )
    return metrics, {"verdict": verdict, "browser": browser["status"]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None, help="Development-only prefix of cases")
    args = parser.parse_args()
    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be positive")
    metrics, result = execute(args.limit)
    print(f"RO1 builder workflow verdict: {result['verdict']} ({metrics['passed_case_count']}/{metrics['executed_case_count']})")
    return 0 if result["verdict"] in {"supported", "partially_supported", "pending"} else 1


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    try:
        raise SystemExit(run_logged("ro1_builder_workflow", main))
    except Ro1Error as error:
        print(f"RO1 builder workflow failed: {error}", file=sys.stderr)
        raise SystemExit(2)
