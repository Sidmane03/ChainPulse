# Roadmap: ChainPulse

**v1.0 Approved:** 2026-12-24 (Complete — 21/21 requirements, Phases 1–5)
**v2.0 Approved:** 2026-12-26 (Active — 28/28 requirements, Phases 6–12)

## Overview

Milestone v1.0 delivered the deterministic local intelligence engine and dashboard. Milestone v2.0 connects that engine to public MCP servers and AI agents with zero recurring cost, zero code execution, and bitemporal retrospective exposure tracking — grounded in [docs/research/v2/](../docs/research/v2/README.md) and [live API probes (2026-12-26)](../docs/research/v2/10-empirical-probe-2026-12-26.md).

## Completed Milestone: v1.0 MVP (Phases 1–5)

- [x] **Phase 1: Repeatable OSV import** — Inspect a small, refreshable set of npm advisories locally. (completed 2026-12-24)
- [x] **Phase 2: First npm project report** — Identify affected npm versions recorded in a local lockfile. (completed 2026-12-24)
- [x] **Phase 3: Explainable triage** — Decide which npm findings need attention first and understand why. (completed 2026-12-25)
- [x] **Phase 4: PyPI and coverage** — Analyze pinned Python dependencies alongside npm and see what was checked. (completed 2026-12-25)
- [x] **Phase 5: Dashboard and project trends** — Triage a local project and see how its findings changed across scans. (completed 2026-12-25)

See [Phase 5 verification](phases/05-dashboard-and-project-trends/05-VERIFICATION.md) and `.planning/phases/01-*`..`05-*` for full v1.0 records.

---

## Active Milestone: v2.0 MCP & AI Agent Supply Chain Monitoring (Phases 6–12)

- [x] **Phase 6: MCP Server Discovery & Inventory** — Build a deduplicated, offline-reproducible MCP server inventory in `.chainpulse/inventory.duckdb`. (completed 2026-12-26)
- [x] **Phase 6.5: Dependency-First MCP & AI-Agent Watchlist** — Automatically discover top shared MCP/agent runtime dependencies, correlate against local OSV/KEV/EPSS catalogs, and expose via CLI and dashboard **Ecosystem** tab. (completed 2026-12-27)
- [ ] **Phase 7: Manifest Collection & Dependency Mapping** — Collect commit-pinned lockfiles, range manifests, and fallback SBOMs without executing code.
- [ ] **Phase 8: Vulnerability, Malware & Provenance Correlation** — Correlate collected dependencies via v1.0 engine + `deps.dev` `GetVersion` and provenance signals.
- [ ] **Phase 9: AI Agent Discovery & Ecosystem Integration** — Add core AI agent frameworks, awesome lists, and Hugging Face Spaces under a 5-class taxonomy.
- [ ] **Phase 10: MCP Metadata, Script & Provenance Drift Monitoring** — Track `server.json`, script, maintainer, permission, and static tool diffs as `Review` signals.
- [ ] **Phase 11: Retrospective Exposure Intelligence & Local Alerts** — Enable bitemporal Monday-scan vs. Friday-advisory correlation and disappearance reasons.
- [ ] **Phase 12: Advanced Dashboard, Timeline & Export** — Deliver Inventory browser, Timeline/Drift UI, CycloneDX 1.7 JSON export, and offline `--demo-v2`.

---

## Phase Details (v2.0)

### Phase 6: MCP Server Discovery & Inventory
**Goal:** Build a deduplicated, offline-reproducible MCP server inventory in `.chainpulse/inventory.duckdb`.

**Depends on:** Phase 5 (v1.0 complete)

**Requirements:** DISC-01, DISC-02, DISC-03, DISC-04

**Plans:** 2/2 plans complete

- [x] Wave 1 · [06-01 Inventory store and Official MCP Registry v0.1](phases/06-mcp-server-discovery-and-inventory/06-01-PLAN.md) — Isolated `inventory.duckdb`, canonical dedup, `updated_since` checkpointing, `hosted_service`/`mcpb` classification, offline fixture.
- [x] Wave 2 · [06-02 Secondary MCP seeds, CLI and offline demo](phases/06-mcp-server-discovery-and-inventory/06-02-PLAN.md) — Reference/Docker/Awesome/npm collectors, cross-source dedup, CLI commands, `examples/inventory_demo.py`.

**Success Criteria:**
1. Sync Official MCP Registry `v0.1` via `updated_since` and `version=latest` with resumable `sync_checkpoints` / `collector_runs` into isolated `.chainpulse/inventory.duckdb`, leaving v1.0 catalogs untouched.
2. Ingest secondary seeds (`modelcontextprotocol/servers`, `docker/mcp-registry`, `punkpeye/awesome-mcp-servers`, npm Search API) and deduplicate by normalized `github.com/{owner}/{repo}` (+ optional monorepo path) while keeping per-registry `project_listings` provenance and lifecycle status.
3. Remote-only entries (`remotes[]` with no repo/package) are labeled `hosted_service` (`unchecked`) and `mcpb` packages are recorded as inventory-only (`unchecked`) with zero probing of live remote URLs.
4. `inventory-refresh --offline` reproduces the fixture inventory and prints ecosystem breakdown counts (remote-only vs. repo-backed vs. `npm`/`pypi`/`mcpb`) and throttling warnings.

