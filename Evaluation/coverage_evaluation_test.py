#!/usr/bin/env python3
"""
ArrowMapper Test Coverage Evaluation (NFR7)
=========================================================
Verifies NFR7: "Backend and frontend test suites maintain at least 80%
statement coverage."

Unlike the other Evaluation/*.py scripts, this one does NOT hit the live
running system — it parses the machine-readable JSON files already produced
by run_backend_tests.sh and run_frontend_tests.sh under Evaluation/Test_coverage/:
    backend_coverage.json       (coverage.py JSON report, via --cov-report=json)
    backend_test_results.json   (junit-xml converted to JSON by junit_to_json.py)
    frontend_coverage.json      (Istanbul json-summary reporter)
    frontend_test_results.json  (Jest's own --json --outputFile report)
and rolls both suites into a single verdict against the >=80% target,
plus a grouped/stacked bar chart of covered vs. uncovered statements.

Usage:
    python coverage_evaluation_test.py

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
BACKEND_RESULTS_JSON = os.path.join(TEST_COVERAGE_DIR, "backend_test_results.json")
FRONTEND_COVERAGE_JSON = os.path.join(TEST_COVERAGE_DIR, "frontend_coverage.json")
FRONTEND_RESULTS_JSON = os.path.join(TEST_COVERAGE_DIR, "frontend_test_results.json")
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "NFR7_results")

COVERAGE_TARGET = 80.0

# Status palette (covered = good, uncovered = critical) — never reused for series identity.
COLOR_COVERED = "#0ca30c"
COLOR_UNCOVERED = "#d03b3b"
COLOR_TARGET_LINE = "#52514e"


def read_json(path, produced_by):
    if not os.path.exists(path):
        print(f"\n[ERROR] Required file not found: {path}")
        print(f"        Run {produced_by} first — it writes this file under Evaluation/Test_coverage/.")
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_backend(coverage_data, results_data):
    """coverage.py's JSON report ('totals') and our junit_to_json.py summary."""
    totals = coverage_data["totals"]
    stmts = totals["num_statements"]
    covered = totals["covered_lines"]
    summary = results_data["summary"]

    return {
        "statements": stmts,
        "missed_statements": totals["missing_lines"],
        "covered_statements": covered,
        "statement_coverage_pct": float(totals["percent_statements_covered"]),
        "tests_passed": summary["passed"],
        "tests_failed": summary["failures"],
        "tests_errors": summary["errors"],
        "tests_skipped": summary["skipped"],
        "tests_total": summary["total"],
    }


def parse_frontend(coverage_data, results_data):
    """Istanbul's coverage-summary.json ('total') and Jest's --json test report."""
    total = coverage_data["total"]

    return {
        "statement_coverage_pct": float(total["statements"]["pct"]),
        "branch_coverage_pct": float(total["branches"]["pct"]),
        "function_coverage_pct": float(total["functions"]["pct"]),
        "line_coverage_pct": float(total["lines"]["pct"]),
        "statements_covered": total["statements"]["covered"],
        "statements_total": total["statements"]["total"],
        "test_suites_passed": results_data.get("numPassedTestSuites", 0),
        "test_suites_total": results_data.get("numTotalTestSuites", 0),
        "tests_passed": results_data.get("numPassedTests", 0),
        "tests_failed": results_data.get("numFailedTests", 0),
        "tests_total": results_data.get("numTotalTests", 0),
    }


