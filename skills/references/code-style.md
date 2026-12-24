## Coding & Modification Principles

This document standardizes how AI coding tools implement changes. Mechanical formatting, lint, type-checking, and test rules are governed by `pyproject.toml` and `Makefile`.

### Clarify Boundaries Before Implementing

1. Confirm the requirements, existing implementation, impact scope, and acceptance criteria before modifying code.
1. Never hide assumptions or trade-offs. Confirm open questions promptly.
1. When an answer can be safely inferred from requirements, tests, or adjacent modules, proceed with the most conservative interpretation.

### Keep It Simple

1. Complete the task with the minimum code needed to satisfy current requirements; do not add unrequested flexibility upfront.
1. Do not abstract one-off logic into a new framework; reuse existing shared implementations whenever available.
1. Keep functions single-responsibility; avoid nested functions and function-level imports.
1. Use names that convey full business meaning; avoid cryptic abbreviations.

### Make Targeted Changes

1. Every modified line should trace back to the current requirement, a bug fix, or cleanup directly resulting from the change.
1. Preserve existing user modifications; do not refactor unrelated code along the way.
1. Remove unused imports, variables, and functions introduced by your changes. Before removing historical dead code, search the entire repository for references and confirm there are no dynamic loading paths.
1. Log exceptions at boundaries where they can be handled or enriched with diagnostic context, avoiding duplicate logs across layers; never log passwords, tokens, or secrets.

### English Code Comments & Documentation Standard

1. All `#` comments and Python `"""..."""` docstrings in source code (module headers, class/method docstrings, inline logic comments, CLI help text, and script/config comments) must be written in concise, idiomatic **English only**, with no Chinese or mixed-language comments.
1. Route functions in `api/*.py` must strictly follow `FB003` and `FB004`: document route contracts in pure English docstrings, and do not add `#` inline comments inside route function bodies.
1. Whenever adding or modifying documentation under `skills/`, synchronize the changes to the `.agents/skills/` mirror directory to maintain a single source of truth.
