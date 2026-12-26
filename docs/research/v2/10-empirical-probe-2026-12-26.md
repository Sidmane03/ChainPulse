# 10 — Empirical Live-API Probe Findings (2026-12-26)

> **Probe Executed:** `2026-12-26T06:00:02Z` · **Mode:** Strictly passive, read-only, zero `GITHUB_TOKEN` (unauthenticated budget respected: 60 → 32 remaining GitHub core calls; zero `remotes[]` endpoints probed; zero code executed).
>
> **Reproducible Scripts (session scratch):** `probe_v2_apis.py`, `probe_delta_and_depsdev.py` (raw JSON saved in `probe_results.json`).

---

## Summary of Measured Results

| Check | Sample / Scope | Key Measured Result | Architecture Impact |
|---|---|---|---|
| **Official MCP Registry `v0.1`** | First 2 pages (`limit=100`, `version=latest`; 200 entries; `nextCursor` still active) | `191/200` (95.5%) have `remotes[]`; **`152/200` (76.0%) remote-only** (no repo, no package); `44/200` (22.0%) have GitHub `repository.url` (38 unique); `13/200` (6.5%) have `packages[]` (`npm`: 10, `pypi`: 2, **`mcpb`: 1**); `status`: `198` active, `2` deprecated. **No `ETag` and no `RateLimit-*` headers** returned. | **1.** Use `updated_since` (not `ETag`) for incremental sync. **2.** Treat `hosted_service` as first-class (`unchecked`). **3.** Recognize `mcpb` registryType. *(Caveat: first 200 lexicographic entries may differ from full catalog.)* |
| **GitHub Root Manifest / Lockfile Prevalence** | 25 unique GitHub repos from Official Registry (`22` returned 200, `2` returned `404`, **`1` returned `301`**) | **`13/22` (59%) had NO manifest at repo root** (`server.json`: 12, `glama.json`: 5, `smithery.yaml`: 1). Of 9 with root manifests: **5 had lockfiles** (`pnpm-lock.yaml`: 2, `package-lock.json`: 2, `Cargo.lock`: 1, `go.sum`: 1); **4 had manifest-only** (`package.json`, `pyproject.toml`, `requirements.txt`). | **1.** Phase 7 **must** scan recursive Git tree / subdirs (monorepos), not just root `/contents`. **2.** Handle GitHub `301` repo-rename redirects safely on same host. **3.** `pnpm-lock.yaml` is as common as `package-lock.json` in this sample! |
| **OpenSSF Scorecard API** | 20 accessible GitHub repos from Official Registry | **`0 / 20` indexed** (100% HTTP `404`) | Long-tail community MCP repos are rarely indexed by Scorecard. Keep it strictly optional for major frameworks/reference repos; always display `not indexed` / `unknown` (never `0/10`). |
| **OSV vs. GHSA `type=malware` Delta** | Latest 100 npm & 100 `pip` GHSA malware entries vs. local `.chainpulse/npm.duckdb` (`2026-12-24`) & `pypi.duckdb` (`2026-12-25`) | **PyPI:** `0/100` `GHSA-` IDs in local OSV (and 5/5 spot-checked returned `404` on live `api.osv.dev/v1/vulns/{id}`), **BUT `100/100` package names ARE already in local OSV `MAL-` records!** (incl. `bitget-wallet-mcp`, `bitget-wallet-skill-cli`, `bitget-wallet-skill`). **npm:** `78/100` `GHSA-` IDs present; `10/100` absent ID but **present in local `MAL-`** (e.g., `oa-skill`, `mtsso-skills-official`); `12/100` absent (samples published `2026-12-25` to `2026-12-26`, *after* local `npm.duckdb` collection on `2026-12-24`). | **Do NOT build a redundant GHSA PyPI malware importer** — the `404` is an **ID/alias cross-linking gap**, not a missing-package gap! If GHSA malware is ever queried for lag checks, deduplicate by `(ecosystem, normalized_pkg, version)` or double-counting will occur. |
| **`deps.dev` Post-Dec-14-2026 Cutoff** | 4 pre-Dec-14 npm versions + 3 post-Dec-14 versions (`@modelcontextprotocol/sdk@1.32.3` Dec 17, `agami-core@0.10.0` Dec 14, `fastmcp@4.2.11` Dec 22) | **Pre-Dec-14:** `4/4` returned `200` on `:dependencies` (`1`–`101` nodes). **Post-Dec-14:** **`3/3` returned `404` (`"dependencies not found"`)** on `:dependencies`. Meanwhile `GetVersion` returned `200` with **`attestations`**, **`slsaProvenances`**, **`licenses`**, **`advisoryKeys`**, **`projectStatus`**, **`isDeprecated`**, **`deprecatedReason`**, **`relatedProjects`**. | **Empirically confirms** `deps.dev` cannot serve transitive graphs for new releases. **Bonus:** `deps.dev` `GetVersion` can supply provenance/attestation/deprecation fields in **one zero-auth call**! |
| **npm & PyPI Native Provenance APIs** | 4 npm versions (`/-/npm/v1/attestations/...`) + 2 PyPI wheels (`/integrity/.../provenance`) | **npm:** `2/4` returned `200` (`{"attestations": [...]}` with 2 entries each: `@modelcontextprotocol/sdk@1.10.0`, `@extremely-agency/mcp@0.1.1`); `2/4` returned `404`. **PyPI PEP 740:** `1/2` returned `200` (`{"attestation_bundles": [...], "version": ...}` for `agami-core@0.10.0`); `1/2` returned `404` (`shipready-mcp@0.1.0`). | Presence checks are clean, lightweight, and immediately differentiate signed-CI MCP packages from unattested builds. |

