#!/usr/bin/env python3
"""
ArrowMapper API Response Time Benchmark
========================================
Measures response times for the 45 API endpoints it exercises (every operation
in the OpenAPI specification except the admin ontology upload POST /ontology/load,
which would mutate the triple store).
NFR1 verification: "Typical API requests < 200ms"

Usage:
    python performance_test.py

Prereqs: pip install requests tabulate matplotlib
"""

import os
import requests
import time
import json
import statistics
from tabulate import tabulate
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE_URL = "http://localhost:8000"
ITERATIONS = 10
API_PREFIX = "/api/v1"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "NFR1_results")

# ─── UPDATE THESE WITH REAL VALUES ──────────────────────────
LOGIN_EMAIL = "admin@admin.com"
LOGIN_PASSWORD = "admin"
# Document, comparison, validation and mapped-classes-with-labels endpoints are
# gated by get_standard_user and answer 403 to an administrator, so they are
# benchmarked with a regular account instead.
USER_EMAIL = "a@a.com"
USER_PASSWORD = "a"
TEST_PCA_CLASS_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585"
TEST_NAMED_GRAPH_URI = "http://arrowmapper/custom-mappings/centrifugal-pump"
# ────────────────────────────────────────────────────────────


def get_auth_token(email=LOGIN_EMAIL, password=LOGIN_PASSWORD):
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "email": email, "password": password
    })
    resp.raise_for_status()
    data = resp.json()
    return data["access_token"], data["refresh_token"], data["user"]


def fetch_test_data(headers, user, user_headers):
    """Pull a real document/version/company to exercise instead of hardcoded IDs.

    Document lookups go through user_headers: those routes are user-only."""
    own_company_id = user["company_id"]
    user_id = user["user_id"]

    # Find or create another company
    companies = requests.get(f"{BASE_URL}/api/v1/companies/", headers=headers).json()
    other_companies = [c for c in companies if c["company_id"] != own_company_id]
    if not other_companies:
        new_co = requests.post(
            f"{BASE_URL}/api/v1/companies/",
            headers=headers,
            json={"company_name": f"OtherCompanySetup_{int(time.time())}"}
        ).json()
        company_id = new_co["company_id"]
    else:
        company_id = other_companies[0]["company_id"]

    # Find or create a document
    documents_resp = requests.get(f"{BASE_URL}/api/v1/documents", headers=user_headers).json()
    documents = documents_resp.get("items", [])
    if not documents:
        create_resp = requests.post(
            f"{BASE_URL}/api/v1/documents",
            headers=user_headers,
            json={"document_name": f"FetchSetupDoc_{int(time.time())}"}
        ).json()
        document_id = create_resp["document_id"]
    else:
        document_id = documents[0]["document_id"]

    versions_resp = requests.get(
        f"{BASE_URL}/api/v1/documents/{document_id}/versions", headers=user_headers
    ).json()
    versions = versions_resp.get("versions", [])
    if not versions:
        save_resp = requests.put(
            f"{BASE_URL}/api/v1/documents/{document_id}/versions",
            headers=user_headers,
            json={"content_json": {"sections": []}}
        ).json()
        document_version_id = save_resp["document_history_id"]
    else:
        document_version_id = versions[0]["document_history_id"]

    # Fetch an ontology file id for download benchmark (optional — skip if none)
    ontology_file_id = None
    files_resp = requests.get(f"{BASE_URL}/api/v1/ontology/files", headers=headers).json()
    files = files_resp if isinstance(files_resp, list) else files_resp.get("files", [])
    if files:
        ontology_file_id = files[0].get("file_id") or files[0].get("ontology_file_id") or files[0].get("id")

    # Fetch another user's ID
    users_resp = requests.get(f"{BASE_URL}/api/v1/users/", headers=headers).json()
    users = users_resp.get("users", [])
    other_user_id = None
    for u in users:
        if u["user_id"] != user_id:
            other_user_id = u["user_id"]
            break
    if not other_user_id:
        signup_resp = requests.post(f"{BASE_URL}/api/v1/auth/signup", json={
            "email": f"role_test_{int(time.time())}@example.com",
            "password": "TestPass123!",
            "full_name": "Role Test User",
            "company_id": company_id
        }).json()
        other_user_id = signup_resp["user"]["user_id"]

    return document_id, document_version_id, company_id, user_id, ontology_file_id, other_user_id


