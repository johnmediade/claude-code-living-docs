#!/usr/bin/env python3
"""Adds one line per commit to an overview file, for people with several projects.

Usage: chronicle.py <overview file> <project name> <text>
- writes “- YYYY-MM-DD · project · text” right below <!-- chronicle:start -->
- keeps the newest 20 entries
- adds the block at the end of the file if it is missing
Called by the git post-commit hook that setup_project.py installs when you pass --index.
"""
from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

KEEP = 20
BLOCK = re.compile(r"<!-- chronicle:start -->\n(.*?)<!-- chronicle:end -->", re.S)


def add(file: Path, project: str, text: str, today: date | None = None) -> None:
    s = file.read_text(encoding="utf-8")
    m = BLOCK.search(s)
    if not m:
        s = s.rstrip() + "\n\n## Latest changes\n<!-- chronicle:start -->\n<!-- chronicle:end -->\n"
        m = BLOCK.search(s)
    text = " ".join(text.split())[:200]
    new = f"- {(today or date.today()).isoformat()} · {project} · {text}"
    old = [z for z in m.group(1).splitlines() if z.strip()]
    if old and old[0] == new:
        return
    lines = [new] + old[: KEEP - 1]
    file.write_text(s[: m.start(1)] + "\n".join(lines) + "\n" + s[m.end(1):], encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    add(Path(sys.argv[1]).expanduser(), sys.argv[2], sys.argv[3])
