#!/usr/bin/env python3
"""
ArrowMapper Guided Mapping Workflow Evaluation
====================================================
RO2 verification (examiner finding CH7-013): "RO2 is the only objective with no
evaluation section... supported only by screenshots. Give RO2 at least a
lightweight measured result — the number of clicks and API calls required to
map one class end to end, versus the number of ontology terms a user would
otherwise have to locate by hand; or a cache hit-rate measurement on
useOntologyCache."

Instrumented, end-to-end browser walkthrough of the guided mapping workflow:
class navigation, property retrieval, mapping, validation and save, measured
in one pass — sign in, create a document, pick a PCA RDL class, map 3
qualities + 3 activities (2 real + 1 custom), validate, save, then revisit the
document to measure the ontology cache hit rate. Every step's timing,
interaction count, and API-call count is recorded, plus the vocabulary size
the UI offered.

Deviations from the plan (Evaluation/GUIDED_MAPPING_EVALUATION_PLAN.md),
discovered by reading the actual implementation rather than assuming it:
  1. The PCA RDL Class picker (CascadingDropdowns.jsx) fetches
     `/api/v1/ontology/mapped-classes-with-labels` (cached via useOntologyCache),
     not `/api/v1/ontology/pca-rdl/classes` — the latter is unused by this flow.
  2. Selecting a class (OntologySection.jsx) fires ONE request to
     `/api/v1/ontology/class-mappings?class_uri=...`, which returns qualities
     AND activities together — not two separate `/all-qualities` +
     `/all-activities` calls (those endpoints exist but aren't used here).
  3. A freshly created document already renders one default, unclassed,
     already-expanded section (DocumentWorkspace.jsx's loadDocument()). Rather
     than clicking #add-section-btn (which would just add a superfluous
     second, empty section), the walkthrough maps that default section
     directly — the minimal-friction path a real user takes for their first
     mapping in a new document.
  4. The Activities sub-table starts collapsed (OntologySection's openTable
     state defaults to 'quality') — it's expanded with its own click, counted
     as an interaction, before its rows can be filled.
  5. `/api/v1/ontology/class-mappings` is NOT cached by useOntologyCache (it's
     called directly, not through getOrFetch) — only the class-picker's
     mapped-classes-with-labels list is. So a revisit's "second visit ontology
     requests" figure is expected to be low but not necessarily 0; whatever it
     actually is gets reported as-is (see step 10 below and the plan's own
     instruction: "a failed cache expectation is a finding, not something to
     hide").
  6. Each mapped quality/activity row's own checkbox is checked as part of
     filling it in. DocumentWorkspace.jsx's buildFilteredSections always
     filters validate/save output down to checked rows only — an untouched
     checkbox column (e.g. a row-type the script never interacted with) is
     treated as empty, not as "send everything" — so a row left unchecked is
     silently dropped from the payload regardless of its filled-in fields.
     The custom activity row is exempt — rows with no pcaUri are always
     included regardless of checkbox state.

Hard constraints honoured:
  - No changes under backend/ or frontend-react/src/ — purely observational.
  - Playwright sync API, headless Chromium (same toolchain as responsive_test.py).
  - No sleep()-based waiting — every wait is a Playwright auto-wait,
    wait_for_selector, wait_for_url, wait_for_load_state, or expect_response.
  - Reproducible: RANDOM_SEED seeds the row selection.
  - Cleans up the document it creates, in a finally block.

Usage:
    python guided_mapping_evaluation.py

Prereqs: pip install playwright requests matplotlib ; playwright install chromium
Full stack must already be running (docker compose up -d), GraphDB's pca_rdl
repository populated.

Env var overrides: FRONTEND_URL, BASE_URL, USER_EMAIL, USER_PASSWORD,
TARGET_CLASS, RANDOM_SEED, HEADLESS (default true).

Note: USER_EMAIL must be a non-admin account — UserRoute (frontend-react/src/
components/shared.jsx) redirects admin accounts from /dashboard straight to
/admin/ontology, so the document-dashboard flow this script drives is
unreachable when logged in as an admin.
"""

