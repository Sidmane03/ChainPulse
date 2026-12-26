# 09 — Recommended v2 Architecture, Schema & Roadmap

> **Verification Date:** 2026-12-26 · **Baseline:** Extends ChainPulse v1.0 (`chainpulse/` — Python 3.12, `duckdb==2.0.1`, `httpx==0.29.0`, `semver==3.2.2`, `cvss==3.6`, `packaging==26.4`, stdlib `http.server` serving `chainpulse/web/`).
>
> **Core Architectural Rule:** Keep **zero recurring infrastructure cost**, **single-writer embedded DuckDB**, **zero code execution of scanned projects**, and **strict offline scan determinism**. Do **not** introduce PostgreSQL, Redis, Dockerized microservices, React/Node build toolchains, vector DBs, or mandatory LLMs.

---

## 1. Existing ChainPulse v1.0 Baseline (Observed in Repo)

| Module / Store | Role Today | Reuse in v2 |
|---|---|---|
| `store.py` | Single-writer DuckDB transaction + `runs` attempt tracking (`running`/`success`/`failed`/`interrupted`) | Reuse pattern for `inventory.duckdb` & collector run logs |
| `catalog.py` | Bulk CSV → temp DuckDB → atomic `.replace()` for `.chainpulse/npm.duckdb` & `pypi.duckdb`, `ETag` `304`, `alias_groups` | Keep untouched! Add `purl` formatting helper only when exporting/joining |
| `feeds.py` | Independent `.chainpulse/kev.duckdb` & `epss.duckdb`, `.pending` markers, strict validation & redirect check | Reuse for optional Scorecard / provenance cache (relax redirect check **only** for GitHub async SBOM 302 host) |
| `npm.py`, `pypi.py`, `versions.py` | Pure parsers for `package-lock.json` v3 & exact `requirements.txt` pins + SemVer/PEP 440 evaluators | Extend with sibling parsers (`pnpm_lock.py`, `uv_lock.py`, `manifests.py` for range-only `package.json`/`pyproject.toml`) |
| `triage.py` | Deterministic `triage-v1` (`Malicious` > `Known exploited` > `High` > `Medium` > `Review` > `Low`) | Keep `triage-v1` intact! Display **separate** `Signals` / `Drift` badges rather than polluting CVE priority order |
| `report.py` & `history.py` | `.chainpulse/history.duckdb` (`scans` table), coverage counts, `compare()` | Extend via additive `evaluations` table for retrospective re-checks without mutating historical scans |
| `dashboard.py` & `web/` | Loopback `127.0.0.1:8765` stdlib HTTP server + vanilla JS/CSS | Add Inventory, Server Detail Timeline, Retrospective Alerts & Drift views |

---

## 2. Target v2 Data Collection Architecture

```mermaid
flowchart TD
    subgraph Discovery["1. Discovery (Refresh Commands Only)"]
        R1["Official MCP Registry\n(v0.1, updated_since)"]
        R2["npm Search + GitHub Seeds\n(modelcontextprotocol/servers,\ndocker/mcp-registry, awesome lists)"]
        R3["Optional: Glama API / HF Hub\n(Phase 6 opt-in / Phase 9)"]
    end

    subgraph Collectors["2. Passive Collectors (No Execution, Cached HTTPX + ETag)"]
        C1["GitHub REST/GraphQL\n(HEAD SHA, releases, raw manifests\npinned to commit SHA)"]
        C2["npm & PyPI Metadata\n(packument, JSON, PEP 691,\nSLSA/PEP 740 attestations)"]
        C3["deps.dev v3\n(direct deps, licenses, metadata;\nlegacy graphs sunset May 2027)"]
        C4["OpenSSF Scorecard API\n(optional repo posture)"]
        C5["Fallback: GitHub Async SBOM\n(generate-report → fetch-report)"]
    end

    subgraph Stores["3. Embedded Local DuckDB Stores (.chainpulse/)"]
        D1[("inventory.duckdb\n(entities, snapshots, manifests,\ndependencies, drift events)")]
        D2[("npm.duckdb & pypi.duckdb\n(existing OSV + MAL- catalogs)")]
        D3[("kev.duckdb & epss.duckdb\n(existing feeds)")]
        D4[("history.duckdb\n(scans + retrospective evaluations)")]
    end

    subgraph Engine["4. Offline Correlation Engine"]
        E1["Matchers (SemVer / PEP 440)\n+ Claim Grader (Confirmed Match\nvs Potential Exposure)"]
        E2["triage-v1 Ranking\n+ Retrospective Diff Engine"]
    end

    subgraph UI["5. Localhost Dashboard (127.0.0.1)"]
        U1["Overview · MCP Inventory ·\nTimeline & Drift · Retroactive Alerts ·\nCycloneDX Export"]
    end

    R1 & R2 & R3 --> D1
    D1 --> C1 & C2 & C3 & C4 & C5
    C1 & C2 & C3 & C4 & C5 --> D1
    D1 & D2 & D3 --> E1
    E1 --> E2
    E2 --> D4
    D1 & D4 --> U1
```

