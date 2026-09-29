#!/usr/bin/env python3
"""
Seed baseline test data — Company A / Company B + a@a.com / b@b.com
=====================================================================
Nearly every other script in Evaluation/ assumes two distinct tenants already
exist: Company A (user a@a.com / password "a") and Company B (user b@b.com /
password "b") — e.g. comparison_evaluation.py, persistence_evaluation.py,
security_evaluation_test.py, company_isolation_test.py, concurrent_users_test.py.

This recreates that baseline through the live API (POST /api/v1/companies,
POST /api/v1/auth/signup) rather than raw SQL, so it goes through the same
validation/password-hashing/audit-logging path a real signup does. Idempotent:
safe to re-run after a `docker compose down -v` wipe, or against a database
that already has some/all of this data — existing companies/users are
detected and skipped rather than duplicated or errored on.

Usage:
    python seed_test_data.py

Prereqs: pip install requests
  - Backend up (docker compose up -d) and healthy.
  - Seed admin account admin@admin.com / admin exists (auto-created by the
    backend on startup — see backend/app/main.py's seed_admin_user()).
"""
import sys

import requests

BASE_URL = "http://localhost:8000"
ADMIN_EMAIL = "admin@admin.com"
ADMIN_PASSWORD = "admin"

COMPANIES = [
    {"company_name": "Company A", "contact_email": "a@company.com", "contact_phone": "+1-555-0101",
     "user_email": "a@a.com", "user_password": "a", "full_name": "User A"},
    {"company_name": "Company B", "contact_email": "b@company.com", "contact_phone": "+1-555-0102",
     "user_email": "b@b.com", "user_password": "b", "full_name": "User B"},
]

DUPLICATE_EMAIL_DETAIL = "User with this email already exists"


def login(email, password):
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={"email": email, "password": password})
    if resp.status_code == 429:
        print("[ERROR] Login rate-limited: five failed attempts within 15 minutes trips a lockout.")
        print("        Wait 15 minutes and re-run, or use a different reference workstation.")
        sys.exit(2)
    resp.raise_for_status()
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def get_or_create_company(admin_headers, company_name, contact_email=None, contact_phone=None):
    resp = requests.get(f"{BASE_URL}/api/v1/companies", headers=admin_headers, params={"limit": 100})
    resp.raise_for_status()
    existing = next((c for c in resp.json() if c["company_name"] == company_name), None)
    if existing:
        print(f"  Company '{company_name}' already exists ({existing['company_id']}) — reusing.")
        return existing["company_id"]

    resp = requests.post(f"{BASE_URL}/api/v1/companies", headers=admin_headers, json={
        "company_name": company_name, "contact_email": contact_email, "contact_phone": contact_phone,
    })
    resp.raise_for_status()
    company = resp.json()
    print(f"  Created company '{company_name}' ({company['company_id']}).")
    return company["company_id"]


def ensure_user(company_id, email, password, full_name):
    resp = requests.post(f"{BASE_URL}/api/v1/auth/signup", json={
        "email": email, "password": password, "full_name": full_name, "company_id": company_id,
    })
    if resp.status_code == 400 and resp.json().get("detail") == DUPLICATE_EMAIL_DETAIL:
        print(f"  User '{email}' already exists — skipping.")
        return
    resp.raise_for_status()
    user_id = resp.json()["user"]["user_id"]
    print(f"  Created user '{email}' ({user_id}) in company {company_id}.")


def main():
    print("=" * 70)
    print("Seeding baseline test data: Company A/B + a@a.com/b@b.com")
    print("=" * 70)

    admin_headers = login(ADMIN_EMAIL, ADMIN_PASSWORD)

    for entry in COMPANIES:
        print(f"\n{entry['company_name']}:")
        company_id = get_or_create_company(
            admin_headers, entry["company_name"], entry["contact_email"], entry["contact_phone"]
        )
        ensure_user(company_id, entry["user_email"], entry["user_password"], entry["full_name"])

    print(f"\n{'=' * 70}\nDone.\n{'=' * 70}")


if __name__ == "__main__":
    main()
