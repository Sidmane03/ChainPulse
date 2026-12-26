# Requirements: ChainPulse

**Defined:** 2026-12-24 (v1.0) · 2026-12-26 (v2.0)

**Core value:** A developer can identify which of their dependencies to investigate first and see the evidence behind that decision.

## v2.0 Requirements (Active Milestone)

**Milestone v2.0:** MCP & AI Agent Supply Chain Monitoring · **28 requirements across Phases 6–12**

### MCP Server Discovery & Inventory (`DISC`)

- [x] **DISC-01** — Sync MCP server listings from the Official MCP Registry `v0.1` (`updated_since` incremental cursor + `version=latest` checkpointing) into an isolated `.chainpulse/inventory.duckdb` using `collector_runs` / `sync_checkpoints`, without touching v1.0 catalogs or executing fetched code.
- [x] **DISC-02** — Import secondary MCP seeds from `modelcontextprotocol/servers`, `docker/mcp-registry`, `punkpeye/awesome-mcp-servers`, and npm Search API (`/-/v1/search`), normalizing and deduplicating projects by canonical lowercase `github.com/{owner}/{repo}` (+ optional monorepo path) while retaining per-registry `project_listings` provenance and lifecycle status (`active`/`deprecated`/`deleted`).
- [x] **DISC-03** — Explicitly classify remote-only entries (`remotes[]` with no repository/package) as `hosted_service` (`unchecked`) and record `mcpb` package references as inventory-only (`unchecked`) without probing live remote endpoints.
- [x] **DISC-04** — Support an offline fixture refresh mode (`inventory-refresh --offline`) and report full-registry breakdown counts (remote-only vs. repo-backed vs. `npm`/`pypi`/`mcpb`) plus observed throttling warnings.

### Manifest Collection & Dependency Mapping (`MANF`)

- [ ] **MANF-01** — Provide a shared polite HTTPX client supporting optional `GITHUB_TOKEN` env var (never persisted in DuckDB), `ETag`/`If-None-Match` (`304 Not Modified`), `Retry-After`/backoff, byte limits, and safe same-host `301` redirect handling for renamed/transferred GitHub repositories.
- [ ] **MANF-02** — Discover manifests across monorepo subdirectories via commit-pinned recursive Git Trees (`git/trees/{sha}?recursive=1`), fetching raw manifest contents strictly read-only at immutable `commit_sha` (recording `content_sha256` and `parser_version`) with zero code execution.
- [ ] **MANF-03** — Parse `pnpm-lock.yaml`, `uv.lock`, and `poetry.lock` (reusing stdlib `tomllib` where applicable) alongside existing `package-lock.json` v3 and exact `requirements.txt` pins, assigning canonical ECMA-427 `purl` identifiers while preserving SemVer/PEP 440 matching.
- [ ] **MANF-04** — Parse range-only `package.json` and `pyproject.toml` manifests explicitly as `Potential Exposure` (`uncertainty_reason: unpinned_range`), never conflating ranges with exact lockfile `Confirmed dependency match` claims.
- [ ] **MANF-05** — Add optional GitHub Async SBOM export fallback (`generate-report` → `fetch-report/{sbom_uuid}`, SPDX 2.3 JSON) for repositories lacking supported lockfiles, recording `source_kind` (`lockfile_exact`, `github_sbom`, `manifest_range`) distinctly and validating redirect targets safely.

### Vulnerability, Malware & Provenance Correlation (`CORR`)

- [ ] **CORR-01** — Correlate collected inventory dependency observations offline against existing `.chainpulse/npm.duckdb`, `pypi.duckdb`, `kev.duckdb`, `epss.duckdb`, and `triage-v1` policy, assigning explicit claim grades (`Confirmed dependency match` vs. `Potential exposure`) without altering v1.0 priority order.
- [ ] **CORR-02** — Enrich published npm/PyPI MCP server releases via zero-auth `deps.dev` v3 `GetVersion` (SPDX licenses, deprecation status/reason, `advisoryKeys`, `attestations`, `slsaProvenances`, direct requirement metadata) — never relying on discontinued post-Dec-14-2026 transitive graphs.
- [ ] **CORR-03** — Check native npm (`/-/npm/v1/attestations/{pkg}@{ver}`) and PyPI PEP 740 (`/integrity/{proj}/{ver}/{file}/provenance`) attestation presence plus opportunistic OpenSSF Scorecard scores for tracked frameworks/reference repos, representing missing Scorecard entries explicitly as `not indexed` / `unknown` (never `0`).
- [ ] **CORR-04** — Include a reproducible read-only check verifying `npm-refresh` vs. GHSA `type=malware` overlap (deduplicating by `(ecosystem, normalized_package, version)`) and document whether any additional vulnerability feed (e.g., `cvelistV5` delta) is warranted before building one.

### AI Agent Discovery & Ecosystem Integration (`AGENT`)

