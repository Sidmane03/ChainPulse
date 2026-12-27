---
gsd_state_version: 1.0
milestone: v2.0
milestone_name: MCP & AI Agent Supply Chain Monitoring
status: ready_to_plan
stopped_at: Phase 6 complete (2/2) — ready to discuss Phase 7
last_updated: 2026-12-27T14:26:00.000Z
last_activity: 2026-12-27
progress:
  total_phases: 8
  completed_phases: 2
  total_plans: 3
  completed_plans: 3
  percent: 25
---

# Project State

## Project Reference

See [PROJECT.md](PROJECT.md) and [REQUIREMENTS.md](REQUIREMENTS.md).

**Core value** — Identify which dependencies deserve attention first and show the evidence.

## Current Position

Phase: 7 (Manifest Collection & Dependency Mapping)
Plan: Not started
Status: Ready to plan
Last activity: 2026-12-27 — [Quick task 261227-rbl](quick/261227-rbl-redesign-chainpulse-project-dashboard-an/261227-rbl-SUMMARY.md) delivered the project dashboard for review. Wait for feedback before further UI work. Repo-first Phases 7–12 remain open.

Previously, [Phase 6.5 (dependency-first watchlist)](phases/06.5-dependency-first-watchlist/06.5-VERIFICATION.md) tracked 178 packages and 704 ranked advisories (Malicious=2, KEV=2, High=11). All 85 tests passed.

## Previous Milestone

- **v1.0 MVP** (Phases 1–5, 10 plans, 21/21 requirements) — Complete and verified on 2026-12-25. Phase folders `01`–`05` retained in `.planning/phases/` (no `MILESTONES.md` archive yet). See [Phase 5 verification](phases/05-dashboard-and-project-trends/05-VERIFICATION.md).

## Decisions

- Keep the local dashboard, per-project history, npm and pinned PyPI support in the MVP.
- Preserve timestamped dependency observations separately from publication and collection dates. Defer MCP and agentic repository monitoring to a later milestone.
- Use sequential, interactive delivery with plan checks and verification.
- [Phase 3]: User delegated remaining triage decisions and requested Phase 3 execution on 2026-12-25. Rank malicious reports, then KEV, then EPSS bands with CVSS and exact EPSS as tie breakers.
- [Phase 4]: The user requested recommended defaults and execution. Keep separate OSV catalogs, exact Python pins and per-ecosystem coverage with a 48-hour freshness warning.
- [v2.0 kickoff, 2026-12-26]: Reuse `docs/research/v2/` (11 verified docs + live API probes) instead of re-running parallel research. Scope Phases 6–12 as Milestone v2.0.
- [v2.0 kickoff, 2026-12-26]: Support optional `GITHUB_TOKEN` env var (60 req/hr unauth, 5,000 req/hr auth). Keep Glama and PulseMCP out of Phase 6 core (optional future adapters). Exclude Smithery (sunset Oct 31, 2026).
- [Phase 6 planning, 2026-12-26]: Live 8,000-entry Official MCP Registry probe found 58.7% remote-only, 33.1% repo-only, 6.5% repo+pkg, 1.5% pkg-only, and 96 `mcpb` vs 81 `pypi` entries (~36% GitHub repo sharing across listings). Keep Phase 6 schema minimal (4 tables) and isolate `--offline`/`--demo` in `.chainpulse/inventory-demo.duckdb`.

- [Phase 6 execution] Store validated capped pages without moving the last complete checkpoint. Bound each complete watermark by the traversal start and ignore older replays. A superseded run cannot publish stale data.
- [Phase 6 execution] The archived Docker registry supplies historical definitions via a single bounded ZIP. The optional GitHub token goes only to the reference directory request.
- [Phase 6.5 execution, 2026-12-27]: Added dependency-first watchlist alongside repo-first Phases 7–12. Auto-discovers shared runtime deps from 28 npm/PyPI MCP and AI-agent anchors (+ optional local `inventory.duckdb` counts), reuses `triage-v1`, isolates offline demo in `watchlist-demo.duckdb`, and exposes CLI + dashboard **Ecosystem** tab.

## Approval gates

1. Requirements and roadmap approved on 2026-12-24 (v1.0).
2. The user requested execution of both Phase 1 plans on 2026-12-24 after reviewing the plan summary.
3. The user authorized Phase 2 planning and execution together on 2026-12-24.
4. The user delegated remaining Phase 3 choices and requested execution on 2026-12-25.
5. The user authorized Phase 4 planning and execution using recommendations on 2026-12-25.
6. The user requested Phase 5 planning and execution together with a working local dashboard on 2026-12-25.
7. Milestone v2.0 summary approved on 2026-12-26 (Phases 6–12, skipping redundant GSD research, optional `GITHUB_TOKEN`, Glama/PulseMCP deferred from Phase 6 core).
8. Milestone v2.0 requirements (28 REQs) and roadmap (Phases 6–12) approved on 2026-12-26.
9. The user requested execution of both approved Phase 6 plans on 2026-12-26.

## Session Continuity

Last session: 2026-12-26T10:03:18.023Z
Stopped at: Phase 6 complete (2/2) — ready to discuss Phase 7
Resume file: None

## Quick Tasks Completed

| ID | Date | Description | Status |
|---|---|---|---|
| `261226-oog` | 2026-12-26 | Harden `.gitignore` and add `.gitattributes` to exclude local tooling, caches, and secrets (GitHub prep step 1) | Complete |
| `261226-r7s` | 2026-12-26 | Complete GitHub readiness: layout/docs, `pyproject.toml`/`.env.example`, `LICENSE`/docs/`README.md`, CI workflow, and 70/70 tests | Complete |
| `261227-ix7` | 2026-12-27 | [Simplify ChainPulse and harden input handling](quick/261227-ix7-simplify-chainpulse-and-harden-input-han/261227-ix7-SUMMARY.md) | Complete |
| `261227-rbl` | 2026-12-27 | [Redesign the project dashboard and plan subsequent UI work](quick/261227-rbl-redesign-chainpulse-project-dashboard-an/261227-rbl-SUMMARY.md) | Complete |
