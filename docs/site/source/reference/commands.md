---
id: generator-commands
title: Generator commands
type: reference
summary: Arguments, write behavior and strict checks for the documentation CLI.
audience: [maintainers, agents]
status: verified
sources: [scripts/docs.py, scripts/test_docs.py, references/output-contract.md]
related: [rebuild]
---

# Generator commands

Run `python scripts/docs.py` from the skill repository root with an operation below. The installed copy at `docs/_tooling/docs.py` supports validation and builds independently. Replace `PATH` with the target repository directory and `NAME` with its display name. Quote values containing spaces.

## Operations

| Arguments | Effect |
| --- | --- |
| `init --repo PATH --project NAME` | Creates a draft index, configuration, contributor instructions and tooling. Refuses an existing `docs/` directory. |
| `validate --repo PATH` | Checks sources, metadata, local links and anchors without comparing generated files. |
| `build --repo PATH` | Validates and writes the site, exports and ownership record. |
| `build --repo PATH --check` | Compares expected and existing outputs without writing. Missing or stale output fails the check. |

## Strict checks

Add `--strict` to validation or either build form to fail on warnings. These include draft pages, missing evidence on verified non-index pages, unresolved authoring markers, incorrect top-level heading counts and unlisted category pages.

A successful check cannot establish factual accuracy. The generator does not run examples or check external URL availability.
