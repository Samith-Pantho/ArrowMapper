#!/usr/bin/env python3
"""
Validation Pipeline Evaluation — Fully Automated with Real Data
================================================================
Uses real Centrifugal Pump data (PCA_100004064) from GraphDB.
Auto-discovers a non-applicable quality for the applicability test.
Sends planted-error payloads (27 rows, including multi-layer combo
rows) to POST /api/v1/validation/validate, verifies detection against
possibly multiple expected layers per row, and generates diagrams
programmatically.

Prerequisites:
    - System running via docker-compose (with GraphDB populated)
    - Centrifugal_pump_20260721_125134.ttl uploaded to GraphDB
    - pip install requests tabulate matplotlib
"""

import requests
import json
import os
import sys
from datetime import datetime
from tabulate import tabulate

# ─── Diagram generation ──────────────────────────────────────
try:
    import matplotlib
    matplotlib.use("Agg")  # non-interactive backend
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    print("WARNING: matplotlib not installed. Diagrams will be skipped.")
    print("Install with: pip install matplotlib --break-system-packages")

BASE_URL = "http://localhost:8000"
LOGIN_EMAIL = "admin@admin.com"
LOGIN_PASSWORD = "admin"
# POST /validation/validate is gated by get_standard_user and answers 403 to an
# administrator; the ontology lookups around it stay on the admin account.
USER_EMAIL = "a@a.com"
USER_PASSWORD = "a"
OUTPUT_DIR = "validation_evaluation_output"

# ─── Real URIs from Centrifugal_pump_20260721_125134.ttl ─────
CENTRIFUGAL_PUMP_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064"
CENTRIFUGAL_PUMP_NAME = "Centrifugal Pump"

# Applicable qualities (from TTL — owl:someValuesFrom via lis:hasQuality)
PRESSURE_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003596"
TEMPERATURE_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003601"
FLOW_RATE_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003606"
POWER_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003595"
MASS_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003589"

# Real PCA quality that is NOT applicable to Centrifugal Pump (no lis:hasQuality
# restriction in the TTL). Used for the applicability-only rows so they pass
# Term Existence and fail only Class–Property Applicability. The multi-layer
# combo rows keep the auto-discovered inapplicable quality (see main()).
ANGULAR_MOMENTUM_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003819"
ANGULAR_MOMENTUM_NAME = "angular momentum"

# Applicable activities (from TTL — owl:someValuesFrom via lis:participantIn)
PUMPING_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100000011"
MEASURING_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004135"
TRANSPORTING_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100000009"

# Well-formed but non-existent URIs (planted for Layer 3 / Layer 4 tests)
FAKE_QUALITY_URI = "http://example.org/fake/nonexistent/property"
FAKE_QUALITY_URI_2 = "http://example.org/fake/prop2"
FAKE_UOM_URI = "http://example.org/fake/uom"
FAKE_ACTIVITY_URI = "http://example.org/fake/act"
FAKE_INTERNAL_QUALITY_URI = "http://example.org/fake/internal/flow"
FAKE_INTERNAL_ACTIVITY_URI = "http://example.org/fake/internal/act"

# internalUri is checked by Layers 3 and 4 exactly like pcaUri, so every row
# whose planted error is NOT on internalUri carries a real, applicable PCA URI
# there (mirroring its pcaUri, or a known-good one when the pcaUri is itself
# the planted error). Only rows that plant an internalUri error use a
# malformed / non-existent / non-applicable value.


def check_ontology_ready(headers):
    """Fail fast with a clear message if GraphDB/the PCA RDL ontology isn't loaded,
    instead of silently running all 27 planted-error rows through a degraded
    pipeline (term_existence/applicability layers report "unavailable") and reporting a
    misleadingly low detection rate as if it reflected the validation logic."""
    resp = requests.get(f"{BASE_URL}/api/v1/ontology/status", headers=headers)
    resp.raise_for_status()
    status_data = resp.json()
    if status_data.get("status") == "unavailable":
        print(f"\n[ERROR] Ontology status is 'unavailable' — GraphDB/PCA RDL isn't ready: "
              f"{status_data.get('error', 'no detail')}")
        print("        The Term Existence and Applicability validation layers depend on GraphDB and would be "
              "skipped, making the detection-rate results meaningless.")
        print("        Provision the 'pca_rdl' GraphDB repository and upload the PCA RDL ontology, then re-run.")
        sys.exit(1)
    print(f"  Ontology status: {status_data.get('status')} "
          f"({status_data.get('pca_class_count', '?')} classes loaded)")


def get_auth_token(email=LOGIN_EMAIL, password=LOGIN_PASSWORD):
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "email": email, "password": password
    })
    resp.raise_for_status()
    return resp.json()["access_token"]


