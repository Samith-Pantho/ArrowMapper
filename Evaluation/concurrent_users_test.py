#!/usr/bin/env python3
"""
ArrowMapper API Concurrency Benchmark
======================================
Fires CONCURRENT_USERS simultaneous requests at each of the 45 API endpoints.
NFR2 verification: "System supports 20+ concurrent users"

Usage:
    python concurrent_users_test.py

Prereqs: pip install requests tabulate matplotlib psycopg2-binary
"""

import os
import time
import json
import statistics
from concurrent.futures import ThreadPoolExecutor

import requests
from tabulate import tabulate
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

from db_test_cleanup import get_connection, hard_delete_companies, hard_delete_documents, hard_delete_users, hard_delete_ontology_files

BASE_URL = "http://localhost:8000"
CONCURRENT_USERS = 30
API_PREFIX = "/api/v1"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "NFR2_results")

# ─── UPDATE THESE WITH REAL VALUES ──────────────────────────
LOGIN_EMAIL = "admin@admin.com"
LOGIN_PASSWORD = "admin"
# Document, comparison, validation and mapped-classes-with-labels endpoints are
# gated by get_standard_user and answer 403 to an administrator, so they are
# exercised with a regular account instead.
USER_EMAIL = "a@a.com"
USER_PASSWORD = "a"
TEST_PCA_CLASS_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585"
TEST_NAMED_GRAPH_URI = "http://arrowmapper/custom-mappings/centrifugal-pump"
# ────────────────────────────────────────────────────────────


def get_auth_token(email=LOGIN_EMAIL, password=LOGIN_PASSWORD):
    print(f"Logging in as {email} to get auth token...")
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "email": email, "password": password
    })
    resp.raise_for_status()
    data = resp.json()
    return data["access_token"], data["refresh_token"], data["user"]


def fetch_test_data(headers, user, user_headers):
    """Create a fresh throwaway document/version to exercise instead of hardcoded
    IDs, and reuse-or-create another company for the read-only company benchmarks
    (Update company/Delete company create their own throwaway targets, so an
    existing other-tenant company here is only ever read, never mutated).

    The document is always freshly created rather than reused from whatever the
    user already has: "Save document version" below fires 30 concurrent PUT
    requests with {"sections": []}, which would otherwise silently overwrite a
    real document's content 30 times over. Document lookups go through
    user_headers: those routes are user-only.
    """
    own_company_id = user["company_id"]

    # Find or create another company
    companies = requests.get(f"{BASE_URL}/api/v1/companies", headers=headers).json()
    other_companies = [c for c in companies if c["company_id"] != own_company_id]
    if not other_companies:
        new_co = requests.post(
            f"{BASE_URL}/api/v1/companies",
            headers=headers,
            json={"company_name": f"OtherCompanySetup_{int(time.time())}"}
        ).json()
        company_id = new_co["company_id"]
    else:
        company_id = other_companies[0]["company_id"]

    create_resp = requests.post(
        f"{BASE_URL}/api/v1/documents",
        headers=user_headers,
        json={"document_name": f"NFR2SetupDoc_{int(time.time())}"}
    ).json()
    document_id = create_resp["document_id"]

    save_resp = requests.put(
        f"{BASE_URL}/api/v1/documents/{document_id}/versions",
        headers=user_headers,
        json={"content_json": {"sections": []}}
    ).json()
    document_version_id = save_resp["document_history_id"]

    # Fetch an ontology file id for download benchmark (optional — skip if none)
    ontology_file_id = None
    files_resp = requests.get(f"{BASE_URL}/api/v1/ontology/files", headers=headers).json()
    files = files_resp if isinstance(files_resp, list) else files_resp.get("files", [])
    if files:
        ontology_file_id = files[0].get("file_id") or files[0].get("ontology_file_id") or files[0].get("id")

    return document_id, document_version_id, company_id, ontology_file_id


def strip_api_prefix(path):
    return path[len(API_PREFIX):] if path.startswith(API_PREFIX) else path


