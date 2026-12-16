#!/usr/bin/env python3
"""Claude Code hook for the SessionStart event: shows Claude where the project stands.

Prints the “Where we are” section of the main document and any documentation checks that
failed (review overdue, too many ideas, CLAUDE.md too long). Claude Code adds this text to
Claude's context. The hook never blocks and never fails a session.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import livingdocs as ld  # noqa: E402

MAX_STATUS = 6000  # Claude Code caps hook output at 10,000 characters


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    root = ld.git_root(data.get("cwd") or ".")
    if root is None:
        return 0
    cfg = ld.load(root)
    if cfg is None:
        return 0
    doc = ld.main_doc(root, cfg)
    shown = str(Path(cfg.get("docs", "docs")) / cfg.get("main", "DOCUMENTATION.md"))
    out: list[str] = []
    status = ld.find(doc.read_text(encoding="utf-8"), "status") if doc.is_file() else None
    if status and status.strip():
        if len(status) > MAX_STATUS:
            status = status[:MAX_STATUS].rsplit("\n", 1)[0] + "\n" + ld.say(cfg, "cut", doc=shown)
        out += [ld.say(cfg, "start_head", name=cfg.get("name", root.name), doc=shown), "", status.strip()]
    elif doc.is_file():
        out.append(ld.say(cfg, "start_none", doc=shown))
    found = ld.check(root, cfg)
    if found:
        out += ["", ld.say(cfg, "start_checks")] + ["- " + f for f in found]
    if out:
        print("\n".join(out).strip())
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