### Key Architectural Principles

1. **Strict Read/Refresh Separation (Preserves v1.0 Invariant):** Only explicit `*-refresh` / `collect` CLI commands talk to the network. `scan`, `evaluate`, and `dashboard` operate 100% offline against local DuckDB snapshots.
2. **Isolate New Data in `.chainpulse/inventory.duckdb`:** Leaving `npm.duckdb`, `pypi.duckdb`, `kev.duckdb`, `epss.duckdb`, and `history.duckdb` untouched keeps single-writer lock contention low, allows atomic `.replace()` rebuilds of threat catalogs, and prevents schema regressions in v1.0 local scans!
3. **One Reusable Polite HTTP Client (`chainpulse/http.py`):** Centralize `User-Agent`, `ETag`/`If-None-Match` (`304 Not Modified`), `Retry-After`, exponential backoff on `429`/`5xx`, response byte caps, explicit timeout, and host-allowlist redirect rules. Accept an **optional** `GITHUB_TOKEN` env var (never stored in DuckDB!).
4. **Canonical Identity & Deduplication:**
   - **Repositories:** Normalized lowercase `github.com/{owner}/{repo}` (+ optional `monorepo_path`).
   - **Packages:** **Package URL (`purl`, ECMA-427)** — e.g., `pkg:npm/%40modelcontextprotocol/server-filesystem@0.6.4` or `pkg:pypi/mcp-server-git@2025.9.25`.
   - **Projects:** Stable UUID/slug `project_id` + explicit `project_type` (`mcp_server`, `agent_framework`, `agent_app`, `agent_tool`, `hosted_service`) + `classification_source`.
5. **Minimal New Dependencies:** Wait until actually needed—prefer Python stdlib (`json`, `hashlib`, `urllib`, `re`, `ast` for Python static tool extraction) and existing `httpx`, `duckdb`, `semver`, `packaging`, `cvss`. Only add a TOML/YAML parser if `tomllib` (stdlib in Python 3.12! handles `pyproject.toml` and `uv.lock`!) isn't sufficient (e.g., `pnpm-lock.yaml` may warrant PyYAML or a narrow subset parser).

---

## 3. Proposed DuckDB Schema (`.chainpulse/inventory.duckdb` + `history.duckdb` Extension)

