#!/usr/bin/env python3
"""Checks the documentation of a project against the living-docs rules.

Usage: check_docs.py [project folder]
Exit code 0 when everything is in order, 1 when something is off, 2 when the project is not set up.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import livingdocs as ld  # noqa: E402


def main(argv: list[str]) -> int:
    start = Path(argv[1]) if len(argv) > 1 else Path(".")
    root = ld.git_root(start) or start.resolve()
    cfg = ld.load(root)
    if cfg is None:
        print(f"No {ld.CONFIG} in {root}. Run tools/setup_project.py first.", file=sys.stderr)
        return 2
    found = ld.check(root, cfg)
    for f in found:
        print("- " + f)
    if not found:
        print("Docs are in order.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
