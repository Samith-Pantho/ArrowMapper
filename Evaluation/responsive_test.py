#!/usr/bin/env python3
"""
ArrowMapper Responsive Design Test
=====================================
NFR5 verification: "The UI adapts correctly across viewport widths from
640px to 1920px, with no horizontal overflow, on every key page."

Fully automated with Playwright (headless Chromium) against the live
running system:
  1. Signs up a throwaway regular user via the API and creates a throwaway
     document (needed to render the Document Workspace page).
  2. Logs in through the real UI login form — once as that regular user
     (for the user-only pages) and once as the existing admin account
     (for the admin-only pages), since the app redirects admins away from
     user routes and non-admins away from admin routes.
  3. For every (page, breakpoint) pair: resizes the viewport, navigates,
     and checks for horizontal overflow (document.documentElement.scrollWidth
     > viewport width) as an objective responsiveness signal.
  4. Saves a JSON results file + a markdown report.
  5. Cleans up the throwaway document.

Usage:
    python responsive_test.py

Prereqs (install these yourself first):
    pip install playwright requests
    playwright install chromium
"""

import json
import os
import time
import uuid

import requests
from playwright.sync_api import sync_playwright

FRONTEND_URL = "http://localhost:5000"
API_BASE_URL = "http://localhost:8000"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "NFR5_results")

ADMIN_EMAIL = "admin@admin.com"
ADMIN_PASSWORD = "admin"
TEST_USER_PASSWORD = "Nfr5Test!2026"

BREAKPOINTS = [
    {"label": "Mobile", "width": 640, "height": 900},
    {"label": "Tablet", "width": 1024, "height": 900},
    {"label": "Laptop", "width": 1440, "height": 900},
    {"label": "Desktop", "width": 1920, "height": 1080},
]


def api_signup_throwaway_user():
    """Create a fresh, disposable non-admin user and return (email, auth_headers)."""
    companies = requests.get(f"{API_BASE_URL}/api/v1/auth/companies").json()
    non_system = [c for c in companies if c.get("company_name") != "System"]
    if not non_system:
        raise RuntimeError("No non-System company available to sign up a throwaway user")
    company_id = non_system[0]["company_id"]

    email = f"nfr5-{uuid.uuid4().hex[:8]}@example.com"
    resp = requests.post(f"{API_BASE_URL}/api/v1/auth/signup", json={
        "email": email,
        "password": TEST_USER_PASSWORD,
        "full_name": "NFR5 Responsive Test User",
        "company_id": company_id,
    })
    resp.raise_for_status()
    token = resp.json()["access_token"]
    return email, {"Authorization": f"Bearer {token}"}


def api_create_throwaway_document(headers):
    name = f"NFR5-Responsive-Doc-{uuid.uuid4().hex[:8]}"
    resp = requests.post(f"{API_BASE_URL}/api/v1/documents", headers=headers, json={"document_name": name})
    resp.raise_for_status()
    return resp.json()["document_id"]


def ui_login(page, email, password):
    page.goto(f"{FRONTEND_URL}/login", wait_until="networkidle")
    page.fill("#signin-email", email)
    page.fill("#signin-password", password)
    page.click("#signin-submit")
    page.wait_for_function("() => !window.location.pathname.startsWith('/login')", timeout=20000)


def check(page, path_route, breakpoint):
    page.set_viewport_size({"width": breakpoint["width"], "height": breakpoint["height"]})
    start = time.time()
    page.goto(f"{FRONTEND_URL}{path_route}", wait_until="networkidle", timeout=20000)
    load_time_s = round(time.time() - start, 2)
    page.wait_for_timeout(300)  # let MUI finish any layout/transition animations
    overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 1")
    return load_time_s, overflow


