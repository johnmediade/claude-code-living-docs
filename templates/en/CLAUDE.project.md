# {{PROJECT}} · Rules for Claude Code

One or two sentences: what this project is and who it is for.

## Documentation

- The living documentation is `{{DOCS}}/{{MAIN}}`. Read “Where we are” and the changelog before the first answer.
- A change is done only when the docs are updated: replace “Where we are” with the current state, add a changelog entry (date, commit), update the sections it touches and record decisions with their reason.
- Keep it lean: nothing that the code or git already shows. At most ten open improvement ideas.
- Never in the docs or in git: passwords, tokens, keys, IP addresses. The docs only say where they are kept.

## How we work

- Rules that are specific to this project. Write them so they can be checked, for example “Run `npm test` before every commit”.

## Tech in short

- Language, build and test commands, anything Claude cannot see from the code.
