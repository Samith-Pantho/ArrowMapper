#!/usr/bin/env python3
"""
ArrowMapper Company Data Isolation Test
=========================================
NFR3 verification: "No standard user shall be able to read or write data
belonging to another company."

Administrators see across tenants only where their own areas require it:
ontology loading, company management, and cross-tenant audit review. They do
not reach the document, comparison or validation routes at all — those are
gated by get_standard_user, which refuses an administrator with 403. Probe 12
below states that outcome explicitly rather than leaving it as an unstated
assumption behind the other eleven "must be blocked" probes.

Fully automated against the live running system:
  1. Signs in as the two standard accounts, one per tenant; their own companies
     become Company A and Company B.
  2. Signs up one throwaway user in Company A that is promoted to the "admin"
     role, used only by probe 12.
  3. The two standard users each create a throwaway document.
  4. Company A's standard user then probes Company B's resources (and vice
     versa where relevant) across every endpoint that touches company-owned
     data — these must all be blocked.
  5. Company A's *admin* user then requests Company B's document directly —
     this must be refused (403), since administrators are barred from the
     document routes outright.
  6. Each probe's actual result is recorded — no assumptions, only what the
     live system actually returns.
  7. Cleans up the throwaway documents it created.

Usage:
    python company_isolation_test.py

Prereqs: pip install requests tabulate matplotlib
"""

import os
import json
import uuid
from urllib.parse import quote

import requests
from tabulate import tabulate
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from db_test_cleanup import get_connection, hard_delete_documents, hard_delete_users

PROBE_CLASS_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064"
BASE_URL = "http://localhost:8000"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "NFR3_results")

# ─── UPDATE THESE WITH REAL VALUES ──────────────────────────
LOGIN_EMAIL = "admin@admin.com"
LOGIN_PASSWORD = "admin"
# Probes 1-11 run as this standard account against the peer tenant's data: the
# document and comparison routes they target are gated by get_standard_user and
# refuse an administrator, so an admin principal could not reach them to be
# blocked by tenant scoping.
USER_EMAIL = "a@a.com"
USER_PASSWORD = "a"
PEER_EMAIL = "b@b.com"
PEER_PASSWORD = "b"
# Still needed for the Company A user that gets promoted to admin for probe 12.
TEST_USER_PASSWORD = "Nfr3Test!2026"
# ────────────────────────────────────────────────────────────


def get_admin_token():
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "email": LOGIN_EMAIL, "password": LOGIN_PASSWORD
    })
    resp.raise_for_status()
    data = resp.json()
    return data["access_token"], data["user"]


def login_standard_user(email, password):
    """Sign in as a standard (non-admin) account — one per tenant."""
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "email": email, "password": password
    })
    resp.raise_for_status()
    data = resp.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]


def fetch_company(admin_headers, company_id):
    """Looks the company up directly by id rather than paginating GET /companies
    (default limit=100) and filtering client-side — the companies table
    accumulates throwaway rows from other Evaluation scripts, so a fixed-size
    page can easily miss it once the total exceeds that limit."""
    resp = requests.get(f"{BASE_URL}/api/v1/companies/{company_id}", headers=admin_headers)
    if resp.status_code == 404:
        raise RuntimeError(f"Company {company_id} not found")
    resp.raise_for_status()
    return resp.json()


def signup_throwaway_user(company_id, label):
    """Create a fresh, disposable user in the given company and return its
    auth headers, email, and user_id (the user_id is needed by promote_to_admin)."""
    email = f"nfr3-{label.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    resp = requests.post(f"{BASE_URL}/api/v1/auth/signup", json={
        "email": email,
        "password": TEST_USER_PASSWORD,
        "full_name": f"NFR3 Test User {label}",
        "company_id": company_id,
    })
    resp.raise_for_status()
    data = resp.json()
    token = data["access_token"]
    user_id = data["user"]["user_id"]
    return {"Authorization": f"Bearer {token}"}, email, user_id


def promote_to_admin(system_admin_headers, user_id):
    """Promote a throwaway user to the 'admin' role via the System-admin-only
    role endpoint. get_current_user() re-queries the User row from the database
    on every request rather than trusting the role embedded in the JWT, so the
    existing (pre-promotion) bearer token for this user starts authorizing as
    an admin immediately after this call returns — no re-login required."""
    resp = requests.patch(
        f"{BASE_URL}/api/v1/users/{user_id}/role",
        headers=system_admin_headers,
        json={"role": "admin"},
    )
    resp.raise_for_status()
    return resp.json()


