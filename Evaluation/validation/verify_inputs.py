#!/usr/bin/env python3
"""Verify that pinned evaluation inputs still match what was registered.

Two checks run: the ontology manifest, and every input of ``preregistration.yaml`` that carries a
SHA-256. Only inputs that never change during development carry one: the ontology files, the
manifest that pins them, and the pinned tool versions. ``--study`` limits
the second check to the studies about to run, so an edit to another objective's registered file does
not stop this one.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import verify_manifest, verify_registered_inputs  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=PACKAGE_ROOT / "inputs" / "manifest.sha256")
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--preregistration", type=Path, default=PACKAGE_ROOT / "config" / "preregistration.yaml")
    parser.add_argument("--study", action="append", metavar="ID",
                        help="check only this study's registered inputs, for example E-RO5 (repeatable)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        result = verify_manifest(args.manifest, args.repo_root)
        registered = verify_registered_inputs(args.preregistration, args.repo_root, args.study)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"manifest": result, "registered_inputs": registered}, indent=2, sort_keys=True))
    else:
        for item in result["files"]:
            print(f"{'OK' if item['matches'] else 'FAIL'}  {item['path']}")
        for item in registered["inputs"]:
            print(f"{'OK' if item['matches'] else 'FAIL'}  {item['study']}  {item['path']}")
        if registered["unhashed"]:
            print(f"{len(registered['unhashed'])} registered input(s) carry no hash (development files, not pinned)")
        for name in registered["unknown_studies"]:
            print(f"FAIL  unknown study {name}")
    return 0 if result["valid"] and registered["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