def generate_coverage_chart(backend, frontend, path):
    """Grouped + stacked bar chart: one cluster per suite, one bar per coverage
    metric available for that suite (backend only reports statement coverage;
    frontend reports statements/branches/functions/lines), each bar stacked as
    covered (bottom) + uncovered (top) up to 100%."""
    bars = [
        ("Backend\nStatements", backend["statement_coverage_pct"]),
        ("Frontend\nStatements", frontend["statement_coverage_pct"]),
        ("Frontend\nBranches", frontend["branch_coverage_pct"]),
        ("Frontend\nFunctions", frontend["function_coverage_pct"]),
        ("Frontend\nLines", frontend["line_coverage_pct"]),
    ]
    labels = [b[0] for b in bars]
    covered = [b[1] for b in bars]
    uncovered = [100 - v for v in covered]

    # x positions with an extra gap between the backend cluster (1 bar) and the
    # frontend cluster (4 bars) so the two suites read as separate groups.
    x = [0, 1.6, 2.6, 3.6, 4.6]
    bar_width = 0.7

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.bar(x, covered, width=bar_width, color=COLOR_COVERED, label="Covered",
           edgecolor="#fcfcfb", linewidth=2)
    ax.bar(x, uncovered, width=bar_width, bottom=covered, color=COLOR_UNCOVERED,
           label="Uncovered", edgecolor="#fcfcfb", linewidth=2)

    for xi, cov in zip(x, covered):
        ax.text(xi, min(cov + 3, 97), f"{cov:.1f}%", ha="center", va="bottom",
                fontsize=10, fontweight="bold", color="#0b0b0b")

    ax.axhline(COVERAGE_TARGET, color=COLOR_TARGET_LINE, linewidth=1.5, linestyle="--", zorder=3)
    ax.text(x[-1] + bar_width / 2 + 0.1, COVERAGE_TARGET, f"{COVERAGE_TARGET:.0f}% target",
            va="center", ha="left", fontsize=9, color=COLOR_TARGET_LINE)

    # Suite-cluster labels above each group.
    ax.text(x[0], 108, "Backend", ha="center", fontsize=11, fontweight="bold", color="#52514e")
    ax.text((x[1] + x[4]) / 2, 108, "Frontend", ha="center", fontsize=11, fontweight="bold", color="#52514e")

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylabel("Coverage (%)")
    ax.set_ylim(0, 115)
    ax.set_yticks(range(0, 101, 20))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#e1e0d9", linewidth=1, zorder=0)
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", frameon=False)
    ax.set_title("NFR7: Test Coverage — Backend vs. Frontend (target ≥80%)", fontweight="bold")

    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Coverage chart saved to {path}")


def generate_markdown_report(backend, frontend, verdict, path):
    lines = [
        "# NFR7: Test Coverage — Results",
        "",
        f"**Result: {verdict['overall_pass_label']}** — target is ≥{COVERAGE_TARGET:.0f}% statement coverage on both suites.",
        "",
        "![Coverage chart](NFR7_Coverage_Chart.png)",
        "",
        "## Backend (pytest-cov)",
        "",
        f"- Statement coverage: **{backend['statement_coverage_pct']:.1f}%** "
        f"({backend['covered_statements']}/{backend['statements']} statements) "
        f"— {'PASS' if backend['statement_coverage_pct'] >= COVERAGE_TARGET else 'FAIL'}",
        f"- Tests: {backend['tests_passed']} passed, {backend['tests_failed']} failed, "
        f"{backend['tests_errors']} errors, {backend['tests_skipped']} skipped "
        f"({backend['tests_total']} total)",
        "",
        "## Frontend (Jest/Istanbul)",
        "",
        f"- Statement coverage: **{frontend['statement_coverage_pct']:.1f}%** "
        f"({frontend['statements_covered']}/{frontend['statements_total']} statements) "
        f"— {'PASS' if frontend['statement_coverage_pct'] >= COVERAGE_TARGET else 'FAIL'}",
        f"- Branch coverage: {frontend['branch_coverage_pct']:.1f}%",
        f"- Function coverage: {frontend['function_coverage_pct']:.1f}%",
        f"- Line coverage: {frontend['line_coverage_pct']:.1f}%",
        f"- Test suites: {frontend['test_suites_passed']}/{frontend['test_suites_total']} passed",
        f"- Tests: {frontend['tests_passed']} passed, {frontend['tests_failed']} failed "
        f"({frontend['tests_total']} total)",
        "",
        "## Combined verdict",
        "",
        "| Suite | Statement coverage | Target | Result |",
        "|-------|--------------------|--------|--------|",
        f"| Backend | {backend['statement_coverage_pct']:.1f}% | ≥{COVERAGE_TARGET:.0f}% | "
        f"{'PASS' if verdict['backend_pass'] else 'FAIL'} |",
        f"| Frontend | {frontend['statement_coverage_pct']:.1f}% | ≥{COVERAGE_TARGET:.0f}% | "
        f"{'PASS' if verdict['frontend_pass'] else 'FAIL'} |",
        f"| **Combined (mean)** | **{verdict['combined_coverage_pct']:.1f}%** | ≥{COVERAGE_TARGET:.0f}% | "
        f"**{verdict['overall_pass_label']}** |",
        "",
        "Combined figure is the unweighted mean of the two suites' statement coverage; "
        "the overall verdict requires *both* suites individually meet the target, "
        "not just the mean.",
    ]

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Markdown report saved to {path}")


