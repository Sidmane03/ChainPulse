# 08 — Master Data Source Integration Matrix & API Comparison

> **Verification Date:** 2026-12-26 · **Purpose:** Implementation-ready reference comparing every candidate registry, repository, package, advisory, malware, and provenance source using the exact 12-field integration matrix format.
>
> **Notation:** Items not confirmed in public documentation are explicitly labeled **`Undocumented / Verify directly`** — no limits, licenses, or endpoints have been invented.

---

## 1. Master 12-Field Data Source Integration Matrix

### A. Discovery Sources (MCP Servers & AI Agents)

| Source name | Official URL | API documentation | API availability | Authentication | Free tier | Available data | Historical data | Update frequency | License | Sample response | Integration priority |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Official MCP Registry** | `https://registry.modelcontextprotocol.io` | `https://registry.modelcontextprotocol.io/openapi.yaml` | **Public** (REST `v0.1`, public preview) | **None** (read-only) | Free public access; exact numeric rate limit **Undocumented** (evolving rate limiting + AI spam detection; backoff advised) | Reverse-DNS ID, `title`, `description`, `version`, `repository.url`, `packages[]` (`npm`/`pypi`/`oci`), `remotes[]`, `_meta` (`status`, `publishedAt`, `updatedAt`, `isLatest`) | **Yes** (immutable per-version records + `/versions` + `updated_since` RFC 3339 sync) | Continuous (real-time on publish) | **Metadata/Registry Data: CC0 1.0 Universal**; code transitioning MIT → **Apache-2.0**; docs **CC-BY-4.0** | See [§2.1](#21-official-mcp-registry-get-v01servers) | **Essential (Phase 6)** |
| **Smithery** | `https://smithery.ai` | Legacy `api.smithery.ai` (proxy/API keys **sunset Oct 31, 2026**) | **Unavailable / Deprecated** (post-Arcade.dev acquisition, non-proxied directory only) | Previously Bearer token (accounts/keys shut down Oct 31, 2026) | Hobby tier discontinued (previously ~50k RPCs/mo managed routing) | Public web links to vendor MCP URLs | No documented API retention | Periodic web updates | Proprietary (Arcade.dev); individual server repo licenses vary | Legacy only — omitted | **Avoid / Do Not Depend On** |
| **Glama MCP Directory** | `https://glama.ai` | `https://glama.ai/api/mcp/v1` (official docs linked from site) | **Public (key-gated)** | **API key** (`Authorization: Bearer`) | **100 req/s per IP** (`RateLimit-*` headers); account/plan eligibility **Verify directly** | Indexed MCP server repos (`owner`/`repo`), filtering attributes (`/v1/attributes`), cursor pagination (`after`/`endCursor`, ≤100/page) | Current catalog snapshot; historical retention **Undocumented** | Continuous | **API Data License (NOT public domain):** requires prominent visible credit, direct link to `https://glama.ai` (no `nofollow`/`sponsored`/`ugc`), and per-server link back to Glama | Cursor list `{servers, pageInfo: {endCursor, hasNextPage}}` (verify exact fields via live docs) | **Optional (Phase 6)** |
| **PulseMCP** | `https://pulsemcp.com` | `https://api.pulsemcp.com/v0.1/servers` (verify current public portal) | **Restricted / Key-gated** (verify unauth status on `v0.1`) | `X-API-Key` (and `X-Tenant-ID` on partner tiers; verify free tier) | Numeric limits **Undocumented / Verify directly** | Server metadata, repo links, npm/pip names, stars, download counts, transports | **Undocumented** | Continuous | API Commons ToS (`v0.1.0`, Mar 2025, CA law); **no scraping** outside intended API/MCP tools | Verify live JSON schema before coding | **Optional (after verifying terms)** |
| **MCP.so** | `https://mcp.so` | **None documented** | **Unavailable** (no official public REST API found) | N/A | N/A | Web directory (configs, descriptions, repo links) | N/A | Continuous | Website terms (no bulk scraping); third-party HF exports carry separate dataset licenses | N/A | **Skip (use upstream sources)** |
| **Docker MCP Registry** | `https://github.com/docker/mcp-registry` | GitHub repo files (via GitHub REST / Git) | **Public** (GitHub) | Optional GitHub PAT | GitHub limits apply | Containerized MCP definitions, OCI refs, SBOM/signed build ecosystem context | **Yes** (full Git history) | Continuous PRs | **MIT License** | YAML/JSON repo definitions (Git-backed) | **Recommended (Phase 6)** |
| **`modelcontextprotocol/servers`** | `https://github.com/modelcontextprotocol/servers` | GitHub REST / Git | **Public** | Optional GitHub PAT | GitHub limits apply | Official reference MCP servers (`filesystem`, `git`, `fetch`, `memory`, etc.) | **Yes** (full Git history) | Continuous | Check repo `LICENSE` (transitioning/MIT/Apache-2.0 — verify) | Git repo manifests | **Essential Seed (Phase 6)** |
| **Awesome Lists (`awesome-mcp-servers`, `awesome-ai-agents`)** | `https://github.com/punkpeye/awesome-mcp-servers` · `https://github.com/e2b-dev/awesome-ai-agents` | GitHub REST / raw Markdown | **Public** | Optional GitHub PAT | GitHub limits apply | Unstructured Markdown links to repos categorized by domain | **Yes** (Git commit history) | Daily / PRs | `awesome-mcp-servers`: **MIT License** (verify `awesome-ai-agents` separately) | Markdown list entries | **Recommended Seed (Phase 6 & 9)** |
| **Hugging Face Hub API** | `https://huggingface.co` | `https://huggingface.co/.well-known/openapi.json` | **Public** (REST) | Optional (`Bearer hf_...` for higher limits) | Fixed 5-min window; ~**1,000 req/5 min** authenticated free tier (unauth lower; **Verify exact**) | Models & Spaces metadata (`/api/models`, `/api/spaces`), SDK, tags, downloads, YAML frontmatter license | Current metadata + repo Git revisions | Continuous | Per-repo license declared in YAML frontmatter (MIT, Apache-2.0, CC-BY-NC, OpenRAIL, etc.) | See OpenAPI spec | **Recommended (Phase 9)** |

---

### B. Repository, Dependency & Package Intelligence Sources

| Source name | Official URL | API documentation | API availability | Authentication | Free tier | Available data | Historical data | Update frequency | License | Sample response | Integration priority |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **GitHub REST API** | `https://api.github.com` | `https://docs.github.com/en/rest` | **Public** | Optional PAT (recommended; `Contents: read` for fine-grained) | **60 req/hr/IP** unauth; **5,000 req/hr** auth; Search **10/min** unauth / **30/min** auth / code **10/min** auth-only; **`304` costs 0 quota** | Repo metadata, HEAD SHA, trees, tags/releases, raw manifests pinned to SHA | **Yes** (commit SHAs, tags, releases; force-pushes may break SHAs) | Real-time | GitHub API Terms (no HTML scraping; honor repo licenses) | Standard REST JSON | **Essential (Phase 7)** |
| **GitHub GraphQL API** | `https://api.github.com/graphql` | `https://docs.github.com/en/graphql` | **Public (auth required)** | **PAT / GitHub App** | **5,000 points/hr** (complexity-weighted) | Batched repo metadata across 50–100 repos per query | **Yes** (tags/releases/commit history) | Real-time | GitHub API Terms | Nested JSON graph | **Recommended (Phase 7 scale)** |
| **GitHub Async SBOM API** | `https://api.github.com` | `https://docs.github.com/en/rest/dependency-graph/sboms` | **Public** (for public repos) | Optional (public); PAT required (private) | Counts against REST limits | **SPDX 2.3 JSON** Dependency Graph (`generate-report` → `fetch-report/{sbom_uuid}`) | **No** (default branch only) | Continuous on push | GitHub API Terms + per-package licenses | SPDX 2.3 JSON (via `302` download URL) | **Recommended Fallback (Phase 7)** |
| **`deps.dev` API v3** | `https://deps.dev` | `https://docs.deps.dev/api/v3/` | **Public** (REST + gRPC) | **None** | Free; **no published hard numeric cap** (`429` backoff advised) | Package versions, SPDX licenses, OSV advisories, project links, **direct dependency requirements**; ⚠️ **new pre-computed transitive graphs stopped Dec 14, 2026** (existing sunset **May 20, 2027**, indirect cap 500) | **Yes** (version metadata ongoing; legacy graphs kept in BigQuery) | Continuous | Google Terms / Privacy (verify bulk redistribution notice) | See [§2.2](#22-depsdev-v3-getdependencies) | **Recommended Enrichment Only (not transitive ground truth)** |
| **Libraries.io API** | `https://libraries.io` | `https://libraries.io/api` | **Public** | Optional tiny usage; **`?api_key=`** recommended | Unauth heavily limited (~60/hr/IP); authenticated cap **Verify directly** | Multi-platform projects, deps, **dependents**, contributors, repos | Periodic bulk exports on Zenodo (BigQuery historical) | Periodic | **CC BY-SA 4.0** (ShareAlike!) for data; code historically AGPL | REST JSON | **Optional / Defer** |
| **npm Registry API** | `https://registry.npmjs.org` | `https://docs.npmjs.com` | **Public** | **None** (read-only) | Fair-use / anti-abuse throttling (`429`); exact cap **Undocumented** | `/-/v1/search`, full packuments, `time`, `maintainers`, `scripts`, `mcpName`, **`/-/npm/v1/attestations/{pkg}@{ver}`** | **Yes** (all published versions + timestamps) | Real-time | npm Registry Terms (respect acceptable use) | Packument & attestation JSON | **Essential (Phase 6, 7, 10)** |
| **PyPI JSON / PEP 691 / PEP 740 APIs** | `https://pypi.org` | `https://peps.python.org/pep-0691/` · `https://peps.python.org/pep-0740/` | **Public** | **None** (read-only) | Warehouse/Fastly dynamic throttling; exact cap **Undocumented** | `/pypi/{pkg}/json`, Simple JSON, SHA-256 digests, `yanked`, **`/integrity/{proj}/{ver}/{file}/provenance`** | **Yes** (release history + upload timestamps) | Real-time | PyPI AUP; per-package licenses | JSON / in-toto SLSA statement | **Essential (Phase 6, 7, 10)** |

---

### C. Threat, Malware & Provenance Intelligence Sources

| Source name | Official URL | API documentation | API availability | Authentication | Free tier | Available data | Historical data | Update frequency | License | Sample response | Integration priority |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **OSV Bulk Exports (`npm`, `PyPI`)** *(already in v1.0)* | `https://osv.dev` | `https://google.github.io/osv.dev/data/` | **Public** (GCS ZIP + REST API) | **None** | Free bulk download (`ETag` conditional requests) | Vulnerabilities + OpenSSF `MAL-` + GHSA + PyPA in OSV JSON schema (`published`, `modified`, `withdrawn`, `aliases`, `ranges`) | Current snapshot; ChainPulse retains historical scans | ~**15 min** sync target | Aggregator: **per-upstream-source license** (preserve record URLs & attribution) | OSV JSON (`chainpulse/data/npm.json`) | **Essential (Active v1.0)** |
| **OpenSSF Malicious Packages** *(via OSV in v1.0)* | `https://github.com/ossf/malicious-packages` | Repo README & OSV schema | **Public** (GitHub + OSV) | **None** | Free | `MAL-YYYY-*` reports across 8 ecosystems (`malicious-packages-origins`) | **Yes** (Git history) | Continuous | Repo `LICENSE`: **Apache-2.0** (preserve upstream origin notices) | OSV `MAL-` JSON | **Essential (Active v1.0)** |
| **CISA KEV** *(already in v1.0)* | `https://github.com/cisagov/kev-data` | Repo / CISA KEV catalog | **Public** | **None** | Free bulk JSON | Actively exploited CVEs, `dateReleased`, vendor/product, required action | **Yes** (Git mirror history) | Irregular (as added) | **U.S. Public Domain** (17 U.S.C. § 105) | JSON `{count, dateReleased, vulnerabilities[]}` | **Essential (Active v1.0)** |
| **FIRST EPSS** *(already in v1.0)* | `https://www.first.org/epss/` | `https://www.first.org/epss/data.html` | **Public** (daily CSV.gz + API) | **None** | Free daily CSV.gz | `cve`, `epss` (30-day probability), `percentile`, `score_date`, `model_version` | Historical archive available via FIRST | **Daily** | Free public use without restrictions blocking dashboards/scanners | `#score_date:...` + CSV | **Essential (Active v1.0)** |
| **GitHub Advisory Database API** | `https://github.com/advisories` | `https://docs.github.com/en/rest/security-advisories/global-advisories` | **Public** (REST + GraphQL) | Optional PAT | **60 req/hr/IP** unauth; **5,000 req/hr** auth | `reviewed`, `unreviewed`, and `malware` advisories (`type=` must be explicit!) | **Yes** (GitHub repo history) | Continuous | **CC-BY-4.0** (attribution required) | See [§2.3](#23-github-advisory-database-get-advisories) | **Optional Gap-Check (Phase 8)** |
| **CVE List V5 (`cvelistV5`)** | `https://github.com/CVEProject/cvelistV5` | Repo README (CVE 5.1/5.1.1 schema) | **Public** (GitHub + ZIP deltas) | **None** (for public ZIP/git) | Free bulk/delta ZIPs + `deltaLog.json` | Raw CVE 5.1 JSON (CVSS v4.0, product IDs incl. `purl`) | **Yes** (full midnight baseline + 30-day rolling deltas + Git) | ~**7 min** upstream; hourly delta ZIPs | CVE Terms (check repo license/terms before redistribution) | CVE 5.1 JSON | **Optional Lag-Check (Phase 8)** |
| **NVD API 2.0** | `https://nvd.nist.gov` | `https://nvd.nist.gov/developers/vulnerabilities` | **Public** | Optional free `apiKey` header | **5 req/30s** unauth; **50 req/30s** with key | CVEs, CPE matches, CVSS vectors, timestamps | **Yes** (full history) | Continuous | **U.S. Public Domain** | NVD 2.0 JSON | **Defer (use OSV / `cvelistV5`)** |
| **OpenSSF Scorecard API** | `https://api.securityscorecards.dev` | `https://github.com/ossf/scorecard` | **Public** (REST) | **None** | Free public REST (no published hard cap; backoff on throttling) | 0–10 posture score & checks (`Signed-Releases`, `Branch-Protection`, `Code-Review`, `Binary-Artifacts`, etc.) | Historical BigQuery / periodic snapshots | Periodic (~weekly/continuous on tracked repos) | **Apache-2.0** (verify API data terms) | JSON `{date, repo, score, checks[]}` | **Recommended (Phase 8 / 10)** |
| **Sigstore Rekor** | `https://rekor.sigstore.dev` | `https://docs.sigstore.dev` | **Public** | **None** (read) | Free public transparency log | Immutable signed entries backing npm/PyPI SLSA provenance | **Yes** (append-only log) | Real-time | Open infrastructure | Signed Rekor bundle / UUID | **Optional Deep-Verify (Phase 10)** |
| **Datadog Malicious Dataset** | `https://github.com/Datadog/malicious-software-packages-dataset` | Repo README | **Public** (GitHub research dataset) | None | Free | Confirmed malicious package metadata/archives (**password-protected `infected`**) | **Yes** | Periodic | **Apache-2.0** (citation requested; individual samples may retain original licenses) | Metadata + zip archives (**do not execute!**) | **Research Only (Not Live Feed)** |

---

## 2. Quick-Reference Documented Sample Responses

### 2.1 Official MCP Registry (`GET /v0.1/servers`)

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
        "transport": { "type": "stdio" }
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

### 2.2 `deps.dev` v3 (`GET /v3/systems/npm/packages/react/versions/18.2.0:dependencies`)

```json
{
  "nodes": [
    { "versionKey": { "system": "NPM", "name": "react", "version": "18.2.0" } },
    { "versionKey": { "system": "NPM", "name": "loose-envify", "version": "1.4.0" } },
    { "versionKey": { "system": "NPM", "name": "js-tokens", "version": "4.0.0" } }
  ],
  "edges": [
    { "fromNode": 0, "toNode": 1, "requirement": "^1.1.0" },
    { "fromNode": 1, "toNode": 2, "requirement": "^3.0.0 || ^4.0.0" }
  ]
}
```

### 2.3 GitHub Advisory Database (`GET /advisories?ecosystem=npm&type=malware`)

```http
GET https://api.github.com/advisories?ecosystem=npm&type=malware
Accept: application/vnd.github+json
```

*(Note: omitting `type=` returns only `reviewed` advisories and silently drops `unreviewed` and `malware`! Exact payload schema fields are documented in the GitHub REST Global Advisories reference.)*

---

## 3. Licensing & Attribution Compliance Checklist

| Risk Tier | Sources | Required Action in ChainPulse |
|---|---|---|
| **Low (Public Domain / Permissive)** | CISA KEV, NVD, FIRST EPSS, OpenSSF Scorecard (code Apache-2.0) | Retain source URL & retrieval timestamp |
| **Attribution Required (`CC-BY-4.0` / Per-Origin)** | OSV exports, GHSA, OpenSSF `malicious-packages` origins | Preserve individual advisory ID, URL, license notice & `malicious-packages-origins` in JSON and UI |
| **Special Display Attribution (Link-back)** | **Glama API** | Display prominent visible credit + non-`nofollow` link to `https://glama.ai` + per-server Glama listing link on every screen showing Glama data |
| **ShareAlike / Copyleft Caution (`CC BY-SA 4.0`)** | **Libraries.io** | Avoid bundling/redistributing derived datasets unless accepting ShareAlike obligations |
| **Anti-Scraping / Terms Caution** | **PulseMCP**, **MCP.so**, **GitHub HTML** | Use documented APIs only; never scrape HTML pages |

---

## 4. References (Verified 2026-12-26)

All primary documentation links are cataloged individually in [01-mcp-registries.md](01-mcp-registries.md), [02-ai-agent-ecosystem.md](02-ai-agent-ecosystem.md), [03-dependency-intelligence.md](03-dependency-intelligence.md), and [04-threat-intelligence-sources.md](04-threat-intelligence-sources.md) (all verified 2026-12-26).
