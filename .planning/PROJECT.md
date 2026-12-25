# ChainPulse

## What This Is

ChainPulse is a local software supply chain threat intelligence tool for developers. It connects public advisories to the package versions recorded in a project's dependency files and shows which findings deserve attention first. The longer-term product also monitors changes to Model Context Protocol (MCP) tools and makes findings available to other clients.

## Core Value

A developer can identify which of their dependencies to investigate first and see the evidence behind that decision.

## Requirements

### Validated

- [x] Phase 1 — Import and inspect a limited npm OSV sample, update changed records and recover safely after interruption. [Verification](phases/01-repeatable-osv-import/01-VERIFICATION.md)

- [x] Phase 2 — Refresh the OSV npm catalog, group explicit aliases and match npm v3 lockfiles. Retain dated observations of matched and unmatched versions. [Verification](phases/02-first-npm-project-report/02-VERIFICATION.md)

- [x] Phase 3 — Explain npm priorities with OpenSSF reports, CISA KEV, FIRST EPSS and attributed CVSS evidence. Preserve unknowns and dated snapshots. [Verification](phases/03-explainable-triage/03-VERIFICATION.md)

- [x] Phase 4 — Check exact Python pins alone or with npm and distinguish checked, uncertain, unchecked and skipped input. [Verification](phases/04-pypi-and-coverage/04-VERIFICATION.md)

- [x] Phase 5 — Filter ranked findings, inspect evidence and compare complete scans in a local dashboard. Reproduce an offline example with a skipped scan between two complete observations. [Verification](phases/05-dashboard-and-project-trends/05-VERIFICATION.md)

### Active

All five increments are verified. Review the dashboard with the developer before defining the next milestone.

### Out of Scope

- Required LLMs, RAG and vector databases would add cost and complexity to a deterministic task.
- Unauthorized collection, package execution and automated changes to user projects fall outside the read-only analysis goal.
- Later releases can add deps.dev enrichment, MCP metadata monitoring, read-only MCP queries, CI/CD reports and optional AI explanations or classification. These can reuse a proven set of project findings.

## Context

The local dashboard and Python CLI check npm v3 lockfiles and exact requirements.txt pins, rank matches and save dated reports with per-ecosystem coverage. Independent OSV, KEV and EPSS snapshots keep scans offline. See the [quick start](../README.md) for a walkthrough of ranked evidence and scan history.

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
- **Delivery** — The roadmap was approved and Phase 1 executed on request. Continue sequentially with interactive planning.

## Key Decisions

| Decision | Rationale | Outcome |
|---|---|---|
| Local dashboard with filters and ranked findings | Gives developers a complete triage workflow and a demonstrable portfolio result | Validated in Phase 5 |
| npm before PyPI, both in MVP | Separate snapshots and version rules keep same-name packages distinct. Python packaging handles name normalization and PEP 440 ordering. | Validated in Phase 4 |
| Python, HTTPX and one DuckDB file per mode | The sample and live data remain isolated without a database service | Validated in Phase 1 |
| Use OSV including OpenSSF, plus CISA KEV and FIRST EPSS | Avoid a separate OpenSSF importer unless coverage checks justify it. See [OSV data sources](https://google.github.io/osv.dev/data/) | Validated in Phase 3 |
| Rank each CVE independently and use the highest-ranked candidate | Keep likelihood and severity tied to the same evidence. Use the cvss library for versioned vector scoring. | Validated in Phase 3 |
| Store local project scan history | Show trends from actual project findings without a scheduling service | Validated in Phase 5 |
| Preserve timestamped evidence across project types | Support later comparisons with newly published reports without adding MCP functionality to the MVP | Selected |
| Serve local browser assets with the Python standard library | Reuse the scanner and embedded store without a second runtime or build process | Validated in Phase 5 |
| Defer PostgreSQL, Parquet and GitHub Actions | Reconsider for concurrent writers, portable history and automated reporting respectively | Proposed |

## Evolution

At each phase transition, review active requirements against evidence, record validated outcomes with phase references, explain exclusions and revisit decisions. Update the description if the product changes.

At each milestone, reassess the core value, review all sections and exclusions, and update the context to reflect what shipped.

---
*Last updated 2026-12-25 after Phase 5 verification.*
