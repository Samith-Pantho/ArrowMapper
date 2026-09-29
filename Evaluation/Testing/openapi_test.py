#!/usr/bin/env python3
"""
ArrowMapper Auto-Generated OpenAPI Specification Test
=========================================================
NFR6 verification: "The system automatically generates a complete, accurate
OpenAPI specification, browsable via Swagger UI and ReDoc, without any
hand-maintained API documentation."

Fully automated against the live running system:
  1. Fetches /openapi.json and validates it's a well-formed OpenAPI document
     (required top-level keys, per-operation structure).
  2. Extracts spec metadata: OpenAPI version, title, API version, total
     paths, total operations (methods), total schemas.
  3. Groups operations by tag (endpoint groups) and counts each.
  4. Checks documentation completeness: what fraction of operations have a
     summary/description and a documented response model — a real quality
     signal, not just "does the endpoint exist".
  5. Verifies /docs (Swagger UI) and /redoc (ReDoc) are reachable (HTTP 200).
  6. Saves a JSON results file + a markdown report.

Usage:
    python openapi_test.py

Prereqs: pip install requests
"""

import json
import os

import requests

BASE_URL = "http://localhost:8000"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "NFR6_results")

REQUIRED_TOP_LEVEL_KEYS = ["openapi", "info", "paths"]
HTTP_METHODS = ["get", "post", "put", "patch", "delete", "options", "head"]


def fetch_openapi_spec():
    resp = requests.get(f"{BASE_URL}/openapi.json", timeout=15)
    resp.raise_for_status()
    return resp.json()


def probe_status(path):
    try:
        r = requests.get(f"{BASE_URL}{path}", timeout=10)
        return r.status_code
    except requests.RequestException as e:
        return f"error: {e}"


def validate_structure(spec):
    """Basic well-formedness checks — not a full OpenAPI schema validator,
    but enough to prove the generated doc is structurally sound."""
    issues = []
    for key in REQUIRED_TOP_LEVEL_KEYS:
        if key not in spec:
            issues.append(f"Missing required top-level key: '{key}'")

    info = spec.get("info", {})
    for key in ("title", "version"):
        if key not in info:
            issues.append(f"Missing required info.{key}")

    return issues


def collect_operations(spec):
    """Flatten paths -> list of {path, method, tags, summary, description, has_responses, operation_id}."""
    operations = []
    for path, path_item in spec.get("paths", {}).items():
        if not isinstance(path_item, dict):
            continue
        for method, op in path_item.items():
            if method.lower() not in HTTP_METHODS or not isinstance(op, dict):
                continue
            operations.append({
                "path": path,
                "method": method.upper(),
                "operation_id": op.get("operationId"),
                "tags": op.get("tags", []),
                "has_summary_or_description": bool(op.get("summary") or op.get("description")),
                "has_responses": bool(op.get("responses")),
                "has_200_or_2xx_response": any(
                    str(code).startswith("2") for code in op.get("responses", {})
                ),
            })
    return operations


def group_by_tag(operations):
    groups = {}
    for op in operations:
        tags = op["tags"] or ["(untagged)"]
        for tag in tags:
            groups.setdefault(tag, []).append(op)
    return {tag: len(ops) for tag, ops in sorted(groups.items())}


def generate_markdown_report(result, path):
    spec_info = result["spec_info"]
    checks = result["checks"]
    quality = result["documentation_quality"]

    lines = [
        "# NFR6: Auto-Generated OpenAPI Specification — Results",
        "",
        f"**Result: {result['summary']['passed']}/{result['summary']['total_checks']} checks passed** — "
        f"{'PASS' if result['summary']['overall_pass'] else 'FAIL'}",
        "",
        "## Spec metadata",
        "",
        "| Item | Value |",
        "|------|-------|",
        f"| OpenAPI version | {spec_info['openapi_version']} |",
        f"| Title | {spec_info['title']} |",
        f"| API version | {spec_info['api_version']} |",
        f"| Endpoint groups (tags) | {spec_info['total_tags']} |",
        f"| Total paths | {spec_info['total_paths']} |",
        f"| Total operations (methods) | {spec_info['total_operations']} |",
        f"| Total schemas | {spec_info['total_schemas']} |",
        f"| Swagger UI URL | `/docs` |",
        f"| ReDoc URL | `/redoc` |",
        f"| Programmatic spec | `/openapi.json` |",
        "",
        "## Endpoint groups",
        "",
        "| Tag | Operations |",
        "|-----|-----------|",
    ]
    for tag, count in spec_info["operations_per_tag"].items():
        lines.append(f"| {tag} | {count} |")

    lines += [
        "",
        "## Documentation completeness",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Operations with summary/description | {quality['with_summary_or_description']}/{quality['total_operations']} "
        f"({quality['summary_coverage_pct']}%) |",
        f"| Operations with a documented 2xx response | {quality['with_2xx_response']}/{quality['total_operations']} "
        f"({quality['response_coverage_pct']}%) |",
        "",
        "## Checks",
        "",
        "| Check | Result | Evidence |",
        "|-------|--------|----------|",
    ]
    for c in checks:
        status = "PASS" if c["pass"] else "**FAIL**"
        lines.append(f"| {c['name']} | {status} | {c['evidence']} |")

    if quality["undocumented_operations"]:
        lines += ["", "## Operations missing a summary/description", ""]
        for op in quality["undocumented_operations"]:
            lines.append(f"- `{op['method']} {op['path']}`")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Markdown report saved to {path}")


