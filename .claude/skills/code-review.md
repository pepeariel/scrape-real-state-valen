---
description: Review code changes for PEP8 compliance, DRY principles, and keep README in sync with any logic changes.
---

You are reviewing Python code for this project. Apply the following rules to every change:

## PEP8

- Max line length: 79 characters
- Use `snake_case` for variables, functions, and modules
- Use `UPPER_SNAKE_CASE` for constants
- Two blank lines between top-level definitions (functions, classes)
- One blank line between methods inside a class
- No trailing whitespace
- Imports ordered: stdlib → third-party → local, each group separated by a blank line
- No unused imports
- Use spaces around operators and after commas
- Prefer `f-strings` over `.format()` or `%`

## DRY

- If the same logic appears more than once, extract it into a helper function
- If the same config value is used in multiple places, define it as a constant at the top
- Avoid copy-paste between functions — prefer shared utilities in `db.py`, `storage.py`, or a new module

## Documentation

- After every code change, update `README.md` if:
  - A new CLI flag was added or removed
  - The data flow changed (e.g. new step in the scrape pipeline)
  - A new dependency was added
  - The output format or storage location changed
- Keep the README accurate to the current code — remove stale sections, update examples

## How to apply

When invoked, review the current diff or the files mentioned by the user. Report findings grouped by category (PEP8 / DRY / Docs), then apply fixes directly. Always check if README needs updating last.
