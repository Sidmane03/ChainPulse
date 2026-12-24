# ChainPulse

## What This Is

ChainPulse is a local software supply chain threat intelligence tool for developers. It connects public advisories to the package versions a project actually uses and shows which findings deserve attention first. The longer-term product also monitors changes to Model Context Protocol (MCP) tools and makes findings available to other clients.

## Core Value

A developer can identify which of their dependencies to investigate first and see the evidence behind that decision.

## Requirements

### Validated

None yet. No application has been implemented.

### Active

- [ ] Start with a small, repeatable OSV ingestion pipeline that can refresh a local dataset incrementally.
- [ ] Normalize advisories, keep source evidence, and collapse duplicate reports conservatively.
- [ ] Match resolved npm versions from package-lock.json first, then exact PyPI pins from requirements.txt.
- [ ] Prioritize matches deterministically using available CVSS, FIRST EPSS, CISA KEV and malicious package evidence. Explain missing information.
- [ ] Let developers filter and inspect ranked findings for a local project in a dashboard and compare results across scans.
- [ ] Demonstrate each capability with meaningful tests, reproducible examples and short explanations of significant choices.

### Out of Scope

- Required LLMs, RAG and vector databases would add cost and complexity to a deterministic task.
- Unauthorized collection, package execution and automated changes to user projects fall outside the read-only analysis goal.
- Later releases can add deps.dev enrichment, MCP metadata monitoring, read-only MCP queries, CI/CD reports and optional AI explanations or classification. These can reuse a proven set of project findings.

## Context

This is a solo portfolio project starting in a workspace with development tooling and no application code. A successful demo begins with public data and a sample project. A developer opens the local dashboard, narrows the list and traces a priority back to a specific package version and source advisory. Incomplete coverage must be visible.

## Constraints

- **Cost** — Target zero recurring infrastructure spend. Keep the main workflow local and usable without a paid API or an LLM.
- **Maintainability** — Prefer readable Python and a few direct dependencies. Introduce abstractions and services only for observed needs.
- **Data** — Use public or authorized sources only. Keep project inputs local by default. Preserve attribution and respect source terms.
- **Delivery** — Gather requirements and create a roadmap only. Application code requires explicit approval of both the roadmap and a separate first phase plan.

## Key Decisions

| Decision | Rationale | Outcome |
|---|---|---|
| Local dashboard with filters and ranked findings | Gives developers a complete triage workflow and a demonstrable portfolio result | Selected |
| npm before PyPI, both in MVP | Prove one version matching path before adding another | Selected |
| Begin with Python, HTTPX and an embedded DuckDB file | One local process can refresh and inspect data without a database service | Proposed |
| Use OSV including OpenSSF, plus CISA KEV and FIRST EPSS | Avoid a separate OpenSSF importer unless coverage checks justify it. See [OSV data sources](https://google.github.io/osv.dev/data/) | Selected |
| Store local project scan history | Show trends from actual project findings without a scheduling service | Selected |
| Add FastAPI, Next.js and Tailwind CSS when the dashboard needs them | Keep UI dependencies out of early pipeline work | Proposed |
| Defer PostgreSQL, Parquet and GitHub Actions | Reconsider for concurrent writers, portable history and automated reporting respectively | Proposed |

## Evolution

At each phase transition, review active requirements against evidence, record validated outcomes with phase references, explain exclusions and revisit decisions. Update the description if the product changes.

At each milestone, reassess the core value, review all sections and exclusions, and update the context to reflect what shipped.

---
*Last updated 2026-12-24 after the initial scope discussion.*
