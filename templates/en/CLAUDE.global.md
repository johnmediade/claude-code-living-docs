# Global rules for Claude Code: documentation

These rules apply in every project. A project's own `CLAUDE.md` adds to them. If the two disagree, the project wins.

## 1. Get the current state first

- Before the first answer, read the project's `CLAUDE.md` and its documentation, above all “Where we are” and the changelog. Then check `git log` and `git status`.
- For outside systems, read what the docs already say about them and work from the current official documentation, not from memory.
- If a project has no documentation, offer to create it from the template.

## 2. Docs are part of the work

- A change is done only when the docs are updated: the current state, a changelog entry with date and commit, the sections it touches, and every decision with its reason.
- Write so that someone new can continue without asking.

## 3. Stay lean

- Test for every line in the docs and in `CLAUDE.md`: does someone new need this to continue or to avoid a mistake? If not, leave it out.
- Do not repeat what the code or git already shows.
- “Where we are” describes the current state only. Replace it, do not append to it.
- Summarize older changelog entries from time to time. The details are in git.
- Never trim a decision and its reason while the decision still holds.
- Keep each `CLAUDE.md` under 200 lines. If it grows, propose what to merge or move to `.claude/rules/`.

## 4. Notice and learn

- When something stands out along the way (a weak spot, an outdated dependency, duplicated logic, a security risk), note it under “Improvement ideas” with benefit and effort. Do not build it unasked.
- At most ten ideas stay open. When a new one comes in, the weakest goes.
- When the user corrects you, propose adding the lesson to the right `CLAUDE.md`. If it overlaps an existing rule, change that rule instead of adding one.
- The docs carry the line “Last reviewed: YYYY-MM-DD”. If the date is more than a month old or missing at the start of a session, propose a review of rules, docs and ideas. The user approves, then you enter the new date.

## 5. No secrets in the docs

- Passwords, tokens, keys, IP addresses and login names never go into docs, git or chat. The docs only say where they are kept.