def main():
    print("=" * 70)
    print("ArrowMapper Test Coverage Evaluation (NFR7)")
    print("=" * 70)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print(f"\nReading backend coverage/results JSON from {TEST_COVERAGE_DIR}...")
    backend_coverage_data = read_json(BACKEND_COVERAGE_JSON, "run_backend_tests.sh")
    backend_results_data = read_json(BACKEND_RESULTS_JSON, "run_backend_tests.sh")
    backend = parse_backend(backend_coverage_data, backend_results_data)
    print(f"  Backend statement coverage: {backend['statement_coverage_pct']:.1f}% "
          f"({backend['covered_statements']}/{backend['statements']} statements) | "
          f"{backend['tests_passed']} passed, {backend['tests_failed']} failed")

    print(f"\nReading frontend coverage/results JSON from {TEST_COVERAGE_DIR}...")
    frontend_coverage_data = read_json(FRONTEND_COVERAGE_JSON, "run_frontend_tests.sh")
    frontend_results_data = read_json(FRONTEND_RESULTS_JSON, "run_frontend_tests.sh")
    frontend = parse_frontend(frontend_coverage_data, frontend_results_data)
    print(f"  Frontend statement coverage: {frontend['statement_coverage_pct']:.1f}% "
          f"(branch={frontend['branch_coverage_pct']:.1f}%, "
          f"funcs={frontend['function_coverage_pct']:.1f}%, "
          f"lines={frontend['line_coverage_pct']:.1f}%) | "
          f"{frontend['tests_passed']} passed, {frontend['tests_failed']} failed")

    backend_pass = backend["statement_coverage_pct"] >= COVERAGE_TARGET
    frontend_pass = frontend["statement_coverage_pct"] >= COVERAGE_TARGET
    combined_coverage_pct = (backend["statement_coverage_pct"] + frontend["statement_coverage_pct"]) / 2
    overall_pass = backend_pass and frontend_pass

    verdict = {
        "backend_pass": backend_pass,
        "frontend_pass": frontend_pass,
        "combined_coverage_pct": combined_coverage_pct,
        "overall_pass": overall_pass,
        "overall_pass_label": "PASS" if overall_pass else "FAIL",
    }

    print(f"\nGenerating coverage chart...")
    chart_path = os.path.join(OUTPUT_DIR, "NFR7_Coverage_Chart.png")
    generate_coverage_chart(backend, frontend, chart_path)

    result = {
        "coverage_target_pct": COVERAGE_TARGET,
        "backend": backend,
        "frontend": frontend,
        "verdict": verdict,
    }
    json_path = os.path.join(OUTPUT_DIR, "NFR7_Coverage_Results.json")
    with open(json_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"Results saved to {json_path}")

    generate_markdown_report(backend, frontend, verdict, path=os.path.join(OUTPUT_DIR, "NFR7_Coverage_Results.md"))

    print(f"\nBackend {backend['statement_coverage_pct']:.1f}% | "
          f"Frontend {frontend['statement_coverage_pct']:.1f}% | "
          f"Combined (mean) {combined_coverage_pct:.1f}% | "
          f"NFR7: {verdict['overall_pass_label']}")


if __name__ == "__main__":
    main()