### Phase 7: Manifest Collection & Dependency Mapping
**Goal:** Collect commit-pinned lockfiles, range-only manifests, and optional GitHub Async SBOM fallbacks without executing third-party code.

**Depends on:** Phase 6

**Requirements:** MANF-01, MANF-02, MANF-03, MANF-04, MANF-05

**Success Criteria:**
1. Shared polite HTTPX client supports optional `GITHUB_TOKEN` env var (never stored in DuckDB), `ETag`/`304`, `Retry-After`/backoff, byte caps, and safe same-host `301` redirect handling for renamed/transferred GitHub repos.
2. Recursive commit-pinned Git Trees (`git/trees/{sha}?recursive=1`) locate monorepo subdirectory manifests and store immutable `commit_sha`, `content_sha256`, and `parser_version` with zero code execution.
3. Local parsers handle `pnpm-lock.yaml`, `uv.lock`, and `poetry.lock` alongside existing `package-lock.json` v3 and exact `requirements.txt`, emitting canonical ECMA-427 `purl` identifiers while retaining SemVer/PEP 440 matching.
4. Range-only `package.json`/`pyproject.toml` entries record `Potential Exposure` (`unpinned_range`), and optional GitHub Async SBOM fallback (`generate-report` → `fetch-report/{sbom_uuid}`) labels `source_kind` distinctly with safe redirect handling.

### Phase 8: Vulnerability, Malware & Provenance Correlation
**Goal:** Correlate inventory dependency observations offline against v1.0 threat catalogs and enrich releases with `deps.dev` `GetVersion` and provenance signals.

**Depends on:** Phase 7

**Requirements:** CORR-01, CORR-02, CORR-03, CORR-04

**Success Criteria:**
1. Offline correlation matches inventory observations against `.chainpulse/npm.duckdb`, `pypi.duckdb`, `kev.duckdb`, `epss.duckdb`, and `triage-v1`, outputting explicit `Confirmed dependency match` vs. `Potential exposure` grades without altering v1.0 ranking rules.
2. Zero-auth `deps.dev` v3 `GetVersion` enrichment captures SPDX licenses, deprecation status/reason, `advisoryKeys`, `attestations`, `slsaProvenances`, and direct requirement metadata without calling discontinued post-Dec-14-2026 transitive graph endpoints.
3. Native npm attestation and PyPI PEP 740 presence checks plus opportunistic OpenSSF Scorecard lookups store missing Scorecard results as `not indexed` / `unknown` (never `0`).
4. A reproducible read-only check compares fresh `npm-refresh` against GHSA `type=malware` (deduplicated by `(ecosystem, normalized_package, version)`) and documents whether extra vulnerability feeds (e.g., `cvelistV5`) are justified.

### Phase 9: AI Agent Discovery & Ecosystem Integration
**Goal:** Extend discovery to open-source AI agent frameworks, curated collections, and Hugging Face Spaces while enforcing a 5-class project taxonomy.

**Depends on:** Phase 6 (and reuses Phase 7–8 pipelines)

**Requirements:** AGENT-01, AGENT-02, AGENT-03

**Success Criteria:**
1. Baseline seed catalog tracks core frameworks (`langgraph`, `crewai`, `autogen`, `google-adk`, `openai-agents`, `pydantic-ai`, `smolagents`, `mastra`, `llama-index`) plus `e2b-dev/awesome-ai-agents` and `slavakurilyak/awesome-ai-agents`.
2. Hugging Face Hub API (`/api/spaces`) collector respects 5-minute rate-limit windows and per-repo YAML frontmatter licenses with zero execution of Spaces code.
3. Deterministic classification assigns `project_type` (`mcp_server`, `agent_framework`, `agent_app`, `agent_tool`, `hosted_service`) and `classification_source` (`registry_explicit`, `curated_seed`, `manifest_heuristic`) to every inventory row.

### Phase 10: MCP Metadata, Script & Provenance Drift Monitoring
**Goal:** Monitor static metadata, maintainer, install-script, provenance, permission, and source-level tool-definition changes strictly as separate `Review` signals.

**Depends on:** Phase 8

**Requirements:** DRIFT-01, DRIFT-02, DRIFT-03, DRIFT-04