```mermaid
erDiagram
    PROJECTS ||--o{ PROJECT_LISTINGS : "discovered in"
    PROJECTS ||--o{ REPO_SNAPSHOTS : "observed at revision"
    PROJECTS ||--o{ PACKAGE_RELEASES : "published as"
    REPO_SNAPSHOTS ||--o{ MANIFEST_ARTIFACTS : "contains"
    MANIFEST_ARTIFACTS ||--o{ DEPENDENCY_OBSERVATIONS : "records"
    PACKAGE_RELEASES ||--o{ DEPENDENCY_OBSERVATIONS : "direct reqs / legacy graph"
    PACKAGE_RELEASES ||--o| PROVENANCE_SIGNALS : "attested by"
    REPO_SNAPSHOTS ||--o{ TOOL_DEFINITIONS : "static defs"
    REPO_SNAPSHOTS ||--o{ DRIFT_EVENTS : "diff from prior"
    PROJECTS ||--o{ RETRO_EVALUATIONS : "evaluated against"
    DEPENDENCY_OBSERVATIONS ||--o{ RETRO_EVALUATIONS : "matches"

    PROJECTS {
        varchar project_id PK
        varchar project_type
        varchar classification_source
        varchar canonical_repo_url
        varchar monorepo_path
        varchar display_name
        varchar first_seen_at
        varchar last_checked_at
    }
    PROJECT_LISTINGS {
        varchar listing_id PK
        varchar project_id FK
        varchar registry_source
        varchar external_id
        varchar listing_url
        varchar lifecycle_status
        varchar raw_hash
        varchar source_published_at
        varchar source_updated_at
        varchar collected_at
    }
    REPO_SNAPSHOTS {
        varchar snapshot_id PK
        varchar project_id FK
        varchar commit_sha
        varchar release_tag
        varchar source_committed_at
        varchar observed_at
        varchar parser_version
        varchar status
    }
    MANIFEST_ARTIFACTS {
        varchar artifact_id PK
        varchar snapshot_id FK
        varchar file_path
        varchar manifest_kind
        varchar content_sha256
        varchar parse_status
        varchar warning
    }
    PACKAGE_RELEASES {
        varchar purl PK
        varchar ecosystem
        varchar name
        varchar version
        varchar project_id FK
        varchar published_at
        varchar maintainers_json
        varchar scripts_json
        boolean has_install_script
        varchar collected_at
    }
    PROVENANCE_SIGNALS {
        varchar purl PK
        varchar provenance_status
        varchar source_repo_claim
        varchar attestation_url
        double scorecard_score
        varchar scorecard_date
        varchar checked_at
    }
    DEPENDENCY_OBSERVATIONS {
        varchar obs_id PK
        varchar project_id FK
        varchar snapshot_id FK
        varchar source_kind
        varchar ecosystem
        varchar package_name
        varchar version_spec
        varchar exact_version
        varchar purl
        varchar dependency_path
        varchar certainty_level
        varchar observed_at
    }
    TOOL_DEFINITIONS {
        varchar tool_snap_id PK
        varchar snapshot_id FK
        varchar tool_name
        varchar description_sha256
        varchar schema_sha256
        varchar annotations_json
        varchar extraction_method
    }
    DRIFT_EVENTS {
        varchar event_id PK
        varchar project_id FK
        varchar from_snapshot_id FK
        varchar to_snapshot_id FK
        varchar event_kind
        varchar severity_label
        varchar summary
        varchar diff_json
        varchar detected_at
    }
    RETRO_EVALUATIONS {
        varchar eval_id PK
        varchar obs_id FK
        varchar project_id FK
        varchar catalog_ecosystem
        varchar catalog_collected_at
        varchar advisory_group
        varchar advisory_id
        varchar advisory_published_at
        varchar claim_level
        varchar uncertainty_reason
        varchar priority
        varchar evaluated_at
    }
```

### Operational Tables (Reusing `store.py` Pattern)
- `collector_runs` — tracks `(run_id, collector_name, started_at, finished_at, status, items_checked, items_changed, http_304_count, error_summary)`.
- `sync_checkpoints` — stores `(source_name, cursor_or_checkpoint, etag, last_success_at)` so Official MCP Registry `updated_since` and GitHub `ETag` polling resume safely after interruption!

> **DuckDB Scale Note:** Index `DEPENDENCY_OBSERVATIONS(ecosystem, package_name)` and `PROJECT_LISTINGS(registry_source, external_id)`. Use batched CSV/`COPY` loads for large bulk registry syncs (just like `catalog.py`). Avoid holding DuckDB write connections open during HTTP requests—fetch, stage, validate, then commit briefly!

---

## 4. Refined Version 2 Roadmap (Phases 6–12)

Adjustments made from the original proposed roadmap based on research evidence:

