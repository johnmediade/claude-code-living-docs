# Living docs for Claude Code

Documentation that stays current while you build with [Claude Code](https://code.claude.com/docs). A small method, three templates and four tools that hold Claude to it.

The problem: Claude builds fast, and the docs fall behind. A week later nobody knows where the project stands, a new session starts from zero, and `CLAUDE.md` has grown into a diary.

The method in one sentence: **rules go into `CLAUDE.md`, the state of the project goes into one living document, and a change is done only when that document is updated.**

## The method

1. **Separate rules from state.** `CLAUDE.md` holds stable rules. What is built, what is open and what was decided lives in `docs/DOCUMENTATION.md`. Status that sits in `CLAUDE.md` is loaded into every session and goes stale.
2. **Read the state first.** Before the first answer Claude reads “Where we are” and the changelog. A hook puts that section into every new session, so it does not depend on Claude remembering.
3. **Docs are part of the work.** A change is done when the docs are updated: the current state, a changelog entry with date and commit, and every decision with its reason. A hook reminds Claude once at the end of a turn if code is newer than the docs.
4. **Replace, do not append.** “Where we are” describes today. It is rewritten, never extended. The history is in the changelog, the details are in git.
5. **Stay lean.** Every line must pass one test: does someone new need this to continue or to avoid a mistake? Nothing that the code or git already shows. Keep each `CLAUDE.md` under 200 lines, the size the [Claude Code docs](https://code.claude.com/docs/en/memory) recommend.
6. **Decisions keep their reasons.** A decision is never trimmed while it still holds. It is the part of the docs that the code cannot tell you.
7. **Ten ideas at most.** What Claude notices along the way goes under “Improvement ideas” with benefit and effort, and is not built unasked. A new idea pushes out the weakest.
8. **Review once a month.** The document carries a line “Last reviewed: YYYY-MM-DD”. When it is older than a month, Claude proposes a review: trim, merge, update.

## What is in the box

| Path | What it is |
|---|---|
| `templates/en`, `templates/de` | `CLAUDE.global.md` (rules for all projects), `CLAUDE.project.md`, `DOCUMENTATION.md`, in English and German |
| `tools/setup_project.py` | Sets up a project: settings file, documents from the templates, hooks |
| `tools/docs_reminder.py` | Hook at the end of a turn (`Stop`): asks Claude once to update the docs when code is newer |
| `tools/session_start.py` | Hook at the start of a session (`SessionStart`): shows Claude “Where we are” and failed checks |
| `tools/check_docs.py` | Checks a project: sections present, review date, number of ideas, length of `CLAUDE.md` |
| `tools/chronicle.py`, `tools/post-commit` | Optional: one line per commit in an overview file, for people with several projects |

The tools need Python 3.9 or newer and git. Nothing else is installed.

## Set up a project

Clone this repository to a place where it can stay, because the hooks point to it:

```bash
git clone https://github.com/johnmediade/claude-code-living-docs.git ~/claude-code-living-docs
```

Then set up your project. It must be a git repository:

```bash
python3 ~/claude-code-living-docs/tools/setup_project.py ~/code/my-project --name "My Project"
```

This creates `.living-docs`, `docs/DOCUMENTATION.md` and `CLAUDE.md` (only if they do not exist yet) and adds two hooks to `.claude/settings.local.json`. Running it again changes nothing that is already there. Start a new Claude Code session in the project to load the hooks.

Options:

- `--lang de` for German templates and reminders.
- `--docs /path/to/folder` if the docs live outside the repository, for example in a synced folder.
- `--index /path/to/overview.md` to get one line per commit in an overview file. This installs a git `post-commit` hook.

For rules that apply to all your projects, copy the content of `templates/en/CLAUDE.global.md` into `~/.claude/CLAUDE.md`.

## How the hooks behave

**At the end of a turn.** `docs_reminder.py` looks at the uncommitted changes. If any changed file is newer than every Markdown file in the docs folder, it blocks the stop once and tells Claude what to update. Claude can answer that the change is too small to matter and end the turn. The hook never blocks twice in a row, so it cannot loop. Changes in `.claude/`, `node_modules/`, `dist/` and similar folders are ignored. Add your own with `ignore=data/, notes.txt` in `.living-docs`.

**At the start of a session.** `session_start.py` prints the “Where we are” section (shortened if it is very long) and any failed checks. Claude Code adds this text to Claude's context. The hook never blocks.

**On your own.** Run the checks whenever you like, or in CI:

```bash
python3 ~/claude-code-living-docs/tools/check_docs.py ~/code/my-project
```

Exit code 0 means the docs are in order, 1 means something is off.

## Settings

`.living-docs` in the project root:

```
name=My Project
docs=docs
main=DOCUMENTATION.md
lang=en
# optional
ignore=data/, notes.txt
index=/path/to/overview.md
```

The settings file and `.claude/settings.local.json` contain paths from your machine. `settings.local.json` is meant to stay out of git. Commit `.living-docs` only if a relative `docs` path is all it contains.

Section headings are matched by their words, in English or German, so `## 1. Where we are` and `## 📍 Wo wir stehen` both work.

## When CLAUDE.md gets too long

- Move rules that apply to part of the code into `.claude/rules/`. A rule file can be limited to paths with a `paths:` entry in its frontmatter and then loads only when Claude works on matching files.
- Split a long file with `@path/to/file` imports. This organizes the file, but imported files still load with it and cost the same context.
- Move everything that describes the state of the project into the living document.

## Other coding agents

`AGENTS.md` is the cross-tool counterpart of `CLAUDE.md`. Keep the rules in `AGENTS.md` and put a `CLAUDE.md` next to it that starts with the line `@AGENTS.md`, followed by anything that is specific to Claude Code. The living document works with any agent. The two hooks are specific to Claude Code.

## What this does not do

- It does not write the docs for you. Claude writes them, the hook only makes sure it happens.
- It does not check that the docs are true, only that they were touched after the code.
- The reminder looks at uncommitted changes. If you commit before the turn ends, there is nothing left to compare.
- It does not scan for secrets. Keep passwords, tokens and keys out of the docs.

## Tests

```bash
python3 -m unittest discover tests
```

## License

[MIT](LICENSE)

This project is not affiliated with Anthropic. Claude is a trademark of Anthropic.
