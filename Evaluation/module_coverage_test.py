#!/usr/bin/env python3
"""
ArrowMapper Test Suite Results — Per-Module Coverage
=========================================================
Granular companion to NFR7 (coverage_evaluation_test.py): NFR7 rolls backend
and frontend coverage into one combined >=80% verdict, which can hide a weak
module behind a healthy overall average. This script re-aggregates the same
per-file coverage data by source directory — services, api/routes,
infrastructure, models, schemas, shared for the backend; components, pages,
pages/admin, store, api, utils for the frontend — so any module dragging the
average down is visible on its own bar. Two separate charts are produced
(backend, frontend) since the two suites report different metrics and have
very different module layouts.

Reads the same JSON files run_backend_tests.sh / run_frontend_tests.sh
already write to Evaluation/Test_coverage/:
    backend_coverage.json    (coverage.py JSON report, per-file "summary")
    frontend_coverage.json   (Istanbul json-summary reporter, per-file stats)

Usage:
    python module_coverage_test.py

Prereqs: run_backend_tests.sh and run_frontend_tests.sh must have been run
at least once already (this script only reads their JSON output files) plus
`pip install matplotlib`.
"""

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEST_COVERAGE_DIR = os.path.join(SCRIPT_DIR, "Test_coverage")
BACKEND_COVERAGE_JSON = os.path.join(TEST_COVERAGE_DIR, "backend_coverage.json")
FRONTEND_COVERAGE_JSON = os.path.join(TEST_COVERAGE_DIR, "frontend_coverage.json")
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "Test_Suite_Results")

COVERAGE_TARGET = 80.0
COLOR_PASS = "#0ca30c"
COLOR_FAIL = "#d03b3b"
COLOR_TARGET_LINE = "#52514e"

DISPLAY_NAME_OVERRIDES = {
    "(root)": "app root",
    "api/routes": "routes",
    "infrastructure": "infra",
}


def read_json(path, produced_by):
    if not os.path.exists(path):
        print(f"\n[ERROR] Required file not found: {path}")
        print(f"        Run {produced_by} first — it writes this file under Evaluation/Test_coverage/.")
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _module_key(file_path, root_marker):
    """Group a file path by its immediate containing directory, relative to
    the given root marker — 'app/services/auth_service.py' -> 'services';
    'app/api/routes/documents.py' -> 'api/routes'; a file that sits directly
    under the root -> '(root)'. Handles both relative ('app/...') and
    absolute ('/home/.../app/...') path styles."""
    normalized = file_path.replace("\\", "/")
    marker_mid = f"/{root_marker}/"
    if marker_mid in normalized:
        after_root = normalized.split(marker_mid, 1)[1]
    elif normalized.startswith(f"{root_marker}/"):
        after_root = normalized[len(root_marker) + 1:]
    else:
        after_root = normalized
    directory = os.path.dirname(after_root)
    return directory if directory else "(root)"


def _finalize_modules(modules):
    result = []
    for name, agg in modules.items():
        pct = (agg["covered"] / agg["statements"] * 100) if agg["statements"] else 100.0
        result.append({
            "module": name,
            "display_name": DISPLAY_NAME_OVERRIDES.get(name, name),
            "statements": agg["statements"],
            "covered_statements": agg["covered"],
            "coverage_pct": round(pct, 1),
            "file_count": agg["files"],
            "pass": pct >= COVERAGE_TARGET,
        })
    result.sort(key=lambda m: m["coverage_pct"])
    return result


def aggregate_backend_modules(coverage_data):
    """coverage.py's per-file 'summary' has num_statements/covered_lines — sum
    both per module so the module % is statement-weighted, not a mean of
    per-file percentages (which would misweight small vs. large files)."""
    modules = {}
    for file_path, file_data in coverage_data["files"].items():
        key = _module_key(file_path, "app")
        summary = file_data["summary"]
        agg = modules.setdefault(key, {"statements": 0, "covered": 0, "files": 0})
        agg["statements"] += summary["num_statements"]
        agg["covered"] += summary["covered_lines"]
        agg["files"] += 1
    return _finalize_modules(modules)


def aggregate_frontend_modules(coverage_data):
    modules = {}
    for file_path, file_data in coverage_data.items():
        if file_path == "total":
            continue
        key = _module_key(file_path, "src")
        stmts = file_data["statements"]
        agg = modules.setdefault(key, {"statements": 0, "covered": 0, "files": 0})
        agg["statements"] += stmts["total"]
        agg["covered"] += stmts["covered"]
        agg["files"] += 1
    return _finalize_modules(modules)