def _setup_delete_document(headers, i):
    """Create a fresh throwaway document for the 'Delete document' benchmark to
    target, and report its id so it can be hard-deleted at cleanup regardless
    of whether the benchmarked DELETE call itself succeeds."""
    new_id = requests.post(
        f"{BASE_URL}/api/v1/documents", headers=headers,
        json={"document_name": f"DelDoc_{int(time.time())}_{i}"}
    ).json()["document_id"]
    return {"path": f"/api/v1/documents/{new_id}", "created_id": new_id}


def _setup_delete_company(headers, i):
    """Same as _setup_delete_document, for the 'Delete company' benchmark."""
    new_id = requests.post(
        f"{BASE_URL}/api/v1/companies", headers=headers,
        json={"company_name": f"DelCo_{int(time.time())}_{i}"}
    ).json()["company_id"]
    return {"path": f"/api/v1/companies/{new_id}", "created_id": new_id}


def _setup_update_company(headers, i):
    """Create a fresh throwaway company for the 'Update company' benchmark to
    rename"""
    new_id = requests.post(
        f"{BASE_URL}/api/v1/companies", headers=headers,
        json={"company_name": f"UpdCoTarget_{int(time.time())}_{i}"}
    ).json()["company_id"]
    return {"path": f"/api/v1/companies/{new_id}", "created_id": new_id}