def discover_inapplicable_quality(headers):
    """
    Auto-discover a quality URI that EXISTS in PCA RDL but is NOT applicable
    to Centrifugal Pump. Compares all-qualities vs class-specific qualities.
    """
    all_resp = requests.get(f"{BASE_URL}/api/v1/ontology/pca-rdl/all-qualities", headers=headers)
    all_resp.raise_for_status()
    all_qualities = {q["quality"]: q["label"] for q in all_resp.json().get("qualities", [])}

    class_resp = requests.get(
        f"{BASE_URL}/api/v1/ontology/class-mappings",
        params={"class_uri": CENTRIFUGAL_PUMP_URI},
        headers=headers
    )
    class_resp.raise_for_status()
    applicable_uris = {q["quality"] for q in class_resp.json().get("qualities", [])}

    # Find a quality that exists globally but is NOT applicable to this class
    for uri, label in all_qualities.items():
        if uri not in applicable_uris:
            print(f"  Auto-discovered inapplicable quality: {label} ({uri})")
            return uri, label

    # Fallback: use a made-up but valid PCA-format URI
    print("  WARNING: Could not find inapplicable quality via API. Using fallback.")
    return "http://rds.posccaesar.org/ontology/plm/rdl/PCA_999999999", "FallbackProperty"


