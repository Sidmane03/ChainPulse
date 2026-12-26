# 01 — MCP Server Discovery & Registries

> **Verification Date:** 2026-12-26 · **Scope:** Public, authorized, read-only discovery of Model Context Protocol (MCP) servers, their source repositories, package identifiers, versions, publishers, and timestamps.

---

## 1. Strategic Recommendation

**Build Phase 6 discovery in three tiers:**

1. **Tier 1 (Essential, zero auth):** Official MCP Registry (`registry.modelcontextprotocol.io/v0.1/servers`), supplemented by `modelcontextprotocol/servers` and `docker/mcp-registry` on GitHub for curated/containerized reference sets.
2. **Tier 2 (Recommended, low friction):** Package-ecosystem discovery via npm Search API (`/-/v1/search`) and GitHub curated list (`punkpeye/awesome-mcp-servers` / `mcpservers.org`) to capture servers not yet published to the Official Registry. Note that PyPI lacks an equivalent central full-text search JSON endpoint and relies on the Simple API (PEP 691) or external indexers.
3. **Tier 3 (Optional / conditional):** **Glama** (`glama.ai/api/mcp/v1`) *if* attribution requirements fit the local dashboard UI; **PulseMCP** only after confirming free-tier API-key terms. **Do not** depend on **Smithery** (proxy/API-key services shut down October 31, 2026) or scrape **MCP.so** without permission.

---

## 2. Source-by-Source Analysis

### 2.1 Official MCP Registry (`registry.modelcontextprotocol.io`) — **Essential**

- **Official Website / Base URL:** `https://registry.modelcontextprotocol.io` (staging: `https://staging.registry.modelcontextprotocol.io`)
- **Source Repository:** `https://github.com/modelcontextprotocol/registry` (Go + PostgreSQL, self-hostable via Docker Compose)
- **OpenAPI Spec:** `https://registry.modelcontextprotocol.io/openapi.yaml`
- **Authentication:** **None** for read-only discovery endpoints. Publishing requires namespace verification (GitHub, DNS, or HTTP challenges).
- **Documented Endpoints (v0.1, frozen):**
  - `GET /v0.1/servers` — List servers with cursor pagination.
    - `limit` (integer): max entries per page.
    - `cursor` (string): opaque cursor from `metadata.nextCursor`.
    - `updated_since` (RFC 3339 timestamp, e.g. `2025-10-23T00:00:00.000Z`): incremental sync for aggregators.
    - `search` (string): substring search; must be ≥ 3 Unicode characters after trimming whitespace (shorter values return `HTTP 422`).
    - `version` (string): filter to `latest` or an exact version string (e.g., `1.2.3`). Without it, multiple versions of the same server are returned, sorted lexicographically by name then version string (note: `"1.10.0"` sorts before `"1.2.0"`).
  - `GET /v0.1/servers/{serverName}/versions` — List all versions for a URL-encoded reverse-DNS server name (e.g., `io.modelcontextprotocol%2Feverything`).
  - `GET /v0.1/servers/{serverName}/versions/{version}` — Fetch exact metadata for a version or `latest`.
- **Incremental Sync Best Practices (documented):**
  - Keep the initial `updated_since` constant while paginating through `nextCursor`.
  - Persist a new checkpoint **only** after all pages succeed.
  - Keep a minor overlap window and deduplicate by `(name, version)` to avoid boundary loss.
  - Mirror status transitions (`active`, `deprecated`, `deleted`). Version payloads are immutable once published (like npm); only lifecycle status mutates.