def strip_api_prefix(path):
    return path[len(API_PREFIX):] if path.startswith(API_PREFIX) else path


def measure(method, url, headers, json_body=None):
    start = time.perf_counter()
    try:
        r = requests.request(method, url, headers=headers, json=json_body, timeout=10)
        elapsed_ms = (time.perf_counter() - start) * 1000
        error_msg = None
        if r.status_code >= 400:
            error_msg = f"HTTP {r.status_code}: {r.text}"
        return elapsed_ms, r.status_code, error_msg
    except requests.RequestException as e:
        elapsed_ms = (time.perf_counter() - start) * 1000
        return elapsed_ms, None, str(e)


def run_benchmark(endpoints, headers, user_headers):
    results = []
    for ep in endpoints:
        ep_headers = user_headers if ep.get("auth") == "user" else headers
        method = ep["method"]
        times = []
        status = None
        success_count = 0
        failed_count = 0
        last_error = None
        for i in range(ITERATIONS):
            path = ep["path"]
            body = ep.get("body")
            
            if "setup_func" in ep:
                try:
                    setup_data = ep["setup_func"](ep_headers, i)
                    if "path" in setup_data:
                        path = setup_data["path"]
                    if "body" in setup_data:
                        body = setup_data["body"]
                except Exception as e:
                    times.append(0)
                    failed_count += 1
                    last_error = f"Setup failed: {str(e)}"
                    continue

            if callable(body):
                body = body(i)
                
            url = f"{BASE_URL}{path}"
            elapsed, code, error = measure(method, url, ep_headers, body)
            times.append(elapsed)
            status = code
            if code is not None and 200 <= code < 400:
                success_count += 1
            else:
                failed_count += 1
                last_error = error or f"HTTP {code}"
        results.append({
            "category": ep.get("category", "General"),
            "label": ep["label"],
            "method": method,
            "path": strip_api_prefix(ep["path"]),
            "status": status,
            "success_count": success_count,
            "failed_count": failed_count,
            "last_error": last_error,
            "min_ms": min(times),
            "max_ms": max(times),
            "mean_ms": statistics.mean(times),
            "median_ms": statistics.median(times),
            "stdev_ms": statistics.stdev(times) if len(times) > 1 else 0,
            "p95_ms": sorted(times)[int(len(times) * 0.95)],
            "pass": failed_count == 0 and statistics.median(times) < 200,
        })
    return results


def generate_response_time_chart(results, path):
    sorted_results = sorted(results, key=lambda r: r["median_ms"], reverse=True)
    labels = [f"{r['label']} ({r['method']})" for r in sorted_results]
    medians = [r["median_ms"] for r in sorted_results]
    colors = ["#2ecc71" if r["pass"] else "#e74c3c" for r in sorted_results]

    fig, ax = plt.subplots(figsize=(12, max(9, len(results) * 0.28)))

    y_pos = range(len(labels))
    ax.barh(y_pos, medians, color=colors)
    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(labels, fontsize=7)
    ax.invert_yaxis()
    ax.axvline(200, color="black", linestyle="--", linewidth=1, label="200ms threshold (NFR1)")
    ax.set_xlabel("Median response time (ms)")
    ax.set_title("API Response Time by Endpoint")
    ax.legend(loc="lower right")

    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Response time chart saved to {path}")