def build_test_payload(wrong_domain_uri, wrong_domain_name):
    """Build a ValidateAllRequest with 27 rows: 23 planted-error rows
    (including single- and multi-layer combo cases) + 4 clean controls."""
    return {
        "document_id": "eval-centrifugal-pump",
        "sections": [
            {
                "id": "section-pump",
                "pcaClass": {
                    "pcaUri": CENTRIFUGAL_PUMP_URI,
                    "pcaName": CENTRIFUGAL_PUMP_NAME
                },
                "qualities": [
                    # 1: INVALID internalUri → L2 (IRI Syntax, internalUri)
                    {
                        "id": "q-invalid-iri",
                        "pcaName": "pressure",
                        "pcaUri": PRESSURE_URI,
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "CompanyPressure",
                        "internalUri": "not a valid uri",  # PLANTED: invalid IRI
                        "internalUnit": "bar",
                        "dataType": "xsd:float",
                        "status": ""
                    },
                    # 2: MISSING internalName → L1 (Completeness, internalName)
                    {
                        "id": "q-missing-name",
                        "pcaName": "thermodynamic temperature",
                        "pcaUri": TEMPERATURE_URI,
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "",  # PLANTED: empty name on mapped row
                        "internalUri": TEMPERATURE_URI,
                        "internalUnit": "degC",
                        "dataType": "xsd:float",
                        "status": ""
                    },
                    # 3: MISSING internalUnit → L1 (Completeness, internalUnit)
                    {
                        "id": "q-missing-unit",
                        "pcaName": "volumetric flow rate",
                        "pcaUri": FLOW_RATE_URI,
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "CompanyFlowRate",
                        "internalUri": FLOW_RATE_URI,
                        "internalUnit": "",  # PLANTED: missing unit
                        "dataType": "xsd:float",
                        "status": ""
                    },
                    # 4: MISSING dataType → L1 (Completeness, dataType)
                    {
                        "id": "q-missing-dtype",
                        "pcaName": "power",
                        "pcaUri": POWER_URI,
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "CompanyPower",
                        "internalUri": POWER_URI,
                        "internalUnit": "kW",
                        "dataType": "",  # PLANTED: missing data type
                        "status": ""
                    },
                    # 5: Nonexistent pcaUri → L3 + L4
                    {
                        "id": "q-fake-uri",
                        "pcaName": "FakeProperty",
                        "pcaUri": FAKE_QUALITY_URI,  # PLANTED: well-formed but fake
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "CompanyFake",
                        "internalUri": PRESSURE_URI,  # real, so L3/L4 hits are attributable to pcaUri only
                        "internalUnit": "degC",
                        "dataType": "xsd:float",
                        "status": ""
                    },
                    # 6: Exists but not applicable → L4 only
                    {
                        "id": "q-wrong-domain",
                        "pcaName": ANGULAR_MOMENTUM_NAME,
                        "pcaUri": ANGULAR_MOMENTUM_URI,  # PLANTED: exists, not applicable to Centrifugal Pump
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "CompanyWrong",
                        "internalUri": PRESSURE_URI,  # real + applicable, so the L4 hit is on pcaUri only
                        "internalUnit": "m",
                        "dataType": "xsd:float",
                        "status": ""
                    },
                    # 7: Completely unmapped → L1 (Completeness, no internal mapping)
                    {
                        "id": "q-unmapped",
                        "pcaName": "mass",
                        "pcaUri": MASS_URI,
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "",  # PLANTED: all empty
                        "internalUri": "",
                        "internalUnit": "",
                        "dataType": "",
                        "status": ""
                    },
                    # 8: MALFORMED pcaUri → L2 (IRI Syntax, pcaUri) only
                    {
                        "id": "q-invalid-pca-iri",
                        "pcaName": "InvalidPcaProperty",
                        "pcaUri": "not-a-uri",  # PLANTED: malformed pcaUri
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "CompanyInvalidPca",
                        "internalUri": PRESSURE_URI,
                        "internalUnit": "m",
                        "dataType": "xsd:float",
                        "status": ""
                    },
                    # 9: MALFORMED uom → L2 (IRI Syntax, uom) only
                    {
                        "id": "q-invalid-uom",
                        "pcaName": "pressure",
                        "pcaUri": PRESSURE_URI,
                        "symbol": "", "uom": "bad uom iri", "uomLabel": "", "uomSymbol": "",  # PLANTED
                        "internalName": "CompanyPressureUom",
                        "internalUri": PRESSURE_URI,
                        "internalUnit": "bar",
                        "dataType": "xsd:float",
                        "status": ""
                    },
                    # 10: well-formed but non-existent uom → L3 (uom) only
                    {
                        "id": "q-fake-uom",
                        "pcaName": "pressure",
                        "pcaUri": PRESSURE_URI,
                        "symbol": "", "uom": FAKE_UOM_URI, "uomLabel": "", "uomSymbol": "",  # PLANTED
                        "internalName": "CompanyPressureFakeUom",
                        "internalUri": PRESSURE_URI,
                        "internalUnit": "bar",
                        "dataType": "xsd:float",
                        "status": ""
                    },
                    # 11: L1 + L2 combo — missing internalUnit + invalid internalUri
                    {
                        "id": "q-L1-L2-combo",
                        "pcaName": "thermodynamic temperature",
                        "pcaUri": TEMPERATURE_URI,
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "CompanyTempCombo",
                        "internalUri": "broken",  # PLANTED: invalid IRI
                        "internalUnit": "",  # PLANTED: missing unit
                        "dataType": "xsd:float",
                        "status": ""
                    },
                    # 12: L1 + L4 combo — missing internalName + wrong domain
                    {
                        "id": "q-L1-L4-combo",
                        "pcaName": wrong_domain_name,
                        "pcaUri": wrong_domain_uri,  # PLANTED: not applicable
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "",  # PLANTED: empty name
                        "internalUri": PRESSURE_URI,  # real + applicable, so the L4 hit is on pcaUri only
                        "internalUnit": "m",
                        "dataType": "xsd:float",
                        "status": ""
                    },
                    # 13: L2 + L4 combo — invalid internalUri + wrong domain
                    {
                        "id": "q-L2-L4-combo",
                        "pcaName": wrong_domain_name,
                        "pcaUri": wrong_domain_uri,  # PLANTED: not applicable
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "CompanyL2L4Combo",
                        "internalUri": "broken",  # PLANTED: invalid IRI
                        "internalUnit": "m",
                        "dataType": "xsd:float",
                        "status": ""
                    },
                    # 14: L1 + L2 + L3 + L4 combo — missing dataType + invalid
                    #     internalUri + fake pcaUri (fake pcaUri naturally also
                    #     fails the applicability check)
                    {
                        "id": "q-L1-L2-L3",
                        "pcaName": "FakeProperty2",
                        "pcaUri": FAKE_QUALITY_URI_2,  # PLANTED: well-formed but fake
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "CompanyFake2",
                        "internalUri": "broken",  # PLANTED: invalid IRI
                        "internalUnit": "kg",
                        "dataType": "",  # PLANTED: missing data type
                        "status": ""
                    },
                    # 15: Well-formed but non-existent internalUri → L3 + L4
                    #      (fake internal URI naturally also fails applicability)
                    {
                        "id": "q-fake-internal-uri",
                        "pcaName": "volumetric flow rate",
                        "pcaUri": FLOW_RATE_URI,
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "CompanyFlowFakeInternal",
                        "internalUri": FAKE_INTERNAL_QUALITY_URI,  # PLANTED: well-formed but fake
                        "internalUnit": "m3/s",
                        "dataType": "xsd:float",
                        "status": ""
                    },
                    # 16: Real but non-applicable internalUri → L4 only
                    {
                        "id": "q-wrong-domain-internal",
                        "pcaName": "pressure",
                        "pcaUri": PRESSURE_URI,
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "CompanyPressureWrongInternal",
                        "internalUri": ANGULAR_MOMENTUM_URI,  # PLANTED: exists, not applicable to Centrifugal Pump
                        "internalUnit": "bar",
                        "dataType": "xsd:float",
                        "status": ""
                    },
                    # 17: CLEAN quality (pressure) → should pass all layers
                    {
                        "id": "q-clean-pressure",
                        "pcaName": "pressure",
                        "pcaUri": PRESSURE_URI,
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "CompanyPressure",
                        "internalUri": PRESSURE_URI,
                        "internalUnit": "bar",
                        "dataType": "xsd:float",
                        "status": ""
                    },
                    # 18: CLEAN quality (mass) → should pass all layers
                    {
                        "id": "q-clean-mass",
                        "pcaName": "mass",
                        "pcaUri": MASS_URI,
                        "symbol": "", "uom": "", "uomLabel": "", "uomSymbol": "",
                        "internalName": "CompanyMass",
                        "internalUri": MASS_URI,
                        "internalUnit": "kg",
                        "dataType": "xsd:float",
                        "status": ""
                    },
                ],
                "activities": [
                    # 19: MISSING returnType → L1 (Completeness, returnType)
                    {
                        "id": "a-missing-return",
                        "pcaName": "Pumping",
                        "pcaUri": PUMPING_URI,
                        "internalName": "CompanyPumpingNoReturn",
                        "internalUri": PUMPING_URI,
                        "returnType": "",  # PLANTED: missing return type
                        "status": ""
                    },
                    # 20: MALFORMED pcaUri → L2 (IRI Syntax, pcaUri) only
                    {
                        "id": "a-invalid-pca-iri",
                        "pcaName": "InvalidPcaActivity",
                        "pcaUri": "%%%bad",  # PLANTED: malformed pcaUri
                        "internalName": "CompanyInvalidPcaAct",
                        "internalUri": PUMPING_URI,
                        "returnType": "xsd:boolean",
                        "status": ""
                    },
                    # 21: Nonexistent pcaUri → L3 + L4
                    {
                        "id": "a-fake-uri",
                        "pcaName": "FakeActivity",
                        "pcaUri": FAKE_ACTIVITY_URI,  # PLANTED: well-formed but fake
                        "internalName": "CompanyFakeAct",
                        "internalUri": PUMPING_URI,  # real, so L3/L4 hits are attributable to pcaUri only
                        "returnType": "xsd:boolean",
                        "status": ""
                    },
                    # 22: L1 + L2 combo — missing returnType + invalid internalUri
                    {
                        "id": "a-L1-L2-combo",
                        "pcaName": "Transporting",
                        "pcaUri": TRANSPORTING_URI,
                        "internalName": "CompanyTransportCombo",
                        "internalUri": "broken",  # PLANTED: invalid IRI
                        "returnType": "",  # PLANTED: missing return type
                        "status": ""
                    },
                    # 23: Completely unmapped → L1 (Completeness, no internal mapping)
                    {
                        "id": "a-unmapped",
                        "pcaName": "Measuring",
                        "pcaUri": MEASURING_URI,
                        "internalName": "",  # PLANTED: completely unmapped
                        "internalUri": "",
                        "returnType": "",
                        "status": ""
                    },
                    # 24: INVALID internalUri → L2 (IRI Syntax, internalUri)
                    {
                        "id": "a-invalid-iri",
                        "pcaName": "Transporting",
                        "pcaUri": TRANSPORTING_URI,
                        "internalName": "CompanyTransport",
                        "internalUri": "spaces not allowed",  # PLANTED: invalid IRI
                        "returnType": "xsd:boolean",
                        "status": ""
                    },
                    # 25: Well-formed but non-existent internalUri → L3 + L4
                    {
                        "id": "a-fake-internal-uri",
                        "pcaName": "Transporting",
                        "pcaUri": TRANSPORTING_URI,
                        "internalName": "CompanyTransportFakeInternal",
                        "internalUri": FAKE_INTERNAL_ACTIVITY_URI,  # PLANTED: well-formed but fake
                        "returnType": "xsd:boolean",
                        "status": ""
                    },
                    # 26: CLEAN activity (Pumping) → should pass
                    {
                        "id": "a-clean-pumping",
                        "pcaName": "Pumping",
                        "pcaUri": PUMPING_URI,
                        "internalName": "CompanyPumping",
                        "internalUri": PUMPING_URI,
                        "returnType": "xsd:boolean",
                        "status": ""
                    },
                    # 27: CLEAN activity (Measuring) → should pass
                    {
                        "id": "a-clean-measuring",
                        "pcaName": "Measuring",
                        "pcaUri": MEASURING_URI,
                        "internalName": "CompanyMeasuring",
                        "internalUri": MEASURING_URI,
                        "returnType": "xsd:boolean",
                        "status": ""
                    },
                ]
            }
        ]
    }


