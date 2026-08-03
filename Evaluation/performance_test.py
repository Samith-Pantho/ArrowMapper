#!/usr/bin/env python3
"""
ArrowMapper API Response Time Benchmark
========================================
Measures response times for all 58 API endpoints.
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
TEST_PCA_CLASS_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585"
TEST_NAMED_GRAPH_URI = "http://arrowmapper/custom-mappings/centrifugal-pump"
# ────────────────────────────────────────────────────────────


def get_auth_token():
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "email": LOGIN_EMAIL, "password": LOGIN_PASSWORD
    })
    resp.raise_for_status()
    data = resp.json()
    return data["access_token"], data["refresh_token"]


def fetch_test_data(headers):
    """Pull a real document/version/company to exercise instead of hardcoded IDs."""
    own_company_id = requests.get(f"{BASE_URL}/api/v1/auth/me", headers=headers).json()["company_id"]

    companies = requests.get(f"{BASE_URL}/api/v1/companies/", headers=headers).json()
    other_companies = [c for c in companies if c["company_id"] != own_company_id]
    if not other_companies:
        raise RuntimeError("No company other than the logged-in user's own company was found")
    company_id = other_companies[0]["company_id"]

    documents = requests.get(
        f"{BASE_URL}/api/v1/documents", params={"company_id": company_id}, headers=headers
    ).json()["items"]
    if not documents:
        raise RuntimeError(f"No documents found for company {company_id}")
    document_id = documents[0]["document_id"]

    versions = requests.get(
        f"{BASE_URL}/api/v1/documents/{document_id}/versions", headers=headers
    ).json()["versions"]
    if not versions:
        raise RuntimeError(f"No versions found for document {document_id}")
    document_version_id = versions[0]["document_history_id"]

    return document_id, document_version_id, company_id


def strip_api_prefix(path):
    return path[len(API_PREFIX):] if path.startswith(API_PREFIX) else path


def measure(method, url, headers, json_body=None):
    start = time.perf_counter()
    try:
        r = requests.request(method, url, headers=headers, json=json_body, timeout=10)
        elapsed_ms = (time.perf_counter() - start) * 1000
        return elapsed_ms, r.status_code, None
    except requests.RequestException as e:
        elapsed_ms = (time.perf_counter() - start) * 1000
        return elapsed_ms, None, str(e)


def run_benchmark(endpoints, headers):
    results = []
    for ep in endpoints:
        method = ep["method"]
        url = f"{BASE_URL}{ep['path']}"
        body = ep.get("body")
        times = []
        status = None
        success_count = 0
        failed_count = 0
        last_error = None
        for _ in range(ITERATIONS):
            elapsed, code, error = measure(method, url, headers, body)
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

    token, refresh_token = get_auth_token()
    headers = {"Authorization": f"Bearer {token}"}
    document_id, document_version_id, company_id = fetch_test_data(headers)
    print(f"Using document_id={document_id} document_version_id={document_version_id} company_id={company_id}\n")

    endpoints = [
        # ─── Authentication (6 endpoints) ───
        {"method": "POST", "path": "/api/v1/auth/login",
         "body": {"email": LOGIN_EMAIL, "password": LOGIN_PASSWORD},
         "label": "Login", "category": "Auth"},
        {"method": "GET", "path": "/api/v1/auth/me",
         "label": "Get current user", "category": "Auth"},
        {"method": "GET", "path": "/api/v1/auth/companies",
         "label": "List companies (public)", "category": "Auth"},
        {"method": "POST", "path": "/api/v1/auth/refresh",
         "body": {"current_token": refresh_token},
         "label": "Refresh token", "category": "Auth"},

        # ─── Documents (8 endpoints) ───
        {"method": "GET", "path": "/api/v1/documents",
         "label": "List documents", "category": "Documents"},
        {"method": "GET", "path": f"/api/v1/documents/{document_id}",
         "label": "Get document", "category": "Documents"},
        {"method": "GET", "path": f"/api/v1/documents/{document_id}/versions",
         "label": "Version history", "category": "Documents"},
        {"method": "GET", "path": f"/api/v1/documents/{document_id}/versions/latest",
         "label": "Latest version", "category": "Documents"},
        {"method": "GET", "path": f"/api/v1/documents/{document_id}/export",
         "label": "Export document", "category": "Documents"},

        # ─── Ontology (16 endpoints) ───
        {"method": "GET", "path": "/api/v1/ontology/status",
         "label": "Ontology status", "category": "Ontology"},
        {"method": "GET", "path": "/api/v1/ontology/pca-rdl/version",
         "label": "PCA RDL version", "category": "Ontology"},
        {"method": "GET", "path": "/api/v1/ontology/pca-rdl/classes",
         "label": "List PCA classes", "category": "Ontology"},
        {"method": "GET", "path": f"/api/v1/ontology/pca-rdl/qualities?pca_class_uri={TEST_PCA_CLASS_URI}",
         "label": "Qualities for class", "category": "Ontology"},
        {"method": "GET", "path": f"/api/v1/ontology/pca-rdl/activities?pca_class_uri={TEST_PCA_CLASS_URI}",
         "label": "Activities for class", "category": "Ontology"},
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
         "label": "Mapped classes + labels", "category": "Ontology"},
        {"method": "GET", "path": f"/api/v1/ontology/class-mappings?class_uri={TEST_PCA_CLASS_URI}",
         "label": "Class mappings", "category": "Ontology"},
        {"method": "GET", "path": "/api/v1/ontology/files",
         "label": "Ontology files list", "category": "Ontology"},

        # ─── Mappings (4 endpoints) ───
        {"method": "GET", "path": f"/api/v1/mappings/{document_version_id}",
         "label": "Get mappings", "category": "Mappings"},
        {"method": "POST", "path": f"/api/v1/validation/{document_version_id}/validate-inline",
         "body": [{"row_id": "r1", "type": "Quality",
                    "company_mapping_quality_name": "Test",
                    "company_mapping_quality_data_type": "xsd:string"}],
         "label": "Validate inline", "category": "Validation"},

        # ─── Validation (4 endpoints) ───
        {"method": "POST", "path": "/api/v1/validation/validate",
         "body": {"sections": []},
         "label": "Full validation (empty)", "category": "Validation"},
        {"method": "POST", "path": "/api/v1/validation/owl/domain-range",
         "body": {"sections": []},
         "label": "OWL domain/range", "category": "Validation"},
        {"method": "POST", "path": "/api/v1/validation/owl/iri-validation",
         "body": {"sections": []},
         "label": "OWL IRI validation", "category": "Validation"},
        {"method": "POST", "path": "/api/v1/validation/shacl/completeness",
         "body": {"sections": []},
         "label": "SHACL completeness", "category": "Validation"},

        # ─── Comparison (5 endpoints) ───
        {"method": "GET", "path": f"/api/v1/comparison/?company_ids={company_id}",
         "label": "Comparison overview", "category": "Comparison"},
        {"method": "GET", "path": "/api/v1/comparison/my-classes",
         "label": "My company classes", "category": "Comparison"},
        {"method": "GET", "path": f"/api/v1/comparison/class-versions?class_uri={TEST_PCA_CLASS_URI}&company_id={company_id}",
         "label": "Class versions", "category": "Comparison"},
        {"method": "GET", "path": f"/api/v1/comparison/export?company_ids={company_id}",
         "label": "Export CSV", "category": "Comparison"},

        # ─── Sections (2 endpoints) ───
        {"method": "GET", "path": f"/api/v1/sections/{document_id}",
         "label": "Get sections", "category": "Sections"},

        # ─── Companies (4 endpoints) ───
        {"method": "GET", "path": "/api/v1/companies/",
         "label": "List companies", "category": "Companies"},
        {"method": "GET", "path": f"/api/v1/companies/{company_id}",
         "label": "Get company", "category": "Companies"},

        # ─── Users (1 endpoint) ───
        {"method": "GET", "path": "/api/v1/users/",
         "label": "List users", "category": "Users"},

        # ─── Export (1 endpoint) ───
        {"method": "GET", "path": f"/api/v1/export/semantic-contract/{document_version_id}",
         "label": "Semantic contract", "category": "Export"},

        # ─── Audit (4 endpoints) ───
        {"method": "GET", "path": "/api/v1/audit/",
         "label": "Audit logs", "category": "Audit"},
        {"method": "GET", "path": "/api/v1/audit/actions",
         "label": "Audit actions", "category": "Audit"},
        {"method": "GET", "path": "/api/v1/audit/types",
         "label": "Audit types", "category": "Audit"},
        {"method": "GET", "path": "/api/v1/audit/users",
         "label": "Audit users", "category": "Audit"},

        # ─── Reviews (1 endpoint) ───
        {"method": "GET", "path": "/api/v1/reviews/queue",
         "label": "Review queue", "category": "Reviews"},

        # ─── Infrastructure (2 endpoints) ───
        {"method": "GET", "path": "/",
         "label": "Root", "category": "Infrastructure"},
        {"method": "GET", "path": "/health",
         "label": "Health check", "category": "Infrastructure"},
    ]

    print(f"\n{len(endpoints)} endpoints × {ITERATIONS} iterations = {len(endpoints) * ITERATIONS} requests\n")
    results = run_benchmark(endpoints, headers)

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