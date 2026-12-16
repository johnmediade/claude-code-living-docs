"""Shared helpers for the living-docs tools: config, sections, checks.

Standard library only, works with Python 3.9 and newer.
"""
from __future__ import annotations

import re
import subprocess
from datetime import date
from pathlib import Path

CONFIG = ".living-docs"

# A section is found when its heading contains one of these words (English or German).
HEADINGS = {
    "status": ("where we are", "wo wir stehen"),
    "decisions": ("decisions", "entscheidungen"),
    "ideas": ("improvement ideas", "verbesserungsideen"),
    "changelog": ("changelog", "änderungsprotokoll"),
}
REVIEWED = re.compile(r"(?:Last reviewed|Zuletzt gesichtet):\s*(\d{4}-\d{2}-\d{2})", re.I)

MAX_CLAUDE_MD_LINES = 200  # size the Claude Code docs recommend per CLAUDE.md
MAX_IDEAS = 10
MAX_REVIEW_DAYS = 31

TEXT = {
    "en": {
        "no_doc": "The main document {doc} does not exist yet. Create it from the template.",
        "no_section": "{doc} has no section “{section}”.",
        "no_review": "{doc} has no line “Last reviewed: YYYY-MM-DD”.",
        "review_old": "{doc} was last reviewed on {day} ({days} days ago). Suggest a review: trim, merge, update.",
        "too_many_ideas": "{doc} lists {n} improvement ideas, the limit is {max}. Drop the weakest.",
        "claude_long": "{file} has {n} lines, the recommended limit is {max}. Shorten it or move parts to .claude/rules/.",
        "reminder": (
            "Living docs: {name} has code changes that are newer than its documentation. "
            "Before you end this turn, update {doc}: replace “Where we are” with the current state, "
            "add a changelog entry (date, commit if there is one) and record any decision with its reason. "
            "Never put passwords, tokens, keys or IP addresses into the docs. "
            "If the change is too small to matter for the docs, say so in one sentence and end the turn."
        ),
        "start_head": "Living docs for {name} ({doc}):",
        "start_none": "Living docs: {doc} has no “Where we are” section yet. Read the document before you answer.",
        "start_checks": "Documentation checks to raise with the user:",
        "cut": "[… shortened, read the full section in {doc}]",
    },
    "de": {
        "no_doc": "Das Hauptdokument {doc} gibt es noch nicht. Lege es aus der Vorlage an.",
        "no_section": "In {doc} fehlt der Abschnitt „{section}“.",
        "no_review": "In {doc} fehlt die Zeile „Zuletzt gesichtet: JJJJ-MM-TT“.",
        "review_old": "{doc} wurde zuletzt am {day} gesichtet (vor {days} Tagen). Schlage eine Sichtung vor: kürzen, zusammenfassen, aktualisieren.",
        "too_many_ideas": "{doc} führt {n} Verbesserungsideen, erlaubt sind {max}. Die schwächste fliegt raus.",
        "claude_long": "{file} hat {n} Zeilen, empfohlen sind höchstens {max}. Kürzen oder Teile nach .claude/rules/ verschieben.",
        "reminder": (
            "Living docs: In {name} gibt es Änderungen am Code, die neuer sind als die Doku. "
            "Zieh vor dem Ende dieser Runde {doc} nach: „Wo wir stehen“ durch den aktuellen Stand ersetzen, "
            "einen Eintrag ins Änderungsprotokoll (Datum, Commit falls vorhanden) und jede Entscheidung mit Begründung. "
            "Keine Passwörter, Tokens, Schlüssel oder IP-Adressen in die Doku. "
            "Ist die Änderung so klein, dass sie in der Doku nichts ändert, sag das in einem Satz und beende die Runde."
        ),
        "start_head": "Living docs für {name} ({doc}):",
        "start_none": "Living docs: {doc} hat noch keinen Abschnitt „Wo wir stehen“. Lies das Dokument, bevor du antwortest.",
        "start_checks": "Hinweise zur Doku, die du dem Nutzer nennen sollst:",
        "cut": "[… gekürzt, den ganzen Abschnitt in {doc} lesen]",
    },
}
SECTION_NAMES = {
    "en": {"status": "Where we are", "decisions": "Decisions", "ideas": "Improvement ideas", "changelog": "Changelog"},
    "de": {"status": "Wo wir stehen", "decisions": "Entscheidungen", "ideas": "Verbesserungsideen", "changelog": "Änderungsprotokoll"},
}