def build_endpoints(refresh_token, document_id, document_version_id, company_id, ontology_file_id, results):
    def _setup_update_user_role(headers, i):
        """Target one of the 30 throwaway users the earlier 'Signup' benchmark
        already created (it runs before this endpoint in run_all()'s sequential
        loop, so its results are already in `results` by the time this fires),
        instead of signing up 30 more here. 30 concurrent signups each cost a
        blocking bcrypt hash (~300ms, not offloaded to a thread pool — see
        NFR2 report), which previously serialized on the backend's single
        event loop and made this endpoint's own PATCH calls queue up behind
        them, inflating 'Update user role' to a ~4.6s mean / 9.2s max that had
        nothing to do with the role-update logic itself. Reusing existing
        users never touches a real account's role either way — still not live
        data. Falls back to a fresh signup only if Signup didn't leave enough
        ids (e.g. some of its 30 requests failed)."""
        signup_ids = _ids_for(results, "Signup")
        if i < len(signup_ids):
            return {"path": f"/api/v1/users/{signup_ids[i]}/role"}
        new_user_id = requests.post(f"{BASE_URL}/api/v1/auth/signup", json={
            "email": f"nfr2_roletarget_{int(time.time())}_{i}@example.com",
            "password": "TestPass123!", "full_name": f"NFR2 Role Target_{i}",
            "company_id": company_id,
        }).json()["user"]["user_id"]
        return {"path": f"/api/v1/users/{new_user_id}/role", "created_id": new_user_id}

    endpoints = [
        # ─── Authentication (5 endpoints) ───
        {"method": "POST", "path": "/api/v1/auth/login",
         "body": {"email": LOGIN_EMAIL, "password": LOGIN_PASSWORD},
         "label": "Login", "category": "Auth"},
        {"method": "POST", "path": "/api/v1/auth/signup",
         "body": lambda i: {"email": f"nfr2_test_{int(time.time())}_{i}@example.com",
                            "password": "TestPass123!", "full_name": f"NFR2 Test User_{i}",
                            "company_id": company_id},
         "label": "Signup", "category": "Auth",
         "capture_id_fn": lambda body: (body.get("user") or {}).get("user_id")},
        {"method": "GET", "path": "/api/v1/auth/companies",
         "label": "List companies (public)", "category": "Auth"},
        {"method": "POST", "path": "/api/v1/auth/refresh",
         "body": {"current_token": refresh_token},
         "label": "Refresh token", "category": "Auth"},
        {"method": "POST", "path": "/api/v1/auth/logout",
         "label": "Logout", "category": "Auth"},

        # ─── Documents (9 endpoints) ───
        {"method": "POST", "path": "/api/v1/documents",
         "body": lambda i: {"document_name": f"NFR2Doc_{int(time.time())}_{i}"},
         "label": "Create document", "category": "Documents", "auth": "user",
         "capture_id_fn": lambda body: body.get("document_id")},
        {"method": "GET", "path": "/api/v1/documents",
         "label": "List documents", "category": "Documents", "auth": "user"},
        {"method": "GET", "path": f"/api/v1/documents/{document_id}",
         "label": "Get document", "category": "Documents", "auth": "user"},
        {"method": "PUT", "path": f"/api/v1/documents/{document_id}/versions",
         "body": {"content_json": {"sections": []}},
         "label": "Save document version", "category": "Documents", "auth": "user"},
        {"method": "GET", "path": f"/api/v1/documents/{document_id}/versions",
         "label": "Version history", "category": "Documents", "auth": "user"},
        {"method": "GET", "path": f"/api/v1/documents/{document_id}/versions/latest",
         "label": "Latest version", "category": "Documents", "auth": "user"},
        {"method": "GET", "path": f"/api/v1/documents/{document_id}/versions/{document_version_id}",
         "label": "Specific version", "category": "Documents", "auth": "user"},
        {"method": "GET", "path": f"/api/v1/documents/{document_id}/export",
         "label": "Export document", "category": "Documents", "auth": "user"},
        {"method": "DELETE", "path": f"/api/v1/documents/{document_id}",
         "setup_func": _setup_delete_document,
         "label": "Delete document", "category": "Documents", "auth": "user"},

        # ─── Ontology (12 endpoints) ───
        {"method": "GET", "path": "/api/v1/ontology/status",
         "label": "Ontology status", "category": "Ontology"},
        {"method": "GET", "path": "/api/v1/ontology/pca-rdl/classes",
         "label": "List PCA classes", "category": "Ontology"},
        {"method": "GET", "path": "/api/v1/ontology/pca-rdl/all-qualities",
         "label": "All qualities", "category": "Ontology"},
        {"method": "GET", "path": "/api/v1/ontology/pca-rdl/all-activities",
         "label": "All activities", "category": "Ontology"},
        {"method": "GET", "path": "/api/v1/ontology/named-graphs",
         "label": "Named graphs", "category": "Ontology"},
        {"method": "GET", "path": f"/api/v1/ontology/custom-status?named_graph={TEST_NAMED_GRAPH_URI}",
         "label": "Custom graph status", "category": "Ontology"},
        {"method": "GET", "path": "/api/v1/ontology/mapped-classes",
         "label": "Mapped classes", "category": "Ontology"},
        {"method": "GET", "path": "/api/v1/ontology/mapped-classes-with-labels",
         "label": "Mapped classes + labels", "category": "Ontology", "auth": "user"},
        {"method": "GET", "path": f"/api/v1/ontology/class-mappings?class_uri={TEST_PCA_CLASS_URI}",
         "label": "Class mappings", "category": "Ontology"},
        {"method": "POST", "path": "/api/v1/ontology/generate",
         "body": {"name": "nfr2_test", "mapped_classes": [{"classUri": "http://example.com/Class1",
                   "classLabel": "Class1", "qualities": [], "activities": []}]},
         "label": "Generate ontology TTL", "category": "Ontology",
         "capture_id_fn": lambda body: body.get("file_id")},
        {"method": "GET", "path": "/api/v1/ontology/files",
         "label": "Ontology files list", "category": "Ontology"},

        # ─── Validation (2 endpoints) ───
        {"method": "POST", "path": f"/api/v1/validation/{document_version_id}/validate-inline",
         "body": [{"row_id": "r1", "type": "Quality",
                    "company_mapping_quality_name": "Test",
                    "company_mapping_quality_data_type": "xsd:string"}],
         "label": "Validate inline", "category": "Validation", "auth": "user"},
        {"method": "POST", "path": "/api/v1/validation/validate",
         "body": {"sections": []},
         "label": "Full validation (empty)", "category": "Validation", "auth": "user"},

        # ─── Comparison (4 endpoints) ───
        {"method": "GET", "path": "/api/v1/comparison/my-classes",
         "label": "My company classes", "category": "Comparison", "auth": "user"},
        {"method": "GET", "path": f"/api/v1/comparison/class-versions?class_uri={TEST_PCA_CLASS_URI}&company_id={company_id}",
         "label": "Class versions", "category": "Comparison", "auth": "user"},
        {"method": "GET", "path": f"/api/v1/comparison/version-class-data?version_id={document_version_id}&class_uri={TEST_PCA_CLASS_URI}",
         "label": "Version class data", "category": "Comparison", "auth": "user"},
        {"method": "POST", "path": "/api/v1/comparison/export",
         "body": {"items": [{"version_id": document_version_id, "class_uri": TEST_PCA_CLASS_URI,
                              "company_id": company_id, "document_id": document_id}]},
         "label": "Export CSV", "category": "Comparison", "auth": "user"},

        # ─── Companies (5 endpoints) ───
        {"method": "POST", "path": "/api/v1/companies",
         "body": lambda i: {"company_name": f"NFR2TestCo_{int(time.time())}_{i}"},
         "label": "Create company", "category": "Companies",
         "capture_id_fn": lambda body: body.get("company_id")},
        {"method": "GET", "path": "/api/v1/companies",
         "label": "List companies", "category": "Companies"},
        {"method": "GET", "path": f"/api/v1/companies/{company_id}",
         "label": "Get company", "category": "Companies"},
        {"method": "PUT", "path": f"/api/v1/companies/{company_id}",
         "body": lambda i: {"company_name": f"NFR2TestCo_{int(time.time())}_{i}"},
         "setup_func": _setup_update_company,
         "label": "Update company", "category": "Companies"},
        {"method": "DELETE", "path": f"/api/v1/companies/{company_id}",
         "setup_func": _setup_delete_company,
         "label": "Delete company", "category": "Companies"},

        # ─── Users (2 endpoints) ───
        {"method": "GET", "path": "/api/v1/users",
         "label": "List users", "category": "Users"},
        {"method": "PATCH", "path": "/api/v1/users/placeholder/role",
         "body": {"role": "user"},
         "setup_func": _setup_update_user_role,
         "label": "Update user role", "category": "Users"},

        # ─── Audit (4 endpoints) ───
        {"method": "GET", "path": "/api/v1/audit",
         "label": "Audit logs", "category": "Audit"},
        {"method": "GET", "path": "/api/v1/audit/actions",
         "label": "Audit actions", "category": "Audit"},
        {"method": "GET", "path": "/api/v1/audit/types",
         "label": "Audit types", "category": "Audit"},
        {"method": "GET", "path": "/api/v1/audit/users",
         "label": "Audit users", "category": "Audit"},

        # ─── Infrastructure (2 endpoints) ───
        {"method": "GET", "path": "/",
         "label": "Root", "category": "Infrastructure"},
        {"method": "GET", "path": "/health",
         "label": "Health check", "category": "Infrastructure"},
    ]
    if ontology_file_id:
        endpoints.append({
            "method": "GET", "path": f"/api/v1/ontology/download/{ontology_file_id}",
            "label": "Download ontology file", "category": "Ontology"
        })
    return endpoints