def create_throwaway_document(headers, label):
    """Create a document and return (document_id, document_history_id)."""
    name = f"NFR3-Isolation-Doc-{label}-{uuid.uuid4().hex[:8]}"
    resp = requests.post(f"{BASE_URL}/api/v1/documents", headers=headers, json={"document_name": name})
    resp.raise_for_status()
    document_id = resp.json()["document_id"]

    versions = requests.get(f"{BASE_URL}/api/v1/documents/{document_id}/versions", headers=headers).json()["versions"]
    document_history_id = versions[0]["document_history_id"]
    return document_id, document_history_id


def probe(method, path, headers, json_body=None):
    r = requests.request(method, f"{BASE_URL}{path}", headers=headers, json=json_body, timeout=15)
    try:
        body = r.json()
    except ValueError:
        body = r.text
    return r.status_code, body


def build_tests(company_a, company_b, doc_a, ver_a, doc_b, ver_b, headers_a, headers_admin_a):
    """Probes 1-11 are fired by Company A's *standard* user, targeting Company B's
    resources, and must all be blocked. Probe 12 is fired by a separate user who
    also belongs to Company A but holds the "admin" role, targeting the same
    Company B document — it must be blocked too, because administrators are
    refused by the document routes themselves."""
    return [
        {
            "id": "doc_detail_leak",
            "name": "Document detail",
            "description": "Company A user requests Company B's document by ID",
            "method": "GET", "path": f"/api/v1/documents/{doc_b}",
            "headers": headers_a, "kind": "blocked",
        },
        {
            "id": "doc_versions_leak",
            "name": "Document version history",
            "description": "Company A user lists Company B's document's versions",
            "method": "GET", "path": f"/api/v1/documents/{doc_b}/versions",
            "headers": headers_a, "kind": "blocked",
        },
        {
            "id": "doc_latest_version_leak",
            "name": "Document latest version",
            "description": "Company A user fetches Company B's document's latest version",
            "method": "GET", "path": f"/api/v1/documents/{doc_b}/versions/latest",
            "headers": headers_a, "kind": "blocked",
        },
        {
            "id": "version_detail_blocked",
            "name": "Specific document's version detail",
            "description": "Company A user requests a specific version of Company B's document — must be blocked",
            "method": "GET", "path": f"/api/v1/documents/{doc_b}/versions/{ver_b}",
            "headers": headers_a, "kind": "blocked",
        },
        {
            "id": "doc_export_leak",
            "name": "Document export",
            "description": "Company A user exports Company B's document",
            "method": "GET", "path": f"/api/v1/documents/{doc_b}/export",
            "headers": headers_a, "kind": "blocked",
        },
        {
            "id": "sections_leak",
            "name": "Document sections",
            "description": "Company A user lists sections of Company B's document",
            "method": "GET", "path": f"/api/v1/sections/{doc_b}",
            "headers": headers_a, "kind": "blocked",
        },
        {
            "id": "semantic_contract_leak",
            "name": "Semantic contract export",
            "description": "Company A user exports the semantic contract for Company B's document version",
            "method": "GET", "path": f"/api/v1/export/semantic-contract/{ver_b}",
            "headers": headers_a, "kind": "blocked",
        },
        {
            "id": "document_list_scoping",
            "name": "Document list scoping",
            "description": "Company A user's document list contains only their own document, never Company B's",
            "method": "GET", "path": "/api/v1/documents",
            "headers": headers_a, "kind": "list_scoped",
            "own_id": doc_a, "foreign_id": doc_b,
        },
        {
            "id": "company_detail_blocked",
            "name": "Company detail",
            "description": "Company A user requests Company B's company record",
            "method": "GET", "path": f"/api/v1/companies/{company_b['company_id']}",
            "headers": headers_a, "kind": "blocked",
        },
        {
            "id": "audit_log_leak",
            "name": "Audit log scoping",
            "description": "Company A user filters the audit log by Company B's document ID — must return nothing",
            "method": "GET", "path": f"/api/v1/audit/?entity_id={doc_b}",
            "headers": headers_a, "kind": "audit_scoped",
        },
        {
            "id": "comparison_carveout",
            "name": "Comparison (peer version data)",
            "description": (
                "Company A user requests the mapping rows of Company B's document version. "
                "Cross-company comparison is scoped by version and class rather than by "
                "company (FR21), so this one is not blocked: expected HTTP 200."
            ),
            "method": "GET",
            "path": (
                f"/api/v1/comparison/version-class-data?version_id={ver_b}"
                f"&class_uri={quote(PROBE_CLASS_URI, safe='')}"
            ),
            "headers": headers_a, "kind": "ok_200",
        },
        {
            "id": "admin_blocked_from_document_routes",
            "name": "Admin barred from document routes",
            "description": (
                "An admin belonging to Company A requests Company B's document directly. "
                "The document routes are gated by get_standard_user, which rejects any "
                "administrator outright — so the cross-tenant read is refused before tenant "
                "scoping is even consulted: expected HTTP 403."
            ),
            "method": "GET", "path": f"/api/v1/documents/{doc_b}",
            "headers": headers_admin_a, "kind": "blocked",
        },
    ]


