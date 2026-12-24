---
name: fastbrace
description: Implement, review, and verify FastBrace backend modules from business requirements, following its layered architecture, API contracts, persistence conventions, and project checks. Use in FastBrace repositories or projects based on this scaffold.
---

# FastBrace

Implement or modify FastBrace backend modules based on business requirements. Inspect workspace changes, requirements, and adjacent modules first; use existing code to confirm compatibility, while treating this skill and the current project tool configuration as the source of truth for standards. When business documentation contains ambiguities that would change business outcomes, clarify the gaps with the user before proceeding.

## On-Demand References

In target repositories that contain `skills/references/`, read from that directory first; otherwise read from the `references/` directory bundled with this skill. Always verify tool commands against the actual files in the target project—do not assume that copying the skill means the check scripts are installed.

| Reference                                                       | Single Responsibility / When to Read                                             |
| --------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| [project.md](references/project.md)                             | Read before development: tech stack, directory layout, and naming                |
| [code-style.md](references/code-style.md)                       | Read before modifying code: scope boundaries, simplicity, and logging principles |
| [modules.md](references/modules.md)                             | Read during feature development: layer contracts, API, models, SQL, config, enum |
| [file-resource.md](references/file-resource.md)                 | Read when handling images, videos, PDFs, or attachments                          |
| [permission.md](references/permission.md)                       | Read when adding or modifying API, menu, or admin module permissions             |
| [scripts.md](references/scripts.md)                             | Read when adding or modifying maintenance scripts                                |
| [version-iter-template.md](references/version-iter-template.md) | Read when writing release notes after completing a business module               |
| `pyproject.toml`, `Makefile`                                    | Confirm actual lint, typecheck, and test configurations/commands before coding   |
| [lint.md](references/lint.md)                                   | Read when resolving style errors or maintaining checkers: rule codes, boundaries |

## Implementation & Verification

1. Map changes only to the layers required by the models, endpoints, workflows, and acceptance criteria in the requirements; do not generate empty entities, value objects, or domain services just to populate directories.
1. Implement according to the module contracts, updating affected interfaces, implementations, callers, and tests together, and verify route registration as well as integration points from specialized references.
1. Run relevant tests first; run `make test` for changes touching business logic, APIs, or shared layers. After completing a code batch, run `make agent-finish`, which handles auto-fixes and static checks without replacing business tests. For documentation-only changes, verify formatting, links, and rule consistency of the modified docs; for checker changes, also verify positive/negative test cases and run a read-only check across the entire repository.
1. When checks fail, distinguish between newly introduced issues, pre-existing issues, and environment blockers; fix newly introduced issues and report unresolved items—never alter business semantics or bulk-rewrite unrelated files just to pass checks.
1. After completing a business module, generate `version-iter-{YYYY-MM-DD}-{module}.md` at the project's conventional location using the template. Deliver a summary covering actual behavior changes, verification results, and open items to confirm.