| Phase | Name | Key Changes Driven by Research | Exit Criteria (Verifiable Offline!) |
|---|---|---|---|
| **6** | **MCP Server Discovery & Inventory** | Anchor on **Official MCP Registry `v0.1`** (`updated_since` sync) + `modelcontextprotocol/servers` + `docker/mcp-registry` + `punkpeye/awesome-mcp-servers`. **Exclude Smithery** (sunset Oct 31, 2026); keep **Glama** opt-in behind key + required attribution! | `inventory-refresh --offline` fixture + live sync into `inventory.duckdb`; deduplicated `projects` & `project_listings`; `hosted_service` labeled explicitly |
| **7** | **Manifest Collection & Dependency Mapping** | **Make local lockfiles (`package-lock.json`, `pnpm-lock.yaml`, `uv.lock`, `poetry.lock` using stdlib `tomllib`) + GitHub Async SBOM fallback the primary transitive ground truth** — because `deps.dev` **stopped generating new pre-computed transitive graphs on Dec 14, 2026** (existing sunset May 20, 2027)! Use `deps.dev` v3 for **direct requirements, SPDX licenses & published metadata** only, plus range-only `package.json`/`pyproject.toml` flagged **`Potential Exposure`**. Adopt **ECMA-427 `purl`** | Zero-execution manifest collection pinned to `commit_sha`; clear distinction between `lockfile_exact`, `github_sbom`, `depsdev_direct_range`, and `manifest_range`; offline fixtures |
| **8** | **Automated Vulnerability, Malware & Provenance Correlation** | Reuse existing OSV/KEV/EPSS/`triage-v1`. Add **npm/PyPI attestation presence checks** + **OpenSSF Scorecard API** (missing = `unknown`, never `0`). Run **gap-measurement script** on GHSA `type=malware` & `CVEProject/cvelistV5` deltas *before* building redundant importers! | Every monitored MCP server shows ranked findings + provenance/Scorecard posture; confirmed gap report justifies (or defers) extra vuln feeds |
| **9** | **AI Agent Discovery & Ecosystem Integration** | Target core frameworks (`langgraph`, `crewai`, `autogen`, `google-adk`, `openai-agents`, `pydantic-ai`, `smolagents`, `mastra`, `llama-index`) + `awesome-ai-agents` + **Hugging Face Hub API** (`/api/spaces`). Enforce `project_type` + `classification_source` | Mixed MCP + AI Agent inventory without conflating frameworks, apps, tools, and hosted services |
| **10** | **MCP Metadata, Script & Provenance Drift Monitoring** | Diff `server.json` versions, `package.json` `scripts`/`maintainers`, Dockerfile/env-var declarations, provenance drops, and optional Python/TS AST static tool defs. Label strictly as **Review signals** (never "Malicious" or claiming runtime poisoning coverage!) | Reproducible drift fixtures (added `postinstall`, dropped provenance, new env var, edited tool description); explicit static-only disclaimer |
| **11** | **Retrospective Exposure Intelligence & Local Alerts** | Append-only `RETRO_EVALUATIONS` separating `observed_at` vs. `advisory_published_at`; classify **introduced vs. newly disclosed** and `gone` disappearance reasons (`fixed`, `removed`, `withdrawn`, `narrowed`, `unknown`); CLI/JSON local alert digest | Offline "Monday scan → Friday `MAL-` published → Saturday re-evaluation" test proves immutable original scan + accurate retroactive timeline |
| **12** | **Advanced Dashboard, Timeline & Export** | Extend stdlib `chainpulse/web/` with MCP Inventory browser, Server Timeline, Drift Diff inspector, Retroactive Exposure view, **mandatory Glama credit component** (when enabled), and **CycloneDX 1.7 JSON export** | Full offline demo (`dashboard --demo-v2`) reproducing all six target ChainPulse questions with zero paid services |

---

## 5. Architecture & Operational Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| **GitHub 60 req/hr unauth exhaustion** | High | Medium | Aggressive `ETag`/`304`, prioritize changed servers from Official Registry `updated_since`, optional read-only `GITHUB_TOKEN`, resumable `sync_checkpoints` |
| **Many MCP repos lack exact lockfiles** | High | High | Support `uv.lock`/`pnpm-lock.yaml`/`poetry.lock` + **GitHub Async SBOM** fallback; **do not rely on `deps.dev` transitive graphs** (discontinued Dec 14, 2026); mark range-only manifests `Potential Exposure` |
| **Alert fatigue from noisy drift diffs** | High | Medium | Keep `DRIFT_EVENTS` separate from `triage-v1` malware/KEV rankings; require multi-signal or sensitive-field criteria for `Review` elevation |
| **False claims of "compromised" or "clean"** | Medium | Critical (credibility) | Enforce three-tier claim labels + `coverage_counts` + explicit "static public metadata cannot detect runtime tool poisoning" UI notices |
| **Registry API breakage (like Smithery Oct 2026)** | Medium | Medium | Isolate each source behind a small adapter; rely primarily on open standards (Official MCP Registry, GitHub, npm, PyPI, `deps.dev`, OSV) |
| **DuckDB write lock contention** | Low | Medium | Never hold write handles during network I/O; keep existing single-writer + `.pending` marker discipline |

---

## 6. Consolidated Research Gaps & Unresolved Questions