def measure(method, url, headers, json_body=None):
    start = time.perf_counter()
    try:
        r = requests.request(method, url, headers=headers, json=json_body, timeout=30)
        elapsed_ms = (time.perf_counter() - start) * 1000
        error_msg = None
        if r.status_code >= 400:
            error_msg = f"HTTP {r.status_code}: {r.text}"
        body = None
        if error_msg is None:
            try:
                body = r.json()
            except ValueError:
                body = None
        return elapsed_ms, r.status_code, error_msg, body
    except requests.RequestException as e:
        elapsed_ms = (time.perf_counter() - start) * 1000
        return elapsed_ms, None, str(e), None


def run_concurrent_endpoint(ep, headers, concurrency):
    """Fire `concurrency` simultaneous requests at one endpoint and collect per-user results."""
    method = ep["method"]
    base_path = ep["path"]
    base_body = ep.get("body")
    has_setup = "setup_func" in ep
    capture_id_fn = ep.get("capture_id_fn")

    def worker(i):
        path = base_path
        body = base_body
        setup_created_id = None
        if has_setup:
            try:
                setup_data = ep["setup_func"](headers, i)
                if "path" in setup_data:
                    path = setup_data["path"]
                if "body" in setup_data:
                    body = setup_data["body"]
                setup_created_id = setup_data.get("created_id")
            except Exception as e:
                return 0.0, None, f"Setup failed: {e}", None, None
        if callable(body):
            body = body(i)
        url = f"{BASE_URL}{path}"
        elapsed_ms, status_code, error_msg, resp_body = measure(method, url, headers, body)
        return elapsed_ms, status_code, error_msg, resp_body, setup_created_id

    batch_start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(worker, i) for i in range(concurrency)]
        outcomes = [f.result() for f in futures]
    batch_elapsed_s = time.perf_counter() - batch_start

    times = [elapsed for elapsed, _, _, _, _ in outcomes]
    success_count = sum(1 for _, code, _, _, _ in outcomes if code is not None and 200 <= code < 400)
    failed_count = concurrency - success_count
    last_error = next((error or f"HTTP {code}" for _, code, error, _, _ in outcomes if not (code is not None and 200 <= code < 400)), None)
    created_ids = []
    if capture_id_fn:
        created_ids = [
            extracted for _, code, _, body, _ in outcomes
            if code is not None and 200 <= code < 400 and body
            for extracted in [capture_id_fn(body)] if extracted
        ]
    # setup_func-created resources (e.g. "Delete company"/"Delete document" benchmarks
    # create a fresh throwaway resource per worker, then only soft-delete it via the
    # endpoint under test) are tracked regardless of the benchmarked call's own outcome —
    # the setup POST already persisted the row either way.
    created_ids += [setup_id for _, _, _, _, setup_id in outcomes if setup_id]

    return {
        "category": ep.get("category", "General"),
        "label": ep["label"],
        "method": method,
        "path": strip_api_prefix(ep["path"]),
        "concurrency": concurrency,
        "created_ids": created_ids,
        "requests_per_second": round(concurrency / batch_elapsed_s, 2) if batch_elapsed_s > 0 else None,
        "batch_wall_time_s": round(batch_elapsed_s, 3),
        "success_count": success_count,
        "failed_count": failed_count,
        "last_error": last_error,
        "min_ms": min(times),
        "max_ms": max(times),
        "mean_ms": statistics.mean(times),
        "median_ms": statistics.median(times),
        "stdev_ms": statistics.stdev(times) if len(times) > 1 else 0,
        "p95_ms": sorted(times)[int(len(times) * 0.95)],
        "response_times_ms": times,
        "pass": failed_count == 0,
    }


