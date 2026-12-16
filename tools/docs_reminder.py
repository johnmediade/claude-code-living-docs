#!/usr/bin/env python3
"""Claude Code hook for the Stop event: reminds Claude once to update the docs.

If the project has uncommitted changes that are newer than every documentation file,
Claude is asked to update the docs before the turn ends. The hook blocks only once per
turn (stop_hook_active), so it can never loop. A project without .living-docs is left alone.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import livingdocs as ld  # noqa: E402

# Changes here never call for a docs update.
IGNORED = (".claude/", ".githooks/", ".git/", "node_modules/", "dist/", "build/", ".venv/", "__pycache__/", ld.CONFIG, ".gitignore", "CLAUDE.local.md")


def changed_files(root: Path) -> list[str]:
    """Paths of all uncommitted changes, relative to the project."""
    out = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "-z"], capture_output=True, text=True).stdout
    parts = out.split("\0")
    paths: list[str] = []
    i = 0
    while i < len(parts):
        entry = parts[i]
        i += 1
        if len(entry) < 4:
            continue
        paths.append(entry[3:])
        if entry[0] in "RC":  # rename or copy: the next field is the old path
            i += 1
    return paths


def matches(rel: str, pattern: str) -> bool:
    """True if rel is the ignored file or lies inside the ignored folder."""
    p = pattern.rstrip("/")
    return rel.rstrip("/") == p or rel.startswith(p + "/")


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    if data.get("stop_hook_active"):
        return 0
    root = ld.git_root(data.get("cwd") or ".")
    if root is None:
        return 0
    cfg = ld.load(root)
    if cfg is None:
        return 0
    docs = ld.docs_dir(root, cfg)
    ignored = list(IGNORED) + [p.strip() for p in cfg.get("ignore", "").split(",") if p.strip()]
    try:
        ignored.append(docs.resolve().relative_to(root.resolve()).as_posix() + "/")
    except ValueError:
        pass  # docs live outside the project
    link = cfg.get("docs", "docs")
    if not Path(link).expanduser().is_absolute():
        ignored.append(link.strip("/"))  # a symlink to the docs shows up as a plain file
    times = []
    for rel in changed_files(root):
        if any(matches(rel, p) for p in ignored):
            continue
        f = root / rel
        if f.is_file():
            times.append(f.stat().st_mtime)
        elif f.is_dir():
            times.extend(x.stat().st_mtime for x in f.rglob("*") if x.is_file())
    if not times:
        return 0
    doc_files = list(docs.glob("*.md")) if docs.is_dir() else []
    index = cfg.get("index", "")
    if index and Path(index).expanduser().is_file():
        doc_files.append(Path(index).expanduser())
    doc_time = max((f.stat().st_mtime for f in doc_files), default=0)
    if doc_time >= max(times):
        return 0
    reason = ld.say(cfg, "reminder", name=cfg.get("name", root.name), doc=str(Path(cfg.get("docs", "docs")) / cfg.get("main", "DOCUMENTATION.md")))
    print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
