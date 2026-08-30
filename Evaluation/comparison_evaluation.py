#!/usr/bin/env python3
"""
Cross-Company Comparison Evaluation — Claim 4
================================================
Backs the thesis's Claim 4 (three-step drill-down, outer-join alignment with
N/A sentinels, CSV export fidelity).

Fully automated against the live running system:
  1. Logs in as admin only long enough to get-or-create "Company A" and
     "Company B" tenants (reused across runs if they already exist), then
     signs up a fresh throwaway user in each (avoids reusing/rate-limiting
     fixed test accounts across repeated runs).
  2. As Company A, saves one document with four qualities on Centrifugal
     Pump; as Company B, saves one document with three qualities on the
     same class — two qualities shared with Company A (rotational speed,
     mass flow, under different internal names), two/one exclusive to each
     side. Real applicable Centrifugal Pump qualities are discovered at
     runtime (GET /api/v1/ontology/class-mappings) and bound to these five
     logical roles, rather than hard-coding guessed PCA URIs.
  3. Drives the three-step drill-down exactly as the Comparison screen
     does: GET /comparison/my-classes, GET /comparison/class-versions
     (once per company_id — the endpoint takes company_id as an explicit
     query param, so seeing Company B's versions from Company A's session
     is the app's actual peer-visibility design, not a bug being probed),
     GET /comparison/version-class-data for each side.
  4. Builds the outer join of the two version-class-data payloads keyed by
     PCA URI and checks it against the expected 5-row table (N/A for the
     side that has no mapping).
  5. Calls POST /comparison/export for the same worked example and checks
     the actual returned CSV: this backend (comparison_service.py
     get_comparison_export / _build_property_section) emits a
     "Class: <label>" title row, a "Quality Properties" title row, a
     header row, one data row per PCA-URI union member, and a blank
     separator row — with literal "N/A" (never an empty string) in every
     cell of a company's column group for a quality it doesn't map. That
     is checked directly against the parsed CSV rather than against the
     simpler fixed 6-row/6-column shape assumed in the planning doc, since
     the live backend's export format is the source of truth.
  6. Archives both evaluation documents and writes five artefacts to
     Evaluation/comparison_evaluation_output/.

Usage:
    python comparison_evaluation.py

Prereqs: pip install requests
  - Backend up (docker compose up -d), all services healthy.
  - Seed admin account admin@admin.com / admin exists (System company).
  - PCA RDL ontology loaded (GET /api/v1/ontology/status reports "ready").
  - Centrifugal_pump_20260721_125134.ttl uploaded to GraphDB, so the
    Centrifugal Pump class (PCA_100004064) has at least 5 applicable
    quality restrictions to bind roles to.
"""

import csv
import io
import json
import os
import sys
import uuid
from datetime import datetime

import requests

BASE_URL = "http://localhost:8000"
ADMIN_EMAIL = "admin@admin.com"
ADMIN_PASSWORD = "admin"
THROWAWAY_USER_PASSWORD = "ComparisonEval!2026"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "comparison_evaluation_output")

CENTRIFUGAL_PUMP_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064"
CENTRIFUGAL_PUMP_LABEL = "Centrifugal Pump"

# Explicit, name-based role -> PCA quality label binding. Every label here is verified to
# exist among the qualities Centrifugal Pump's ontology returns (see
# Evaluation/ontology_verification_output/ontology_verification_report.json). Do not replace
# this with a positional zip(ROLES, qualities) — the API returns qualities alphabetically, so
# a positional binding pairs each role with whichever quality happens to sort into that slot
# (e.g. "acceleration" for rotational_speed), producing a physically incoherent fixture even
# though every row still passes the app's URI/domain-range checks (examiner finding CH7-007).
ROLE_TO_PCA_LABEL = {
    "rotational_speed":    "angular speed",
    "mass_flow":           "mass flow",
    "pressure":            "pressure",
    "outlet_temperature":  "thermodynamic temperature",
    "vibration_amplitude": "velocity",  # ISO 10816 measures vibration severity as a velocity (mm/s)
}

# Which roles each company maps, and the internal name/URI/unit/dataType they use.
COMPANY_A_ROLES = ["rotational_speed", "mass_flow", "pressure", "outlet_temperature"]
COMPANY_B_ROLES = ["rotational_speed", "mass_flow", "vibration_amplitude"]