---

## Notable Live Details Observed

### 1. Official MCP Registry Real Keys (`200` sampled entries)
- Top-level keys: `["_meta", "server"]` (matches [01-mcp-registries.md](01-mcp-registries.md)).
- `server` keys frequency (out of 200): `$schema` (200), `name` (200), `description` (200), `version` (200), `remotes` (191), `websiteUrl` (185), `title` (173), `icons` (88), `repository` (44), `packages` (13), `_meta` (10).
- `_meta` key: `io.modelcontextprotocol.registry/official` (200/200).
- Response headers observed: `server: nginx`, `content-type: application/json` (no `ETag`, no `RateLimit-*`).
- Newest `updatedAt` in sample: `2026-12-26T00:05:13.896857Z`.

### 2. Local OSV Baseline Counts (`.chainpulse/`, read-only)
- **npm** (`collected: 2026-12-24T17:10:49.245649Z`): `234,073` active (`226,068` `MAL-`, `8,003` `GHSA-`), `780` withdrawn.
- **PyPI** (`collected: 2026-12-25T15:15:59.784435Z`, `checked: 2026-12-25T15:24:08.418133Z`): `26,808` active (`12,282` `MAL-`, `6,840` `GHSA-`), `657` withdrawn.

### 3. Active MCP/Skill Malware Naming Themes (Dec 24–25, 2026)
Within just the latest 100 entries on GHSA malware, real packages used AI-agent / MCP themes:
- PyPI (present in local OSV `MAL-`!): `bitget-wallet-mcp`, `bitget-wallet-skill-cli`, `bitget-wallet-skill`
- npm (present in local OSV `MAL-`!): `oa-skill`, `mtsso-skills-official`, `mtsso-identity-skills-official`

*(Note: package names recorded purely as passive advisory metadata; no packages were downloaded or inspected.)*

### 4. Exact Endpoint Response Keys Confirmed
- **npm attestations (`200`):** `["attestations"]`
- **PyPI PEP 740 (`200`):** `["attestation_bundles", "version"]`
- **`deps.dev` v3 `GetVersion` (`200`):** `["advisoryKeys", "attestations", "deprecatedReason", "isDefault", "isDeprecated", "licenses", "links", "projectStatus", "publishedAt", "registries", "relatedProjects", "slsaProvenances", "versionKey"]`
- **GHSA REST `/advisories?type=malware` (`200`):** includes `ghsa_id`, `cve_id`, `published_at`, `updated_at`, `withdrawn_at`, `identifiers`, `vulnerabilities`, `severity`, `cvss`, `cvss_severities`, `references`, `html_url`, `type`, `summary`, `description`.

---

## Caveats & Follow-Up Measurement Needed

1. **Sample bias on Official MCP Registry:** The first 2 pages of `GET /v0.1/servers?version=latest` are lexicographically ordered and represent only 200 entries; run a full-catalog count (once Phase 6 implements pagination with backoff) to measure true ecosystem shares of `remotes[]` vs `packages[]` vs `repository.url`.
2. **Root-only GitHub listing:** Checking `/contents` missed manifests inside monorepo subdirectories (`packages/`, `src/`, `server/`). In Phase 7, use `git/trees/{sha}?recursive=1` (1 API call per commit!) to find nested lockfiles cleanly.
3. **12 npm GHSA entries after local `npm.duckdb` date:** Re-check after running `npm-refresh` to confirm whether all 12 appear in fresh OSV `MAL-` records (5 spot-checked returned `404` on live `api.osv.dev` for the `GHSA-` ID, consistent with the same alias gap observed on PyPI).
