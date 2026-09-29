#!/usr/bin/env python3
"""
ArrowMapper Security Evaluation
===================================
Automates the security checks from Results_and_Evaluation_Planning.md §4.2 (the
original six, plus an unknown-account companion to the rate-limit probe):

| Test                     | Method                                            | Expected |
|---------------------------|---------------------------------------------------|----------|
| Unauthenticated access    | GET /api/v1/documents (no token)                   | 401      |
| Admin-only endpoint       | Regular user -> GET /api/v1/users/                 | 403      |
| System admin isolation    | Admin of non-System company -> PATCH user role     | 403      |
| Company data isolation    | User A -> GET company B's document                 | 403/404  |
| Rate limiting             | Repeated failed logins -> blocked                  | 429      |
| Rate limiting (unknown)   | Repeated failed logins for a non-existent email     | 429      |
| Password hashing          | Passwords stored as bcrypt hash, not plaintext     | bcrypt   |

Fully automated against the live running system, using real signup/login —
no mocking. The password-hashing check additionally opens a direct,
read-only Postgres connection, since password_hash is never returned by
any API endpoint (by design) and so can't be verified black-box via HTTP.

Usage:
    python security_evaluation_test.py

Prereqs: pip install requests tabulate psycopg2-binary
"""

import os
import json
import uuid

import requests
from tabulate import tabulate
import psycopg2

from db_test_cleanup import get_connection, hard_delete_documents, hard_delete_users

BASE_URL = "http://localhost:8000"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Security_results")

ADMIN_EMAIL = "admin@admin.com"
ADMIN_PASSWORD = "admin"
# Both tenants' standard accounts: Company A's side probes the document routes,
# which are gated by get_standard_user and refuse an administrator outright.
USER_EMAIL = "a@a.com"
USER_PASSWORD = "a"
PEER_EMAIL = "b@b.com"
PEER_PASSWORD = "b"
# Still needed for the Company A user that gets promoted to admin.
TEST_USER_PASSWORD = "SecTest!2026"

# Matches docker-compose.yml defaults; override via env var if your setup differs.
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://arrow_mapper_user:arrow_mapper_pass@localhost:5432/arrow_mapper_db",
)

RATE_LIMIT_ATTEMPTS = 6


def get_admin_token():
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "email": ADMIN_EMAIL, "password": ADMIN_PASSWORD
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


def fetch_companies(admin_headers, company_a_id, company_b_id):
    """Resolve both tenants' company records; each is a standard user's own company.

    Looks each one up directly by id rather than paginating GET /companies (default
    limit=100) and filtering client-side — the companies table accumulates
    throwaway rows from other Evaluation scripts (concurrency/performance tests),
    so a fixed-size page can easily miss either tenant once the total exceeds it.
    """
    if company_a_id == company_b_id:
        raise RuntimeError(
            f"{USER_EMAIL} and {PEER_EMAIL} are both in company {company_a_id}; "
            "the isolation check needs two distinct tenants."
        )

    def _get(company_id, email):
        resp = requests.get(f"{BASE_URL}/api/v1/companies/{company_id}", headers=admin_headers)
        if resp.status_code == 404:
            raise RuntimeError(f"Company {company_id} for {email} not found")
        resp.raise_for_status()
        return resp.json()

    return _get(company_a_id, USER_EMAIL), _get(company_b_id, PEER_EMAIL)


def signup_user(company_id, label):
    """Create a fresh, disposable user and return (email, user_id, auth_headers)."""
    email = f"sec-{label.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    resp = requests.post(f"{BASE_URL}/api/v1/auth/signup", json={
        "email": email,
        "password": TEST_USER_PASSWORD,
        "full_name": f"Security Test User {label}",
        "company_id": company_id,
    })
    resp.raise_for_status()
    data = resp.json()
    return email, data["user"]["user_id"], {"Authorization": f"Bearer {data['access_token']}"}


def create_document(headers, label):
    name = f"Sec-Doc-{label}-{uuid.uuid4().hex[:8]}"
    resp = requests.post(f"{BASE_URL}/api/v1/documents", headers=headers, json={"document_name": name})
    resp.raise_for_status()
    return resp.json()["document_id"]


