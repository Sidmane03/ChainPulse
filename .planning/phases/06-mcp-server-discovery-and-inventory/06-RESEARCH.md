# Phase 6 Research: MCP Server Discovery & Inventory

**Date:** 2026-12-26 · **Requirements:** `DISC-01`, `DISC-02`, `DISC-03`, `DISC-04`
**Prior research reused:** [docs/research/v2/01-mcp-registries.md](../../../docs/research/v2/01-mcp-registries.md), [08-api-comparison.md](../../../docs/research/v2/08-api-comparison.md), [09-recommended-architecture.md](../../../docs/research/v2/09-recommended-architecture.md), [10-empirical-probe-2026-12-26.md](../../../docs/research/v2/10-empirical-probe-2026-12-26.md).

## Live Official MCP Registry Measurement (2026-12-26T08:49Z)

Read-only sequential pagination of `GET https://registry.modelcontextprotocol.io/v0.1/servers?version=latest&limit=100` (stopped at `max_pages=80`, 42 s total, zero HTTP errors/429s at 150 ms spacing):

| Metric | Measured Value (first 8,000 entries) | Design Implication |
|---|---|---|
| Total entries (capped) | `8,000` unique names (`nextCursor` still active) | Real catalog exceeds 8,000; Phase 6 needs configurable `--max-pages` + resumable `sync_checkpoints`. |
| Lifecycle status | `7,902` `active`, `98` `deprecated` | Deprecated entries carry `statusChangedAt`, `publishedAt`, `updatedAt`, `isLatest`. Preserve all lifecycle fields. |
| Category breakdown | `remote_only`: **4,693 (58.7%)**, `repo_only_no_pkg`: **2,644 (33.1%)**, `repo_and_pkg`: **520 (6.5%)**, `pkg_only_no_repo`: **123 (1.5%)**, `neither`: **20 (0.25%)** | Most entries are remote-only (`hosted_service` → `unchecked`); a huge third has a repo without `packages[]`. |
| Repo hosting & dedup | `3,156` GitHub listings → **`2,010` unique GitHub repos** (`gitlab`: `8`) | **~36% overlap / monorepo sharing** across listings — canonical `github.com/{owner}/{repo}` (+ optional `monorepo_path`) dedup is essential! Also normalize `gitlab.com` URLs without assuming GitHub-only. |
| Package registry types | `npm`: `474`, **`mcpb`: `96`**, `pypi`: `81`, `oci`: `23`, `cargo`: `17` | `mcpb` exceeds `pypi`! Sample `mcpb` has `identifier` = release download URL + `fileSha256`. Record `mcpb`, `oci`, and `cargo` as inventory-only (`unchecked`) in Phase 6. |
| Timestamp range | `2025-09-09T00:16:49Z` → `2026-12-26T08:43:38Z` | Updated continuously; `updated_since` (with small overlap window + dedup) is the right incremental sync key (no `ETag` or `RateLimit-*` headers returned). |

## Architecture Decisions (Reuse v1.0 Patterns)

1. **Isolated DuckDB store (`.chainpulse/inventory.duckdb`):** Keeps single-writer locks and schemas isolated from `npm.duckdb`, `pypi.duckdb`, `kev.duckdb`, `epss.duckdb`, `history.duckdb`, `demo.duckdb`, `live.duckdb`.
2. **Minimal Phase 6 tables (no speculative bloat):**
   - `projects(project_id PK, project_type, classification_source, canonical_repo_url, monorepo_path, display_name, coverage_status, first_seen_at, last_checked_at)`
   - `project_listings(listing_id PK, project_id FK, registry_source, external_id, listing_url, version, lifecycle_status, source_published_at, source_updated_at, status_changed_at, packages_json, remotes_json, raw_hash, collected_at)`
   - `sync_checkpoints(source_name PK, cursor, updated_since, etag, last_success_at)`
   - `collector_runs(id PK, source_name, started_at, finished_at, status, items_checked, items_inserted, items_updated, items_unchanged, warnings_json, reason)`
   *(Phases 7–11 add `repo_snapshots`, `manifest_artifacts`, `package_releases`, `provenance_signals`, `dependency_observations`, `tool_definitions`, `drift_events`, and `retro_evaluations` when those phases begin.)*