def run_all(endpoints, headers, user_headers, concurrency, results):
    total = len(endpoints)
    for i, ep in enumerate(endpoints, 1):
        print(f"[{i}/{total}] {ep['method']:5s} {ep['path']} — firing {concurrency} concurrent requests...",
              end="", flush=True)
        ep_headers = user_headers if ep.get("auth") == "user" else headers
        r = run_concurrent_endpoint(ep, ep_headers, concurrency)
        outcome = "ok" if r["failed_count"] == 0 else f"{r['failed_count']} FAILED"
        print(f" done in {r['batch_wall_time_s']}s ({r['success_count']}/{concurrency} succeeded, {outcome})",
              flush=True)
        results.append(r)
    return results


def generate_concurrency_line_chart(results, concurrency, path):
    """One line per endpoint, plotting each of the `concurrency` simultaneous users' response times."""
    fig, ax = plt.subplots(figsize=(14, 9))

    cmap_sources = [plt.get_cmap("tab20"), plt.get_cmap("tab20b"), plt.get_cmap("tab20c")]
    colors = [c for cmap in cmap_sources for c in cmap.colors]

    x = list(range(1, concurrency + 1))
    for i, r in enumerate(results):
        ax.plot(
            x, r["response_times_ms"],
            label=f"{r['label']} ({r['method']})",
            color=colors[i % len(colors)],
            linewidth=1, alpha=0.85,
        )

    ax.set_xlabel(f"Concurrent user # (1-{concurrency})")
    ax.set_ylabel("Response time (ms)")
    ax.set_title(f"API Response Time per Concurrent User — {concurrency} simultaneous users × {len(results)} endpoints")
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=6, ncol=1, title="Endpoint")

    ax.set_xticks(range(5, concurrency + 1, 5))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=10, steps=[1, 2, 5, 10]))
    ax.grid(True, linestyle=":", linewidth=0.5, alpha=0.6)

    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Concurrency line chart saved to {path}")