- [ ] **AGENT-01** — Track a baseline seed catalog of core open-source AI agent frameworks (`langgraph`, `crewai`, `autogen`, `google-adk`, `openai-agents`, `pydantic-ai`, `smolagents`, `mastra`, `llama-index`) and curated collections (`e2b-dev/awesome-ai-agents`, `slavakurilyak/awesome-ai-agents`).
- [ ] **AGENT-02** — Discover public AI agent Spaces/demos via the Hugging Face Hub API (`/api/spaces`), respecting 5-minute rate-limit windows and per-repository YAML frontmatter licenses without executing Spaces code.
- [ ] **AGENT-03** — Classify every inventory project with deterministic rules into one of five `project_type` values (`mcp_server`, `agent_framework`, `agent_app`, `agent_tool`, `hosted_service`) plus `classification_source` (`registry_explicit`, `curated_seed`, `manifest_heuristic`) so frameworks, apps, tools, and hosted services are never conflated.

### MCP Metadata, Script & Provenance Drift Monitoring (`DRIFT`)

- [ ] **DRIFT-01** — Capture canonicalized JSON snapshots and SHA-256 hashes of `server.json` (version, description, `repository.url`, `packages[]`, `remotes[]`, lifecycle status) and emit field-level `DRIFT_EVENTS` on changes without duplicating unchanged checks.
- [ ] **DRIFT-02** — Detect changes in package `maintainers[]`, install lifecycle scripts (`preinstall`/`postinstall`, `binding.gyp`), loss of provenance attestations between consecutive releases, and release-vs-tag mismatches.
- [ ] **DRIFT-03** — Diff declared permission/config fields (env vars, `remotes[]`, Dockerfile privilege/volume changes, GitHub Actions `permissions:`) and optional static Python AST / source-level tool descriptions (`description_sha256`, `schema_sha256`, annotations) without invoking tools.
- [ ] **DRIFT-04** — Present all drift findings strictly as separate `Review` / informational signals (never mutating `triage-v1` malware/KEV ranks or claiming detection of runtime dynamic `tools/list` poisoning).

### Retrospective Exposure Intelligence & Local Alerts (`RETRO`)

- [ ] **RETRO-01** — Store append-only `RETRO_EVALUATIONS` separating four timestamps (`source_event_at`, `observed_at`, `advisory_published_at`, `advisory_modified_at`) so re-evaluating a Monday snapshot against a Friday `MAL-` report never rewrites Monday's original scan or implies Friday's report existed on Monday.
- [ ] **RETRO-02** — Compute bounded exposure windows (`first_observed_at`, `last_observed_at`, `advisory_available_at`, snapshot-gap warnings) and distinguish **introduced in release** (new/changed dependency) from **newly disclosed** (unchanged dependency hit by new advisory).
- [ ] **RETRO-03** — Classify every disappearing (`gone`) finding with an explicit reason (`version_upgraded_to_fixed`, `dependency_removed`, `advisory_withdrawn`, `advisory_narrowed`, `scope_changed`, or `unknown`) without equating disappearance to confirmed compromise/remediation.
- [ ] **RETRO-04** — Provide a local CLI/JSON alert digest answering which monitored projects newly match malicious packages, KEV CVEs, retrospective advisories, or high-signal drift events.

### Advanced Dashboard, Timeline & Export (`DASH`)

- [ ] **DASH-01** — Extend the loopback stdlib dashboard (`127.0.0.1`) with an **Inventory browser** filterable by `project_type`, ecosystem, registry source, coverage status, claim grade (`Confirmed match` / `Potential exposure` / `unchecked`), and provenance posture.
- [ ] **DASH-02** — Add a **Server/Agent Timeline & Drift Diff** view plotting commit/release snapshots, dependency changes, advisory publication dates, `RETRO_EVALUATIONS`, and `DRIFT_EVENTS` side-by-side with explicit evidence links and non-causation notices.
- [ ] **DASH-03** — Export scoped project findings and dependencies as **CycloneDX 1.7 JSON** (ECMA-424) preserving ECMA-427 `purl`, claim grades, advisory sources, and attribution notices.
- [ ] **DASH-04** — Ship a reproducible offline demo (`dashboard --demo-v2`) with synthetic MCP/agent snapshots covering a `MAL-` match, a KEV match, a `Potential Exposure` range, a drift event, and a Monday-scan → Friday-`MAL-` retrospective timeline with zero network access or LLM.

## Acceptance Criteria

- **v2.0:** Each phase ships focused automated tests, a reproducible offline example, and rationale for material architectural decisions. Live network calls occur strictly in explicit refresh/collect commands; correlation, retrospective evaluation, and dashboard rendering run 100% offline.
- **v2.0:** No package installation, code execution, or active probing of third-party remote MCP endpoints (`remotes[]`). Optional `GITHUB_TOKEN` is read from env only and never written to DuckDB.
- **v2.0:** Every finding clearly separates **Confirmed dependency match**, **Potential exposure** (with `uncertainty_reason`), and **Confirmed compromise** (external authoritative source only; never inferred locally). Missing Scorecard entries show `not indexed` / `unknown`, never `0`.
- **v2.0:** All source attributions and licenses are preserved (Official MCP Registry CC0 1.0, OSV/GHSA CC-BY-4.0 / per-origin, OpenSSF Apache-2.0, CISA KEV public domain, FIRST EPSS).
- **v1.0 (retained):** From a clean local checkout, reproduce two complete scans showing a known affected version, a fixed boundary, a duplicate advisory and a change in priority or presence, plus an incomplete example with an unsupported entry.