3. **Canonical Identity & Deduplication:**
   - Parse `github.com/{owner}/{repo}` and `gitlab.com/{namespace}/{repo}` (strip `.git`, trailing `/`, query/fragment, lowercase host/owner/repo; extract `/tree/{ref}/{subpath}` as `monorepo_path` when present).
   - Repo-backed project ID: `uuid5(NAMESPACE_URL, f"repo:{canonical_repo_url}" + (f"#{monorepo_path}" if monorepo_path else ""))` — stable across registry sources and case differences!
   - Non-repo entries: `pkg:{registryType}:{identifier}` for `pkg_only_no_repo`, or `registry:official:{server_name}` for `remote_only` (`hosted_service`) / `neither`.
   - `project_type`: `hosted_service` when `remotes[]` present with no repo and no package; otherwise `mcp_server` (Phase 9 expands the full 5-class taxonomy).
   - `coverage_status`: `unchecked` for `hosted_service`, `mcpb`/`oci`/`cargo`-only, and `neither`; `pending_manifest` for repo-backed or `npm`/`pypi`-backed servers awaiting Phase 7 collection.
4. **Resumable, Transactional Updates (mirrors `store.py`):**
   - Stage validated entries before committing per source run; mark prior `status='running'` rows as `interrupted` on next writer acquisition.
   - Advance `sync_checkpoints.updated_since` **only** when pagination finishes cleanly (`nextCursor` exhausted) — never advance past a partial/failed or `--max-pages`-truncated run! Keep a 60-second overlap window when issuing `updated_since` and deduplicate on `(registry_source, external_id)`.
   - Never fetch or probe `remotes[]` URLs, `mcpb` binary URLs, or package tarballs.
5. **Secondary Seed Sources (`DISC-02`):** Keep each collector small, pure-parser + polite HTTPX with injected `transport` for deterministic offline tests:
   - `modelcontextprotocol/servers`: GitHub Contents/Tree listing of `src/` (or raw README fallback), optional `GITHUB_TOKEN` env var (never stored in DuckDB).
   - `docker/mcp-registry`: GitHub Tree listing of `servers/` (YAML/directory names; extract `github.com/...` URLs without executing anything).
   - `punkpeye/awesome-mcp-servers`: raw `README.md` (`raw.githubusercontent.com`, avoids GitHub REST quota!) — regex-extract normalized GitHub/GitLab repo links, rejecting non-repo links, image badges, and duplicate anchors.
   - npm Search API (`GET https://registry.npmjs.org/-/v1/search?text=mcp-server&size=250&from=0`): parse `objects[].package` (`name`, `version`, `date`, `links.repository`, `links.npm`, `publisher.username`).
   - All network fetches enforce explicit timeouts, `follow_redirects=False` (or same-host validation), response byte caps, and clean `429`/`Retry-After` warnings (never crashing previously committed data!).
   - **Explicit exclusions:** Smithery (shut down Oct 31, 2026), Glama & PulseMCP (deferred optional adapters), MCP.so (no public API / anti-scraping).
6. **CLI Surface (reusing `chainpulse/__main__.py` conventions + `clean()`):**
   - `inventory-refresh [--offline] [--source SOURCE ...] [--max-pages N]` (defaults to live Official Registry + secondary seeds; `--offline` loads bundled synthetic fixture into `.chainpulse/inventory-demo.duckdb` so live inventory stays isolated, mirroring `demo.duckdb` vs `live.duckdb`!)
   - `inventory-status [--demo] [--json]` (counts by category, `project_type`, `registry_source`, package `registryType`, lifecycle status, last runs, checkpoints, warnings)
   - `inventory-show <id-or-name> [--demo]` (prints normalized project, all `project_listings`, packages/remotes metadata, coverage status — printable via `clean()`!)

## Risks & Guardrails

- **Control characters / terminal injection:** Pass all registry titles, descriptions, external IDs, and error reasons through `clean()` before terminal printing (mirroring Phase 1 `test_terminal_controls`).
- **Oversized responses / redirect SSRF:** Cap HTTP responses (e.g., 8 MiB JSON/Markdown), disable automatic redirects (`follow_redirects=False`), allow only expected HTTPS hosts.
- **Zero GitHub token:** Gracefully run unauthenticated (warn clearly if GitHub REST hits `403`/`429`, preserving Official Registry, Awesome raw README, and npm Search results!).
- **Monorepo collision:** `modelcontextprotocol/servers` hosts multiple servers (`filesystem`, `git`, `fetch`) under one repo URL — use `monorepo_path` (`src/filesystem`, etc.) when present so they stay distinct yet linked to the same `canonical_repo_url`.
- **Single-file DuckDB safety:** Never hold DuckDB write locks during HTTP requests; fetch and validate in memory first, then write in one short transaction.