- **Available Data:** Reverse-DNS `name`, `title`, `description`, `version`, `repository` (`url`, `source`), `packages[]` (`registryType` such as `npm`/`pypi`/`oci`, `identifier`, `version`, `transport`), `remotes[]` (`streamable-http` / SSE endpoint URLs), `_meta.io.modelcontextprotocol.registry/official` (`status`, `publishedAt`, `updatedAt`, `isLatest`), and optional `_meta.io.modelcontextprotocol.registry/publisher-provided` (≤ 4 KB JSON limit).
- **Important Note:** The registry does **not** host source code or binaries—it stores `server.json` metadata pointing to npm, PyPI, OCI registries, GitHub repos, or remote HTTP servers. Package ownership uses namespace proofs (e.g., `mcpName` in npm `package.json`).
- **Rate Limits & Preview Status:** Operates under a public preview model (breaking changes or data resets remain possible before GA). The project implements evolving rate limiting, automated AI-based spam detection, and community reporting; **exact numeric req/s or req/min thresholds are undocumented** in indexed public docs. Back off and retry on throttling rather than launching concurrent full re-downloads.
- **Licensing:**
  - **Registry Data & Submitted Metadata:** Dedicated to the public domain under **CC0 1.0 Universal** (per Official MCP Registry Terms; contributors must hold rights to make this perpetual dedication).
  - **Project Code & Docs:** `modelcontextprotocol/registry` code is transitioning from **MIT** to **Apache-2.0** (older MIT contributions remain MIT unless relicensed); non-specification documentation is **CC-BY-4.0**.

#### Documented `ServerResponse` JSON Example

```json
{
  "server": {
    "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
    "name": "io.github.alice/weather",
    "title": "Weather",
    "description": "A sample MCP server for weather information.",
    "version": "1.0.0",
    "repository": {
      "url": "https://github.com/alice/mcp-weather-server",
      "source": "github"
    },
    "packages": [
      {
        "registryType": "npm",
        "identifier": "mcp-weather-server",
        "version": "1.0.0",
        "transport": {
          "type": "stdio"
        }
      }
    ]
  },
  "_meta": {
    "io.modelcontextprotocol.registry/official": {
      "status": "active",
      "publishedAt": "2026-10-02T01:34:47.844422Z",
      "updatedAt": "2026-10-02T01:34:47.844422Z",
      "isLatest": true
    }
  }
}
```

#### Remote-Only `server.json` Variant

```json
{
  "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
  "name": "io.github.my-username/weather",
  "title": "Weather",
  "description": "A remote MCP server for weather information.",
  "repository": {
    "url": "https://github.com/my-username/mcp-weather-server",
    "source": "github"
  },
  "version": "1.0.0",
  "remotes": [
    {
      "type": "streamable-http",
      "url": "https://weather.example.com/mcp"
    }
  ]
}
```

---

### 2.2 Smithery (`smithery.ai`) — **Do Not Depend On (Deprecated Proxy/API Status)**

- **Official Website:** `https://smithery.ai`
- **Critical 2026 Status Change (Verified):**
  - **August 2026:** Acquired by **Arcade.dev**.
  - **October 31, 2026:** Officially shut down its hosted MCP proxy infrastructure, managed identities, API keys, user accounts, Smithery CLI/SDKs, and hosted endpoints (`run.tools`, `server.smithery.ai`). Paid subscriptions accrued post-acquisition were refunded/canceled.
  - **Current State:** Public, non-proxied directory pointing directly to official vendor-hosted MCP URLs.
- **Historical API (Legacy Reference Only):** Previously exposed `https://api.smithery.ai` (`GET /servers?q=&page=&pageSize=`, `GET /servers/{qualified_name}`) with Bearer token auth and Hobby-tier caps (~50,000 RPCs/mo for managed routing).
- **Post-October 2026 API Availability:** **Deprecated / Uncertain** — programmatic reliance on `api.smithery.ai` is discouraged because account API keys and SDK endpoints were sunset. **Do not integrate in Phase 6** unless Arcade.dev later publishes a supported unauthenticated read-only catalog API.
- **Licensing:** Proprietary platform terms under Arcade.dev; individual indexed MCP servers carry their own repository licenses.

---