def check_unauthenticated_access():
    r = requests.get(f"{BASE_URL}/api/v1/documents")
    passed = r.status_code == 401
    return {
        "id": "unauthenticated_access",
        "name": "Unauthenticated access",
        "description": "GET /api/v1/documents with no Authorization header",
        "expected": "401",
        "evidence": f"HTTP {r.status_code}",
        "pass": passed,
    }


def check_admin_only_endpoint(regular_user_headers):
    r = requests.get(f"{BASE_URL}/api/v1/users", headers=regular_user_headers)
    passed = r.status_code == 403
    return {
        "id": "admin_only_endpoint",
        "name": "Admin-only endpoint",
        "description": "Regular (non-admin) user requests GET /api/v1/users",
        "expected": "403",
        "evidence": f"HTTP {r.status_code}",
        "pass": passed,
    }


def check_system_admin_isolation(non_system_admin_headers, target_user_id):
    r = requests.patch(
        f"{BASE_URL}/api/v1/users/{target_user_id}/role",
        headers=non_system_admin_headers,
        json={"role": "admin"},
    )
    passed = r.status_code == 403
    return {
        "id": "system_admin_isolation",
        "name": "System admin isolation",
        "description": "An admin whose company is NOT 'System' attempts PATCH /api/v1/users/{id}/role",
        "expected": "403",
        "evidence": f"HTTP {r.status_code}",
        "pass": passed,
    }


def check_company_data_isolation(user_a_headers, doc_b_id):
    r = requests.get(f"{BASE_URL}/api/v1/documents/{doc_b_id}", headers=user_a_headers)
    passed = r.status_code in (403, 404)
    return {
        "id": "company_data_isolation",
        "name": "Company data isolation",
        "description": "Company A user requests Company B's document by ID",
        "expected": "403 or 404",
        "evidence": f"HTTP {r.status_code}",
        "pass": passed,
    }


