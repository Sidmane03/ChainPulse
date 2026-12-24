# ChainPulse

## What This Is

ChainPulse is a local software supply chain threat intelligence tool for developers. It connects public advisories to the package versions recorded in a project's dependency files and shows which findings deserve attention first. The longer-term product also monitors changes to Model Context Protocol (MCP) tools and makes findings available to other clients.

## Core Value

A developer can identify which of their dependencies to investigate first and see the evidence behind that decision.

## Requirements

### Validated

None yet. No application has been implemented.

### Active

- [ ] Start with a small, repeatable OSV ingestion pipeline that can refresh a local dataset incrementally.
- [ ] Normalize advisories, keep source evidence, and collapse duplicate reports conservatively.
- [ ] Match resolved npm versions from package-lock.json first, then exact PyPI pins from requirements.txt.
- [ ] Preserve when each project dependency version was observed, including versions with no current finding. Keep source publication and modification dates distinct from local collection times.
- [ ] Prioritize matches deterministically using available CVSS, FIRST EPSS, CISA KEV and malicious package evidence. Explain missing information.
- [ ] Let developers filter and inspect ranked findings for a local project in a dashboard and compare results across scans.
- [ ] Demonstrate each capability with meaningful tests, reproducible examples and short explanations of significant choices.

### Out of Scope

- Required LLMs, RAG and vector databases would add cost and complexity to a deterministic task.
- Unauthorized collection, package execution and automated changes to user projects fall outside the read-only analysis goal.
- Later releases can add deps.dev enrichment, MCP metadata monitoring, read-only MCP queries, CI/CD reports and optional AI explanations or classification. These can reuse a proven set of project findings.

## Context

This is a solo portfolio project starting in a workspace with development tooling and no application code. A successful demo begins with public data and a sample project. A developer opens the local dashboard, narrows the list and traces a priority back to a specific package version and source advisory. Incomplete coverage must be visible.

## Post-MVP direction

Extend the same intelligence engine to monitor public or authorized MCP server and agentic AI repositories. Collect dependency manifests and dated metadata snapshots with their repository revision or source reference. Compare historical dependency versions with advisory publication dates, malicious package reports and changes to tool descriptions, schemas or other relevant metadata.

Present these correlations on a dashboard timeline. Link each event to its underlying evidence and distinguish two claims.

- **Confirmed dependency match** — A specific manifest or lockfile records an exact package version covered by the cited advisory or malicious package report. The observation alone cannot establish installation, execution or compromise.
- **Potential exposure** — A version constraint, gap between snapshots or other incomplete evidence leaves the actual version uncertain. Show the missing evidence. Temporal proximity to a metadata change cannot establish causation.

For example, a Monday snapshot may record a version first reported as malicious on Friday. A later review can flag the Monday match while preserving Friday as the report date. The timeline must not imply the report was available on Monday.

### What the MVP needs to preserve

Use a stable project identifier independent of ecosystem, with a simple project type label. Associate a dated scan and its input reference with the observed ecosystem, package and version, even when there is no finding. Keep the advisory's publication and modification dates, when supplied, separate from local observation time. A later scan must leave prior observations intact.

These fields serve the MVP's project history directly. Defer repository polling, MCP-specific tables, metadata collectors, historical correlation logic and generalized plugin interfaces.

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
| Preserve timestamped evidence across project types | Support later comparisons with newly published reports without adding MCP functionality to the MVP | Selected |
| Add FastAPI, Next.js and Tailwind CSS when the dashboard needs them | Keep UI dependencies out of early pipeline work | Proposed |
| Defer PostgreSQL, Parquet and GitHub Actions | Reconsider for concurrent writers, portable history and automated reporting respectively | Proposed |

## Evolution

At each phase transition, review active requirements against evidence, record validated outcomes with phase references, explain exclusions and revisit decisions. Update the description if the product changes.

At each milestone, reassess the core value, review all sections and exclusions, and update the context to reflect what shipped.

---
*Last updated 2026-12-24 after defining the five increments and post-MVP direction.*