**Success Criteria:**
1. Canonicalized `server.json` snapshots and SHA-256 hashes emit field-level `DRIFT_EVENTS` on changes without duplicating unchanged checks.
2. Detects `maintainers[]` changes, install lifecycle script additions (`preinstall`/`postinstall`, `binding.gyp`), loss of provenance attestations across releases, and release-vs-tag mismatches.
3. Diffs declared permission/config fields (env vars, `remotes[]`, Dockerfile privilege/volume flags, GitHub Actions `permissions:`) and optional static Python AST tool definitions (`description_sha256`, `schema_sha256`, annotations) without invoking tools.
4. All drift findings appear strictly under separate `Review` / informational signals — never mutating `triage-v1` malware/KEV ranks or claiming runtime dynamic `tools/list` poisoning coverage.

### Phase 11: Retrospective Exposure Intelligence & Local Alerts
**Goal:** Enable append-only bitemporal evaluation linking prior dependency snapshots to newly published advisories and `MAL-` reports, with actionable local alerts.

**Depends on:** Phase 8, Phase 10

**Requirements:** RETRO-01, RETRO-02, RETRO-03, RETRO-04

**Success Criteria:**
1. Append-only `RETRO_EVALUATIONS` keep `source_event_at`, `observed_at`, `advisory_published_at`, and `advisory_modified_at` distinct; an offline Monday-scan → Friday-`MAL-` → Saturday-reevaluation fixture leaves Monday's original scan unchanged.
2. Reports bounded exposure windows (`first_observed_at`, `last_observed_at`, `advisory_available_at`, snapshot-gap warnings) and distinguishes **introduced in release** from **newly disclosed** findings.
3. Classifies every `gone` finding with an explicit reason (`version_upgraded_to_fixed`, `dependency_removed`, `advisory_withdrawn`, `advisory_narrowed`, `scope_changed`, or `unknown`).
4. Local CLI/JSON alert digest lists monitored projects newly matching malicious packages, KEV CVEs, retrospective advisories, or high-signal drift events.

### Phase 12: Advanced Dashboard, Timeline & Export
**Goal:** Extend the local stdlib dashboard with an Inventory browser, Server/Agent Timeline & Drift Diff view, CycloneDX 1.7 export, and offline `--demo-v2`.

**Depends on:** Phase 9, Phase 10, Phase 11

**Requirements:** DASH-01, DASH-02, DASH-03, DASH-04

**Success Criteria:**
1. Inventory browser filters by `project_type`, ecosystem, registry source, coverage status, claim grade (`Confirmed match` / `Potential exposure` / `unchecked`), and provenance posture.
2. Timeline & Drift Diff view renders commits/releases, dependency changes, advisory publication dates, `RETRO_EVALUATIONS`, and `DRIFT_EVENTS` side-by-side with evidence links and explicit non-causation notices.
3. CycloneDX 1.7 JSON export (ECMA-424) preserves ECMA-427 `purl`, claim grades, advisory sources, and attribution notices.
4. `dashboard --demo-v2` reproduces offline synthetic MCP/agent snapshots covering a `MAL-` match, KEV match, `Potential Exposure` range, drift event, and Monday → Friday retrospective timeline with zero network access or LLM.

## Delivery Conventions

- Run phases in sequence. Each phase ships focused automated tests, a reproducible offline example, and rationale for material design choices.
- Only explicit refresh/collect CLI commands make network requests; correlation, retrospective evaluation, and dashboard views run 100% offline.
- Keep `triage-v1` deterministic and separate from informational `DRIFT_EVENTS`.
- Do not modify v1.0 single-writer DuckDB schemas without backwards compatibility; store v2 inventory/metadata in `.chainpulse/inventory.duckdb`.

## Progress

| Phase | Milestone | Plans complete | Status | Completed |
|---|---|---|---|---|
| 1. Repeatable OSV import | v1.0 | 2/2 | Complete | 2026-12-24 |
| 2. First npm project report | v1.0 | 2/2 | Complete | 2026-12-24 |
| 3. Explainable triage | v1.0 | 2/2 | Complete | 2026-12-25 |
| 4. PyPI and coverage | v1.0 | 2/2 | Complete | 2026-12-25 |
| 5. Dashboard and project trends | v1.0 | 2/2 | Complete | 2026-12-25 |
| 6. MCP Server Discovery & Inventory | v2.0 | 2/2 | Complete | 2026-12-26 |
| 7. Manifest Collection & Dependency Mapping | v2.0 | 0/— | Pending | — |
| 8. Vulnerability, Malware & Provenance Correlation | v2.0 | 0/— | Pending | — |
| 9. AI Agent Discovery & Ecosystem Integration | v2.0 | 0/— | Pending | — |
| 10. MCP Metadata, Script & Provenance Drift Monitoring | v2.0 | 0/— | Pending | — |
| 11. Retrospective Exposure Intelligence & Local Alerts | v2.0 | 0/— | Pending | — |
| 12. Advanced Dashboard, Timeline & Export | v2.0 | 0/— | Pending | — |
