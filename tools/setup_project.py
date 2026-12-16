#!/usr/bin/env python3
"""Sets up a project for living docs. Safe to run again: nothing that exists is overwritten.

Usage: setup_project.py <project folder> [--name NAME] [--docs FOLDER] [--lang en|de] [--index FILE]

  --name   project name used in reminders (default: folder name)
  --docs   documentation folder, inside the project (default: docs) or an absolute path,
           for example a synced folder outside the repository
  --lang   language of templates and reminders: en (default) or de
  --index  overview file that gets one line per commit (optional, installs a git post-commit hook)

What it does:
  1. writes .living-docs (the settings the tools read)
  2. creates the main document from the template, if there is none
  3. creates CLAUDE.md from the template, if there is none
  4. adds the Stop and SessionStart hooks to .claude/settings.local.json
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
TEMPLATES = TOOLS.parent / "templates"
sys.path.insert(0, str(TOOLS))
import livingdocs as ld  # noqa: E402


def fill(text: str, name: str) -> str:
    return text.replace("{{PROJECT}}", name).replace("{{DATE}}", date.today().isoformat())


def add_hook(settings: dict, event: str, command: str, matcher: str | None = None) -> bool:
    groups = settings.setdefault("hooks", {}).setdefault(event, [])
    if any(h.get("command") == command for g in groups for h in g.get("hooks", [])):
        return False
    group: dict = {"hooks": [{"type": "command", "command": command, "timeout": 30}]}
    if matcher:
        group["matcher"] = matcher
    groups.append(group)
    return True


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Set up a project for living docs.")
    ap.add_argument("project")
    ap.add_argument("--name")
    ap.add_argument("--docs", default="docs")
    ap.add_argument("--lang", choices=("en", "de"), default="en")
    ap.add_argument("--index")
    a = ap.parse_args(argv[1:])

    project = Path(a.project).expanduser().resolve()
    root = ld.git_root(project)
    if root is None or root.resolve() != project:
        print(f"{project} is not the top folder of a git repository. Run “git init” there first. Nothing was changed.", file=sys.stderr)
        return 1
    name = a.name or project.name
    done: list[str] = []

    cfg_file = project / ld.CONFIG
    if cfg_file.exists():
        done.append(f"kept      {ld.CONFIG} (already there)")
    else:
        lines = [f"name={name}", f"docs={a.docs}", "main=DOCUMENTATION.md", f"lang={a.lang}"]
        if a.index:
            lines.append(f"index={Path(a.index).expanduser().resolve()}")
        cfg_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        done.append(f"created   {ld.CONFIG}")
    cfg = ld.load(project) or {}
    name = cfg.get("name", name)
    language = ld.lang(cfg)

    docs = ld.docs_dir(project, cfg)
    docs.mkdir(parents=True, exist_ok=True)
    doc = ld.main_doc(project, cfg)
    if doc.exists():
        done.append(f"kept      {doc} (already there)")
    else:
        doc.write_text(fill((TEMPLATES / language / "DOCUMENTATION.md").read_text(encoding="utf-8"), name), encoding="utf-8")
        done.append(f"created   {doc}")

    claude = project / "CLAUDE.md"
    if claude.exists() or (project / ".claude" / "CLAUDE.md").exists():
        done.append(f"kept      CLAUDE.md (already there; copy the documentation rules from templates/{language}/CLAUDE.project.md if they are missing)")
    else:
        text = fill((TEMPLATES / language / "CLAUDE.project.md").read_text(encoding="utf-8"), name)
        claude.write_text(text.replace("{{DOCS}}", cfg.get("docs", "docs").rstrip("/")).replace("{{MAIN}}", cfg.get("main", "DOCUMENTATION.md")), encoding="utf-8")
        done.append("created   CLAUDE.md")

    settings_file = project / ".claude" / "settings.local.json"
    settings_file.parent.mkdir(exist_ok=True)
    try:
        settings = json.loads(settings_file.read_text(encoding="utf-8")) if settings_file.exists() else {}
    except ValueError:
        print(f"{settings_file} is not valid JSON. Fix it and run setup again. Hooks were not added.", file=sys.stderr)
        return 1
    changed = add_hook(settings, "Stop", f'python3 "{TOOLS / "docs_reminder.py"}"')
    changed = add_hook(settings, "SessionStart", f'python3 "{TOOLS / "session_start.py"}"', "startup|resume|clear|compact") or changed
    if changed:
        settings_file.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        done.append("added     hooks in .claude/settings.local.json")
    else:
        done.append("kept      hooks in .claude/settings.local.json (already there)")

    if cfg.get("index"):
        current = subprocess.run(["git", "-C", str(project), "config", "core.hooksPath"], capture_output=True, text=True).stdout.strip()
        hooks_dir = project / (current or ".githooks")
        hook = hooks_dir / "post-commit"
        call = f'"{TOOLS / "post-commit"}" "$@"'
        if hook.exists() and str(TOOLS / "post-commit") not in hook.read_text(encoding="utf-8"):
            done.append(f"skipped   git hook: {hook} exists. Add this line to it yourself: {call}")
        else:
            hooks_dir.mkdir(parents=True, exist_ok=True)
            hook.write_text(f"#!/usr/bin/env bash\nexec {call}\n", encoding="utf-8")
            hook.chmod(0o755)
            if not current:
                subprocess.run(["git", "-C", str(project), "config", "core.hooksPath", ".githooks"], check=True)
            done.append(f"installed git post-commit hook in {hooks_dir.name}/")

    print(f"Living docs set up for {name}:")
    for d in done:
        print("  " + d)
    print("Start a new Claude Code session in the project to load the hooks.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
