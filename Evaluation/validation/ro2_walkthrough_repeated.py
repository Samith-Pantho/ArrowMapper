#!/usr/bin/env python3
"""Run the registered RO2 task through the deployed guided editor."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

EVALUATION_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EVALUATION_ROOT.parent
PACKAGE_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common import sharding
from validation.common.evidence import write_csv_evidence
from validation.common.ro1 import build_registered_cases, load_population, registered_seed_book
from validation.common.ro1_api import Ro1ApiClient
from validation.common.ro2 import licensed_properties_with_template
from validation.ro2_selection_correctness import batches, should_report_progress
from validation.seed_test_data import load_fixture_config


STUDY = "ro2_walkthrough_repeated"
OUTPUT = PACKAGE_ROOT / "outputs" / "ro2" / "walkthrough_runs.csv"
FIELDS = [
    "case_id", "seed", "class_uri", "class_label", "target_type", "target_uri",
    "target_label", "guided_decision_set_size", "control", "pass", "error",
    "clicks", "keystrokes", "selections", "interactions", "http_requests",
    "api_requests", "failed_requests", "class_mapping_latency_ms",
    "latency_exceeds_1350_ms", "task_elapsed_ms", "field_keystrokes_json",
    "class_keystrokes", "finalize_keystrokes", "request_trace_json",
]


def _account() -> dict[str, str]:
    fixture = load_fixture_config()
    return next(
        account
        for company in fixture["companies"]
        for account in company["accounts"]
        if company["company_name"] == "Company A" and account["role"] == "user"
    )


def _install_seed(
    client: Ro1ApiClient, seed: int, *, max_batches: int | None = None
) -> None:
    artifacts = sorted(
        (PACKAGE_ROOT / "outputs" / "ro2" / "artifacts").glob(
            f"template-{seed}-batch-*.ttl"
        )
    )
    if not artifacts:
        raise FileNotFoundError(
            f"No template artifacts for seed {seed}; run ro2_selection_correctness.py first"
        )
    if max_batches is not None:
        artifacts = artifacts[:max_batches]
    for index, artifact in enumerate(artifacts, 1):
        print(
            f"RO2 walkthrough template load: seed {seed}, batch {index}/{len(artifacts)}",
            flush=True,
        )
        client.load_file(
            artifact,
            named_graph=f"urn:arrowmapper:validation:ro2:walkthrough:{index:03d}",
            source="RO2 real guided-editor walkthrough",
        )


def _request_recorder(page):
    starts: dict[int, float] = {}
    active: list[dict] | None = None

    def on_request(request):
        nonlocal active
        starts[id(request)] = time.perf_counter()
        if active is not None:
            active.append(
                {
                    "method": request.method,
                    "url": request.url,
                    "resource_type": request.resource_type,
                    "status": None,
                    "latency_ms": None,
                    "failure": None,
                }
            )

    def finish(request, status=None, failure=None):
        nonlocal active
        started = starts.pop(id(request), None)
        if active is None:
            return
        for item in reversed(active):
            if item["url"] == request.url and item["status"] is None and item["failure"] is None:
                item["status"] = status
                item["failure"] = failure
                item["latency_ms"] = (
                    round((time.perf_counter() - started) * 1000.0, 3)
                    if started is not None
                    else None
                )
                break

    page.on("request", on_request)
    page.on("response", lambda response: finish(response.request, response.status))
    page.on("requestfailed", lambda request: finish(request, failure=request.failure))

    def start() -> list[dict]:
        nonlocal active
        active = []
        return active

    def stop() -> None:
        nonlocal active
        active = None

    return start, stop


def _class_latency(trace: list[dict], class_uri: str) -> float | None:
    matches = []
    for item in trace:
        parsed = urlparse(item["url"])
        if not parsed.path.endswith("/ontology/class-mappings"):
            continue
        requested = parse_qs(parsed.query).get("class_uri", [])
        if class_uri in requested and item["latency_ms"] is not None:
            matches.append(float(item["latency_ms"]))
    return max(matches) if matches else None


def _login_and_create_document(page, frontend_url: str) -> None:
    account = _account()
    page.goto(f"{frontend_url}/login", wait_until="networkidle")
    page.get_by_label("Email Address").first.fill(account["email"])
    page.get_by_label("Password").first.fill(account["password"])
    page.get_by_role("button", name="Sign In").click()
    page.wait_for_url(lambda url: "/login" not in url, timeout=30000)
    page.get_by_role("button", name="New Document").click()
    page.get_by_label("Document Title").fill(f"RO2 walkthrough {int(time.time())}")
    page.get_by_role("button", name="Create", exact=True).click()
    page.wait_for_url(lambda url: "/documents/" in url, timeout=30000)
    page.get_by_role("combobox", name="PCA RDL Class").wait_for(timeout=30000)


def _run_case(page, case, target, decision_size: int, control: str, start_capture, stop_capture):
    trace = start_capture()
    started = time.perf_counter()
    internal_name = f"Internal {case.case_id}"
    internal_uri = f"urn:arrowmapper:validation:ro2:{case.case_id}"
    third_value = "unit" if target[0] == "quality" else "result"
    clicks = 0
    selections = 0
    error = ""
    passed = False
    try:
        dropdown = page.get_by_role("combobox", name="PCA RDL Class")
        dropdown.click()
        clicks += 1
        dropdown.fill(case.class_label)
        with page.expect_response(
            lambda response: "/api/v1/ontology/class-mappings" in response.url,
            timeout=30000,
        ):
            page.get_by_role("option", name=case.class_label, exact=True).first.click()
        clicks += 1
        selections += 1

        label = target[2]
        if target[0] == "activity":
            page.get_by_text("Activity Properties", exact=True).click()
        cell = page.get_by_text(label, exact=True).last
        cell.wait_for(timeout=30000)
        row = cell.locator("xpath=ancestor::tr")
        row.locator('input[type="checkbox"]').click()
        clicks += 1
        selections += 1
        text_inputs = row.locator('input[type="text"]')
        values = [internal_name, internal_uri, third_value]
        for index, value in enumerate(values):
            text_inputs.nth(index).click()
            text_inputs.nth(index).fill(value)
            clicks += 1
        text_inputs.nth(len(values) - 1).press("Tab")
        passed = True
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    finally:
        page.wait_for_timeout(50)
        stop_capture()

    latency = _class_latency(trace, case.class_uri)
    field_lengths = [len(internal_name), len(internal_uri), len(third_value)]
    class_keystrokes = len(case.class_label)
    finalize_keystrokes = 1
    keystrokes = class_keystrokes + sum(field_lengths) + finalize_keystrokes
    api_requests = [item for item in trace if "/api/" in item["url"]]
    failed = [item for item in trace if item["failure"] or (item["status"] or 0) >= 400]
    return {
        "case_id": case.case_id,
        "seed": case.seed,
        "class_uri": case.class_uri,
        "class_label": case.class_label,
        "target_type": target[0],
        "target_uri": target[1],
        "target_label": target[2],
        "guided_decision_set_size": decision_size,
        "control": control,
        "pass": str(passed).lower(),
        "error": error,
        "clicks": clicks,
        "keystrokes": keystrokes,
        "selections": selections,
        "interactions": clicks + keystrokes,
        "http_requests": len(trace),
        "api_requests": len(api_requests),
        "failed_requests": len(failed),
        "class_mapping_latency_ms": "" if latency is None else latency,
        "latency_exceeds_1350_ms": str(latency is not None and latency > 1350.0).lower(),
        "task_elapsed_ms": round((time.perf_counter() - started) * 1000.0, 3),
        "field_keystrokes_json": json.dumps(field_lengths, separators=(",", ":")),
        "class_keystrokes": class_keystrokes,
        "finalize_keystrokes": finalize_keystrokes,
        "request_trace_json": json.dumps(trace, separators=(",", ":")),
    }


def execute(
    *, class_limit: int | None = None, seed_limit: int | None = None, seed_indexes: str | None = None,
    shard_out: str | None = None, merge_from: str | None = None,
) -> list[dict]:
    if merge_from:
        registered = registered_seed_book(PACKAGE_ROOT).for_group("ro2")
        shards = sharding.read_shards(merge_from, STUDY)
        sharding.merged_seeds(shards)
        merged = sharding.order_by_seed([row for shard in shards for row in shard["data"]["rows"]], registered)
        write_csv_evidence(OUTPUT, FIELDS, merged)
        return merged
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("Playwright is required for the RO2 walkthrough") from exc
    population, oracle = load_population(REPO_ROOT)
    population.assert_registered_counts()
    all_seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro2")
    pool = all_seeds[:seed_limit] if seed_limit is not None else all_seeds
    seeds = [seed for _, seed in sharding.select(all_seeds, seed_indexes) if seed in pool]
    classes = population.equipment_classes[:class_limit] if class_limit is not None else population.equipment_classes
    all_cases = build_registered_cases(population, all_seeds)
    by_seed = {seed: [case for case in all_cases if case.seed == seed] for seed in all_seeds}
    client = Ro1ApiClient.from_environment()
    client.login_fixture_admin()
    frontend_url = os.environ.get("ARROWMAPPER_VALIDATION_FRONTEND_URL", "http://localhost:5100").rstrip("/")
    batch_size = int(os.environ.get("ARROWMAPPER_RO2_TEMPLATE_BATCH_SIZE", "20"))
    total = len(classes) * len(seeds)
    rows: list[dict] = []
    limited_batches = (
        (len(classes) + batch_size - 1) // batch_size
        if class_limit is not None
        else None
    )
    # The dropdown obtains and caches its mapped-class population on mount, so
    # the first seed must exist before the browser opens the document editor.
    _install_seed(client, seeds[0], max_batches=limited_batches)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        _login_and_create_document(page, frontend_url)
        start_capture, stop_capture = _request_recorder(page)
        for seed_index, seed in enumerate(seeds):
            if seed_index:
                _install_seed(client, seed, max_batches=limited_batches)
            template = {case.class_uri: case for case in by_seed[seed]}
            planned = []
            for term in classes:
                qualities, activities = licensed_properties_with_template(
                    oracle, population, term.uri, template
                )
                case = template[term.uri]
                if qualities:
                    chosen = sorted(qualities)[0]
                    label = next((item.label for item in population.qualities if item.uri == chosen), chosen)
                    target = ("quality", chosen, label)
                else:
                    chosen = sorted(activities)[0]
                    label = next((item.label for item in population.activities if item.uri == chosen), chosen)
                    target = ("activity", chosen, label)
                planned.append((term, case, target, len(qualities) + len(activities)))
            sizes = [item[3] for item in planned]
            smallest, largest = min(sizes), max(sizes)
            for term, case, target, size in planned:
                tags = []
                if term.uri == classes[0].uri:
                    tags.append("stable_repeat")
                if size == smallest:
                    tags.append("small_decision_set")
                if size == largest:
                    tags.append("large_decision_set")
                rows.append(_run_case(page, case, target, size, ";".join(tags), start_capture, stop_capture))
                if should_report_progress(len(rows), total):
                    print(f"RO2 guided walkthrough: {len(rows)}/{total}", flush=True)
        browser.close()
    if shard_out:
        sharding.write_shard(shard_out, STUDY, {"rows": rows}, seeds=seeds)
        print(f"RO2 walkthrough shard written: {len(seeds)} seed(s), {len(rows)} runs to {shard_out}")
        return rows
    write_csv_evidence(OUTPUT, FIELDS, rows)
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--class-limit", type=int)
    parser.add_argument("--seed-limit", type=int)
    sharding.add_arguments(parser)
    args = parser.parse_args()
    rows = execute(
        class_limit=args.class_limit, seed_limit=args.seed_limit, seed_indexes=args.seed_indexes,
        shard_out=args.shard_out, merge_from=args.merge_from,
    )
    failures = sum(row["pass"] != "true" for row in rows)
    print(f"RO2 walkthrough: {len(rows)} runs, {failures} failures")
    # A shard only collects; its failing runs are reported when the shards are merged.
    return 0 if args.shard_out else (1 if failures else 0)


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    raise SystemExit(run_logged("ro2_walkthrough_repeated", main))