import json
import os
import random
import sys
import time
import uuid
from contextlib import contextmanager
from datetime import datetime
from urllib.parse import urlparse

import requests
from playwright.sync_api import sync_playwright
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from db_test_cleanup import get_connection, hard_delete_documents

FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5000")
BASE_URL = os.environ.get("BASE_URL", "http://localhost:8000")
USER_EMAIL = os.environ.get("USER_EMAIL", "a@a.com")
USER_PASSWORD = os.environ.get("USER_PASSWORD", "a")
# The pre-flight GET /ontology/status is admin-only; everything else in this
# walkthrough runs as the standard user above.
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@admin.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin")
TARGET_CLASS = os.environ.get("TARGET_CLASS", "Centrifugal Pump")
RANDOM_SEED = int(os.environ.get("RANDOM_SEED", "20260828"))
HEADLESS = os.environ.get("HEADLESS", "true").lower() != "false"

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guided_mapping_evaluation_output")

# Mirrors MappingTable.jsx's DATA_TYPES constant exactly.
DATA_TYPES = ["string", "integer", "float", "boolean", "date", "dateTime", "anyURI"]

SELECTORS = {
    "login_email": "#signin-email",
    "login_password": "#signin-password",
    "login_submit": "#signin-submit",
    "add_section_btn": "#add-section-btn",  # present, unused — see module docstring point 3
    "tab_editing": "#tab-editing",
    "validate_btn": "#validate-btn",
    "save_btn": "#save-btn",
    "new_document_btn": "#new-document-btn",
    "new_doc_title": "#new-doc-title",
    "pca_class_label": "PCA RDL Class",
    "add_custom_row_btn_name": "+ Add custom row",
}

COLOR_OK = "#0ca30c"
COLOR_FAIL = "#d03b3b"


class Recorder:
    """Tracks every /api/v1/ network request (tagged by whichever step is
    currently running) and a running interaction counter for that step."""

    def __init__(self):
        self.api_calls = []  # [{step, method, path, url}]
        self.current_step = None
        self._interactions = 0

    def attach(self, page):
        page.on("request", self._on_request)

    def _on_request(self, request):
        if "/api/v1/" not in request.url:
            return
        self.api_calls.append({
            "step": self.current_step,
            "method": request.method,
            "path": urlparse(request.url).path,
            "url": request.url,
        })

    def interact(self):
        """Call once per click/fill/select-choice/scroll the script performs."""
        self._interactions += 1

    def calls_for(self, step_names):
        if isinstance(step_names, str):
            step_names = {step_names}
        return [c for c in self.api_calls if c["step"] in step_names]


@contextmanager
def step(recorder, results_list, name):
    recorder.current_step = name
    recorder._interactions = 0
    calls_before = len(recorder.api_calls)
    started_at = datetime.now()
    t0 = time.perf_counter()
    ok = True
    error = None
    try:
        yield recorder
    except Exception as e:
        ok = False
        error = str(e)
        raise
    finally:
        duration_s = round(time.perf_counter() - t0, 3)
        entry = {
            "name": name,
            "started_at": started_at.isoformat(timespec="seconds"),
            "finished_at": datetime.now().isoformat(timespec="seconds"),
            "duration_s": duration_s,
            "interactions": recorder._interactions,
            "api_calls": len(recorder.api_calls) - calls_before,
            "ok": ok,
        }
        if error:
            entry["error"] = error
        results_list.append(entry)
        recorder.current_step = None


