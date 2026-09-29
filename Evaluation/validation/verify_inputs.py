#!/usr/bin/env python3
"""Verify that pinned evaluation inputs still match the registered manifest."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import verify_manifest  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=PACKAGE_ROOT / "inputs" / "manifest.sha256")
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        result = verify_manifest(args.manifest, args.repo_root)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        for item in result["files"]:
            print(f"{'OK' if item['matches'] else 'FAIL'}  {item['path']}")
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