def generate_markdown_report(results, summary, path):
    lines = [
        "# NFR1: API Response Time Benchmark — Results",
        "",
        f"**Result: {summary['endpoints_passed']}/{summary['endpoints_total']} endpoints passed "
        f"(<200ms median, no failed requests)** — "
        f"{'PASS' if summary['endpoints_passed'] == summary['endpoints_total'] else 'PARTIAL'}",
        "",
        f"**Overall median response time:** {summary['overall_median_ms']}ms",
        f"**Requests:** {summary['total_requests']} total | {summary['total_success']} succeeded | "
        f"{summary['total_failed']} failed | success rate {summary['success_rate_pct']}%",
        "",
        "| Category | Endpoint | Method | Path | Status | Median (ms) | Mean (ms) | P95 (ms) | "
        "Min (ms) | Max (ms) | Success | Failed | Result |",
        "|----------|----------|--------|------|--------|-------------|-----------|----------|"
        "----------|----------|---------|--------|--------|",
    ]
    for r in results:
        result = "PASS" if r["pass"] else "**FAIL**"
        lines.append(
            f"| {r['category']} | {r['label']} | {r['method']} | `{r['path']}` | {r['status']} "
            f"| {r['median_ms']:.1f} | {r['mean_ms']:.1f} | {r['p95_ms']:.1f} "
            f"| {r['min_ms']:.1f} | {r['max_ms']:.1f} | {r['success_count']} | {r['failed_count']} | {result} |"
        )

    failed = [r for r in results if not r["pass"]]
    if failed:
        lines += ["", "## Failures", ""]
        for r in failed:
            reason = f"{r['failed_count']} failed request(s)" if r["failed_count"] else \
                f"median {r['median_ms']:.1f}ms exceeds 200ms threshold"
            evidence = f" [{r['last_error']}]" if r["last_error"] else ""
            lines.append(f"- **{r['label']}** (`{r['method']} {r['path']}`): {reason}{evidence}")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Markdown report saved to {path}")