def generate_markdown_report(results, summary, path):
    lines = [
        "# NFR2: API Concurrency Benchmark — Results",
        "",
        f"**Result: {summary['endpoints_passed']}/{summary['endpoints_total']} endpoints passed "
        f"(zero failed requests at {summary['concurrent_users']} concurrent users)** — "
        f"{'PASS' if summary['endpoints_passed'] == summary['endpoints_total'] else 'PARTIAL'}",
        "",
        f"**Concurrent users per endpoint:** {summary['concurrent_users']}",
        f"**Requests:** {summary['total_requests']} total | {summary['total_success']} succeeded | "
        f"{summary['total_failed']} failed | success rate {summary['success_rate_pct']}%",
        "",
        "| Category | Endpoint | Method | Req/s | Mean (ms) | Median (ms) | P95 (ms) | "
        "Success | Failed | Result |",
        "|----------|----------|--------|-------|-----------|-------------|----------|"
        "---------|--------|--------|",
    ]
    for r in results:
        result = "PASS" if r["pass"] else "**FAIL**"
        lines.append(
            f"| {r['category']} | {r['label']} | {r['method']} `{r['path']}` | {r['requests_per_second']} "
            f"| {r['mean_ms']:.1f} | {r['median_ms']:.1f} | {r['p95_ms']:.1f} "
            f"| {r['success_count']} | {r['failed_count']} | {result} |"
        )

    failed = [r for r in results if not r["pass"]]
    if failed:
        lines += ["", "## Failures", ""]
        for r in failed:
            evidence = f" [{r['last_error']}]" if r["last_error"] else ""
            lines.append(
                f"- **{r['label']}** (`{r['method']} {r['path']}`): "
                f"{r['failed_count']}/{r['success_count'] + r['failed_count']} failed{evidence}"
            )

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Markdown report saved to {path}")


def _ids_for(results, label):
    result = next((r for r in results if r["label"] == label), None)
    return result.get("created_ids", []) if result else []


def cleanup_created_resources(results, setup_document_id=None):
    """Hard-delete every row this run created, across every table — not just
    the companies/documents from the 'Create'/'Delete' benchmarks (30 of each,
    every run, previously left behind entirely), but also the 30 throwaway
    users from 'Signup', the ontology_file rows from 'Generate ontology TTL',
    and the throwaway document fetch_test_data() creates up front to drive the
    read/version-save document benchmarks (setup_document_id — its
    document_history rows include every version 'Save document version' wrote
    during the run, not just the initial one). The API's own DELETE endpoints
    only soft-delete (status flag), so this connects to Postgres directly via
    db_test_cleanup — see that module for why raw SQL is needed and the
    FK-safe deletion order it follows.
    """
    company_ids = (_ids_for(results, "Create company") + _ids_for(results, "Delete company")
                   + _ids_for(results, "Update company"))
    document_ids = _ids_for(results, "Create document") + _ids_for(results, "Delete document")
    if setup_document_id:
        document_ids.append(setup_document_id)
    user_ids = _ids_for(results, "Signup") + _ids_for(results, "Update user role")
    ontology_file_ids = _ids_for(results, "Generate ontology TTL")

    print("\nHard-deleting created test data from the database...")
    conn = get_connection()
    try:
        hard_delete_companies(conn, company_ids)
        print(f"  Companies: removed {len(company_ids)} (and everything under them)")
        hard_delete_documents(conn, document_ids)
        print(f"  Documents: removed {len(document_ids)} (and everything under them)")
        hard_delete_ontology_files(conn, ontology_file_ids)
        print(f"  Ontology files: removed {len(ontology_file_ids)} database row(s) "
              "(the .ttl file itself lives on the backend's storage volume and isn't reachable from here)")
        hard_delete_users(conn, user_ids)
        print(f"  Signed-up users: removed {len(user_ids)}")
    finally:
        conn.close()