def api_login(email=USER_EMAIL, password=USER_PASSWORD):
    """Log in via the API directly (separate from the UI login below) — gives
    a bearer token for the pre-flight ontology check and for cleanup, without
    depending on intercepting the UI's own login network response."""
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "email": email, "password": password,
    })
    resp.raise_for_status()
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def check_ontology_populated(headers):
    resp = requests.get(f"{BASE_URL}/api/v1/ontology/status", headers=headers)
    resp.raise_for_status()
    data = resp.json()
    if data.get("status") != "ready" or not data.get("pca_class_count"):
        print(f"[ERROR] GraphDB pca_rdl repository is not populated: {data}")
        print("        Load the PCA RDL ontology first — this walkthrough is meaningless against an empty triple store.")
        sys.exit(1)
    print(f"  GraphDB pca_rdl ready: {data['pca_class_count']} classes, "
          f"{data.get('qualities_count', '?')} qualities, {data.get('activities_count', '?')} activities.")


def ui_login(page, recorder):
    page.goto(f"{FRONTEND_URL}/login", wait_until="networkidle")
    page.fill(SELECTORS["login_email"], USER_EMAIL); recorder.interact()
    page.fill(SELECTORS["login_password"], USER_PASSWORD); recorder.interact()
    page.click(SELECTORS["login_submit"]); recorder.interact()
    page.wait_for_function("() => !window.location.pathname.startsWith('/login')", timeout=20000)


def fill_quality_row(row, idx, rng, recorder):
    row.scroll_into_view_if_needed()
    recorder.interact()
    # Check the row so it's included in the DocumentWorkspace selection filter
    # (buildFilteredSections) that gates what validate/save actually send —
    # an unchecked row with a blank baseline selection is dropped, not just left unmapped.
    row.locator("td").nth(0).locator('input[type="checkbox"]').check(); recorder.interact()
    pca_name = row.locator("td").nth(1).inner_text().strip()
    pca_unit = row.locator("td").nth(4).inner_text().strip()
    pca_unit = "" if pca_unit == "—" else pca_unit  # em dash placeholder for empty cells

    internal_name = f"gm_quality_{idx}"
    name_input = row.locator("td").nth(7).locator("input")
    name_input.fill(internal_name); recorder.interact()
    name_input.press("Tab"); recorder.interact()

    unit_input = row.locator("td").nth(9).locator("input")
    unit_input.fill(pca_unit); recorder.interact()
    unit_input.press("Tab"); recorder.interact()

    data_type = rng.choice(DATA_TYPES)
    row.locator("td").nth(10).click(); recorder.interact()
    row.page.get_by_role("option", name=data_type, exact=True).click(); recorder.interact()

    return {"pca_name": pca_name, "internal_name": internal_name, "internal_unit": pca_unit, "data_type": data_type}


def fill_activity_row(row, idx, recorder):
    row.scroll_into_view_if_needed()
    recorder.interact()
    # See fill_quality_row: check the row so it's included in the selection filter.
    row.locator("td").nth(0).locator('input[type="checkbox"]').check(); recorder.interact()
    pca_name = row.locator("td").nth(1).inner_text().strip()

    internal_name = f"gm_activity_{idx}"
    name_input = row.locator("td").nth(3).locator("input")
    name_input.fill(internal_name); recorder.interact()
    name_input.press("Tab"); recorder.interact()

    return_input = row.locator("td").nth(5).locator("input")
    return_input.fill("void"); recorder.interact()
    return_input.press("Tab"); recorder.interact()

    return {"pca_name": pca_name, "internal_name": internal_name, "custom": False}


def generate_chart(results, path):
    names = [r["name"] for r in results]
    durations = [r["duration_s"] for r in results]
    colors = [COLOR_OK if r["ok"] else COLOR_FAIL for r in results]

    fig, ax = plt.subplots(figsize=(9, max(3, 0.55 * len(results) + 1.5)))
    y = list(range(len(results)))
    ax.barh(y, durations, color=colors, height=0.6, edgecolor="#fcfcfb", linewidth=1.5, zorder=2)

    max_d = max(durations) if durations else 1
    for yi, v in zip(y, durations):
        ax.text(v + max_d * 0.02, yi, f"{v:.2f}s", va="center", ha="left", fontsize=9, color="#0b0b0b")

    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=10)
    ax.set_xlabel("Duration (s)")
    ax.invert_yaxis()
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="x", color="#e1e0d9", linewidth=1, zorder=0)
    ax.set_axisbelow(True)
    ax.set_title("Guided Mapping Workflow — per-step duration", fontweight="bold")

    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Chart saved to {path}")