### 2.3 Glama (`glama.ai`) — **Optional / Recommended Supplement**

- **Official Website:** `https://glama.ai`
- **Base URL:** `https://glama.ai/api/mcp/v1`
- **Authentication:** **API key required** (`Authorization: Bearer <your-api-key>`) for directory read endpoints.
- **Core Endpoints:**
  - `GET /servers` — Paginated list of indexed MCP server repositories (cursor pagination via `after` mapped to `endCursor` until `hasNextPage` is `false`; up to 100 items per page).
  - `GET /servers/{owner}/{repo}` — Repository-level server metadata.
  - `GET /v1/attributes` — Filtering attributes / runtime categories.
- **Rate Limits:** Documented at **100 requests per second per IP address**, returning IETF draft headers (`RateLimit-Limit`, `RateLimit-Remaining`, `RateLimit-Reset`). *Gap:* Verify free-tier API key eligibility, signup terms, and any monthly quotas directly inside Glama's developer documentation before integration.
- **License & Mandatory Attribution (Important!):**
  - Glama API data is **licensed, not public domain**.
  - Every page/screen displaying Glama data must display visible, prominent credit with a direct hyperlink to `https://glama.ai` **without** `rel="nofollow"`, `rel="sponsored"`, or `rel="ugc"` (e.g., `<a href="https://glama.ai">MCP data from Glama</a>`).
  - Every individual server displayed must link back to its original listing page on Glama.
  - **Assessment for ChainPulse:** Feasible for local/attributed dashboards if we store `source_url` and render mandatory credits whenever Glama rows appear, but keep it **optional** behind an API key so core ChainPulse remains zero-auth.

---

### 2.4 PulseMCP (`pulsemcp.com`) — **Optional (Verify Terms & Auth)**

- **Official Website:** `https://pulsemcp.com`
- **API Base URL:** `https://api.pulsemcp.com/v0.1/servers` (earlier beta seen at `/v0beta/servers`).
- **Authentication:** Newer `v0.1` integrations report `X-API-Key` (and `X-Tenant-ID` on partner/integration tiers); community wrappers (e.g., `pulsemcp-server`) expose `list_servers` (`query`, `integrations`, `count_per_page`, `offset`) and `list_integrations`. *Gap:* Verify whether unauthenticated read-only access still exists on `v0.1` or if all tiers now require an API key.
- **Available Data:** Community & official MCP server metadata, repository links, npm/pip package names, GitHub stars, download counts, and supported transports (`stdio`, HTTP/SSE).
- **Rate Limits:** Exact numeric thresholds are **undocumented** in public summaries; handled via standard HTTP error/429 responses.
- **Terms & Licensing:** API Commons Terms of Service (`v0.1.0`, effective March 2025, California jurisdiction) **explicitly prohibit automated scraping, bots, or spiders outside the intended REST API or official MCP tools** without prior written consent.
- **Assessment:** Only use via the documented API with proper credentials and terms compliance; never scrape `pulsemcp.com` HTML.

---

### 2.5 MCP.so (`mcp.so`) — **Not Recommended for Direct Automation**

- **Official Website:** `https://mcp.so`
- **API Availability:** **No official documented public REST API** identified as of 2026-12-26.
- **Alternative Access:** Community-compiled exports exist on Hugging Face (some referencing CC-BY-4.0 metadata datasets), though provenance, completeness, and upstream authorization must be checked individually per dataset card.
- **Scraping Risk:** Automated bulk scraping risks anti-bot blocks and Terms of Service violations. Prefer upstream sources (Official MCP Registry, GitHub, npm, PyPI).

---

### 2.6 Curated GitHub Collections & Official Reference Repos — **Essential / Recommended**