def main():
    print("=" * 70)
    print("ArrowMapper Auto-Generated OpenAPI Specification Benchmark (NFR6)")
    print("=" * 70)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    checks = []

    print("\nFetching /openapi.json...")
    spec = fetch_openapi_spec()

    print("Validating spec structure...")
    structure_issues = validate_structure(spec)
    checks.append({
        "name": "OpenAPI spec is well-formed",
        "pass": not structure_issues,
        "evidence": "All required top-level keys present" if not structure_issues else "; ".join(structure_issues),
    })

    operations = collect_operations(spec)
    operations_per_tag = group_by_tag(operations)
    schemas = spec.get("components", {}).get("schemas", {})

    spec_info = {
        "openapi_version": spec.get("openapi", "unknown"),
        "title": spec.get("info", {}).get("title", "unknown"),
        "api_version": spec.get("info", {}).get("version", "unknown"),
        "total_paths": len(spec.get("paths", {})),
        "total_operations": len(operations),
        "total_schemas": len(schemas),
        "total_tags": len(operations_per_tag),
        "operations_per_tag": operations_per_tag,
    }
    print(f"  OpenAPI {spec_info['openapi_version']} | {spec_info['title']} v{spec_info['api_version']}")
    print(f"  {spec_info['total_paths']} paths | {spec_info['total_operations']} operations | "
          f"{spec_info['total_tags']} tags | {spec_info['total_schemas']} schemas")

    checks.append({
        "name": "At least one endpoint group (tag) present",
        "pass": spec_info["total_tags"] > 0,
        "evidence": f"{spec_info['total_tags']} tags found",
    })
    checks.append({
        "name": "All operations declare at least one response",
        "pass": all(op["has_responses"] for op in operations),
        "evidence": f"{sum(1 for op in operations if not op['has_responses'])} operation(s) missing a responses block",
    })

    with_summary = [op for op in operations if op["has_summary_or_description"]]
    without_summary = [op for op in operations if not op["has_summary_or_description"]]
    with_2xx = [op for op in operations if op["has_200_or_2xx_response"]]

    quality = {
        "total_operations": len(operations),
        "with_summary_or_description": len(with_summary),
        "summary_coverage_pct": round(100 * len(with_summary) / len(operations), 1) if operations else 0,
        "with_2xx_response": len(with_2xx),
        "response_coverage_pct": round(100 * len(with_2xx) / len(operations), 1) if operations else 0,
        "undocumented_operations": [{"method": op["method"], "path": op["path"]} for op in without_summary],
    }
    print(f"  Documentation coverage: {quality['summary_coverage_pct']}% have a summary/description, "
          f"{quality['response_coverage_pct']}% have a documented 2xx response")

    print("\nProbing /docs and /redoc...")
    docs_status = probe_status("/docs")
    redoc_status = probe_status("/redoc")
    checks.append({
        "name": "Swagger UI reachable (/docs)",
        "pass": docs_status == 200,
        "evidence": f"HTTP {docs_status}",
    })
    checks.append({
        "name": "ReDoc reachable (/redoc)",
        "pass": redoc_status == 200,
        "evidence": f"HTTP {redoc_status}",
    })
    print(f"  /docs  -> {docs_status}")
    print(f"  /redoc -> {redoc_status}")

    total = len(checks)
    passed = sum(1 for c in checks if c["pass"])

    result = {
        "spec_info": spec_info,
        "documentation_quality": quality,
        "checks": checks,
        "summary": {
            "total_checks": total,
            "passed": passed,
            "failed": total - passed,
            "overall_pass": passed == total,
        },
    }

    print(f"\n{passed}/{total} checks passed | NFR6: {'PASS' if passed == total else 'FAIL'}")
    if passed != total:
        print("Failures:")
        for c in checks:
            if not c["pass"]:
                print(f"  - {c['name']}: {c['evidence']}")

    json_path = os.path.join(OUTPUT_DIR, "NFR6_OpenAPI_Results.json")
    with open(json_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\nResults saved to {json_path}")

    generate_markdown_report(result, path=os.path.join(OUTPUT_DIR, "NFR6_OpenAPI_Results.md"))


if __name__ == "__main__":
    main()
