#!/usr/bin/env python3
"""
Persistence & Version-History Evaluation — Claim 2
=====================================================
Backs the thesis's Claim 2 (immutable versioning, previous_history_id chain
reconstruction, diff classification, atomic save + audit-trail integration).

Fully automated against the live running system:
  1. Logs in as admin only long enough to get-or-create a "Company A" tenant
     (reused across runs if it already exists), then signs up a throwaway
     Company A user for the actual test (avoids reusing/rate-limiting a
     fixed test account across repeated runs).
  2. Creates a fresh document and saves it three consecutive times, each
     time with a different set of quality rows, capturing the exact payload
     sent alongside the document_history_id the server returns.
  3. Fetches each version back and checks that what's stored matches what
     was sent (byte-for-byte on the fields the client controls, after
     normalising server-added fields: timestamps, history ids, and
     cross-company mapping enrichment the backend adds when building the
     canonical JSON).
  4. Reconstructs the version chain by walking previous_history_id backwards
     from the latest version and checks the order.
  5. Replicates the frontend's diffRowSet classification
     (frontend-react/src/components/editor/VersionComparisonDialog.jsx)
     between version 2 and version 3, using the server-confirmed row data.
  6. Checks the audit trail: one DOCUMENT_UPDATE/success row per successful
     save, then fires one deliberately malformed save and confirms it is
     rolled back (no new version persisted) while still producing an
     error-typed audit row — proving the save is atomic and the failure is
     never silent.
  7. Archives the document and writes three artefacts to
     Evaluation/persistence_evaluation_output/.

Usage:
    python persistence_evaluation.py

Prereqs: pip install requests
  - Backend up (docker compose up -d), all services healthy.
  - Seed admin account admin@admin.com / admin exists (System company).
  - PCA RDL ontology loaded (GET /api/v1/ontology/status reports "ready").
  - Centrifugal_pump_20260721_125134.ttl uploaded to GraphDB, so the
    Centrifugal Pump class (PCA_100004064) has quality restrictions to
    discover roles from.
"""

import csv
import json
import os
import sys
import uuid
from datetime import datetime

import requests

BASE_URL = "http://localhost:8000"
ADMIN_EMAIL = "admin@admin.com"
ADMIN_PASSWORD = "admin"
THROWAWAY_USER_PASSWORD = "PersistenceEval!2026"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "persistence_evaluation_output")

CENTRIFUGAL_PUMP_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064"
CENTRIFUGAL_PUMP_LABEL = "Centrifugal Pump"

# Logical roles the worked example plays through, bound at runtime to a real quality by
# exact PCA label match (see bind_roles) — never positionally. The API returns qualities
# alphabetically, so a positional zip(ROLES, qualities) pairs each role with whichever
# quality happens to sort into that slot, producing a physically incoherent fixture even
# though every row still passes the app's URI/domain-range checks (examiner finding CH7-007).
# Every label below was verified to exist among the qualities Centrifugal Pump's ontology
# returns (see Evaluation/ontology_verification_output/ontology_verification_report.json).
#
# inlet_temperature originally collided with outlet_temperature on the same PCA label
# ("thermodynamic temperature", returned once) — rebound to the distinct "volumetric flow
# rate" quality and renamed throughout (role, internal name, unit) to inlet_flow_rate so the
# row stays physically coherent rather than merely re-sourced while keeping temperature-shaped
# internals.
ROLE_TO_PCA_LABEL = {
    "rotational_speed":    "angular speed",
    "mass_flow":           "mass flow",
    "pressure":            "pressure",
    "outlet_temperature":  "thermodynamic temperature",
    "inlet_flow_rate":     "volumetric flow rate",
}
ROLE_INTERNAL = {
    "rotational_speed": {"name": "RotationalSpeed", "unit": "rpm", "dtype": "xsd:float"},
    "mass_flow": {"name": "MassFlow", "unit": "kg/h", "dtype": "xsd:float"},
    "pressure": {"name": "Pressure", "unit": "bar", "dtype": "xsd:float"},
    "outlet_temperature": {"name": "OutletTemperature", "unit": "degC", "dtype": "xsd:float"},
    "inlet_flow_rate": {"name": "InletFlowRate", "unit": "m3/h", "dtype": "xsd:float"},
}

QUALITY_EDIT_FIELDS = ["internalName", "internalUri", "internalUnit", "dataType"]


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