| Repository / Directory | Role | Access Method | Update Cadence | Notes |
|---|---|---|---|---|
| `modelcontextprotocol/servers` | Official reference implementations (`Everything`, `Fetch`, `Filesystem`, `Git`, `Memory`, `Sequential Thinking`, `Time`) | GitHub REST / Git clone | Continuous | Small, high-value baseline for testing CVE/manifest pipelines (`CVE-2025-53109`, `CVE-2025-53110`, `CVE-2025-68143`) |
| `docker/mcp-registry` (+ Docker Hub `mcp/` namespace) | **Docker MCP Catalog** — containerized, cryptographically signed MCP servers with SBOM metadata (**MIT License**) | GitHub REST / Git clone | Continuous | Strong signal for container-packaged MCP servers; pairs well with PURL `pkg:oci/...` |
| `punkpeye/awesome-mcp-servers` | Largest community Markdown index (**MIT License**, synced with `mcpservers.org`) | GitHub REST / raw `README.md` | Daily / community PRs | Great discovery seed list, but unstructured Markdown; deduplicate GitHub URLs |
| `mcpservers.org` | Web directory backed by Awesome MCP ecosystem | Community web / API (verify terms before automation) | Continuous | Check official API terms before automating; parsing `punkpeye/awesome-mcp-servers` via GitHub API is cleaner |
| Cline / Cursor / IDE Marketplaces | Client-specific MCP server directories | Various / often proprietary | Continuous | Monitor selectively as optional seed sources if open GitHub indexes exist |

---

### 2.7 Package Registry Discovery: npm & PyPI — **Essential Secondary Discovery**

Many community MCP servers ship directly to npm or PyPI without registering in `registry.modelcontextprotocol.io`.

- **npm Search API:**
  - **Endpoint:** `https://registry.npmjs.org/-/v1/search?text=<query>&size=<1..250>&from=<offset>`
  - **Auth:** None required.
  - **Scoring Weights:** Supports `quality`, `popularity`, `maintenance` query params.
  - **Recommended Discovery Queries:** `mcp-server`, `@modelcontextprotocol`, `model-context-protocol`, `keywords:mcp`.
  - **Metadata Check:** Look for `"mcpName"` in `package.json` (used by Official MCP Registry namespace verification), `repository.url`, `bin`, and install lifecycle scripts (`preinstall`, `postinstall`).
  - **Rate Limits:** No fixed public numeric limit; npm enforces fair-use/anti-abuse throttling (`429`).
- **PyPI Discovery:**
  - **Limitation:** PyPI has **no central full-text JSON search API** comparable to npm's `/-/v1/search` in its modern API surface.
  - **Available Mechanisms:**
    - **Simple API (PEP 691 JSON):** `GET https://pypi.org/simple/` with `Accept: application/vnd.pypi.simple.v1+json` (lists package names; filter locally by patterns such as `mcp-server-`, `-mcp`, `fastmcp`, etc.—verify package metadata individually via JSON API before classifying as an MCP server to avoid false positives!).
    - **JSON API (per package):** `GET https://pypi.org/pypi/{project}/json` for classifiers, project URLs, release files, hashes, and timestamps.
    - **Public BigQuery (`bigquery-public-data.pypi`):** Useful for offline research/analytics if a user configures GCP, but **not** required for ChainPulse's zero-cloud local workflow.
    - **Official MCP Registry cross-reference:** Primary zero-cost way to discover verified PyPI MCP packages without enumerating all of PyPI.

---

## 3. Data Coverage Summary Across MCP Discovery Sources