def build_test_cases(wrong_domain_name):
    """Row ID → error description + expected set of layers (empty = clean)."""
    return [
        {"row_id": "q-invalid-iri",      "error_type": "Invalid internalUri (quality)",         "expected_layers": ["iri_syntax"]},
        {"row_id": "q-missing-name",     "error_type": "Missing internal name",                 "expected_layers": ["completeness"]},
        {"row_id": "q-missing-unit",     "error_type": "Missing internal unit",                 "expected_layers": ["completeness"]},
        {"row_id": "q-missing-dtype",    "error_type": "Missing data type",                     "expected_layers": ["completeness"]},
        {"row_id": "q-fake-uri",         "error_type": "Non-existent PCA URI",                  "expected_layers": ["term_existence", "applicability"]},
        {"row_id": "q-wrong-domain",     "error_type": f"Wrong domain ({ANGULAR_MOMENTUM_NAME})", "expected_layers": ["applicability"]},
        {"row_id": "q-unmapped",         "error_type": "Completely unmapped (quality)",         "expected_layers": ["completeness"]},
        {"row_id": "q-invalid-pca-iri",  "error_type": "Malformed pcaUri (quality)",            "expected_layers": ["iri_syntax"]},
        {"row_id": "q-invalid-uom",      "error_type": "Malformed uom",                         "expected_layers": ["iri_syntax"]},
        {"row_id": "q-fake-uom",         "error_type": "Non-existent uom",                      "expected_layers": ["term_existence"]},
        {"row_id": "q-L1-L2-combo",      "error_type": "Missing unit + invalid internalUri",    "expected_layers": ["completeness", "iri_syntax"]},
        {"row_id": "q-L1-L4-combo",      "error_type": "Missing name + wrong domain",           "expected_layers": ["completeness", "applicability"]},
        {"row_id": "q-L2-L4-combo",      "error_type": "Invalid internalUri + wrong domain",    "expected_layers": ["iri_syntax", "applicability"]},
        {"row_id": "q-L1-L2-L3",         "error_type": "Missing dataType + invalid internalUri + fake pcaUri", "expected_layers": ["completeness", "iri_syntax", "term_existence", "applicability"]},
        {"row_id": "q-fake-internal-uri", "error_type": "Non-existent internalUri (quality)",           "expected_layers": ["term_existence", "applicability"]},
        {"row_id": "q-wrong-domain-internal", "error_type": f"Non-applicable internalUri ({ANGULAR_MOMENTUM_NAME})", "expected_layers": ["applicability"]},
        {"row_id": "q-clean-pressure",   "error_type": "Clean quality: pressure",               "expected_layers": []},
        {"row_id": "q-clean-mass",       "error_type": "Clean quality: mass",                   "expected_layers": []},
        {"row_id": "a-missing-return",   "error_type": "Missing return type",                   "expected_layers": ["completeness"]},
        {"row_id": "a-invalid-pca-iri",  "error_type": "Malformed pcaUri (activity)",           "expected_layers": ["iri_syntax"]},
        {"row_id": "a-fake-uri",         "error_type": "Non-existent PCA URI (activity)",       "expected_layers": ["term_existence", "applicability"]},
        {"row_id": "a-L1-L2-combo",      "error_type": "Missing return type + invalid internalUri", "expected_layers": ["completeness", "iri_syntax"]},
        {"row_id": "a-unmapped",         "error_type": "Completely unmapped (activity)",        "expected_layers": ["completeness"]},
        {"row_id": "a-invalid-iri",      "error_type": "Invalid internalUri (activity)",        "expected_layers": ["iri_syntax"]},
        {"row_id": "a-fake-internal-uri", "error_type": "Non-existent internalUri (activity)",          "expected_layers": ["term_existence", "applicability"]},
        {"row_id": "a-clean-pumping",    "error_type": "Clean activity: Pumping",               "expected_layers": []},
        {"row_id": "a-clean-measuring",  "error_type": "Clean activity: Measuring",             "expected_layers": []},
    ]