def generate_markdown_report(result, path):
    breakpoints = result["breakpoints"]
    lines = [
        "# NFR5: Responsive Design — Results",
        "",
        f"**Result: {result['summary']['passed']}/{result['summary']['total_checks']} checks passed** — "
        f"{'PASS' if result['summary']['overall_pass'] else 'FAIL'}",
        "",
        "| Page | " + " | ".join(f"{bp['width']}px ({bp['label']})" for bp in breakpoints) + " |",
        "|------|" + "|".join(["------"] * len(breakpoints)) + "|",
    ]
    for pg in result["pages"]:
        cells = ["✓ Responsive" if bp["pass"] else "✗ Horizontal overflow" for bp in pg["breakpoints"]]
        lines.append(f"| {pg['name']} | " + " | ".join(cells) + " |")

    failures = [(pg["name"], bp) for pg in result["pages"] for bp in pg["breakpoints"] if not bp["pass"]]
    if failures:
        lines += ["## Failures", ""]
        for name, bp in failures:
            lines.append(f"- **{name}** at {bp['width']}px: horizontal overflow detected")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Markdown report saved to {path}")


def main():
    print("=" * 70)
    print("ArrowMapper Responsive Design Benchmark (NFR5)")
    print("=" * 70)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("\nSigning up throwaway user + document for user-only pages...")
    user_email, user_api_headers = api_signup_throwaway_user()
    document_id = api_create_throwaway_document(user_api_headers)
    print(f"  user={user_email} document_id={document_id}")

    page_groups = [
        {"group": "public", "login": None, "pages": [
            {"name": "Login", "path": "/login"},
        ]},
        {"group": "user", "login": (user_email, TEST_USER_PASSWORD), "pages": [
            {"name": "Document Dashboard", "path": "/dashboard"},
            {"name": "Document Workspace", "path": f"/documents/{document_id}"},
            {"name": "Cross-Company Comparison", "path": "/comparison"},
        ]},
        {"group": "admin", "login": (ADMIN_EMAIL, ADMIN_PASSWORD), "pages": [
            {"name": "Ontology Management", "path": "/admin/ontology"},
            {"name": "Ontology Builder", "path": "/admin/ontology-builder"},
        ]},
    ]

    all_pages_results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for group in page_groups:
            context = browser.new_context()
            page = context.new_page()
            if group["login"]:
                email, password = group["login"]
                print(f"\nLogging in as {email} for '{group['group']}' pages...")
                ui_login(page, email, password)

            for pg in group["pages"]:
                print(f"\n{pg['name']} ({pg['path']}):")
                page_result = {"name": pg["name"], "path": pg["path"], "group": group["group"], "breakpoints": []}
                for bp in BREAKPOINTS:
                    load_time_s, overflow = check(page, pg["path"], bp)
                    passed = not overflow
                    print(f"  {bp['label']:8s} {bp['width']:>4}px -> "
                          f"{'PASS' if passed else 'FAIL'} (horizontal_overflow={overflow}, load={load_time_s}s)")
                    page_result["breakpoints"].append({
                        "label": bp["label"], "width": bp["width"], "height": bp["height"],
                        "horizontal_overflow": overflow, "pass": passed,
                        "load_time_s": load_time_s,
                    })
                all_pages_results.append(page_result)
            context.close()
        browser.close()

    total = sum(len(pg["breakpoints"]) for pg in all_pages_results)
    passed = sum(1 for pg in all_pages_results for bp in pg["breakpoints"] if bp["pass"])

    result = {
        "breakpoints": BREAKPOINTS,
        "pages": all_pages_results,
        "summary": {
            "total_checks": total,
            "passed": passed,
            "failed": total - passed,
            "overall_pass": passed == total,
        },
    }

    json_path = os.path.join(OUTPUT_DIR, "NFR5_Responsive_Results.json")
    with open(json_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\nResults saved to {json_path}")

    generate_markdown_report(result, path=os.path.join(OUTPUT_DIR, "NFR5_Responsive_Results.md"))

    print("\nCleaning up throwaway document...")
    requests.delete(f"{API_BASE_URL}/api/v1/documents/{document_id}", headers=user_api_headers)

    print(f"\n{passed}/{total} checks passed | NFR5: {'PASS' if passed == total else 'FAIL'}")
    if passed != total:
        print("Failures:")
        for pg in all_pages_results:
            for bp in pg["breakpoints"]:
                if not bp["pass"]:
                    print(f"  - {pg['name']} at {bp['width']}px: horizontal overflow detected")


if __name__ == "__main__":
    main()