def git_root(start: str | Path) -> Path | None:
    """Top folder of the git repository that contains start, or None."""
    try:
        out = subprocess.run(["git", "-C", str(start), "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
    except Exception:
        return None
    top = out.stdout.strip()
    return Path(top) if top else None


def load(root: Path) -> dict[str, str] | None:
    """Reads .living-docs (key=value lines, # starts a comment). None if the project is not set up."""
    f = root / CONFIG
    if not f.is_file():
        return None
    cfg: dict[str, str] = {}
    for line in f.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        cfg[k.strip()] = v.strip()
    return cfg


def lang(cfg: dict[str, str]) -> str:
    return "de" if cfg.get("lang", "en").lower().startswith("de") else "en"


def say(cfg: dict[str, str], key: str, **values: object) -> str:
    return TEXT[lang(cfg)][key].format(**values)


def docs_dir(root: Path, cfg: dict[str, str]) -> Path:
    """Folder with the documentation. Relative paths are inside the project, absolute ones may live anywhere."""
    p = Path(cfg.get("docs", "docs")).expanduser()
    return p if p.is_absolute() else root / p


def main_doc(root: Path, cfg: dict[str, str]) -> Path:
    return docs_dir(root, cfg) / cfg.get("main", "DOCUMENTATION.md")


def sections(text: str) -> list[tuple[int, str, str]]:
    """All sections as (heading level, heading text, body). The body runs to the next heading of the
    same or a higher level, so it includes subsections. Headings inside code fences are ignored."""
    lines = text.splitlines()
    heads: list[tuple[int, int, str]] = []
    fence = False
    for i, line in enumerate(lines):
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
            continue
        if fence:
            continue
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if m:
            heads.append((i, len(m.group(1)), m.group(2)))
    out = []
    for n, (i, level, title) in enumerate(heads):
        end = len(lines)
        for j, other_level, _ in heads[n + 1:]:
            if other_level <= level:
                end = j
                break
        out.append((level, title, "\n".join(lines[i + 1:end]).strip("\n")))
    return out


def find(text: str, key: str) -> str | None:
    """Body of the first section whose heading matches the key from HEADINGS, or None."""
    for _, title, body in sections(text):
        t = title.lower()
        if any(word in t for word in HEADINGS[key]):
            return body
    return None


def count_ideas(body: str) -> int:
    """Counts the open ideas in a section: rows of the first table, otherwise top-level list items."""
    rows = [z for z in body.splitlines() if z.strip().startswith("|")]
    if len(rows) >= 2:
        return max(0, len(rows) - 2)  # header and separator line
    return sum(1 for z in body.splitlines() if re.match(r"^(?:[-*+]|\d+[.)])\s+\S", z))


def check(root: Path, cfg: dict[str, str], today: date | None = None) -> list[str]:
    """Everything that is off, as readable sentences. An empty list means the docs are in order."""
    today = today or date.today()
    found: list[str] = []
    doc = main_doc(root, cfg)
    name = doc.name
    if not doc.is_file():
        found.append(say(cfg, "no_doc", doc=name))
    else:
        text = doc.read_text(encoding="utf-8")
        for key in ("status", "decisions", "ideas", "changelog"):
            if find(text, key) is None:
                found.append(say(cfg, "no_section", doc=name, section=SECTION_NAMES[lang(cfg)][key]))
        m = REVIEWED.search(text)
        if not m:
            found.append(say(cfg, "no_review", doc=name))
        else:
            try:
                day = date.fromisoformat(m.group(1))
                days = (today - day).days
                if days > MAX_REVIEW_DAYS:
                    found.append(say(cfg, "review_old", doc=name, day=day.isoformat(), days=days))
            except ValueError:
                found.append(say(cfg, "no_review", doc=name))
        ideas = find(text, "ideas")
        if ideas is not None:
            n = count_ideas(ideas)
            if n > MAX_IDEAS:
                found.append(say(cfg, "too_many_ideas", doc=name, n=n, max=MAX_IDEAS))
    for rel in ("CLAUDE.md", ".claude/CLAUDE.md"):
        f = root / rel
        if f.is_file():
            n = len(f.read_text(encoding="utf-8").splitlines())
            if n > MAX_CLAUDE_MD_LINES:
                found.append(say(cfg, "claude_long", file=rel, n=n, max=MAX_CLAUDE_MD_LINES))
    return found