COMPANY_A_INTERNAL = {
    "rotational_speed": {"name": "rpm_shaft", "unit": "rpm", "dtype": "xsd:float"},
    "mass_flow": {"name": "mass_flow_kgs", "unit": "kg/s", "dtype": "xsd:float"},
    "pressure": {"name": "pressure_out", "unit": "bar", "dtype": "xsd:float"},
    "outlet_temperature": {"name": "temp_out", "unit": "degC", "dtype": "xsd:float"},
}
COMPANY_B_INTERNAL = {
    "rotational_speed": {"name": "speedRPM", "unit": "rpm", "dtype": "xsd:float"},
    "mass_flow": {"name": "flowMass", "unit": "kg/s", "dtype": "xsd:float"},
    "vibration_amplitude": {"name": "vibrationAmp", "unit": "mm/s", "dtype": "xsd:float"},
}


class Prerequisite(Exception):
    """Raised when a hard prerequisite is missing; caught in main() -> exit 3."""


def request(method, path, headers=None, json_body=None, params=None, timeout=20):
    try:
        return requests.request(method, f"{BASE_URL}{path}", headers=headers, json=json_body, params=params, timeout=timeout)
    except requests.exceptions.ConnectionError as e:
        print(f"\n[ERROR] Cannot reach backend at {BASE_URL}: {e}")
        print("        Run `docker compose up -d` and confirm all four services are healthy.")
        sys.exit(1)


def get_admin_token():
    resp = request("POST", "/api/v1/auth/login", json_body={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD})
    if resp.status_code == 429:
        print("\n[ERROR] Login rate-limited: five failed attempts within 15 minutes trips a lockout.")
        print("        Wait 15 minutes and re-run, or use a different reference workstation.")
        sys.exit(2)
    resp.raise_for_status()
    return resp.json()["access_token"]


def get_or_create_company(name):
    """Reuse an existing tenant of this name if present; otherwise create one as admin."""
    resp = request("GET", "/api/v1/auth/companies")
    resp.raise_for_status()
    for c in resp.json():
        if c["company_name"].strip().lower() == name.strip().lower():
            return c["company_id"], False

    admin_token = get_admin_token()
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    resp = request("POST", "/api/v1/companies/", headers=admin_headers, json_body={"company_name": name})
    resp.raise_for_status()
    return resp.json()["company_id"], True


def signup_throwaway_user(company_id, label):
    email = f"comparison-eval-{label.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    resp = request("POST", "/api/v1/auth/signup", json_body={
        "email": email,
        "password": THROWAWAY_USER_PASSWORD,
        "full_name": f"Comparison Evaluation User {label}",
        "company_id": company_id,
    })
    resp.raise_for_status()
    body = resp.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, email, body["user"]["user_id"]


def check_ontology_ready(headers):
    resp = request("GET", "/api/v1/ontology/status", headers=headers)
    resp.raise_for_status()
    status_data = resp.json()
    if status_data.get("status") == "unavailable":
        raise Prerequisite(
            f"Ontology status is 'unavailable' — GraphDB/PCA RDL isn't ready: "
            f"{status_data.get('error', 'no detail')}. Provision the 'pca_rdl' GraphDB repository "
            f"and upload the PCA RDL ontology, then re-run."
        )
    print(f"  Ontology status: {status_data.get('status')} ({status_data.get('pca_class_count', '?')} classes loaded)")


def bind_roles(qualities):
    """Bind logical roles to real qualities by exact PCA label match — never positionally.
    Fails loudly (raises Prerequisite) rather than silently falling back to a positional
    pairing, so a future ontology revision breaks the run instead of quietly producing a
    fresh set of physically nonsensical pairings."""
    by_label = {q["label"]: q for q in qualities}
    bound, missing = {}, []
    for role, label in ROLE_TO_PCA_LABEL.items():
        q = by_label.get(label)
        if q is None:
            missing.append(label)
            continue
        bound[role] = {"pcaUri": q["quality"], "pcaName": q["label"]}
        print(f"  Role '{role}' bound to {q['label']} ({q['quality']})")
    if missing:
        raise Prerequisite(
            "Centrifugal Pump is missing the quality label(s) required for the worked "
            f"example: {', '.join(missing)}. Confirm Centrifugal_pump_20260721_125134.ttl "
            "is uploaded to GraphDB."
        )
    return bound


