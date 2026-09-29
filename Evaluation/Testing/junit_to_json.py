#!/usr/bin/env python3
"""Converts a JUnit XML report (written by `pytest --junit-xml=...`) into a
compact JSON summary. Used by run_backend_tests.sh since no pytest-json-report
plugin is installed in the test venv — junit-xml output is built into pytest
core, so this avoids adding a dependency.

Usage:
    python junit_to_json.py <input.xml> <output.json>
"""

import json
import sys
import xml.etree.ElementTree as ET


def main():
    if len(sys.argv) != 3:
        print("Usage: junit_to_json.py <input.xml> <output.json>", file=sys.stderr)
        sys.exit(1)
    xml_path, json_path = sys.argv[1], sys.argv[2]

    root = ET.parse(xml_path).getroot()
    suite = root if root.tag == "testsuite" else root.find("testsuite")

    tests = []
    for case in suite.iter("testcase"):
        status = "passed"
        message = None
        if case.find("failure") is not None:
            status, message = "failed", case.find("failure").get("message")
        elif case.find("error") is not None:
            status, message = "error", case.find("error").get("message")
        elif case.find("skipped") is not None:
            status, message = "skipped", case.find("skipped").get("message")
        tests.append({
            "classname": case.get("classname"),
            "name": case.get("name"),
            "time_s": float(case.get("time", 0)),
            "status": status,
            "message": message,
        })

    summary = {
        "total": int(suite.get("tests", 0)),
        "failures": int(suite.get("failures", 0)),
        "errors": int(suite.get("errors", 0)),
        "skipped": int(suite.get("skipped", 0)),
        "time_s": float(suite.get("time", 0)),
    }
    summary["passed"] = summary["total"] - summary["failures"] - summary["errors"] - summary["skipped"]

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "tests": tests}, f, indent=2)
    print(f"Wrote {len(tests)} test result(s) to {json_path}")


if __name__ == "__main__":
    main()