def evaluate(test):
    status, body = probe(test["method"], test["path"], test["headers"])
    kind = test["kind"]

    if kind == "blocked":
        passed = status in (403, 404)
        evidence = f"HTTP {status} (expected 403 or 404)"
    elif kind == "ok_200":
        passed = status == 200
        evidence = f"HTTP {status} (expected 200)"
    elif kind == "list_scoped":
        items = body.get("items", []) if isinstance(body, dict) else []
        ids = [i.get("document_id") for i in items]
        passed = status == 200 and test["own_id"] in ids and test["foreign_id"] not in ids
        evidence = f"HTTP {status}; own doc present={test['own_id'] in ids}; foreign doc present={test['foreign_id'] in ids}"
    elif kind == "mappings_self_consistent":
        own_status, own_body = probe("GET", test["own_path"], test["headers"])
        same = status == own_status == 200 and body == own_body
        passed = same
        q = len(body.get("quality", [])) if isinstance(body, dict) else 0
        p = len(body.get("potential", [])) if isinstance(body, dict) else 0
        evidence = (f"HTTP {status} for B's version vs HTTP {own_status} for A's own version; "
                    f"responses identical={same} ({q} quality / {p} potential rows returned either way)")
    elif kind == "audit_scoped":
        logs = body.get("logs", []) if isinstance(body, dict) else []
        passed = status == 200 and len(logs) == 0
        evidence = f"HTTP {status}; {len(logs)} log row(s) returned for Company B's document (expected 0)"
    else:
        passed = False
        evidence = "unknown test kind"

    return status, body, passed, evidence


def run_all(tests):
    results = []
    for i, t in enumerate(tests, 1):
        print(f"[{i}/{len(tests)}] {t['name']}...", end="", flush=True)
        status, body, passed, evidence = evaluate(t)
        print(f" {'PASS' if passed else 'FAIL'} ({evidence})", flush=True)
        results.append({
            "id": t["id"],
            "name": t["name"],
            "description": t["description"],
            "method": t["method"],
            "path": t["path"],
            "status_code": status,
            "evidence": evidence,
            "pass": passed,
        })
    return results


def generate_isolation_chart(results, path):
    """Heatmap: one row per check, one column per HTTP verb it was probed with,
    cell colored red (leak) / green (isolated), annotated with the status code."""
    import numpy as np
    from matplotlib.colors import ListedColormap

    sorted_results = sorted(results, key=lambda r: r["pass"])
    methods = sorted({r["method"] for r in sorted_results})
    labels = [r["name"] for r in sorted_results]

    matrix = np.full((len(sorted_results), len(methods)), np.nan)
    annot = [["" for _ in methods] for _ in sorted_results]
    for i, r in enumerate(sorted_results):
        j = methods.index(r["method"])
        matrix[i, j] = 1 if r["pass"] else 0
        annot[i][j] = f"{'PASS' if r['pass'] else 'FAIL'}\nHTTP {r['status_code']}"

    cmap = ListedColormap(["#e74c3c", "#2ecc71"])
    fig, ax = plt.subplots(figsize=(2.5 + 2.5 * len(methods), max(4, len(results) * 0.55)))
    masked = np.ma.masked_invalid(matrix)
    ax.imshow(masked, cmap=cmap, vmin=0, vmax=1, aspect="auto")

    ax.set_xticks(range(len(methods)))
    ax.set_xticklabels(methods, fontsize=10, fontweight="bold")
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xticks([x - 0.5 for x in range(1, len(methods))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(labels))], minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="minor", bottom=False, left=False)

    for i in range(len(sorted_results)):
        for j in range(len(methods)):
            if annot[i][j]:
                ax.text(j, i, annot[i][j], ha="center", va="center",
                        fontsize=8, fontweight="bold", color="white")

    ax.set_title("NFR3: Company Data Isolation — per-check result heatmap")
    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Isolation heatmap saved to {path}")


