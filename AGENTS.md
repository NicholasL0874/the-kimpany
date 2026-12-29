# Repository Guidelines

## Project Structure

The project is a Python and SQLite prototype for police dispatch briefings. Source files and demo data live at the project root.

- `seed_dispatch_db.py` generates fictional U.S. 911 and Korean 112 records. `requirements.txt` pins Faker.
- `dispatch_schema.sql` defines tables, constraints, and indexes. `brief_sources.sql` retrieves citation-ready evidence for a call.
- `synthetic_dispatch.sqlite3` is the generated sample database. Change the schema or seeder to update the sample reproducibly.
- `PremierOne research fact-check.md` records the project’s research and integration assumptions.

## Local Development

Run these commands from the project root in PowerShell.

```powershell
py -m pip install -r requirements.txt
py seed_dispatch_db.py --output demo_copy.sqlite3
py seed_dispatch_db.py --help
```

The first command installs Faker. The second creates a fresh database with 608 fictional calls by default. The third lists generation options, including `--seed` and `--calls-per-region`. Use a new output path for each run. The seeder protects existing files from overwrite.

## Coding and Data Conventions

Use four-space indentation and `snake_case` for Python functions, variables, and SQL identifiers. Save files as UTF-8 to preserve Korean text. Bind SQL parameters and store timestamps as UTC `YYYY-MM-DDTHH:MM:SSZ`. Keep source IDs stable for citations. Use authored fictional text, invented addresses, and non-dialable callback tokens. Keep real people and agency records out of fixtures and prompts.

## Verification

The seeder runs SQLite integrity and foreign-key checks. There is no automated test suite, coverage target, formatter, or linter configured. After changing the briefing query, try `US-DEMO-ACTIVE`, `KR-DEMO-ACTIVE`, and `US-DEMO-UNKNOWN`. Verify that history matches the exact apartment, unknown-unit calls show only current evidence, and updates after the cutoff stay hidden. Confirm corrected notes carry the superseded flag.

## Commits and Pull Requests

Git history is unavailable in this workspace. If submitting a pull request, use a descriptive commit subject and include the schema or fixture changes, verification results, and whether the sample database was regenerated.
