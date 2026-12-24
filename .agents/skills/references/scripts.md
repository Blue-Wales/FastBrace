# Maintenance Scripts

Document the script's purpose, business rules, arguments, usage, and side effects in its module-level docstring. Example commands must reference real scripts and avoid mentioning nonexistent business modules.

Whenever a script writes to a database or mutates external state, provide a `--dry-run` option that reuses the production argument validation, data filtering, and plan generation without writing to the database, sending notifications, or invoking side-effecting external APIs. Verify the dry-run output first, then execute the live write only after user approval. Purely read-only inspection scripts do not need a meaningless `--dry-run` flag.