## Deferred / Future Candidates

- **GLAMA-01** — Optional Glama MCP Directory API adapter (`glama.ai/api/mcp/v1`) with mandatory visible non-`nofollow` attribution and per-server link-back.
- **PULSE-01** — Optional PulseMCP API adapter after verifying free-tier credentials and ToS compliance.
- **MCP-02** — Provide read-only MCP access to scoped project findings and evidence.
- **CI-01** — Publish a deterministic report in GitHub Actions, with explicit behavior for incomplete analysis.
- **AI-01** — Optionally classify or explain findings from cited evidence, without changing the deterministic ranking.
- **TREND-01** — Explore cross-project or global threat trends only after defining population, retention and coverage.
- **STORE-01** — Reconsider PostgreSQL or Parquet compaction only after benchmarking `.chainpulse/inventory.duckdb` at 500–2,000 repos.

## Out of Scope

| Exclusion | Reason |
|---|---|
| Smithery API integration | Proxy, accounts, API keys, and CLI/SDKs shut down Oct 31, 2026 after Arcade.dev acquisition. |
| Redundant GHSA PyPI malware importer | Empirical probe (2026-12-26) showed `100/100` recent PyPI GHSA malware packages already exist in local OSV `MAL-` (alias gap only). |
| `deps.dev` pre-computed transitive graphs for new releases | Discontinued Dec 14, 2026 (API sunset May 20, 2027); use committed lockfiles and GitHub Async SBOM instead. |
| RAG, vector storage, mandatory LLMs | Evidence and priority rules must remain deterministic and directly inspectable. |
| Unapproved collection, HTML scraping, or executing dependency/Spaces code | Read-only analysis uses documented public/authorized APIs only. |
| Active runtime MCP proxying or probing `remotes[]` / live `tools/list` | Passive metadata monitoring cannot probe third-party endpoints safely. |
| Claiming runtime reachability, exploitability, or "Confirmed compromise" from static files | Static manifest and metadata observations alone support none of these claims. |
| Hosted SaaS accounts, continuous cloud scheduling, automatic remediation | Exceeds zero-recurring-cost local-first scope. |

## v1.0 Requirements (Complete — 21/21)

- [x] **SYNC-01**, **SYNC-02**, **SYNC-03** — OSV sample import, change replay, interrupted refresh recovery (Phase 1)
- [x] **DATA-01**, **DATA-02**, **NPM-01**, **NPM-02** — npm corpus, withdrawals, alias grouping, lockfile v3, SemVer matching (Phase 2)
- [x] **INTEL-01**, **INTEL-02**, **INTEL-03**, **RISK-01**, **RISK-02** — OpenSSF `MAL-`, CISA KEV, FIRST EPSS, CVSS provenance, deterministic `triage-v1` (Phase 3)
- [x] **PYPI-01**, **PYPI-02**, **COVER-01** — PyPI corpus, exact PEP 440 pins, coverage counts & staleness warnings (Phase 4)
- [x] **UI-01**, **UI-02**, **UI-03**, **HIST-01**, **HIST-02**, **DEMO-01** — Local dashboard, filters, evidence inspection, immutable history, complete-scan diff, offline demo (Phase 5)

## Traceability (v2.0)

| Requirement | Phase | Status |
|---|---|---|
| DISC-01 | Phase 6 | Complete |
| DISC-02 | Phase 6 | Complete |
| DISC-03 | Phase 6 | Complete |
| DISC-04 | Phase 6 | Complete |
| MANF-01 | Phase 7 | Pending |
| MANF-02 | Phase 7 | Pending |
| MANF-03 | Phase 7 | Pending |
| MANF-04 | Phase 7 | Pending |
| MANF-05 | Phase 7 | Pending |
| CORR-01 | Phase 8 | Pending |
| CORR-02 | Phase 8 | Pending |
| CORR-03 | Phase 8 | Pending |
| CORR-04 | Phase 8 | Pending |
| AGENT-01 | Phase 9 | Pending |
| AGENT-02 | Phase 9 | Pending |
| AGENT-03 | Phase 9 | Pending |
| DRIFT-01 | Phase 10 | Pending |
| DRIFT-02 | Phase 10 | Pending |
| DRIFT-03 | Phase 10 | Pending |
| DRIFT-04 | Phase 10 | Pending |
| RETRO-01 | Phase 11 | Pending |
| RETRO-02 | Phase 11 | Pending |
| RETRO-03 | Phase 11 | Pending |
| RETRO-04 | Phase 11 | Pending |
| DASH-01 | Phase 12 | Pending |
| DASH-02 | Phase 12 | Pending |
| DASH-03 | Phase 12 | Pending |
| DASH-04 | Phase 12 | Pending |

**Coverage** — v1.0: 21/21 complete (Phases 1–5). v2.0: 28/28 mapped once across Phases 6–12.