1. **Official MCP Registry:** Metadata license **resolved (`CC0 1.0 Universal`)**; exact numeric production rate limit and GA date (exiting public preview) remain undocumented/evolving.
2. **Smithery post-Oct 2026:** Verify whether Arcade.dev retains any public read-only JSON endpoint (currently assumed deprecated/unavailable).
3. **Glama & PulseMCP:** Verify exact free-tier API key signup/quotas and whether PulseMCP `v0.1` offers unauthenticated reads.
4. **PyPI MCP discovery coverage:** Quantify how many PyPI MCP servers are missed when relying on Official Registry + Awesome lists + GitHub manifests (vs. full PEP 691 index scan).
5. **Lockfile prevalence (initial sample measured — see [10-empirical-probe-2026-12-26.md](10-empirical-probe-2026-12-26.md)):** In 22 accessible Official Registry repos, **`13/22` (59%) had no manifest at repo root** (`server.json`: 12, `glama.json`: 5); root manifests included `pnpm-lock.yaml` (2), `package-lock.json` (2), `Cargo.lock` (1), `go.sum` (1), and 4 manifest-only. Phase 7 should use recursive `git/trees/{sha}?recursive=1` + handle GitHub `301` rename redirects! Re-measure across a larger non-prefix sample in Phase 6.
6. **`deps.dev` transition (resolved & empirically confirmed):** New pre-computed transitive graphs stopped **Dec 14, 2026** (`404 "dependencies not found"` verified live on `@modelcontextprotocol/sdk@1.32.3`, `agami-core@0.10.0`, `fastmcp@4.2.11`); existing API graphs sunset **May 20, 2027** (kept in BigQuery). `GetVersion` continues returning `attestations`, `slsaProvenances`, `licenses`, `advisoryKeys`, `projectStatus`, and `deprecatedReason` in one zero-auth call!
7. **OSV vs. GHSA malware delta (empirically measured — see [10-empirical-probe-2026-12-26.md](10-empirical-probe-2026-12-26.md)):** On PyPI, `0/100` recent `GHSA-` IDs existed in OSV, **but `100/100` package names were already present in local `MAL-` records** (alias cross-linking gap, not missing malware!). On npm, `78/100` `GHSA-` IDs + `10/100` pkg-in-`MAL-` (`12/100` published after local Dec 24 snapshot). No redundant GHSA importer needed; deduplicate by `(ecosystem, pkg, version)` if ever cross-checked.
8. **OpenSSF Scorecard coverage (measured):** **`0/20` (100% HTTP `404`)** on sampled Official Registry MCP repos! Use Scorecard only opportunistically for major frameworks/reference repos; always show missing scores as `not indexed` / `unknown`.
9. **Static tool-poisoning false-positive rate:** Evaluate open non-malicious test corpora before adding automated description-pattern warnings in Phase 10.
10. **Provenance payload verification depth:** Decide whether Phase 8 stores **presence/metadata only** from npm/PEP 740 endpoints or adds full Sigstore cryptographic verification (weighing dependency footprint).
11. **Storage growth & compaction:** Benchmark `.chainpulse/inventory.duckdb` size across 500–2,000 repos before deciding on Parquet archival.
12. **License check on ancillary repos (mostly resolved):** `docker/mcp-registry` (**MIT**), `punkpeye/awesome-mcp-servers` (**MIT**), `trailofbits/mcp-context-protector` (**Apache-2.0, archived Nov 2026**), `Datadog/malicious-software-packages-dataset` (**Apache-2.0** w/ citation request), `pydantic/pydantic-ai` (**MIT**), `huggingface/smolagents` (**Apache-2.0**). Still verify `e2b-dev/awesome-ai-agents` and `modelcontextprotocol/servers` root `LICENSE` files if bundling excerpts.

---

## 7. Next Steps (GSD Workflow Alignment)

Per `AGENTS.md` and `.planning/STATE.md`, v1.0 is complete (`status: milestone_complete`). No code or `.planning/` files were modified by this research pack. To proceed into implementation:

1. Review the research findings and open decisions (e.g., whether to enable optional `GITHUB_TOKEN`, whether to include Glama with link-back attribution, and which lockfile parsers to prioritize first in Phase 7).
2. Run `/gsd-new-milestone` to formally open Milestone v2.0 and turn approved findings into `.planning/REQUIREMENTS.md` and `.planning/ROADMAP.md` (Phases 6–12).
3. Start Phase 6 with a small, reproducible offline fixture (echoing ChainPulse's Phase 1 discipline!).

---

## 8. References (Verified 2026-12-26)

- Existing ChainPulse codebase: [store.py](../../../chainpulse/store.py), [catalog.py](../../../chainpulse/catalog.py), [feeds.py](../../../chainpulse/feeds.py), [triage.py](../../../chainpulse/triage.py), [report.py](../../../chainpulse/report.py), [history.py](../../../chainpulse/history.py), [README.md](../../../README.md), [requirements.txt](../../../requirements.txt) (inspected 2026-12-26)
- Cross-references: [01-mcp-registries.md](01-mcp-registries.md) through [08-api-comparison.md](08-api-comparison.md) (verified 2026-12-26)
