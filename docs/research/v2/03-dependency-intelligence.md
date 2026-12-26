# 03 — Repository & Dependency Intelligence

> **Verification Date:** 2026-12-26 · **Scope:** Read-only, zero-execution methods to collect public repository metadata, commit revisions, dependency manifests, transitive graphs, SBOMs, and package provenance.

---

## 1. Strategic Recommendation

**Use a layered, zero-execution pipeline anchored on three pillars:**

1. **GitHub REST API (with optional free PAT + `ETag` conditional requests)** to retrieve repo metadata, default branch HEAD commit SHA, release/tag history, and raw manifest files (`package-lock.json`, `package.json`, `requirements.txt`, `pyproject.toml`, `uv.lock`, `poetry.lock`, `pnpm-lock.yaml`, `server.json`) — **never execute build/install scripts**.
2. **GitHub Async SBOM API** as a *fallback* when a repository lacks supported lockfiles in our local parsers (note: GitHub shifted from synchronous to async `generate-report` → `fetch-report/{sbom_uuid}` flow).
3. **`deps.dev` API v3 (`api.deps.dev/v3`, zero auth)** to enrich published npm/PyPI MCP server packages with **direct dependency requirements**, SPDX licenses, version publication dates, and advisory links. **CRITICAL December 2026 update:** On **December 14, 2026**, `deps.dev` stopped generating new pre-computed transitive dependency graphs (`GetDependencies`) for newly published versions (existing graphs remain served until **May 20, 2027**, and archived in BigQuery). Therefore, **do not rely on `deps.dev` for transitive dependency truth on new MCP releases**—use committed lockfiles and GitHub Async SBOM instead! Adopt **Package URL (`purl`, ECMA-427)** as the canonical cross-ecosystem identifier.

Defer **Libraries.io** unless a specific gap appears, because of its **CC BY-SA 4.0** share-alike data license and API-key requirement.

---

## 2. GitHub APIs (REST, GraphQL, Dependency Graph & SBOM)

### 2.1 Rate Limits & Conditional Caching

| API Surface | Unauthenticated | Authenticated (Free PAT / GitHub App) | Optimization |
|---|---|---|---|
| **REST API** | **60 req / hr / IP** | **5,000 req / hr** (up to 15,000 on select Enterprise Cloud setups) | Send `If-None-Match: <ETag>`. **`304 Not Modified` responses do NOT consume primary rate limit.** |
| **GraphQL API** | Requires auth | **5,000 points / hr** (complexity-weighted) | Ideal for batching metadata of 50–100 repos per query (stars, license, HEAD SHA, default branch, latest release, manifest presence). |
| **Search API (general)** | **10 req / min** | **30 req / min** | Use sparingly; prefer registry/awesome seeds |
| **Search Code API** | Requires auth | **10 req / min** | Use only for targeted checks |
| **Dependency Snapshots** | N/A | Dedicated `dependency_snapshots` rate-limit bucket (write/submission API; not needed for read-only monitoring) | N/A (ChainPulse is read-only). |

> **Practical Implication for ChainPulse:** Monitoring 200 MCP servers daily *without* a token hits the 60 req/hr limit quickly. Either batch slowly across hours or accept an optional user-supplied read-only fine-grained PAT (`Contents: read` / public read) to unlock 5,000 req/hr — keeping **zero-cost** operation and still degrading gracefully when unauthenticated.

### 2.2 Manifest Retrieval Without Code Execution

- Use GitHub Contents / Git Trees API (`GET /repos/{owner}/{repo}/git/trees/{sha}?recursive=1`) or `raw.githubusercontent.com` pinned to an **immutable commit SHA** (never floating `main`) so every observation traces to an exact revision.
- Store `(repo_url, commit_sha, file_path, content_sha256, collected_at)`.
- **Never** run `npm install`, `pip install`, `uv sync`, `setup.py`, or `git clone` hooks.

### 2.3 GitHub Dependency Graph & SBOM Export (Async Pattern)

GitHub exports a repository's Dependency Graph as **SPDX JSON**. Notably, GitHub transitioned toward a **two-step asynchronous workflow** (legacy synchronous `GET /repos/{owner}/{repo}/dependency-graph/sbom` has been updated/deprecated in favor of async generation for reliability on large repos):

1. **Generate report:** `GET /repos/{owner}/{repo}/dependency-graph/sbom/generate-report` → returns `202 Accepted` with `sbom_uuid`.
2. **Fetch report:** `GET /repos/{owner}/{repo}/dependency-graph/sbom/fetch-report/{sbom_uuid}`
   - `202 Processing` → still compiling; retry with backoff.
   - `302 Found` → redirects to a temporary download URL returning SPDX JSON.