def generate_module_chart(modules, suite_label, path):
    """Horizontal bar chart, one bar per module, sorted lowest-coverage-first
    so any module dragging the suite average down is immediately visible."""
    names = [m["display_name"] for m in modules]
    values = [m["coverage_pct"] for m in modules]
    colors = [COLOR_PASS if m["pass"] else COLOR_FAIL for m in modules]

    fig, ax = plt.subplots(figsize=(9, max(3, 0.55 * len(modules) + 1.5)))
    y = list(range(len(modules)))
    ax.barh(y, values, color=colors, height=0.6, edgecolor="#fcfcfb", linewidth=1.5, zorder=2)

    for yi, v, m in zip(y, values, modules):
        ax.text(v + 1.5, yi, f"{v:.1f}% ({m['covered_statements']}/{m['statements']})",
                va="center", ha="left", fontsize=9, color="#0b0b0b")

    ax.axvline(COVERAGE_TARGET, color=COLOR_TARGET_LINE, linewidth=1.5, linestyle="--", zorder=3)
    ax.text(COVERAGE_TARGET, -0.7, f"{COVERAGE_TARGET:.0f}% target",
            rotation=90, va="bottom", ha="right", fontsize=8, color=COLOR_TARGET_LINE)

    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=10)
    ax.set_xlabel("Statement coverage (%)")
    ax.set_xlim(0, 118)
    ax.invert_yaxis()  # lowest coverage at top
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="x", color="#e1e0d9", linewidth=1, zorder=0)
    ax.set_axisbelow(True)
    ax.set_title(f"Test Suite Results — {suite_label} coverage by module", fontweight="bold")

    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"{suite_label} module coverage chart saved to {path}")


def generate_markdown_report(backend_modules, frontend_modules, path):
    def table(modules):
        lines = ["| Module | Coverage | Statements | Files | Result |",
                 "|--------|---------:|-----------:|------:|--------|"]
        for m in modules:
            lines.append(
                f"| {m['display_name']} | {m['coverage_pct']:.1f}% | "
                f"{m['covered_statements']}/{m['statements']} | {m['file_count']} | "
                f"{'PASS' if m['pass'] else 'FAIL'} |"
            )
        return lines

    below_target = [m for m in backend_modules + frontend_modules if not m["pass"]]

    lines = [
        "# Test Suite Results — Per-Module Coverage",
        "",
        "Granular companion to NFR7's combined verdict: modules are re-aggregated "
        "from the same per-file coverage data used there, so a weak module can't "
        "hide behind a healthy suite-wide average.",
        "",
        "## Backend",
        "",
        "![Backend module coverage](Backend_Module_Coverage.png)",
        "",
    ] + table(backend_modules) + [
        "",
        "## Frontend",
        "",
        "![Frontend module coverage](Frontend_Module_Coverage.png)",
        "",
    ] + table(frontend_modules) + [
        "",
        f"## Modules below the {COVERAGE_TARGET:.0f}% target",
        "",
    ]

    if below_target:
        for m in below_target:
            lines.append(f"- **{m['display_name']}**: {m['coverage_pct']:.1f}% "
                          f"({m['covered_statements']}/{m['statements']} statements)")
    else:
        lines.append(f"None — every module meets the ≥{COVERAGE_TARGET:.0f}% target.")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Markdown report saved to {path}")


def main():
    print("=" * 70)
    print("ArrowMapper Test Suite Results — Per-Module Coverage")
    print("=" * 70)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print(f"\nReading {BACKEND_COVERAGE_JSON}...")
    backend_coverage_data = read_json(BACKEND_COVERAGE_JSON, "run_backend_tests.sh")
    backend_modules = aggregate_backend_modules(backend_coverage_data)
    for m in backend_modules:
        print(f"  {m['display_name']:<15} {m['coverage_pct']:>5.1f}%  "
              f"({m['covered_statements']}/{m['statements']} statements, {m['file_count']} files)")

    print(f"\nReading {FRONTEND_COVERAGE_JSON}...")
    frontend_coverage_data = read_json(FRONTEND_COVERAGE_JSON, "run_frontend_tests.sh")
    frontend_modules = aggregate_frontend_modules(frontend_coverage_data)
    for m in frontend_modules:
        print(f"  {m['display_name']:<15} {m['coverage_pct']:>5.1f}%  "
              f"({m['covered_statements']}/{m['statements']} statements, {m['file_count']} files)")

    generate_module_chart(backend_modules, "Backend", os.path.join(OUTPUT_DIR, "Backend_Module_Coverage.png"))
    generate_module_chart(frontend_modules, "Frontend", os.path.join(OUTPUT_DIR, "Frontend_Module_Coverage.png"))

    result = {
        "coverage_target_pct": COVERAGE_TARGET,
        "backend_modules": backend_modules,
        "frontend_modules": frontend_modules,
    }
    json_path = os.path.join(OUTPUT_DIR, "Test_Suite_Results.json")
    with open(json_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\nResults saved to {json_path}")

    generate_markdown_report(backend_modules, frontend_modules,
                              path=os.path.join(OUTPUT_DIR, "Test_Suite_Results.md"))

    below_target = [m for m in backend_modules + frontend_modules if not m["pass"]]
    if below_target:
        print(f"\n{len(below_target)} module(s) below the {COVERAGE_TARGET:.0f}% target:")
        for m in below_target:
            print(f"  - {m['display_name']}: {m['coverage_pct']:.1f}%")
    else:
        print(f"\nAll modules meet the {COVERAGE_TARGET:.0f}% target.")


if __name__ == "__main__":
    main()