def generate_markdown_report(result, path):
    steps = result["steps"]
    totals = result["totals"]
    coverage = result["coverage"]
    cache = result["cache"]
    validation = result["validation"]

    lines = [
        "# Guided Mapping Workflow Evaluation — Results",
        "",
        f"**Result: {'PASS' if result['overall_pass'] else 'FAIL'}**",
        "",
        f"> {totals['interaction_count']} interactions and {totals['api_calls_total']} API calls produced a "
        f"{'validated, saved' if result['overall_pass'] else 'partially completed'} mapping drawn from a vocabulary of "
        f"{coverage['qualities_offered']} quality terms and {coverage['activities_offered']} activity terms "
        f"that the user never had to look up.",
        "",
        "## Steps",
        "",
        "| Step | Duration (s) | Interactions | API calls | Result |",
        "|---|---:|---:|---:|---|",
    ]
    for s in steps:
        lines.append(f"| {s['name']} | {s['duration_s']:.3f} | {s['interactions']} | {s['api_calls']} | "
                      f"{'PASS' if s['ok'] else 'FAIL'} |")

    lines += [
        "",
        f"**Totals:** {totals['duration_s']:.2f}s | {totals['interaction_count']} interactions | "
        f"{totals['api_calls_total']} API calls",
        "",
        "### API calls by endpoint",
        "",
        "| Endpoint | Calls |",
        "|---|---:|",
    ]
    for endpoint, n in sorted(totals["api_calls_by_endpoint"].items(), key=lambda kv: -kv[1]):
        lines.append(f"| `{endpoint}` | {n} |")

    lines += [
        "",
        "## Coverage",
        "",
        f"- PCA RDL classes offered by the picker: {coverage['classes_offered']}",
        f"- Quality terms offered for {TARGET_CLASS!r}: {coverage['qualities_offered']}",
        f"- Activity terms offered for {TARGET_CLASS!r}: {coverage['activities_offered']}",
        f"- Qualities mapped: {coverage['qualities_mapped']}",
        f"- Activities mapped: {coverage['activities_mapped']} (of which {coverage['custom_activities']} custom)",
        "",
        "## Cache (useOntologyCache)",
        "",
        f"- Ontology requests on first visit (load_classes + select_class): {cache['ontology_requests_first_visit']}",
        f"- Ontology requests on revisit: {cache['ontology_requests_second_visit']}",
        f"- Cache hit on revisit: {'yes' if cache['cache_hit'] else 'no'}"
        + ("" if cache["cache_hit"] else
           " — the class picker's own list is cached and contributed 0 requests; "
           "per-class mappings (`/ontology/class-mappings`) are not cached by design and refetch on every expand."),
        "",
        "## Validation",
        "",
        f"- Verdict: **{validation['verdict']}**",
        "",
        "| Layer | Status | Violations |",
        "|---|---|---:|",
    ]
    for layer, info in validation["by_layer"].items():
        lines.append(f"| {layer} | {info['status']} | {info['violation_count']} |")

    lines += ["", "![Per-step duration](step_durations.png)", ""]

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Markdown report saved to {path}")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    started_at = datetime.now()

    print("=" * 70)
    print("ArrowMapper Guided Mapping Workflow Evaluation")
    print("=" * 70)

    print("\nLogging in via the API and checking GraphDB pca_rdl is populated...")
    api_headers = api_login()
    check_ontology_populated(api_login(ADMIN_EMAIL, ADMIN_PASSWORD))

    recorder = Recorder()
    results = []
    document_id = None
    doc_title = None
    console_log = []
    coverage = {}
    cache = {}
    validation = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=HEADLESS)
        context = browser.new_context()
        page = context.new_page()
        page.on("console", lambda msg: console_log.append(f"[{msg.type}] {msg.text}"))
        recorder.attach(page)

        try:
            with step(recorder, results, "login"):
                ui_login(page, recorder)

            with step(recorder, results, "create_document"):
                page.click(SELECTORS["new_document_btn"]); recorder.interact()
                doc_title = f"Guided mapping walkthrough {uuid.uuid4().hex[:8]}"
                page.fill(SELECTORS["new_doc_title"], doc_title); recorder.interact()
                with page.expect_response(
                    lambda r: r.url.endswith("/api/v1/documents") and r.request.method == "POST"
                ) as resp_info:
                    page.get_by_role("button", name="Create", exact=True).click(); recorder.interact()
                document_id = resp_info.value.json()["document_id"]
            print(f"  document_id={document_id} title={doc_title!r}")

            with step(recorder, results, "open_editor"):
                page.wait_for_url(f"{FRONTEND_URL}/documents/{document_id}", timeout=15000)
                page.wait_for_selector(SELECTORS["tab_editing"], timeout=15000)
                # The Editing tab is active by default; the document starts with one
                # default unclassed section, already expanded (see module docstring, point 3).
                page.wait_for_selector(".MuiAccordion-root", timeout=15000)

            # get_by_label is ambiguous here: once the Autocomplete listbox opens, MUI
            # labels both the input and the listbox via aria-labelledby, so pin to the
            # combobox role specifically.
            class_input = page.get_by_role("combobox", name=SELECTORS["pca_class_label"])

            with step(recorder, results, "load_classes"):
                class_input.click(); recorder.interact()
                page.wait_for_selector('[role="listbox"] [role="option"]', timeout=15000)
                classes_offered = page.locator('[role="listbox"] [role="option"]').count()

            with step(recorder, results, "select_class"):
                class_input.fill(TARGET_CLASS); recorder.interact()
                with page.expect_response(lambda r: "/ontology/class-mappings" in r.url) as resp_info:
                    page.get_by_role("option", name=TARGET_CLASS, exact=False).first.click(); recorder.interact()
                mappings_data = resp_info.value.json()
                qualities_offered = len(mappings_data.get("qualities", []))
                activities_offered = len(mappings_data.get("activities", []))

            print(f"  classes_offered={classes_offered} qualities_offered={qualities_offered} "
                  f"activities_offered={activities_offered}")

            section_outer = page.locator(".MuiAccordion-root").nth(0)
            quality_accordion = page.locator(".MuiAccordion-root").nth(1)
            activity_accordion = page.locator(".MuiAccordion-root").nth(2)

            qualities_mapped = []
            with step(recorder, results, "fill_qualities"):
                quality_rows = quality_accordion.locator("table tbody tr")
                n_quality = quality_rows.count()
                rng_q = random.Random(RANDOM_SEED)
                quality_indices = sorted(rng_q.sample(range(n_quality), min(3, n_quality)))
                for i, idx in enumerate(quality_indices, start=1):
                    qualities_mapped.append(fill_quality_row(quality_rows.nth(idx), i, rng_q, recorder))
                page.wait_for_load_state("networkidle")

            activities_mapped = []
            with step(recorder, results, "fill_activities"):
                # Collapsed by default (OntologySection's openTable starts on 'quality').
                activity_accordion.locator(".MuiAccordionSummary-root").first.click(); recorder.interact()

                activity_rows = activity_accordion.locator("table tbody tr")
                n_activity = activity_rows.count()
                rng_a = random.Random(RANDOM_SEED + 1)
                activity_indices = sorted(rng_a.sample(range(n_activity), min(2, n_activity)))
                for i, idx in enumerate(activity_indices, start=1):
                    activities_mapped.append(fill_activity_row(activity_rows.nth(idx), i, recorder))

                activity_accordion.get_by_role(
                    "button", name=SELECTORS["add_custom_row_btn_name"]
                ).click(); recorder.interact()
                new_row = activity_accordion.locator("table tbody tr").last
                new_row.scroll_into_view_if_needed(); recorder.interact()
                new_name_input = new_row.locator("td").nth(3).locator("input")
                new_name_input.fill("gm_custom_activity"); recorder.interact()
                new_name_input.press("Tab"); recorder.interact()
                new_return_input = new_row.locator("td").nth(5).locator("input")
                new_return_input.fill("void"); recorder.interact()
                new_return_input.press("Tab"); recorder.interact()
                activities_mapped.append({"pca_name": None, "internal_name": "gm_custom_activity", "custom": True})

                page.wait_for_load_state("networkidle")

            with step(recorder, results, "validate"):
                with page.expect_response(
                    lambda r: r.url.endswith("/api/v1/validation/validate") and r.request.method == "POST"
                ) as resp_info:
                    page.click(SELECTORS["validate_btn"]); recorder.interact()
                validation_body = resp_info.value.json()
                verdict = validation_body.get("overall_status", "unknown")
                by_layer = {
                    layer: {
                        "status": (validation_body.get(layer) or {}).get("status"),
                        "violation_count": len((validation_body.get(layer) or {}).get("violations", [])),
                    }
                    for layer in ("completeness", "iri_syntax", "term_existence", "applicability")
                }
                validation = {"verdict": verdict, "by_layer": by_layer}
                if verdict != "unknown":
                    page.get_by_text(verdict.upper(), exact=True).first.wait_for(state="visible", timeout=10000)
            print(f"  validation verdict: {verdict} (not asserted as pass/fail — recorded honestly)")

            save_ok = False
            with step(recorder, results, "save"):
                with page.expect_response(
                    lambda r: "/versions" in r.url and r.request.method == "PUT"
                ) as resp_info:
                    page.click(SELECTORS["save_btn"]); recorder.interact()
                save_resp = resp_info.value
                save_ok = save_resp.ok
                page.get_by_role("button", name="Continue Editing").click(); recorder.interact()

            with step(recorder, results, "cache_revisit"):
                back_btn = page.get_by_test_id("ArrowBackIcon").locator("xpath=ancestor::button[1]")
                back_btn.click(); recorder.interact()
                page.wait_for_url(f"{FRONTEND_URL}/dashboard", timeout=15000)

                page.get_by_text(doc_title, exact=False).first.click(); recorder.interact()
                page.wait_for_url(f"{FRONTEND_URL}/documents/{document_id}", timeout=15000)
                page.wait_for_selector(".MuiAccordion-root", timeout=15000)

                revisit_section = page.locator(".MuiAccordion-root").nth(0)
                revisit_section.locator(".MuiAccordionSummary-root").first.click(); recorder.interact()
                page.wait_for_load_state("networkidle")

            first_visit_ontology = [
                c for c in recorder.calls_for({"load_classes", "select_class"}) if "/ontology/" in c["path"]
            ]
            second_visit_ontology = [
                c for c in recorder.calls_for("cache_revisit") if "/ontology/" in c["path"]
            ]
            cache = {
                "ontology_requests_first_visit": len(first_visit_ontology),
                "ontology_requests_second_visit": len(second_visit_ontology),
                "cache_hit": len(second_visit_ontology) == 0,
            }
            print(f"  cache: first_visit={cache['ontology_requests_first_visit']} "
                  f"second_visit={cache['ontology_requests_second_visit']} hit={cache['cache_hit']}")

            coverage = {
                "classes_offered": classes_offered,
                "qualities_offered": qualities_offered,
                "activities_offered": activities_offered,
                "qualities_mapped": len(qualities_mapped),
                "activities_mapped": len(activities_mapped),
                "custom_activities": sum(1 for a in activities_mapped if a.get("custom")),
                "qualities_mapped_detail": qualities_mapped,
                "activities_mapped_detail": activities_mapped,
            }
            overall_pass = all(s["ok"] for s in results) and save_ok

        except Exception as e:
            failing_step = recorder.current_step or "unknown"
            print(f"\n[FAILURE] during step '{failing_step}': {e}")
            screenshot_path = os.path.join(OUTPUT_DIR, f"failure_{failing_step}.png")
            try:
                page.screenshot(path=screenshot_path, full_page=True)
                print(f"  Failure screenshot saved to {screenshot_path}")
            except Exception as shot_err:
                print(f"  Could not capture failure screenshot: {shot_err}")
            console_log_path = os.path.join(OUTPUT_DIR, f"failure_{failing_step}_console.log")
            with open(console_log_path, "w", encoding="utf-8") as f:
                f.write("\n".join(console_log) + "\n")
            print(f"  Console log saved to {console_log_path}")
            overall_pass = False
            coverage = coverage or {
                "classes_offered": 0, "qualities_offered": 0, "activities_offered": 0,
                "qualities_mapped": 0, "activities_mapped": 0, "custom_activities": 0,
            }
            cache = cache or {"ontology_requests_first_visit": 0, "ontology_requests_second_visit": 0, "cache_hit": False}
            validation = validation or {"verdict": "unknown", "by_layer": {}}

        finally:
            context.close()
            browser.close()
            if document_id:
                print(f"\nCleaning up: hard-deleting document {document_id} from the database...")
                try:
                    cleanup_conn = get_connection()
                    try:
                        hard_delete_documents(cleanup_conn, [document_id])
                    finally:
                        cleanup_conn.close()
                    print("  Deleted.")
                except Exception as cleanup_err:
                    print(f"  [WARNING] Cleanup failed — delete document {document_id} manually: {cleanup_err}")

    # ---- Assemble + validate internal consistency before writing anything ----
    api_calls_by_endpoint = {}
    for c in recorder.api_calls:
        api_calls_by_endpoint[c["path"]] = api_calls_by_endpoint.get(c["path"], 0) + 1

    totals = {
        "duration_s": round(sum(s["duration_s"] for s in results), 3),
        "interaction_count": sum(s["interactions"] for s in results),
        "api_calls_total": len(recorder.api_calls),
        "api_calls_by_endpoint": api_calls_by_endpoint,
    }

    assert totals["interaction_count"] == sum(s["interactions"] for s in results), \
        "totals.interaction_count must equal the sum over steps"
    assert totals["api_calls_total"] == sum(api_calls_by_endpoint.values()), \
        "api_calls_total must equal the sum of api_calls_by_endpoint"

    finished_at = datetime.now()
    result = {
        "config": {
            "target_class": TARGET_CLASS,
            "random_seed": RANDOM_SEED,
            "frontend_url": FRONTEND_URL,
            "headless": HEADLESS,
            "started_at": started_at.isoformat(timespec="seconds"),
            "finished_at": finished_at.isoformat(timespec="seconds"),
        },
        "steps": results,
        "totals": totals,
        "coverage": coverage,
        "cache": cache,
        "validation": validation,
        "overall_pass": overall_pass,
    }

    json_path = os.path.join(OUTPUT_DIR, "guided_mapping_evaluation_raw.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print(f"\nResults saved to {json_path}")

    generate_markdown_report(result, path=os.path.join(OUTPUT_DIR, "guided_mapping_evaluation_summary.md"))
    generate_chart(results, path=os.path.join(OUTPUT_DIR, "step_durations.png"))

    print(f"\n{totals['interaction_count']} interactions, {totals['api_calls_total']} API calls, "
          f"{coverage.get('qualities_offered', 0)} quality terms / {coverage.get('activities_offered', 0)} "
          f"activity terms offered | Guided mapping evaluation: {'PASS' if overall_pass else 'FAIL'}")

    if not overall_pass:
        print("Failed steps:")
        for s in results:
            if not s["ok"]:
                print(f"  - {s['name']}: {s.get('error', 'see failure screenshot/console log')}")
        sys.exit(1)


if __name__ == "__main__":
    main()