| Data Field | Official MCP Registry | Glama API | PulseMCP API | npm Search | PyPI Simple + JSON | GitHub Awesome List | Docker MCP Registry |
|---|---|---|---|---|---|---|---|
| Repository URL | Yes (`repository.url`) | Yes (`owner`/`repo`) | Yes | Usually (`repository`) | Usually (`project_urls`) | Yes (links) | Yes |
| Package ID (npm/PyPI/OCI) | Yes (`packages[]`) | Partial / varies | Yes | Yes | Yes | Sometimes | Yes (OCI / repo) |
| Release Versions | Yes (all immutable versions) | Repo/listing metadata | Yes | Yes (latest in search; full in packument) | Yes (JSON API) | No | Yes |
| Publisher / Owner | Yes (reverse-DNS namespace verified) | Yes (GitHub owner) | Yes | Yes (`maintainers`, scope) | Yes (`author`/`maintainer`) | Repo owner | Yes (verified/signed builds) |
| Update Timestamp | Yes (`publishedAt`, `updatedAt`) | Verify exact field | Verify exact field | Yes (`date`) | Yes (`upload_time_iso_8601`) | Via Git commit history | Via Git commit history |
| Lifecycle Status (`active`/`deprecated`/`deleted`) | Yes | Verify exact field | Verify exact field | `deprecated` field per version | `yanked` flag per file | No | Via PR/removal history |
| Hosted/Remote URLs | Yes (`remotes[]`) | Varies | Yes | Rare | Rare | Sometimes | Container-focused |

---

## 4. Research Gaps & Unresolved Questions

1. **Official MCP Registry numeric rate limits & GA timeline:** Metadata licensing is verified as **CC0 1.0 Universal**; exact numeric production rate limits on `registry.modelcontextprotocol.io` and the GA timeline (exiting preview) remain undocumented/evolving and should be checked against the live `openapi.yaml` and repo notices.
2. **Smithery post-October 2026 API:** Confirm whether Arcade.dev retains any public read-only JSON endpoint on `smithery.ai` or permanently retired all programmatic access.
3. **Glama & PulseMCP free-tier limits:** Exact free-tier API key requirements, monthly caps, and whether `PulseMCP v0.1` allows unauthenticated reads were not confirmed from primary official API docs during this search pass.
4. **PyPI full-text discovery:** Without downloading the full Simple index or using BigQuery, PyPI MCP discovery depends heavily on the Official MCP Registry, GitHub Awesome lists, and `deps.dev`/GitHub repo manifests referencing `mcp` SDK packages (`mcp`, `fastmcp`). Quantify how many PyPI MCP servers are missed by that combination.
5. **Deduplication identity:** The same MCP server frequently appears in Official Registry, Glama, npm, PyPI, and Awesome lists with slightly different casing, monorepo subdirectory paths, or fork URLs. Define canonical repo normalization rules (e.g., lowercase `github.com/{owner}/{repo}` + optional subpath) in Phase 6.

---

## 5. References (Verified 2026-12-26)

- Official MCP Registry API & docs: https://registry.modelcontextprotocol.io · https://registry.modelcontextprotocol.io/openapi.yaml (verified 2026-12-26)
- Official MCP Registry repository & license transition: https://github.com/modelcontextprotocol/registry (verified 2026-12-26)
- Official MCP Reference Servers: https://github.com/modelcontextprotocol/servers (verified 2026-12-26)
- Awesome MCP Servers (community list): https://github.com/punkpeye/awesome-mcp-servers · https://mcpservers.org (verified 2026-12-26)
- Docker MCP Registry: https://github.com/docker/mcp-registry (verified 2026-12-26)
- Glama MCP Directory & API Data License: https://glama.ai · base `https://glama.ai/api/mcp/v1` (verified 2026-12-26)
- Smithery acquisition & October 31, 2026 shutdown notice: https://smithery.ai · https://www.arcade.dev (verified 2026-12-26)
- PulseMCP site & terms summary: https://pulsemcp.com · `https://api.pulsemcp.com/v0.1/servers` (verified 2026-12-26)
- MCP.so web directory: https://mcp.so (verified 2026-12-26)
- npm Registry Search API: `https://registry.npmjs.org/-/v1/search` (verified 2026-12-26)
- PyPI Simple API (PEP 691) & JSON API: https://pypi.org/simple/ · https://pypi.org/pypi/ (verified 2026-12-26)
