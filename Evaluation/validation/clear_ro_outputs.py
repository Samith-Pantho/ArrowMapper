#!/usr/bin/env python3
"""Safely clear generated evidence for one selected research objective."""

from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parent
OUTPUTS_ROOT = PACKAGE_ROOT / "outputs"
RO_PATTERN = re.compile(r"ro[1-5]", re.IGNORECASE)
KEEP_NAMES = {".gitkeep", ".gitignore"}


def clear_ro_output(selector: str, *, outputs_root: Path = OUTPUTS_ROOT) -> tuple[Path, int]:
    if not RO_PATTERN.fullmatch(selector):
        raise ValueError(f"invalid RO selector: {selector}")
    normalized = selector.lower()
    root = outputs_root.resolve()
    target = (root / normalized).resolve()
    if target.parent != root or target.name != normalized:
        raise RuntimeError(f"refusing unsafe RO output path: {target}")

    target.mkdir(parents=True, exist_ok=True)
    removed = 0

    def clear(directory: Path) -> int:
        """Remove generated entries below ``directory`` but keep the layout files.

        ``.gitkeep`` and ``.gitignore`` describe how the output tree is versioned,
        not what a run produced. Deleting them would make every run rewrite the
        repository layout and lose the rule that keeps 3,510 generated modules
        out of version control.
        """
        count = 0
        for child in directory.iterdir():
            if child.name in KEEP_NAMES:
                continue
            if child.is_symlink() or child.is_file():
                child.unlink()
                count += 1
            elif child.is_dir():
                if child.resolve().parent != directory.resolve():
                    raise RuntimeError(f"refusing unsafe nested output path: {child}")
                count += clear(child)
                if not any(child.iterdir()):
                    child.rmdir()
            else:
                raise RuntimeError(f"refusing unknown output entry: {child}")
        return count

    removed = clear(target)
    return target, removed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("ro", help="RO1, RO2, RO3, RO4, or RO5")
    args = parser.parse_args()
    try:
        target, removed = clear_ro_output(args.ro)
    except (ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    print(f"Cleared {removed} stale output entr{'y' if removed == 1 else 'ies'} from {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