def get_or_create_company_a():
    """Reuse an existing 'Company A' tenant if present; otherwise create one as admin."""
    resp = request("GET", "/api/v1/auth/companies")
    resp.raise_for_status()
    for c in resp.json():
        if c["company_name"].strip().lower() == "company a":
            return c["company_id"], False

    admin_token = get_admin_token()
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    resp = request("POST", "/api/v1/companies/", headers=admin_headers, json_body={"company_name": "Company A"})
    resp.raise_for_status()
    return resp.json()["company_id"], True


def signup_throwaway_user(company_id):
    email = f"persistence-eval-{uuid.uuid4().hex[:8]}@example.com"
    resp = request("POST", "/api/v1/auth/signup", json_body={
        "email": email,
        "password": THROWAWAY_USER_PASSWORD,
        "full_name": "Persistence Evaluation User",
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


def quality_row(role, bound_roles, internal_unit=None):
    b = bound_roles[role]
    cfg = ROLE_INTERNAL[role]
    return {
        "pcaName": b["pcaName"],
        "pcaUri": b["pcaUri"],
        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
        "internalName": cfg["name"],
        "internalUri": f"http://company-a.example.org/{cfg['name'].lower()}",
        "internalUnit": internal_unit or cfg["unit"],
        "dataType": cfg["dtype"],
        "status": "",
    }


def save_version(headers, doc_id, quality_rows):
    payload = {"content_json": {"sections": [{
        "pcaClass": {"classUri": CENTRIFUGAL_PUMP_URI, "classLabel": CENTRIFUGAL_PUMP_LABEL},
        "qualities": quality_rows,
        "activities": [],
    }]}}
    resp = request("PUT", f"/api/v1/documents/{doc_id}/versions", headers=headers, json_body=payload)
    if resp.status_code >= 500:
        print(f"\n[ERROR] Version save returned HTTP {resp.status_code}: {resp.text[:500]}")
    resp.raise_for_status()
    return resp.json(), quality_rows, payload


def get_versions(headers, doc_id):
    resp = request("GET", f"/api/v1/documents/{doc_id}/versions", headers=headers)
    resp.raise_for_status()
    return resp.json()["versions"]


def get_version(headers, doc_id, history_id):
    resp = request("GET", f"/api/v1/documents/{doc_id}/versions/{history_id}", headers=headers)
    resp.raise_for_status()
    return resp.json()


def normalize_sent(quality_rows):
    """Sent quality rows -> dict keyed by pcaUri, restricted to the fields the client controls."""
    out = {}
    for q in quality_rows:
        out[q["pcaUri"]] = {
            "pcaName": q["pcaName"],
            "internalName": q["internalName"] or None,
            "internalUri": q["internalUri"] or None,
            "internalUnit": q["internalUnit"] or None,
            "dataType": q["dataType"] or None,
        }
    return out


def normalize_stored(version_response, company_id):
    """GET .../versions/{id} content_json -> dict keyed by pcaUri, same shape as normalize_sent,
    stripping server-added fields (timestamps, history ids, other companies' mapping enrichment)."""
    out = {}
    ontology_data = (version_response.get("content_json") or {}).get("Ontologydata", [])
    for section in ontology_data:
        for q in section.get("Mapped_Data", {}).get("Quality", []):
            uri = q.get("pca_rdl_quality_uri")
            if not uri or uri == "-":
                continue
            own = next(
                (cm for cm in q.get("company_mapping_quality", []) if cm.get("company_id") == str(company_id)),
                None,
            )
            out[uri] = {
                "pcaName": q.get("pca_rdl_quality_name"),
                "internalName": (own or {}).get("company_mapping_quality_name") or None,
                "internalUri": (own or {}).get("company_mapping_quality_uri") or None,
                "internalUnit": (own or {}).get("company_mapping_quality_unit") or None,
                "dataType": (own or {}).get("company_mapping_quality_data_type") or None,
            }
    return out


def diff_rows(base_norm, target_norm):
    """Replicates diffRowSet() from VersionComparisonDialog.jsx: rows keyed by pcaUri,
    'modified' if any of QUALITY_EDIT_FIELDS differ, else 'unchanged'/'added'/'removed'."""
    rows = []
    used = set()
    for uri, t in target_norm.items():
        b = base_norm.get(uri)
        if b is None:
            rows.append({"pcaUri": uri, "pcaName": t["pcaName"], "status": "added"})
        else:
            used.add(uri)
            modified = any((b.get(k) or "") != (t.get(k) or "") for k in QUALITY_EDIT_FIELDS)
            rows.append({"pcaUri": uri, "pcaName": t["pcaName"], "status": "modified" if modified else "unchanged"})
    for uri, b in base_norm.items():
        if uri not in used:
            rows.append({"pcaUri": uri, "pcaName": b["pcaName"], "status": "removed"})
    return rows


def get_audit_rows(headers, doc_id, action_type=None, log_type=None):
    params = {"entity_id": doc_id}
    if action_type:
        params["action_type"] = action_type
    if log_type:
        params["log_type"] = log_type
    resp = request("GET", "/api/v1/audit/", headers=headers, params=params)
    resp.raise_for_status()
    return resp.json()["logs"]


def main():
    print("=" * 70)
    print("Persistence & Version-History Evaluation (Claim 2)")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print("=" * 70)

    raw = {"timestamp": datetime.now().isoformat(), "phases": {}}
    failures = []

    try:
        print("\n[1/6] Setup — Company A tenant + throwaway user...")
        company_id, company_created = get_or_create_company_a()
        headers, email, user_id = signup_throwaway_user(company_id)
        print(f"  Company A: {company_id} ({'created' if company_created else 'reused existing'})")
        print(f"  Throwaway user: {email}")

        check_ontology_ready(headers)
        bound_roles = discover_roles(headers)

        doc_name = f"Persistence Evaluation Doc {uuid.uuid4().hex[:8]}"
        doc_id = create_document(headers, doc_name)
        print(f"  Document created: {doc_id} ({doc_name})")

        raw["phases"]["setup"] = {
            "company_id": company_id, "company_created": company_created,
            "user_email": email, "user_id": user_id,
            "document_id": doc_id, "document_name": doc_name,
            "bound_roles": bound_roles,
        }

        # ─── Phase 2: Immutable versioning ──────────────────────────────
        print("\n[2/6] Saving three consecutive versions...")
        v1_rows = [quality_row(r, bound_roles) for r in ["rotational_speed", "mass_flow", "pressure", "outlet_temperature"]]
        v1_resp, v1_sent, v1_payload = save_version(headers, doc_id, v1_rows)
        v1_id = v1_resp["document_history_id"]
        print(f"  v1 saved -> {v1_id} (server version {v1_resp['version']})")

        v2_rows = [quality_row(r, bound_roles) for r in ["rotational_speed", "mass_flow", "pressure", "outlet_temperature"]]
        for q in v2_rows:
            if q["internalName"] == ROLE_INTERNAL["mass_flow"]["name"]:
                q["internalUnit"] = "kg/s"
        v2_resp, v2_sent, v2_payload = save_version(headers, doc_id, v2_rows)
        v2_id = v2_resp["document_history_id"]
        print(f"  v2 saved -> {v2_id} (server version {v2_resp['version']})")

        v3_rows = [quality_row(r, bound_roles) for r in ["rotational_speed", "mass_flow", "pressure"]]
        for q in v3_rows:
            if q["internalName"] == ROLE_INTERNAL["mass_flow"]["name"]:
                q["internalUnit"] = "kg/s"
        v3_rows.append(quality_row("inlet_flow_rate", bound_roles))
        v3_resp, v3_sent, v3_payload = save_version(headers, doc_id, v3_rows)
        v3_id = v3_resp["document_history_id"]
        print(f"  v3 saved -> {v3_id} (server version {v3_resp['version']})")

        immutable_results = {}
        stored_norms = {}
        for label, hid, sent in [("v1", v1_id, v1_sent), ("v2", v2_id, v2_sent), ("v3", v3_id, v3_sent)]:
            version_resp = get_version(headers, doc_id, hid)
            sent_norm = normalize_sent(sent)
            stored_norm = normalize_stored(version_resp, company_id)
            stored_norms[label] = stored_norm
            match = sent_norm == stored_norm
            immutable_results[label] = {
                "document_history_id": hid,
                "immutable_match": match,
                "sent_normalized": sent_norm,
                "stored_normalized": stored_norm,
            }
            print(f"  {label} immutable_match: {match}")
            if not match:
                failures.append(f"phase2.{label}.immutable_match is False")

        raw["phases"]["phase2_immutable_versioning"] = {
            "v1_sent_payload": v1_payload, "v2_sent_payload": v2_payload, "v3_sent_payload": v3_payload,
            "results": immutable_results,
        }

        # ─── Phase 3: Chain reconstruction ──────────────────────────────
        print("\n[3/6] Reconstructing version chain via previous_history_id...")
        versions = get_versions(headers, doc_id)
        by_id = {v["document_history_id"]: v for v in versions}
        latest = max(versions, key=lambda v: v["created_dt"])
        chain = []
        cur = latest
        while cur:
            chain.append(cur["document_history_id"])
            cur = by_id.get(cur.get("previous_history_id"))
        observed_order = chain[:3]
        expected_order = [v3_id, v2_id, v1_id]
        chain_pass = observed_order == expected_order
        print(f"  Observed order: {observed_order}")
        print(f"  Expected order: {expected_order}")
        print(f"  chain_reconstruction: {'PASS' if chain_pass else 'FAIL'}")
        if not chain_pass:
            failures.append("phase3.chain_reconstruction is FAIL")

        raw["phases"]["phase3_chain_reconstruction"] = {
            "all_versions": versions,
            "observed_order": observed_order,
            "expected_order": expected_order,
            "chain_reconstruction": "PASS" if chain_pass else "FAIL",
        }

        # ─── Phase 4: Diff classification (v2 -> v3) ────────────────────
        print("\n[4/6] Classifying diff rows (v2 -> v3)...")
        expected_status = {
            "rotational_speed": "unchanged", "mass_flow": "unchanged", "pressure": "unchanged",
            "outlet_temperature": "removed", "inlet_flow_rate": "added",
        }
        role_by_uri = {b["pcaUri"]: role for role, b in bound_roles.items()}
        observed_rows = diff_rows(stored_norms["v2"], stored_norms["v3"])
        diff_table = []
        for row in observed_rows:
            role = role_by_uri.get(row["pcaUri"], "?")
            expected = expected_status.get(role, "?")
            match = expected == row["status"]
            diff_table.append({
                "role": role, "pcaName": row["pcaName"], "pcaUri": row["pcaUri"],
                "expected": expected, "observed": row["status"], "match": match,
            })
            print(f"  {role:20s} expected={expected:10s} observed={row['status']:10s} match={match}")
            if not match:
                failures.append(f"phase4.{role}.match is False (expected {expected}, got {row['status']})")

        raw["phases"]["phase4_diff_classification"] = {"rows": diff_table}

        # ─── Phase 5: Atomic save + audit-trail integration ─────────────
        print("\n[5/6] Checking audit trail + atomicity of a malformed save...")
        success_rows = get_audit_rows(headers, doc_id, action_type="DOCUMENT_UPDATE", log_type="success")
        audit_row_count = len(success_rows)
        all_saves_audited = audit_row_count == 3
        required_fields = ["audit_log_id", "timestamp", "user_id", "actionType", "logType", "ipAddress"]
        all_rows_have_required_fields = all(all(f in row for f in required_fields) for row in success_rows)
        print(f"  DOCUMENT_UPDATE/success rows for this document: {audit_row_count} (expected 3)")
        print(f"  all_saves_audited: {all_saves_audited}")
        print(f"  all_rows_have_required_fields: {all_rows_have_required_fields}")
        if not all_saves_audited:
            failures.append(f"phase5.all_saves_audited is False ({audit_row_count} rows, expected 3): {success_rows}")
        if not all_rows_have_required_fields:
            failures.append("phase5.all_rows_have_required_fields is False")

        versions_before_malformed = get_versions(headers, doc_id)
        malformed_payload = {"content_json": {"sections": [{
            "pcaClass": {"classUri": CENTRIFUGAL_PUMP_URI, "classLabel": CENTRIFUGAL_PUMP_LABEL},
            "qualities": "BROKEN",  # deliberately not a list of quality dicts
            "activities": [],
        }]}}
        malformed_resp = request("PUT", f"/api/v1/documents/{doc_id}/versions", headers=headers, json_body=malformed_payload)
        versions_after_malformed = get_versions(headers, doc_id)
        version_not_persisted = len(versions_after_malformed) == len(versions_before_malformed)
        error_rows = get_audit_rows(headers, doc_id, action_type="DOCUMENT_UPDATE", log_type="error")
        malformed_save_rejected = malformed_resp.status_code >= 400
        atomic_pass = version_not_persisted and malformed_save_rejected and len(error_rows) >= 1
        print(f"  Malformed save HTTP status: {malformed_resp.status_code}")
        print(f"  version_not_persisted: {version_not_persisted}")
        print(f"  error-typed audit row written: {len(error_rows) >= 1}")
        print(f"  malformed_save_rejected (atomic): {atomic_pass}")
        if not atomic_pass:
            failures.append("phase5.malformed_save_rejected is False")

        raw["phases"]["phase5_audit_and_atomicity"] = {
            "success_audit_rows": success_rows,
            "audit_row_count": audit_row_count,
            "all_saves_audited": all_saves_audited,
            "all_rows_have_required_fields": all_rows_have_required_fields,
            "malformed_save_http_status": malformed_resp.status_code,
            "malformed_save_response": malformed_resp.text[:2000],
            "version_not_persisted": version_not_persisted,
            "error_audit_rows": error_rows,
            "malformed_save_rejected": malformed_save_rejected,
        }

        # ─── Phase 6: Teardown ──────────────────────────────────────────
        print("\n[6/6] Archiving evaluation document...")
        archive_resp = request("DELETE", f"/api/v1/documents/{doc_id}", headers=headers)
        archive_resp.raise_for_status()
        print(f"  Archived: {archive_resp.json()}")

    except Prerequisite as e:
        print(f"\n[ERROR] Missing prerequisite: {e}")
        sys.exit(3)

    # ─── Write outputs ───────────────────────────────────────────────────
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    all_pass = not failures
    raw["overall_pass"] = all_pass
    raw["failures"] = failures

    raw_path = os.path.join(OUTPUT_DIR, "persistence_evaluation_raw.json")
    with open(raw_path, "w") as f:
        json.dump(raw, f, indent=2, default=str)
    print(f"\nRaw output saved to {raw_path}")

    diff_csv_path = os.path.join(OUTPUT_DIR, "diff_classification_table.csv")
    with open(diff_csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Quality", "PCA URI", "Expected", "Observed", "Match"])
        for row in raw["phases"].get("phase4_diff_classification", {}).get("rows", []):
            writer.writerow([row["pcaName"], row["pcaUri"], row["expected"], row["observed"], row["match"]])
    print(f"Diff classification table saved to {diff_csv_path}")

    summary_lines = [
        "# Persistence & Version-History Evaluation — Results (Claim 2)",
        "",
        f"**Overall result: {'PASS' if all_pass else 'FAIL'}**",
        "",
        "| Assertion | Result |",
        "|---|---|",
    ]
    if "phase2_immutable_versioning" in raw["phases"]:
        for label, r in raw["phases"]["phase2_immutable_versioning"]["results"].items():
            summary_lines.append(f"| Immutable match — {label} ({r['document_history_id']}) | {r['immutable_match']} |")
    if "phase3_chain_reconstruction" in raw["phases"]:
        p3 = raw["phases"]["phase3_chain_reconstruction"]
        summary_lines.append(f"| Chain reconstruction ({p3['observed_order']}) | {p3['chain_reconstruction']} |")
    if "phase4_diff_classification" in raw["phases"]:
        for row in raw["phases"]["phase4_diff_classification"]["rows"]:
            summary_lines.append(f"| Diff — {row['pcaName']} (expected {row['expected']}) | {row['observed']} / match={row['match']} |")
    if "phase5_audit_and_atomicity" in raw["phases"]:
        p5 = raw["phases"]["phase5_audit_and_atomicity"]
        summary_lines.append(f"| Audit rows for 3 saves ({p5['audit_row_count']}/3) | {p5['all_saves_audited']} |")
        summary_lines.append(f"| Audit rows carry required fields | {p5['all_rows_have_required_fields']} |")
        summary_lines.append(f"| Malformed save rejected + not persisted (atomic) | {p5['malformed_save_rejected']} |")

    if failures:
        summary_lines += ["", "## Failures", ""]
        for f_ in failures:
            summary_lines.append(f"- {f_}")

    summary_path = os.path.join(OUTPUT_DIR, "persistence_evaluation_summary.md")
    with open(summary_path, "w") as f:
        f.write("\n".join(summary_lines) + "\n")
    print(f"Summary saved to {summary_path}")

    print(f"\n{'=' * 70}")
    print(f"DONE — overall {'PASS' if all_pass else 'FAIL'}")
    print(f"{'=' * 70}")
    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