def discover_roles(headers):
    """Fetch Centrifugal Pump's applicable qualities and bind them to logical roles by label
    (see bind_roles), so pcaUri/pcaName are always valid against the live ontology."""
    resp = request("GET", "/api/v1/ontology/class-mappings", headers=headers, params={"class_uri": CENTRIFUGAL_PUMP_URI})
    resp.raise_for_status()
    qualities = resp.json().get("qualities", [])
    return bind_roles(qualities)


def create_document(headers, name):
    resp = request("POST", "/api/v1/documents", headers=headers, json_body={"document_name": name})
    resp.raise_for_status()
    return resp.json()["document_id"]


def quality_row(role, bound_roles, internal_cfg):
    b = bound_roles[role]
    return {
        "pcaName": b["pcaName"],
        "pcaUri": b["pcaUri"],
        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
        "internalName": internal_cfg["name"],
        "internalUri": f"http://example.org/{internal_cfg['name'].lower()}",
        "internalUnit": internal_cfg["unit"],
        "dataType": internal_cfg["dtype"],
        "status": "",
    }


def save_version(headers, doc_id, quality_rows):
    payload = {"content_json": {"sections": [{
        "pcaClass": {"classUri": CENTRIFUGAL_PUMP_URI, "classLabel": CENTRIFUGAL_PUMP_LABEL},
        "qualities": quality_rows,
        "activities": [],
    }]}}
    resp = request("PUT", f"/api/v1/documents/{doc_id}/versions", headers=headers, json_body=payload)
    resp.raise_for_status()
    return resp.json()