def analyze_results(response_json, test_cases):
    """Match each planted error to its detected violation(s). Supports rows
    that expect zero, one, or multiple simultaneous layers."""
    results = []

    # Build violation lookup: row_id → list of violations
    violation_map = {}
    for layer_key in ["completeness", "iri_syntax", "term_existence", "applicability"]:
        layer = response_json.get(layer_key, {})
        for v in layer.get("violations", []):
            rid = v.get("row_id")
            if rid:
                violation_map.setdefault(rid, []).append({
                    "layer": layer_key,
                    "severity": v.get("severity"),
                    "message": v.get("title", "")[:60],
                })

    for tc in test_cases:
        row_id = tc["row_id"]
        expected_layers = set(tc["expected_layers"])
        violations = violation_map.get(row_id, [])
        detected_layers = {v["layer"] for v in violations}

        correct = detected_layers == expected_layers

        severities = sorted({v["severity"] for v in violations if v["severity"]})
        messages = [v["message"] for v in violations]

        results.append({
            "row_id": row_id,
            "error_type": tc["error_type"],
            "expected_layers": ", ".join(sorted(expected_layers)) if expected_layers else "None",
            "detected_by": ", ".join(sorted(detected_layers)) if detected_layers else "None",
            "severity": ", ".join(severities) if severities else "—",
            "correct": "✓" if correct else "✗",
            "message": "; ".join(messages) if messages else "—",
        })

    return results