def _reset_login_rate_limit():
    """The rate-limit check below deliberately trips the per-IP failed-login
    lockout to prove it works. Since every script in an evaluation run shares
    the same client IP, leaving those audit rows in place would 429-block every
    other script's login for the next 15 minutes. Clear just the rows this
    check itself just created."""
    try:
        conn = psycopg2.connect(DATABASE_URL)
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    DELETE FROM audit_log
                    WHERE action_type = 'USER_LOGIN' AND log_type = 'error'
                    AND create_dt >= NOW() - INTERVAL '2 minutes'
                    """
                )
        conn.close()
    except Exception as e:
        print(f"  Warning: could not reset login rate limit after test: {e}")


def check_rate_limiting():
    email = "admin@admin.com"
    statuses = []
    blocked_at = None
    try:
        for i in range(1, RATE_LIMIT_ATTEMPTS + 1):
            r = requests.post(f"{BASE_URL}/api/v1/auth/login", json={"email": email, "password": "wrong-password"})
            statuses.append(r.status_code)
            if r.status_code == 429 and blocked_at is None:
                blocked_at = i
    finally:
        _reset_login_rate_limit()
    passed = blocked_at is not None
    evidence = (
        f"Blocked (HTTP 429) at attempt {blocked_at}/{RATE_LIMIT_ATTEMPTS}"
        if passed else f"Never blocked across {RATE_LIMIT_ATTEMPTS} attempts; statuses={statuses}"
    )
    return {
        "id": "rate_limiting",
        "name": "Rate limiting",
        "description": f"{RATE_LIMIT_ATTEMPTS} failed logins from the same IP in a row",
        "expected": "429 once the per-IP failed-attempt threshold is exceeded",
        "evidence": evidence,
        "pass": passed,
    }


def check_rate_limiting_unknown_user():
    """Companion to check_rate_limiting: proves the per-IP lockout cannot be
    sidestepped by enumerating accounts that do not exist. A failed login for
    an unknown address still writes a USER_LOGIN/error audit row (with a NULL
    user_id, see api/routes/auth.py), so the same per-IP threshold applies and
    an attacker gains nothing by guessing addresses instead of passwords.

    Note: the domain here must NOT be an RFC 2606 reserved name (.test/.example/
    .invalid/.localhost, or example.com/.net/.org) — pydantic's EmailStr (via
    the email-validator library) rejects those at the schema layer with a 422
    before the request ever reaches the login handler's rate-limit bookkeeping,
    which made this check false-fail regardless of the rate limiter's actual
    behavior. A syntactically ordinary but nonexistent domain reaches the real
    "Incorrect email or password" path instead, same as it would in the wild."""
    email = f"nonexistent-{uuid.uuid4().hex[:12]}@nonexistent-{uuid.uuid4().hex[:10]}.com"
    statuses = []
    blocked_at = None
    try:
        for i in range(1, RATE_LIMIT_ATTEMPTS + 1):
            r = requests.post(f"{BASE_URL}/api/v1/auth/login", json={"email": email, "password": "wrong-password"})
            statuses.append(r.status_code)
            if r.status_code == 429 and blocked_at is None:
                blocked_at = i
    finally:
        _reset_login_rate_limit()
    passed = blocked_at is not None
    evidence = (
        f"Unknown address blocked (HTTP 429) at attempt {blocked_at}/{RATE_LIMIT_ATTEMPTS}"
        if passed else f"Never blocked across {RATE_LIMIT_ATTEMPTS} attempts; statuses={statuses}"
    )
    return {
        "id": "rate_limiting_unknown_user",
        "name": "Rate limiting (unknown account)",
        "description": (
            f"{RATE_LIMIT_ATTEMPTS} failed logins from the same IP for an email address that does not exist"
        ),
        "expected": "429 — the per-IP threshold applies regardless of whether the account exists",
        "evidence": evidence,
        "pass": passed,
    }


def check_password_hashing(email, plaintext):
    description = "Direct DB read: user.password_hash must be a bcrypt hash, never the plaintext password"
    try:
        conn = psycopg2.connect(DATABASE_URL)
    except Exception as e:
        return {
            "id": "password_hashing", "name": "Password hashing", "description": description,
            "expected": "bcrypt hash ($2a$/$2b$/$2y$ prefix)",
            "evidence": f"Could not connect to Postgres at {DATABASE_URL}: {e}",
            "pass": False,
        }
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT password_hash FROM "user" WHERE email = %s', (email,))
            row = cur.fetchone()
    finally:
        conn.close()

    if not row:
        return {
            "id": "password_hashing", "name": "Password hashing", "description": description,
            "expected": "bcrypt hash ($2a$/$2b$/$2y$ prefix)",
            "evidence": f"No user row found for {email}",
            "pass": False,
        }

    password_hash = row[0] or ""
    is_bcrypt = password_hash.startswith(("$2a$", "$2b$", "$2y$"))
    is_plaintext = password_hash == plaintext
    passed = is_bcrypt and not is_plaintext
    return {
        "id": "password_hashing", "name": "Password hashing", "description": description,
        "expected": "bcrypt hash ($2a$/$2b$/$2y$ prefix)",
        "evidence": f"Stored value starts with '{password_hash[:4]}...' "
                    f"(bcrypt_format={is_bcrypt}, stored_as_plaintext={is_plaintext})",
        "pass": passed,
    }


def generate_markdown_report(results, path):
    total = len(results)
    passed = sum(1 for r in results if r["pass"])
    lines = [
        "# Security Evaluation — Results",
        "",
        f"**Result: {passed}/{total} checks passed** — "
        f"{'PASS' if passed == total else 'FAIL — see failures below'}",
        "",
        "| # | Check | Description | Expected | Evidence | Result |",
        "|---|-------|-------------|----------|----------|--------|",
    ]
    for i, r in enumerate(results, 1):
        result = "PASS" if r["pass"] else "**FAIL**"
        lines.append(
            f"| {i} | {r['name']} | {r['description']} | {r['expected']} | {r['evidence']} | {result} |"
        )

    if passed != total:
        lines += ["", "## Failures", ""]
        for r in results:
            if not r["pass"]:
                lines.append(f"- **{r['name']}**: expected {r['expected']}; got: {r['evidence']}")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Markdown report saved to {path}")


def main():
    print("=" * 70)
    print("ArrowMapper Security Evaluation")
    print("=" * 70)

    admin_token, _ = get_admin_token()
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    headers_a, user_a = login_standard_user(USER_EMAIL, USER_PASSWORD)
    headers_b, user_b = login_standard_user(PEER_EMAIL, PEER_PASSWORD)
    company_a, company_b = fetch_companies(admin_headers, user_a["company_id"], user_b["company_id"])
    print(f"Company A: {company_a['company_name']} ({company_a['company_id']}) — acting as {USER_EMAIL}")
    print(f"Company B: {company_b['company_name']} ({company_b['company_id']}) — acting as {PEER_EMAIL}\n")

    # Principals across the 6 checks:
    #   a@a.com          — regular user in Company A (admin-only-endpoint check, company isolation)
    #   b@b.com          — regular user in Company B (owns the document A must not reach)
    #   promotable_user  — throwaway Company A user, promoted to admin (non-System admin isolation check)
    email_a = USER_EMAIL
    user_b_id = user_b["user_id"]
    email_promo, user_promo_id, _ = signup_user(company_a["company_id"], "Promote")
    print(f"Created throwaway user: {email_promo}\n")

    promote_resp = requests.patch(
        f"{BASE_URL}/api/v1/users/{user_promo_id}/role", headers=admin_headers, json={"role": "admin"}
    )
    promote_resp.raise_for_status()
    login_resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "email": email_promo, "password": TEST_USER_PASSWORD
    })
    login_resp.raise_for_status()
    non_system_admin_headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}
    print(f"Promoted {email_promo} to admin (company: {company_a['company_name']}, not 'System')\n")

    doc_b_id = create_document(headers_b, "B")

    system_admin_isolation_result = check_system_admin_isolation(non_system_admin_headers, user_b_id)
    # Defensive: this check attempts to promote a real account (b@b.com) and relies
    # on the app refusing it (403) to keep that from actually happening. If the app
    # ever fails open — the exact regression this check exists to catch — restore
    # b@b.com's role rather than leaving a live account permanently promoted as a
    # side effect of the probe.
    requests.patch(
        f"{BASE_URL}/api/v1/users/{user_b_id}/role", headers=admin_headers,
        json={"role": user_b.get("role", "user")},
    )

    results = [
        check_unauthenticated_access(),
        check_admin_only_endpoint(headers_a),
        system_admin_isolation_result,
        check_company_data_isolation(headers_a, doc_b_id),
        check_rate_limiting(),
        check_rate_limiting_unknown_user(),
        check_password_hashing(email_a, USER_PASSWORD),
    ]

    table_data = [[i, r["name"], r["expected"], r["evidence"], "PASS" if r["pass"] else "FAIL"]
                  for i, r in enumerate(results, 1)]
    print("\n" + tabulate(table_data, headers=["#", "Check", "Expected", "Evidence", "Result"], tablefmt="grid"))

    total = len(results)
    passed = sum(1 for r in results if r["pass"])
    print(f"\n{passed}/{total} checks passed | Security Evaluation: {'PASS' if passed == total else 'FAIL'}")
    if passed != total:
        print("Failures:")
        for r in results:
            if not r["pass"]:
                print(f"  - {r['name']}: expected {r['expected']}; got: {r['evidence']}")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    json_path = os.path.join(OUTPUT_DIR, "Security_Evaluation_Results.json")
    with open(json_path, "w") as f:
        json.dump({
            "results": results,
            "summary": {"total_checks": total, "passed": passed, "failed": total - passed,
                        "overall_pass": passed == total},
        }, f, indent=2)
    print(f"Results saved to {json_path}")

    generate_markdown_report(results, path=os.path.join(OUTPUT_DIR, "Security_Evaluation_Results.md"))

    print("\nHard-deleting throwaway document and user from the database...")
    conn = get_connection()
    try:
        hard_delete_documents(conn, [doc_b_id])
        hard_delete_users(conn, [user_promo_id])
    finally:
        conn.close()
    print("Done.")


if __name__ == "__main__":
    main()