def generate_markdown_report(results, company_a, company_b, path):
    total = len(results)
    passed = sum(1 for r in results if r["pass"])
    lines = [
        "# NFR3: Company Data Isolation — Results",
        "",
        f"**Companies used:** `{company_a['company_name']}` (A) vs `{company_b['company_name']}` (B)",
        "",
        f"**Result: {passed}/{total} checks passed** — "
        f"{'PASS' if passed == total else 'FAIL — cross-company data leak(s) found'}",
        "",
        "| # | Check | Description | HTTP Status | Evidence | Result |",
        "|---|-------|-------------|-------------|----------|--------|",
    ]
    for i, r in enumerate(results, 1):
        result = "PASS" if r["pass"] else "**FAIL**"
        lines.append(
            f"| {i} | {r['name']} | {r['description']} | `{r['method']} {r['path']}` → {r['status_code']} "
            f"| {r['evidence']} | {result} |"
        )

    if passed != total:
        lines += [
            "",
            "## Failures",
            "",
        ]
        for r in results:
            if not r["pass"]:
                lines.append(f"- **{r['name']}** (`{r['method']} {r['path']}`): {r['evidence']}")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Markdown report saved to {path}")


def main():
    print("=" * 70)
    print("ArrowMapper Company Data Isolation Benchmark (NFR3)")
    print("=" * 70)

    admin_token, _ = get_admin_token()
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Each side is whichever tenant its standard account belongs to: both drive the
    # document and comparison routes, which refuse an administrator outright.
    headers_a, user_a = login_standard_user(USER_EMAIL, USER_PASSWORD)
    headers_b, user_b = login_standard_user(PEER_EMAIL, PEER_PASSWORD)
    if user_a["company_id"] == user_b["company_id"]:
        raise RuntimeError(
            f"{USER_EMAIL} and {PEER_EMAIL} are both in company {user_a['company_id']}; "
            "the isolation probes need two distinct tenants to cross."
        )
    company_a = fetch_company(admin_headers, user_a["company_id"])
    company_b = fetch_company(admin_headers, user_b["company_id"])
    print(f"Company A: {company_a['company_name']} ({company_a['company_id']}) — probing as {USER_EMAIL}")
    print(f"Company B: {company_b['company_name']} ({company_b['company_id']}) — held by {PEER_EMAIL}\n")

    # A separate throwaway user, kept apart from headers_a on purpose: headers_a must
    # stay an ordinary "user" for probes 1-11 (the "must be blocked" checks), so the
    # admin-exemption probe gets its own principal that is promoted to admin instead.
    headers_admin_a, email_admin_a, user_id_admin_a = signup_throwaway_user(company_a["company_id"], "A-Admin")
    promote_to_admin(admin_headers, user_id_admin_a)
    print(f"Created throwaway user {email_admin_a} in Company A and promoted it to admin\n")

    doc_a, ver_a = create_throwaway_document(headers_a, "A")
    doc_b, ver_b = create_throwaway_document(headers_b, "B")
    print(f"Company A document: {doc_a}")
    print(f"Company B document: {doc_b}\n")

    tests = build_tests(company_a, company_b, doc_a, ver_a, doc_b, ver_b, headers_a, headers_admin_a)
    results = run_all(tests)

    table_data = [[r["name"], f"{r['method']} {r['path']}", r["status_code"], "PASS" if r["pass"] else "FAIL"]
                  for r in results]
    print("\n" + tabulate(table_data, headers=["Check", "Endpoint", "Status", "Result"], tablefmt="grid"))

    total = len(results)
    passed = sum(1 for r in results if r["pass"])
    print(f"\n{passed}/{total} checks passed | NFR3: {'PASS' if passed == total else 'FAIL'}")
    if passed != total:
        print("Leaks found:")
        for r in results:
            if not r["pass"]:
                print(f"  - {r['name']}: {r['evidence']}")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    json_path = os.path.join(OUTPUT_DIR, "NFR3_Company_Isolation_Results.json")
    with open(json_path, "w") as f:
        json.dump({
            "company_a": company_a,
            "company_b": company_b,
            "results": results,
            "summary": {
                "total_checks": total,
                "passed": passed,
                "failed": total - passed,
                "overall_pass": passed == total,
            },
        }, f, indent=2)
    print(f"Results saved to {json_path}")

    generate_isolation_chart(results, path=os.path.join(OUTPUT_DIR, "NFR3_isolation_chart.png"))

    print("\nHard-deleting throwaway documents and user from the database...")
    conn = get_connection()
    try:
        hard_delete_documents(conn, [doc_a, doc_b])
        hard_delete_users(conn, [user_id_admin_a])
    finally:
        conn.close()
    print("Done.")


if __name__ == "__main__":
    main()