def main():
    print("=" * 70)
    print("ArrowMapper API Response Time Benchmark")
    print("=" * 70)

    token, refresh_token, user = get_auth_token()
    headers = {"Authorization": f"Bearer {token}"}
    user_token, _, _ = get_auth_token(USER_EMAIL, USER_PASSWORD)
    user_headers = {"Authorization": f"Bearer {user_token}"}
    print(f"Admin: {LOGIN_EMAIL} | Standard user (user-only endpoints): {USER_EMAIL}")
    document_id, document_version_id, company_id, user_id, ontology_file_id, other_user_id = fetch_test_data(headers, user, user_headers)
    print(f"Using document_id={document_id} document_version_id={document_version_id} "
          f"company_id={company_id} user_id={user_id} ontology_file_id={ontology_file_id} other_user_id={other_user_id}\n")

    endpoints = [
        # ─── Authentication (5 endpoints) ───
        {"method": "POST", "path": "/api/v1/auth/login",
         "body": {"email": LOGIN_EMAIL, "password": LOGIN_PASSWORD},
         "label": "Login", "category": "Auth"},
        {"method": "POST", "path": "/api/v1/auth/signup",
         "body": lambda i: {"email": f"perf_test_{int(time.time())}_{i}@example.com",
                            "password": "TestPass123!", "full_name": f"Perf Test User_{i}",
                            "company_id": company_id},
         "label": "Signup", "category": "Auth"},
        {"method": "GET", "path": "/api/v1/auth/companies",
         "label": "List companies (public)", "category": "Auth"},
        {"method": "POST", "path": "/api/v1/auth/refresh",
         "body": {"current_token": refresh_token},
         "label": "Refresh token", "category": "Auth"},
        {"method": "POST", "path": "/api/v1/auth/logout",
         "label": "Logout", "category": "Auth"},

        # ─── Documents (9 endpoints) ───
        {"method": "POST", "path": "/api/v1/documents",
         "body": lambda i: {"document_name": f"PerfTest_{int(time.time())}_{i}"},
         "label": "Create document", "category": "Documents", "auth": "user"},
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
         "setup_func": lambda headers, i: {
             "path": f"/api/v1/documents/" + requests.post(
                 f"{BASE_URL}/api/v1/documents",
                 headers=headers,
                 json={"document_name": f"DelDoc_{int(time.time())}_{i}"}
             ).json()["document_id"]
         },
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
         "body": {"name": "perf_test", "mapped_classes": [{"classUri": "http://example.com/Class1", "classLabel": "Class1", "qualities": [], "activities": []}]},
         "label": "Generate ontology TTL", "category": "Ontology"},
        {"method": "GET", "path": "/api/v1/ontology/files",
         "label": "Ontology files list", "category": "Ontology"},
        *([{"method": "GET", "path": f"/api/v1/ontology/download/{ontology_file_id}",
             "label": "Download ontology file", "category": "Ontology"}]
           if ontology_file_id else []),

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
        {"method": "POST", "path": "/api/v1/companies/",
         "body": lambda i: {"company_name": f"PerfTestCo_{int(time.time())}_{i}"},
         "label": "Create company", "category": "Companies"},
        {"method": "GET", "path": "/api/v1/companies/",
         "label": "List companies", "category": "Companies"},
        {"method": "GET", "path": f"/api/v1/companies/{company_id}",
         "label": "Get company", "category": "Companies"},
        {"method": "PUT", "path": f"/api/v1/companies/{company_id}",
         "body": lambda i: {"company_name": f"PerfTestCo_{int(time.time())}_{i}"},
         "label": "Update company", "category": "Companies"},
        {"method": "DELETE", "path": f"/api/v1/companies/{company_id}",
         "setup_func": lambda headers, i: {
             "path": f"/api/v1/companies/" + requests.post(
                 f"{BASE_URL}/api/v1/companies/",
                 headers=headers,
                 json={"company_name": f"DelCo_{int(time.time())}_{i}"}
             ).json()["company_id"]
         },
         "label": "Delete company", "category": "Companies"},

        # ─── Users (2 endpoints) ───
        {"method": "GET", "path": "/api/v1/users/",
         "label": "List users", "category": "Users"},
         {"method": "PATCH", "path": f"/api/v1/users/{other_user_id}/role",
         "body": {"role": "user"},
         "label": "Update user role", "category": "Users"},

        # ─── Audit (4 endpoints) ───
        {"method": "GET", "path": "/api/v1/audit/",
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

    print(f"\n{len(endpoints)} endpoints × {ITERATIONS} iterations = {len(endpoints) * ITERATIONS} requests\n")
    results = run_benchmark(endpoints, headers, user_headers)

    table_data = []
    for r in results:
        table_data.append([
            r["category"], r["label"], r["method"], r["status"],
            f"{r['median_ms']:.1f}", f"{r['mean_ms']:.1f}", f"{r['p95_ms']:.1f}",
            f"{r['min_ms']:.1f}", f"{r['max_ms']:.1f}",
            r["success_count"], r["failed_count"],
            "PASS" if r["pass"] else "FAIL"
        ])

    print(tabulate(table_data, headers=[
        "Category", "Endpoint", "Method", "Status",
        "Median(ms)", "Mean(ms)", "P95(ms)", "Min(ms)", "Max(ms)",
        "Success", "Failed", "<200ms"
    ], tablefmt="grid"))

    total = len(results)
    passed = sum(1 for r in results if r["pass"])
    overall_median = statistics.median([r["median_ms"] for r in results])

    total_requests = sum(r["success_count"] + r["failed_count"] for r in results)
    total_success = sum(r["success_count"] for r in results)
    total_failed = sum(r["failed_count"] for r in results)
    success_rate = (total_success / total_requests * 100) if total_requests else 0

    print(f"\nPassed: {passed}/{total} | Overall median: {overall_median:.1f}ms | NFR1: {'PASS' if passed == total else 'PARTIAL'}")
    print(f"Requests: {total_requests} total | {total_success} succeeded | {total_failed} failed | Success rate: {success_rate:.1f}%")

    if total_failed:
        print("\nEndpoints with failed requests:")
        for r in results:
            if r["failed_count"]:
                print(f"  - {r['label']} ({r['method']} {r['path']}): "
                      f"{r['failed_count']}/{r['success_count'] + r['failed_count']} failed "
                      f"[{r['last_error']}]")

    summary = {
        "total_requests": total_requests,
        "total_success": total_success,
        "total_failed": total_failed,
        "success_rate_pct": round(success_rate, 2),
        "endpoints_passed": passed,
        "endpoints_total": total,
        "overall_median_ms": round(overall_median, 2),
    }

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    json_path = os.path.join(OUTPUT_DIR, "NFR1_API_Response_Time.json")
    with open(json_path, "w") as f:
        json.dump({"results": results, "summary": summary}, f, indent=2)
    print(f"Results saved to {json_path}")

    generate_response_time_chart(results, path=os.path.join(OUTPUT_DIR, "NFR1_response_time_chart.png"))
    generate_markdown_report(results, summary, path=os.path.join(OUTPUT_DIR, "NFR1_API_Response_Time.md"))


if __name__ == "__main__":
    main()