<!-- GSD:project-start source:PROJECT.md -->
## Project

**ChainPulse**

ChainPulse is a local software supply chain threat intelligence tool for developers. It connects public advisories to the package versions recorded in a project's dependency files and shows which findings deserve attention first. The longer-term product also monitors changes to Model Context Protocol (MCP) tools and makes findings available to other clients.

**Core Value:** A developer can identify which of their dependencies to investigate first and see the evidence behind that decision.

### Constraints

- **Cost** — Target zero recurring infrastructure spend. Keep the main workflow local and usable without a paid API or an LLM.
- **Maintainability** — Prefer readable Python and a few direct dependencies. Introduce abstractions and services only for observed needs.
- **Data** — Use public or authorized sources only. Keep project inputs local by default. Preserve attribution and respect source terms.
- **Delivery** — Gather requirements and create a roadmap only. Application code requires explicit approval of both the roadmap and a separate first phase plan.
<!-- GSD:project-end -->

<!-- GSD:stack-start source:STACK.md -->
## Technology Stack

The proposed starting stack is Python, HTTPX and DuckDB. Review the rationale and deferred infrastructure in .planning/PROJECT.md before adding dependencies.
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

Include focused tests, a reproducible offline example and the rationale for significant architectural decisions with each increment.
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

Preserve dated project observations separately from source publication dates. Keep MCP-specific functionality and repository monitoring out of the MVP.
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->
## Project Skills

Project-local GSD skills are in `.codex/skills/`. Follow .planning/STATE.md for current approvals.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->



<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