def main():
    print("=" * 70)
    print("Cross-Company Comparison Evaluation (Claim 4)")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print("=" * 70)

    raw = {"timestamp": datetime.now().isoformat(), "phases": {}}
    failures = []

    try:
        # ─── Phase 1 & 2: Setup + seed both companies ────────────────────
        print("\n[1/6] Setup — Company A + Company B tenants and users...")
        company_a_id, a_created = get_or_create_company("Company A")
        company_b_id, b_created = get_or_create_company("Company B")
        headers_a, email_a, user_a_id = signup_throwaway_user(company_a_id, "A")
        headers_b, email_b, user_b_id = signup_throwaway_user(company_b_id, "B")
        print(f"  Company A: {company_a_id} ({'created' if a_created else 'reused existing'})")
        print(f"  Company B: {company_b_id} ({'created' if b_created else 'reused existing'})")
        print(f"  Throwaway users: {email_a} / {email_b}")

        check_ontology_ready(headers_a)
        bound_roles = discover_roles(headers_a)
        role_by_uri = {b["pcaUri"]: role for role, b in bound_roles.items()}

        print("\n[2/6] Seeding both companies' documents...")
        doc_a_name = f"Comparison Eval Doc A {uuid.uuid4().hex[:8]}"
        doc_a_id = create_document(headers_a, doc_a_name)
        rows_a = [quality_row(r, bound_roles, COMPANY_A_INTERNAL[r]) for r in COMPANY_A_ROLES]
        save_a = save_version(headers_a, doc_a_id, rows_a)
        h_a = save_a["document_history_id"]
        print(f"  Company A doc: {doc_a_id}, version: {h_a} ({len(rows_a)} qualities)")

        doc_b_name = f"Comparison Eval Doc B {uuid.uuid4().hex[:8]}"
        doc_b_id = create_document(headers_b, doc_b_name)
        rows_b = [quality_row(r, bound_roles, COMPANY_B_INTERNAL[r]) for r in COMPANY_B_ROLES]
        save_b = save_version(headers_b, doc_b_id, rows_b)
        h_b = save_b["document_history_id"]
        print(f"  Company B doc: {doc_b_id}, version: {h_b} ({len(rows_b)} qualities)")

        raw["phases"]["setup"] = {
            "company_a_id": company_a_id, "company_a_created": a_created, "user_a_email": email_a,
            "company_b_id": company_b_id, "company_b_created": b_created, "user_b_email": email_b,
            "doc_a_id": doc_a_id, "doc_a_name": doc_a_name, "h_a": h_a,
            "doc_b_id": doc_b_id, "doc_b_name": doc_b_name, "h_b": h_b,
            "bound_roles": bound_roles,
        }

        # ─── Phase 3: Three-step drill-down ──────────────────────────────
        print("\n[3/6] Three-step drill-down (as Company A)...")

        # Step 1: my-classes
        resp = request("GET", "/api/v1/comparison/my-classes", headers=headers_a)
        resp.raise_for_status()
        my_classes = resp.json()
        step1_class = next((c for c in my_classes if c["class_uri"] == CENTRIFUGAL_PUMP_URI), None)
        step1_pass = step1_class is not None
        print(f"  Step 1 GET /comparison/my-classes: Centrifugal Pump present = {step1_pass}")
        if not step1_pass:
            failures.append("phase3.step1: Centrifugal Pump not found in Company A's my-classes")

        # Step 2: class-versions, once per company_id (the endpoint's actual
        # signature — the app's own cross-company visibility, not a leak being probed)
        resp = request("GET", "/api/v1/comparison/class-versions", headers=headers_a,
                        params={"class_uri": CENTRIFUGAL_PUMP_URI, "company_id": company_a_id})
        resp.raise_for_status()
        versions_a_side = resp.json()
        resp = request("GET", "/api/v1/comparison/class-versions", headers=headers_a,
                        params={"class_uri": CENTRIFUGAL_PUMP_URI, "company_id": company_b_id})
        resp.raise_for_status()
        versions_b_side = resp.json()
        h_a_present = any(v["version_id"] == h_a for v in versions_a_side)
        h_b_present = any(v["version_id"] == h_b for v in versions_b_side)
        step2_pass = h_a_present and h_b_present
        print(f"  Step 2 GET /comparison/class-versions: hA present={h_a_present}, hB present (peer visibility)={h_b_present}")
        if not step2_pass:
            failures.append(f"phase3.step2: hA present={h_a_present}, hB present={h_b_present}")

        # Step 3: version-class-data, once per version
        resp = request("GET", "/api/v1/comparison/version-class-data", headers=headers_a,
                        params={"version_id": h_a, "class_uri": CENTRIFUGAL_PUMP_URI})
        resp.raise_for_status()
        data_a = resp.json()
        resp = request("GET", "/api/v1/comparison/version-class-data", headers=headers_a,
                        params={"version_id": h_b, "class_uri": CENTRIFUGAL_PUMP_URI})
        resp.raise_for_status()
        data_b = resp.json()
        step3_pass = data_a.get("found") and data_b.get("found")
        print(f"  Step 3 GET /comparison/version-class-data: A found={data_a.get('found')}, B found={data_b.get('found')}")
        if not step3_pass:
            failures.append(f"phase3.step3: A found={data_a.get('found')}, B found={data_b.get('found')}")

        raw["phases"]["phase3_drilldown"] = {
            "step1_my_classes": my_classes, "step1_pass": step1_pass,
            "step2_versions_company_a": versions_a_side, "step2_versions_company_b": versions_b_side,
            "step2_h_a_present": h_a_present, "step2_h_b_present": h_b_present,
            "step3_data_a": data_a, "step3_data_b": data_b, "step3_pass": step3_pass,
        }

        # ─── Phase 4: Outer-join alignment ───────────────────────────────
        print("\n[4/6] Building outer join of the two version-class-data payloads...")
        a_by_uri = {q["pca_uri"]: q for q in data_a.get("qualities", [])}
        b_by_uri = {q["pca_uri"]: q for q in data_b.get("qualities", [])}
        all_uris = list(dict.fromkeys(list(a_by_uri.keys()) + list(b_by_uri.keys())))

        outer_join_rows = []
        for uri in all_uris:
            role = role_by_uri.get(uri, "?")
            a_entry = a_by_uri.get(uri)
            b_entry = b_by_uri.get(uri)
            observed_a = a_entry["internal_name"] if a_entry else "N/A"
            observed_b = b_entry["internal_name"] if b_entry else "N/A"
            expected_a = COMPANY_A_INTERNAL.get(role, {}).get("name", "N/A") if role in COMPANY_A_ROLES else "N/A"
            expected_b = COMPANY_B_INTERNAL.get(role, {}).get("name", "N/A") if role in COMPANY_B_ROLES else "N/A"
            match = (observed_a == expected_a) and (observed_b == expected_b)
            outer_join_rows.append({
                "role": role, "pca_name": (a_entry or b_entry)["pca_name"], "pca_uri": uri,
                "company_a_internal": observed_a, "company_b_internal": observed_b,
                "expected_company_a_internal": expected_a, "expected_company_b_internal": expected_b,
                "match": match,
            })
            print(f"  {role:20s} A={observed_a:16s} B={observed_b:16s} match={match}")
            if not match:
                failures.append(f"phase4.{role}.match is False (expected A={expected_a}/B={expected_b}, got A={observed_a}/B={observed_b})")

        row_count_pass = len(outer_join_rows) == 5
        if not row_count_pass:
            failures.append(f"phase4.row_count is {len(outer_join_rows)}, expected 5")

        raw["phases"]["phase4_outer_join"] = {"rows": outer_join_rows, "row_count_pass": row_count_pass}

        # ─── Phase 5: CSV export ─────────────────────────────────────────
        print("\n[5/6] Exporting comparison CSV...")
        export_items = [
            {"company_id": company_a_id, "document_id": doc_a_id, "version_id": h_a, "class_uri": CENTRIFUGAL_PUMP_URI},
            {"company_id": company_b_id, "document_id": doc_b_id, "version_id": h_b, "class_uri": CENTRIFUGAL_PUMP_URI},
        ]
        resp = request("POST", "/api/v1/comparison/export", headers=headers_a, json_body={"items": export_items})
        resp.raise_for_status()
        csv_text = resp.text
        csv_rows = list(csv.reader(io.StringIO(csv_text)))

        header_idx = next((i for i, r in enumerate(csv_rows) if r[:2] == ["PCA Name", "PCA URI"]), None)
        csv_header = csv_rows[header_idx] if header_idx is not None else []
        data_rows = []
        if header_idx is not None:
            for r in csv_rows[header_idx + 1:]:
                if not any(cell.strip() for cell in r):
                    break
                data_rows.append(r)

        csv_row_count = len(csv_rows)
        csv_column_set = csv_header
        csv_na_sentinel_count = sum(cell == "N/A" for row in csv_rows for cell in row)
        csv_quality_row_count_pass = len(data_rows) == 5

        # Every cell must be a literal "N/A" string for a missing mapping,
        # never an empty string standing in for it.
        na_never_blank = True
        for row in data_rows:
            for cell, header_cell in zip(row, csv_header):
                if "Internal" in header_cell or "Data Type" in header_cell or "Unit" in header_cell:
                    if cell.strip() == "" and header_idx is not None:
                        na_never_blank = False

        csv_matches_expected = (
            header_idx is not None and csv_quality_row_count_pass and csv_na_sentinel_count > 0 and na_never_blank
        )
        print(f"  CSV total rows (incl. title/header/blank): {csv_row_count}")
        print(f"  CSV header: {csv_header}")
        print(f"  Quality data rows: {len(data_rows)} (expected 5)")
        print(f"  'N/A' sentinel occurrences: {csv_na_sentinel_count}")
        print(f"  N/A never rendered as blank: {na_never_blank}")
        print(f"  csv_matches_expected: {csv_matches_expected}")
        if not csv_matches_expected:
            failures.append("phase5.csv_matches_expected is False")
        if header_idx is None:
            failures.append("phase5: could not locate 'PCA Name'/'PCA URI' header row in exported CSV")

        raw["phases"]["phase5_csv_export"] = {
            "export_items": export_items,
            "csv_row_count": csv_row_count,
            "csv_column_set": csv_column_set,
            "csv_quality_data_row_count": len(data_rows),
            "csv_na_sentinel_count": csv_na_sentinel_count,
            "na_never_blank": na_never_blank,
            "csv_matches_expected": csv_matches_expected,
            "note": (
                "Actual export format (comparison_service.py:_build_property_section) differs from the "
                "planning doc's simplified 6-row/6-column assumption: it emits a 'Class: <label>' title row, "
                "a 'Quality Properties' title row, a header row, one row per PCA URI, and a blank separator "
                "row, with 4 'N/A' cells (Internal Name, Internal URI, Data Type, Unit) per missing company "
                "mapping rather than 2. This script asserts against that real, current behaviour."
            ),
        }

        # ─── Phase 6: Teardown ───────────────────────────────────────────
        print("\n[6/6] Archiving evaluation documents...")
        request("DELETE", f"/api/v1/documents/{doc_a_id}", headers=headers_a).raise_for_status()
        request("DELETE", f"/api/v1/documents/{doc_b_id}", headers=headers_b).raise_for_status()
        print("  Both documents archived.")

    except Prerequisite as e:
        print(f"\n[ERROR] Missing prerequisite: {e}")
        sys.exit(3)

    # ─── Write outputs ───────────────────────────────────────────────────
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    all_pass = not failures
    raw["overall_pass"] = all_pass
    raw["failures"] = failures

    raw_path = os.path.join(OUTPUT_DIR, "comparison_evaluation_raw.json")
    with open(raw_path, "w") as f:
        json.dump(raw, f, indent=2, default=str)
    print(f"\nRaw output saved to {raw_path}")

    exported_csv_path = os.path.join(OUTPUT_DIR, "exported_comparison.csv")
    with open(exported_csv_path, "w", newline="") as f:
        f.write(csv_text)
    print(f"Exported CSV saved to {exported_csv_path}")

    drilldown_path = os.path.join(OUTPUT_DIR, "drilldown_table.csv")
    with open(drilldown_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Step", "Endpoint", "Result"])
        p3 = raw["phases"].get("phase3_drilldown", {})
        writer.writerow(["1 — my-classes", "GET /comparison/my-classes", p3.get("step1_pass")])
        writer.writerow(["2 — class-versions (Company A)", "GET /comparison/class-versions?company_id=A",
                          p3.get("step2_h_a_present")])
        writer.writerow(["2 — class-versions (Company B)", "GET /comparison/class-versions?company_id=B",
                          p3.get("step2_h_b_present")])
        writer.writerow(["3 — version-class-data", "GET /comparison/version-class-data", p3.get("step3_pass")])
    print(f"Drilldown table saved to {drilldown_path}")

    outer_join_path = os.path.join(OUTPUT_DIR, "outer_join_table.csv")
    with open(outer_join_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Quality (PCA URI)", "Company A internal", "Company B internal", "Match"])
        for row in raw["phases"].get("phase4_outer_join", {}).get("rows", []):
            writer.writerow([f"{row['pca_name']} ({row['pca_uri']})", row["company_a_internal"],
                              row["company_b_internal"], row["match"]])
    print(f"Outer join table saved to {outer_join_path}")

    summary_lines = [
        "# Cross-Company Comparison Evaluation — Results (Claim 4)",
        "",
        f"**Overall result: {'PASS' if all_pass else 'FAIL'}**",
        "",
        "| Assertion | Result |",
        "|---|---|",
    ]
    if "phase3_drilldown" in raw["phases"]:
        p3 = raw["phases"]["phase3_drilldown"]
        summary_lines.append(f"| Step 1 — Centrifugal Pump in my-classes | {p3['step1_pass']} |")
        summary_lines.append(f"| Step 2 — hA/hB visible via class-versions | {p3['step2_h_a_present']}/{p3['step2_h_b_present']} |")
        summary_lines.append(f"| Step 3 — version-class-data found (A/B) | {p3['step3_pass']} |")
    if "phase4_outer_join" in raw["phases"]:
        for row in raw["phases"]["phase4_outer_join"]["rows"]:
            summary_lines.append(f"| Outer join — {row['pca_name']} | A={row['company_a_internal']}, B={row['company_b_internal']}, match={row['match']} |")
    if "phase5_csv_export" in raw["phases"]:
        p5 = raw["phases"]["phase5_csv_export"]
        summary_lines.append(f"| CSV quality data rows (5 expected) | {p5['csv_quality_data_row_count']} |")
        summary_lines.append(f"| CSV N/A sentinel occurrences | {p5['csv_na_sentinel_count']} |")
        summary_lines.append(f"| CSV N/A never rendered blank | {p5['na_never_blank']} |")
        summary_lines.append(f"| CSV matches expected | {p5['csv_matches_expected']} |")

    if failures:
        summary_lines += ["", "## Failures", ""]
        for f_ in failures:
            summary_lines.append(f"- {f_}")

    summary_path = os.path.join(OUTPUT_DIR, "comparison_evaluation_summary.md")
    with open(summary_path, "w") as f:
        f.write("\n".join(summary_lines) + "\n")
    print(f"Summary saved to {summary_path}")

    print(f"\n{'=' * 70}")
    print(f"DONE — overall {'PASS' if all_pass else 'FAIL'}")
    print(f"{'=' * 70}")
    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