def main():
    print("=" * 70)
    print("ArrowMapper API Concurrency Benchmark (NFR2)")
    print("=" * 70)

    token, refresh_token, user = get_auth_token()
    headers = {"Authorization": f"Bearer {token}"}
    user_token, _, _ = get_auth_token(USER_EMAIL, USER_PASSWORD)
    user_headers = {"Authorization": f"Bearer {user_token}"}
    document_id, document_version_id, company_id, ontology_file_id = fetch_test_data(headers, user, user_headers)
    print(f"Using document_id={document_id} document_version_id={document_version_id} company_id={company_id} ontology_file_id={ontology_file_id}\n")

    results = []
    endpoints = build_endpoints(refresh_token, document_id, document_version_id, company_id, ontology_file_id, results)
    print(f"{len(endpoints)} endpoints × {CONCURRENT_USERS} concurrent users = "
          f"{len(endpoints) * CONCURRENT_USERS} requests\n")

    run_all(endpoints, headers, user_headers, CONCURRENT_USERS, results)

    table_data = [
        [
            r["category"], r["label"], r["method"], r["concurrency"],
            r["requests_per_second"], f"{r['mean_ms']:.1f}", f"{r['median_ms']:.1f}", f"{r['p95_ms']:.1f}",
            r["success_count"], r["failed_count"],
            "PASS" if r["pass"] else "FAIL",
        ]
        for r in results
    ]
    print(tabulate(table_data, headers=[
        "Category", "Endpoint", "Method", "Concurrency",
        "Req/s", "Mean(ms)", "Median(ms)", "P95(ms)",
        "Success", "Failed", "0 Failed?"
    ], tablefmt="grid"))

    total = len(results)
    passed = sum(1 for r in results if r["pass"])
    total_requests = sum(r["success_count"] + r["failed_count"] for r in results)
    total_success = sum(r["success_count"] for r in results)
    total_failed = sum(r["failed_count"] for r in results)
    success_rate = (total_success / total_requests * 100) if total_requests else 0

    print(f"\nEndpoints with zero failed requests: {passed}/{total} | "
          f"NFR2 ({CONCURRENT_USERS} concurrent users): {'PASS' if passed == total else 'PARTIAL'}")
    print(f"Requests: {total_requests} total | {total_success} succeeded | {total_failed} failed | "
          f"Success rate: {success_rate:.1f}%")

    if total_failed:
        print("\nEndpoints with failed requests:")
        for r in results:
            if r["failed_count"]:
                print(f"  - {r['label']} ({r['method']} {r['path']}): "
                      f"{r['failed_count']}/{r['success_count'] + r['failed_count']} failed "
                      f"[{r['last_error']}]")

    summary = {
        "concurrent_users": CONCURRENT_USERS,
        "total_requests": total_requests,
        "total_success": total_success,
        "total_failed": total_failed,
        "success_rate_pct": round(success_rate, 2),
        "endpoints_passed": passed,
        "endpoints_total": total,
    }

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    json_path = os.path.join(OUTPUT_DIR, "NFR2_Concurrency_Results.json")
    with open(json_path, "w") as f:
        json.dump({"results": results, "summary": summary}, f, indent=2)
    print(f"Results saved to {json_path}")

    generate_concurrency_line_chart(
        results, CONCURRENT_USERS, path=os.path.join(OUTPUT_DIR, "NFR2_concurrency_line_chart.png")
    )
    generate_markdown_report(results, summary, path=os.path.join(OUTPUT_DIR, "NFR2_Concurrency_Results.md"))

    cleanup_created_resources(results, document_id)


if __name__ == "__main__":
    main()