- **Permissions:** Public repositories can be queried unauthenticated (subject to 60 req/hr/IP) or authenticated (`Contents: read` for fine-grained tokens). Private repos strictly require authentication and grants.
- **Caveats & Limitations:**
  - Reflects the default branch's Dependency Graph state (not arbitrary historical commit SHAs!).
  - May include unpinned manifest constraints alongside lockfile pins; inspect SPDX version fields and `purl` qualifiers carefully before classifying as a **Confirmed dependency match** vs. **Potential exposure**.
  - License data derives from package registries and ClearlyDefined; treat missing/NOASSERTION values as unknown.
  - Because `fetch-report` returns `302` to a separate download host, validate redirect targets safely (unlike `feeds.py`'s same-host redirect check!).

---

## 3. `deps.dev` API v3 (Open Source Insights — Google) — **Recommended Enrichment Only**

- **Official URL / Base:** `https://deps.dev` · `https://api.deps.dev/v3` (also gRPC: `deps_dev.v3.Insights` from `github.com/google/deps.dev`)
- **Authentication:** **None** (free public API).
- **Rate Limits:** **No strictly published hard numeric rate limit.** Under heavy load, responds with `HTTP 429 Too Many Requests` — implement exponential backoff and local DuckDB caching.
- **Supported Ecosystems (`{system}`):** `npm`, `pypi`, `maven`, `go`, `cargo`, `rubygems` (plus NuGet referenced in ecosystem updates; verify exact enum in proto/docs). Note: percent-encode scoped npm names (e.g., `@colors/colors` → `%40colors%2Fcolors`).
> [!WARNING]
> **Pre-Computed Transitive Graph Discontinuation (Verified 2026-12-26):** Starting **December 14, 2026**, `deps.dev` stopped generating new pre-computed dependency graphs and dependent info (`GetDependencies`, v3 and v3alpha) for newly published npm, Cargo, Maven, and PyPI package versions. Previously generated graphs stay accessible via the API until **May 20, 2027** (and indefinitely in the BigQuery public dataset). **Direct dependency requirements remain fully served** for all versions of all packages. Open Source Insights cited non-determinism across OS/architecture/manager contexts and recommended **lockfiles, SBOMs, and build records** as ground truth.

- **Core REST Endpoints:**
  - `GET /v3/systems/{system}/packages/{name}` (`GetPackage`) — All published versions and publication timestamps.
  - `GET /v3/systems/{system}/packages/{name}/versions/{version}` (`GetVersion`) — Concrete version metadata: **licenses** (SPDX expressions), **advisory keys** (OSV), **project links** (source repo), publication date, **direct dependency requirements**.
  - `GET /v3/systems/{system}/packages/{name}/versions/{version}:dependencies` (`GetDependencies`, **legacy / sunsetting May 20, 2027**) — Pre-computed resolved graph for **pre-December 14, 2026** versions only; indirect (transitive) nodes documented as **capped at 500** (`totalDependencies` provides the full count). Do **not** build Phase 7 transitive coverage on this endpoint for new releases!
  - `GET /v3/query` (`Query`) — Query package versions by criteria such as component name or file content hash.
- **Historical Data:** Returns metadata for **historical published package versions** (huge value for Phase 11 retrospective analysis and comparing published MCP server packages even when a GitHub repo lacks a lockfile!).
- **Data License:** Verify current `deps.dev` terms of use before bulk public redistribution; suitable for local enrichment and link-back attribution.

#### Documented `:dependencies` JSON Response Example

```json
{
  "nodes": [
    {
      "versionKey": {
        "system": "NPM",
        "name": "react",
        "version": "18.2.0"
      }
    },
    {
      "versionKey": {
        "system": "NPM",
        "name": "loose-envify",
        "version": "1.4.0"
      }
    },
    {
      "versionKey": {
        "system": "NPM",
        "name": "js-tokens",
        "version": "4.0.0"
      }
    }
  ],
  "edges": [
    {
      "fromNode": 0,
      "toNode": 1,
      "requirement": "^1.1.0"
    },
    {
      "fromNode": 1,
      "toNode": 2,
      "requirement": "^3.0.0 || ^4.0.0"
    }
  ]
}
```

- `nodes[0]` is always the root package version.
- `edges[].fromNode` / `toNode` are integer indices into `nodes[]`; `requirement` preserves the declared version constraint.
- **Why this matters for ChainPulse:** Historically, `:dependencies` resolved transitive dependencies without running `npm install`/`pip install`, but after **December 14, 2026** it covers only older pre-computed releases (and sunsets **May 20, 2027**). Use `deps.dev` going forward for **direct requirements, SPDX licenses, OSV links, and historical published metadata**—and label any legacy graph retrieved before May 2027 as *pre-computed historical snapshot*, never live ground truth!

---

## 4. Libraries.io API — **Optional / Defer**

- **Base URL:** `https://libraries.io/api/`
- **Core Endpoints:** `GET /platforms`, `GET /projects/{platform}/{project_name}`, `.../dependencies`, `.../dependents`, `.../contributors`, `GET /search?q=`, `GET /repositories/{owner}/{name}`, `GET /users/{username}`.
- **Authentication:** Optional for tiny requests, **`?api_key=YOUR_API_KEY`** (free account) for standard usage.
- **Rate Limits:** Unauthenticated requests are heavily restricted (documented ~60 req/hr/IP in summaries); **exact authenticated limit requires direct verification in Libraries.io docs**. Returns `429` when exceeded.
- **Historical Snapshots:** Periodically exported bulk datasets on Zenodo (and historically Google BigQuery).
- **Licensing (Critical Caution):** Metadata datasets are licensed under **CC BY-SA 4.0 (ShareAlike)**; platform source code historically AGPL. If ChainPulse ever redistributes enriched datasets, CC BY-SA 4.0 imposes copyleft obligations. Prefer `deps.dev` + native npm/PyPI APIs unless Libraries.io's `dependents` metric is uniquely needed.

---

## 5. Standards: Package URL (`purl`), CycloneDX, and SPDX

Formal standardization matured significantly by 2025–2026:

| Standard | Steward / Formal ID | Current Versions | Role in ChainPulse v2 |
|---|---|---|---|
| **Package URL (`purl`)** | Ecma TC54 — **ECMA-427** | `pkg:type/namespace/name@version` | **Adopt internally as canonical cross-ecosystem key** (`pkg:npm/%40modelcontextprotocol/server-filesystem@0.6.3`, `pkg:pypi/mcp-server-git@2025.9.25`, `pkg:oci/...`). Maps cleanly across OSV, `deps.dev`, GitHub SBOMs, CycloneDX, and SPDX. |
| **CycloneDX** | OWASP / Ecma — **ECMA-424** | 1.6 (baseline ECMA-424), **1.7** (mature current) | Best **export format** (JSON) for security/AppSec consumers: native `vulnerabilities`, VEX/VDR, `purl`-first, plus AI-BOM/ML-BOM extensions. Optional export in Phase 12. |
| **SPDX** | Linux Foundation — **ISO/IEC 5962** | **2.3** (widely emitted by GitHub SBOM & CI tools), **3.0 / 3.0.1** (element-graph redesign, modular profiles: Licensing, Security, AI, Dataset, Build) | Best **import format** when consuming GitHub SBOM exports (SPDX 2.3 JSON) and for legal/license compliance workflows. |

> **Design Note:** Keep ChainPulse's existing ecosystem-specific SemVer (`semver` 3.2.2) and PEP 440 (`packaging` 26.4) version matchers! Use `purl` for **identity, joins, and export**, not naive string comparison.

---

## 6. Direct Package Registry APIs (npm & PyPI)

### 6.1 npm Registry (`registry.npmjs.org`)

- **Packument / Metadata:** `GET https://registry.npmjs.org/{package}` (full history of versions, `time` publication timestamps, `maintainers`, `dist.integrity`, `scripts`, `dependencies`, `repository`, `mcpName`).
  - *Operational tip:* Full packuments for popular packages can be multiple MB. Cache with `ETag`/`If-None-Match` and prefer version-specific endpoints when possible (`/{package}/{version}`).
- **Provenance Attestations:** `GET https://registry.npmjs.org/-/npm/v1/attestations/{pkg}@{version}` — Sigstore/Fulcio/Rekor-logged **SLSA v1** provenance binding the tarball to the CI workflow & commit SHA (verifiable without executing the package; mirrors `npm audit signatures`).
- **Security Audits Endpoints:** `POST /-/npm/v1/security/audits` (legacy full tree) and `/-/npm/v1/security/advisories/bulk` (modern npm v7+). **Not needed** for ChainPulse core because ChainPulse already matches locally against full offline OSV archives (zero leakage of user lockfiles!).
- **Rate Limits:** No fixed published numeric cap; fair-use anti-abuse throttling returns `429`.

### 6.2 PyPI (`pypi.org` / Warehouse)

- **JSON API:** `GET https://pypi.org/pypi/{project}/json` (or `/{project}/{version}/json`) — release metadata, `requires_dist`, `project_urls`, `yanked`, SHA-256 `digests`, `upload_time_iso_8601`.
- **Simple API (PEP 691 JSON):** `GET https://pypi.org/simple/{project}/` with header `Accept: application/vnd.pypi.simple.v1+json` — lightweight file list, hashes, `requires-python`, `yanked`, and provenance links.
- **Digital Attestations (PEP 740):** `GET https://pypi.org/integrity/{project}/{version}/{filename}/provenance` — returns in-toto/SLSA v1 and PyPI Publish attestations signed via Sigstore and logged in Rekor (e.g., Trusted Publishers via GitHub Actions/GitLab CI).
- **Rate Limits & Acceptable Use:** Dynamic rate limiting enforced by Warehouse/Fastly (exact numeric ceiling undocumented publicly); respect PyPI Acceptable Use Policy and use conditional requests / caching.
- **Analytics:** `bigquery-public-data.pypi` exists for bulk ecosystem analytics (outside zero-cloud local MVP scope).

---

## 7. Comparison of Dependency Visibility Across Methods

| Method | Direct Deps | Transitive Deps | Exact Versions | Historical Revisions | Auth Needed | Code Execution |
|---|---|---|---|---|---|---|
| Raw `package-lock.json` v3 (already supported) | Yes | Yes | Yes (pinned) | Yes (via Git commit SHA) | Optional (PAT recommended for scale) | **No** |
| Raw `requirements.txt` exact pins (already supported) | Listed only | Only if compiled/pinned | Yes (`==`) | Yes (via Git commit SHA) | Optional | **No** |
| **Recommended additions:** `pnpm-lock.yaml`, `yarn.lock`, `uv.lock`, `poetry.lock` | Yes | Yes | Yes (pinned) | Yes (via Git commit SHA) | Optional | **No** |
| Raw `package.json` / `pyproject.toml` (ranges) | Yes | No | **No** (ranges only → Potential exposure!) | Yes (via Git commit SHA) | Optional | **No** |
| GitHub Async SBOM API (SPDX 2.3) | Yes | Ecosystem-dependent | Often yes (verify lockfile vs manifest) | **No** (default branch only) | Optional (public); required (private) | **No** |
| `deps.dev` v3 (`GetVersion` / legacy `:dependencies`) | Yes (ongoing) | **Pre-Dec 14, 2026 only** (API sunset **May 20, 2027**; indirect cap 500) | Direct requirements ongoing; legacy graphs only | Historical **package versions** (not repo commits) | **None** | **No** |

---

## 8. Research Gaps & Unresolved Questions

1. **`deps.dev` transition follow-up:** Verified! New pre-computed graphs stopped **Dec 14, 2026**, existing graphs sunset **May 20, 2027** (indirect cap 500; retained in BigQuery), direct deps continue. Confirm exact BigQuery schema/cost if ChainPulse ever offers optional offline historical queries.
2. **Exact `npm` attestation JSON schema & `PyPI` PEP 740 verification library:** Confirm exact response envelopes for `/-/npm/v1/attestations/{pkg}@{version}` and whether pure-Python verification without heavy crypto dependencies (or presence-only metadata checks first) is appropriate for ChainPulse's lean dependency budget.
3. **GitHub secondary rate limits:** Primary limits verified (REST 60/hr unauth, 5,000/hr auth; GraphQL 5,000 pts/hr; Search 10/min unauth, 30/min auth, code search 10/min auth-only); secondary abuse limits during parallel fetches are dynamic—use conservative sequential concurrency and `Retry-After` handling.
4. **Lockfile prevalence among MCP servers:** Measure empirically in Phase 6 how many Official MCP Registry repositories commit `package-lock.json` vs `pnpm-lock.yaml` vs `uv.lock` vs range-only manifests.

---

## 9. References (Verified 2026-12-26)

- GitHub REST API rate limits & conditional requests: https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api (verified 2026-12-26)
- GitHub Dependency Graph & async SBOM endpoints (`/dependency-graph/sbom/generate-report`, `/fetch-report/{sbom_uuid}`): https://docs.github.com/en/rest/dependency-graph/sboms (verified 2026-12-26)
- `deps.dev` API v3 & source: https://docs.deps.dev/api/v3/ · https://github.com/google/deps.dev (verified 2026-12-26)
- Libraries.io API & CC BY-SA 4.0 data license: https://libraries.io/api (verified 2026-12-26)
- Package URL (`purl`, ECMA-427): https://github.com/package-url/purl-spec · https://ecma-international.org (verified 2026-12-26)
- CycloneDX (ECMA-424, v1.6/1.7): https://cyclonedx.org (verified 2026-12-26)
- SPDX (ISO/IEC 5962, v2.3/3.0): https://spdx.dev (verified 2026-12-26)
- npm provenance & audit endpoints: https://docs.npmjs.com/generating-provenance-statements (verified 2026-12-26)
- PyPI JSON API, PEP 691 Simple API & PEP 740 attestations: https://peps.python.org/pep-0691/ · https://peps.python.org/pep-0740/ · `https://pypi.org/integrity/{project}/{version}/{filename}/provenance` (verified 2026-12-26)