def generate_diagrams(analysis, test_cases, response_json, output_dir):
    """Generate all evaluation diagrams programmatically using matplotlib."""
    if not HAS_MATPLOTLIB:
        print("\n  Skipping diagram generation (matplotlib not installed)")
        return

    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    by_row_id = {r["row_id"]: r for r in analysis}
    layer_keys = ["completeness", "iri_syntax", "term_existence", "applicability"]

    # ── Diagram 1: Detection Rate by Layer (Stacked Bar) ────────────
    fig, ax = plt.subplots(figsize=(10, 6))
    layers = ["Completeness", "IRI Syntax", "Term Existence", "Class–Property\nApplicability"]

    detected_counts = []
    missed_counts = []
    for lk in layer_keys:
        expected_rows = [tc for tc in test_cases if lk in tc["expected_layers"]]
        det = sum(
            1 for tc in expected_rows
            if lk in by_row_id[tc["row_id"]]["detected_by"].split(", ")
        )
        detected_counts.append(det)
        missed_counts.append(len(expected_rows) - det)

    x = range(len(layers))
    bars1 = ax.bar(x, detected_counts, color="#2ecc71", label="Detected", width=0.5)
    bars2 = ax.bar(x, missed_counts, bottom=detected_counts, color="#e74c3c", label="Missed", width=0.5)
    ax.set_xticks(x)
    ax.set_xticklabels(layers, fontsize=10)
    ax.set_ylabel("Number of Planted Errors", fontsize=12)
    ax.set_title("Validation Pipeline — Error Detection Rate by Layer", fontsize=14, fontweight="bold")
    ax.legend(loc="upper right")
    ax.set_ylim(0, max(d + m for d, m in zip(detected_counts, missed_counts)) + 1)

    for bar, count in zip(bars1, detected_counts):
        if count > 0:
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height()/2,
                    str(count), ha="center", va="center", fontweight="bold", color="white", fontsize=14)
    for bar, count, base in zip(bars2, missed_counts, detected_counts):
        if count > 0:
            ax.text(bar.get_x() + bar.get_width()/2, base + count/2,
                    str(count), ha="center", va="center", fontweight="bold", color="white", fontsize=14)

    plt.tight_layout()
    path1 = os.path.join(output_dir, f"detection_rate_by_layer.png")
    fig.savefig(path1, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {path1}")

    # ── Diagram 2: Per-Layer Precision/Recall Breakdown ─────────────
    fig, ax = plt.subplots(figsize=(9, 5))
    layer_display = ["Completeness", "IRI Syntax", "Term Existence", "Applicability"]
    tp_counts, fn_counts, fp_counts = [], [], []
    for lk in layer_keys:
        tp = fn = fp = 0
        for tc in test_cases:
            expected = lk in tc["expected_layers"]
            detected = lk in by_row_id[tc["row_id"]]["detected_by"].split(", ")
            if expected and detected:
                tp += 1
            elif expected and not detected:
                fn += 1
            elif not expected and detected:
                fp += 1
        tp_counts.append(tp); fn_counts.append(fn); fp_counts.append(fp)

    x = range(len(layer_display))
    b1 = ax.bar([i - 0.25 for i in x], tp_counts, width=0.25, color="#2ecc71", label="True Positive")
    b2 = ax.bar(x, fn_counts, width=0.25, color="#e74c3c", label="False Negative (missed)")
    b3 = ax.bar([i + 0.25 for i in x], fp_counts, width=0.25, color="#f39c12", label="False Positive (unexpected)")
    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            if h > 0:
                ax.text(bar.get_x() + bar.get_width()/2, h + 0.2,
                        str(int(h)), ha="center", fontweight="bold", fontsize=10)
    ax.set_xticks(x); ax.set_xticklabels(layer_display, fontsize=11)
    ax.set_ylabel("Count", fontsize=12)
    ax.set_title("Validation Pipeline — Per-Layer Precision/Recall Breakdown", fontsize=14, fontweight="bold")
    ax.legend()

    plt.tight_layout()
    path2 = os.path.join(output_dir, f"layer_precision_recall.png")
    fig.savefig(path2, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {path2}")

    # ── Diagram 3: Confusion Matrix Heatmap (Expected vs Detected) ──
    # Multi-label aware: a row with several expected/detected layers fans out
    # into one increment per (expected, detected) pair; "None" captures clean
    # rows, missed detections (expected but not detected), and unexpected
    # detections (detected but not expected).
    fig, ax = plt.subplots(figsize=(8, 7))
    all_layers = ["completeness", "iri_syntax", "term_existence", "applicability", "None"]
    display_labels = ["Completeness", "IRI Syntax", "Term Existence", "Applicability", "Clean"]
    n = len(all_layers)
    matrix = [[0] * n for _ in range(n)]

    for tc in test_cases:
        expected_list = tc["expected_layers"] if tc["expected_layers"] else ["None"]
        detected_str = by_row_id[tc["row_id"]]["detected_by"]
        detected_list = detected_str.split(", ") if detected_str != "None" else ["None"]
        for e in expected_list:
            if e not in all_layers:
                continue
            e_idx = all_layers.index(e)
            for d in detected_list:
                if d not in all_layers:
                    continue
                d_idx = all_layers.index(d)
                matrix[e_idx][d_idx] += 1

    im = ax.imshow(matrix, cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(display_labels, fontsize=10, rotation=45, ha="right")
    ax.set_yticklabels(display_labels, fontsize=10)
    ax.set_xlabel("Detected By Layer", fontsize=12)
    ax.set_ylabel("Expected Layer", fontsize=12)
    ax.set_title("Validation Pipeline — Error Classification Matrix", fontsize=14, fontweight="bold")

    max_val = max((max(row) for row in matrix), default=0)
    for i in range(n):
        for j in range(n):
            val = matrix[i][j]
            if val > 0:
                ax.text(j, i, str(val), ha="center", va="center",
                        fontweight="bold", fontsize=14,
                        color="white" if max_val and val > max_val / 2 else "black")

    plt.colorbar(im, ax=ax, label="Count")
    plt.tight_layout()
    path3 = os.path.join(output_dir, f"confusion_matrix.png")
    fig.savefig(path3, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"  Saved: {path3}")

    return [path1, path2, path3]


def generate_markdown_report(summary, analysis, path):
    lines = [
        "# Validation Pipeline Evaluation — Results",
        "",
        f"**Class:** {summary['class_name']} (`{summary['class_uri']}`)",
        f"**Data source:** `{summary['data_source']}`",
        "",
        f"**Detection rate: {summary['correctly_detected']}/{summary['planted_error_rows']} "
        f"planted errors correctly detected ({summary['detection_rate']})**",
        f"**False positives on clean rows:** {summary['false_positives']}",
        f"**Overall validation status:** {summary['overall_status']}",
        "",
        "## Layer statuses",
        "",
        "| Layer | Status |",
        "|-------|--------|",
    ]
    for layer, status in summary["layer_statuses"].items():
        lines.append(f"| {layer} | {status} |")

    lines += [
        "",
        "## Per-row results",
        "",
        "| Row ID | Planted Error | Expected Layer(s) | Detected By | Severity | Correct? | Message |",
        "|--------|----------------|--------------------|--------------|----------|----------|---------|",
    ]
    for r in analysis:
        lines.append(
            f"| {r['row_id']} | {r['error_type']} | {r['expected_layers']} | {r['detected_by']} "
            f"| {r['severity']} | {r['correct']} | {r['message']} |"
        )

    incorrect = [r for r in analysis if r["correct"] != "✓"]
    if incorrect:
        lines += ["", "## Failures", ""]
        for r in incorrect:
            lines.append(
                f"- **{r['row_id']}** ({r['error_type']}): expected [{r['expected_layers']}], "
                f"detected [{r['detected_by']}]"
            )

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"  Markdown report saved to {path}")


def main():
    print("=" * 70)
    print("Validation Pipeline Evaluation — Centrifugal Pump (PCA_100004064)")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print("=" * 70)

    # Step 1: Authenticate
    print("\n[1/5] Authenticating...")
    token = get_auth_token()
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    user_token = get_auth_token(USER_EMAIL, USER_PASSWORD)
    user_headers = {"Authorization": f"Bearer {user_token}", "Content-Type": "application/json"}
    print(f"  Authenticated as {LOGIN_EMAIL} (ontology lookups) and {USER_EMAIL} (validation)")

    check_ontology_ready(headers)

    # Step 2: Auto-discover inapplicable quality
    print("\n[2/5] Discovering inapplicable quality for applicability test...")
    wrong_domain_uri, wrong_domain_name = discover_inapplicable_quality(headers)

    # Step 3: Build and send test payload
    print("\n[3/5] Building test payload (27 rows: 23 planted-error rows + 4 clean)...")
    payload = build_test_payload(wrong_domain_uri, wrong_domain_name)
    print(f"  Sending to POST {BASE_URL}/api/v1/validation/validate ...")
    resp = requests.post(
        f"{BASE_URL}/api/v1/validation/validate",
        headers=user_headers,
        json=payload
    )
    resp.raise_for_status()
    result = resp.json()

    # Save raw response
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    raw_path = os.path.join(OUTPUT_DIR, "validation_evaluation_raw.json")
    with open(raw_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"  Raw response saved to {raw_path}")

    # Step 4: Analyze results
    print("\n[4/5] Analyzing results...")
    test_cases = build_test_cases(wrong_domain_name)
    analysis = analyze_results(result, test_cases)

    # Print results table
    table_data = [[
        r["row_id"], r["error_type"], r["expected_layers"],
        r["detected_by"], r["severity"], r["correct"], r["message"]
    ] for r in analysis]

    print("\n" + tabulate(table_data, headers=[
        "Row ID", "Planted Error", "Expected Layer(s)",
        "Detected By", "Severity", "Correct?", "Message"
    ], tablefmt="grid"))

    # Summary
    total_errors = sum(1 for tc in test_cases if tc["expected_layers"])
    detected = sum(1 for r in analysis if r["correct"] == "✓" and r["expected_layers"] != "None")
    clean_rows = [r for r in analysis if r["expected_layers"] == "None"]
    clean_correct = sum(1 for r in clean_rows if r["correct"] == "✓")
    false_positives = sum(1 for r in clean_rows if r["correct"] == "✗")

    print(f"\n{'=' * 70}")
    print(f"SUMMARY — Centrifugal Pump (PCA_100004064)")
    print(f"{'=' * 70}")
    print(f"  Data source:        Centrifugal_pump_20260721_125134.ttl")
    print(f"  Qualities in TTL:   48 (lis:hasQuality restrictions)")
    print(f"  Activities in TTL:  21 (lis:participantIn restrictions)")
    print(f"  Planted-error rows: {total_errors}")
    print(f"  Correctly detected: {detected}/{total_errors}")
    print(f"  Clean rows:         {clean_correct}/{len(clean_rows)} correct, {false_positives} false positives")
    print(f"  Detection rate:     {detected/total_errors*100:.0f}%")
    print(f"  False positive rate: {false_positives}/{len(clean_rows)}")
    print(f"  Wrong domain (L4-only rows): {ANGULAR_MOMENTUM_NAME} ({ANGULAR_MOMENTUM_URI})")
    print(f"  Wrong domain (combo rows):   {wrong_domain_name} ({wrong_domain_uri})")

    print(f"\n  Layer statuses:")
    for layer in ["completeness", "iri_syntax", "term_existence", "applicability"]:
        status = result.get(layer, {}).get("status", "unknown")
        count = len(result.get(layer, {}).get("violations", []))
        available = result.get(layer, {}).get("available", True)
        avail_str = "" if available else " (UNAVAILABLE)"
        print(f"    {layer:15s}: {status:12s} ({count} violations){avail_str}")
    print(f"    {'overall':15s}: {result.get('overall_status', 'unknown')}")

    # Step 5: Generate diagrams
    print(f"\n[5/5] Generating diagrams...")
    diagram_paths = generate_diagrams(analysis, test_cases, result, OUTPUT_DIR)

    # Save summary report as JSON
    summary = {
        "timestamp": datetime.now().isoformat(),
        "data_source": "Centrifugal_pump_20260721_125134.ttl",
        "class_uri": CENTRIFUGAL_PUMP_URI,
        "class_name": CENTRIFUGAL_PUMP_NAME,
        "total_qualities_in_ttl": 48,
        "total_activities_in_ttl": 21,
        "planted_error_rows": total_errors,
        "correctly_detected": detected,
        "detection_rate": f"{detected/total_errors*100:.0f}%",
        "false_positives": false_positives,
        "wrong_domain_quality": {"uri": ANGULAR_MOMENTUM_URI, "name": ANGULAR_MOMENTUM_NAME},
        "wrong_domain_quality_combo_rows": {"uri": wrong_domain_uri, "name": wrong_domain_name},
        "layer_statuses": {
            layer: result.get(layer, {}).get("status", "unknown")
            for layer in ["completeness", "iri_syntax", "term_existence", "applicability"]
        },
        "overall_status": result.get("overall_status", "unknown"),
        "test_results": analysis,
        "diagrams_generated": diagram_paths if diagram_paths else [],
    }
    summary_path = os.path.join(OUTPUT_DIR, "validation_evaluation_summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\n  Summary report saved to {summary_path}")

    generate_markdown_report(
        summary, analysis, path=os.path.join(OUTPUT_DIR, "validation_evaluation_summary.md")
    )

    print(f"\n{'=' * 70}")
    print(f"DONE — All outputs in ./{OUTPUT_DIR}/")
    print(f"{'=' * 70}")

    # Exit with non-zero if any test failed
    all_correct = all(r["correct"] == "✓" for r in analysis)
    sys.exit(0 if all_correct else 1)


if __name__ == "__main__":
    main()
