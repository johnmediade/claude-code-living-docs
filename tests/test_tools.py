"""Tests for the living-docs tools. Run from the repository root: python3 -m unittest discover tests"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import date, timedelta
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "tools"
sys.path.insert(0, str(TOOLS))
import chronicle  # noqa: E402
import livingdocs as ld  # noqa: E402

ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}


def run(tool: str, *args: str, stdin: str = "", cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOLS / tool), *args], input=stdin, capture_output=True, text=True, cwd=cwd, env=ENV)


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True, env=ENV).stdout


class Project(unittest.TestCase):
    """A throwaway git repository, set up for living docs."""

    lang = "en"

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve() / "demo"
        self.root.mkdir()
        git(self.root, "init", "-q", "-b", "main")
        (self.root / "app.py").write_text("print('hi')\n")
        r = run("setup_project.py", str(self.root), "--name", "Demo", "--lang", self.lang)
        self.assertEqual(r.returncode, 0, r.stderr)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "start")
        self.doc = self.root / "docs" / "DOCUMENTATION.md"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def stop(self, active: bool = False) -> str:
        r = run("docs_reminder.py", stdin=json.dumps({"cwd": str(self.root), "stop_hook_active": active}))
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def older(self, f: Path, seconds: int = 100) -> None:
        t = time.time() - seconds
        os.utime(f, (t, t))


class Setup(Project):
    def test_creates_everything_and_is_repeatable(self) -> None:
        self.assertTrue(self.doc.is_file())
        self.assertIn("Demo", (self.root / "CLAUDE.md").read_text())
        self.assertNotIn("{{", self.doc.read_text() + (self.root / "CLAUDE.md").read_text())
        s = json.loads((self.root / ".claude" / "settings.local.json").read_text())
        self.assertEqual(len(s["hooks"]["Stop"]), 1)
        self.assertEqual(len(s["hooks"]["SessionStart"]), 1)
        self.doc.write_text(self.doc.read_text() + "\nmine\n")
        r = run("setup_project.py", str(self.root))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("mine", self.doc.read_text())
        s = json.loads((self.root / ".claude" / "settings.local.json").read_text())
        self.assertEqual(len(s["hooks"]["Stop"]), 1)

    def test_keeps_other_settings_and_existing_claude_md(self) -> None:
        other = Path(self.tmp.name).resolve() / "other"
        other.mkdir()
        git(other, "init", "-q", "-b", "main")
        (other / "CLAUDE.md").write_text("my rules\n")
        (other / ".claude").mkdir()
        (other / ".claude" / "settings.local.json").write_text('{"permissions": {"allow": ["Bash(ls)"]}}')
        self.assertEqual(run("setup_project.py", str(other)).returncode, 0)
        self.assertEqual((other / "CLAUDE.md").read_text(), "my rules\n")
        s = json.loads((other / ".claude" / "settings.local.json").read_text())
        self.assertEqual(s["permissions"]["allow"], ["Bash(ls)"])
        self.assertIn("Stop", s["hooks"])

    def test_refuses_folder_without_git(self) -> None:
        plain = Path(self.tmp.name).resolve() / "plain"
        plain.mkdir()
        r = run("setup_project.py", str(plain))
        self.assertEqual(r.returncode, 1)
        self.assertEqual(list(plain.iterdir()), [])

    def test_broken_settings_are_not_overwritten(self) -> None:
        f = self.root / ".claude" / "settings.local.json"
        f.write_text("{broken")
        self.assertEqual(run("setup_project.py", str(self.root)).returncode, 1)
        self.assertEqual(f.read_text(), "{broken")

    def test_fresh_project_passes_the_check(self) -> None:
        r = run("check_docs.py", str(self.root))
        self.assertEqual(r.returncode, 0, r.stdout)


class Reminder(Project):
    def test_silent_when_nothing_changed(self) -> None:
        self.assertEqual(self.stop(), "")

    def test_blocks_once_when_code_is_newer_than_docs(self) -> None:
        self.older(self.doc)
        (self.root / "app.py").write_text("print('new')\n")
        out = json.loads(self.stop())
        self.assertEqual(out["decision"], "block")
        self.assertIn("Demo", out["reason"])
        self.assertIn("docs/DOCUMENTATION.md", out["reason"])
        self.assertEqual(self.stop(active=True), "")

    def test_silent_after_docs_were_updated(self) -> None:
        (self.root / "app.py").write_text("print('new')\n")
        self.older(self.root / "app.py")
        self.doc.write_text(self.doc.read_text() + "\n- updated\n")
        self.assertEqual(self.stop(), "")

    def test_new_folder_and_rename_count_as_changes(self) -> None:
        self.older(self.doc)
        (self.root / "src").mkdir()
        (self.root / "src" / "a b.py").write_text("x = 1\n")
        self.assertIn("block", self.stop())
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "more")
        self.assertEqual(self.stop(), "")
        git(self.root, "mv", "app.py", "main.py")
        self.assertIn("block", self.stop())

    def test_ignored_files_do_not_trigger(self) -> None:
        self.older(self.doc)
        (self.root / ".claude" / "notes.txt").write_text("x")
        (self.root / ".gitignore").write_text("node_modules/\n")
        (self.root / "CLAUDE.local.md").write_text("x")
        self.assertEqual(self.stop(), "")
        cfg = self.root / ".living-docs"
        cfg.write_text(cfg.read_text() + "ignore=data/, notes.txt\n")
        (self.root / "data").mkdir()
        (self.root / "data" / "x.csv").write_text("1")
        (self.root / "notes.txt").write_text("1")
        self.assertEqual(self.stop(), "")

    def test_project_without_config_or_git_is_left_alone(self) -> None:
        (self.root / ".living-docs").unlink()
        (self.root / "app.py").write_text("print('new')\n")
        self.assertEqual(self.stop(), "")
        r = run("docs_reminder.py", stdin=json.dumps({"cwd": self.tmp.name}))
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        r = run("docs_reminder.py", stdin="not json", cwd=Path(self.tmp.name))
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_docs_outside_the_project(self) -> None:
        outside = Path(self.tmp.name).resolve() / "synced"
        outside.mkdir()
        (outside / "DOCUMENTATION.md").write_text(self.doc.read_text())
        cfg = self.root / ".living-docs"
        cfg.write_text(cfg.read_text().replace("docs=docs", f"docs={outside}"))
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "cfg")
        self.older(outside / "DOCUMENTATION.md")
        (self.root / "app.py").write_text("print('new')\n")
        self.assertIn("block", self.stop())
        (outside / "DOCUMENTATION.md").write_text("# x\n")
        self.assertEqual(self.stop(), "")


class ReminderGerman(Project):
    lang = "de"

    def test_german_reminder_and_template(self) -> None:
        self.assertIn("Wo wir stehen", self.doc.read_text())
        self.older(self.doc)
        (self.root / "app.py").write_text("print('neu')\n")
        self.assertIn("Änderungsprotokoll", json.loads(self.stop())["reason"])
        self.assertEqual(run("check_docs.py", str(self.root)).returncode, 0)


class SessionStart(Project):
    def start(self) -> str:
        r = run("session_start.py", stdin=json.dumps({"cwd": str(self.root), "source": "startup"}))
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_shows_status_and_no_checks_when_fine(self) -> None:
        out = self.start()
        self.assertIn("Living docs for Demo", out)
        self.assertIn("What works today", out)
        self.assertNotIn("Documentation checks", out)

    def test_reports_overdue_review_and_long_status(self) -> None:
        old = (date.today() - timedelta(days=40)).isoformat()
        text = self.doc.read_text().replace("Last reviewed: " + date.today().isoformat(), "Last reviewed: " + old)
        text = text.replace("- The next step.", "- The next step.\n" + "- filler line for a very long status section\n" * 400)
        self.doc.write_text(text)
        out = self.start()
        self.assertIn("40 days ago", out)
        self.assertIn("shortened", out)
        self.assertLess(len(out), 10000)

    def test_quiet_without_setup_and_with_missing_doc(self) -> None:
        self.doc.unlink()
        self.assertIn("does not exist yet", self.start())
        (self.root / ".living-docs").unlink()
        self.assertEqual(self.start(), "")


class Checks(unittest.TestCase):
    def test_sections_ignore_code_fences_and_include_subsections(self) -> None:
        text = "# T\n\n## 1. Where we are\na\n### Sub\nb\n```\n## not a heading\n```\n## 📍 Changelog\nc\n"
        self.assertEqual(ld.find(text, "status"), "a\n### Sub\nb\n```\n## not a heading\n```")
        self.assertEqual(ld.find(text, "changelog"), "c")
        self.assertIsNone(ld.find(text, "ideas"))
        self.assertEqual(ld.find("## Getroffene Entscheidungen (Kurzfassung)\nx\n", "decisions"), "x")

    def test_count_ideas_in_tables_and_lists(self) -> None:
        self.assertEqual(ld.count_ideas("intro\n\n| Idea | Benefit |\n|---|---|\n| a | b |\n| c | d |\n"), 2)
        self.assertEqual(ld.count_ideas("- one\n  - detail\n- two\n1. three\n"), 3)
        self.assertEqual(ld.count_ideas("nothing yet"), 0)

    def test_check_finds_every_problem(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            cfg = {"docs": "docs", "main": "D.md", "lang": "en"}
            self.assertEqual(len(ld.check(root, cfg)), 1)  # document missing
            rows = "".join(f"| idea {i} | x | y |\n" for i in range(11))
            (root / "docs" / "D.md").write_text("## Where we are\nx\n## Improvement ideas\n| Idea | B | E |\n|---|---|---|\n" + rows + "Last reviewed: 2020-01-01\n")
            (root / "CLAUDE.md").write_text("line\n" * 201)
            found = "\n".join(ld.check(root, cfg, today=date(2020, 3, 1)))
            for part in ("“Decisions”", "“Changelog”", "60 days ago", "11 improvement ideas", "201 lines"):
                self.assertIn(part, found)
            self.assertNotIn("“Where we are”", found)

    def test_review_date_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            cfg = {"lang": "de"}
            body = "## Wo wir stehen\n## Entscheidungen\n## Verbesserungsideen\n## Änderungsprotokoll\nZuletzt gesichtet: 2026-01-01\n"
            (root / "docs" / "DOCUMENTATION.md").write_text(body)
            self.assertEqual(ld.check(root, cfg, today=date(2026, 2, 1)), [])
            self.assertEqual(len(ld.check(root, cfg, today=date(2026, 2, 2))), 1)


class Chronicle(unittest.TestCase):
    def test_adds_newest_first_keeps_twenty_and_skips_repeats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "index.md"
            f.write_text("# Overview\n\nintro\n")
            day = date(2026, 5, 4)
            chronicle.add(f, "Demo", "first   change\nwith break", day)
            chronicle.add(f, "Demo", "first change with break", day)
            self.assertEqual(f.read_text().count("first change"), 1)
            for i in range(25):
                chronicle.add(f, "Demo", f"change {i}", day)
            text = f.read_text()
            self.assertTrue(text.startswith("# Overview\n\nintro\n"))
            lines = [z for z in text.splitlines() if z.startswith("- ")]
            self.assertEqual(len(lines), 20)
            self.assertEqual(lines[0], "- 2026-05-04 · Demo · change 24")

    def test_post_commit_hook_writes_the_overview(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "p"
            root.mkdir()
            index = Path(tmp).resolve() / "all projects.md"
            index.write_text("# All\n")
            git(root, "init", "-q", "-b", "main")
            r = run("setup_project.py", str(root), "--name", "P", "--index", str(index))
            self.assertEqual(r.returncode, 0, r.stderr)
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "Add the first feature")
            self.assertIn("· P · Add the first feature", index.read_text())


if __name__ == "__main__":
    unittest.main()
