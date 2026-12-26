# ChainPulse Version 2 — Ecosystem & Threat Intelligence Research Pack

> **Direction:** ChainPulse — Continuous Software Supply Chain Threat Intelligence and Dependency Risk Monitoring for MCP Servers and AI Agents.
>
> **Verification Date:** 2026-12-26 (passive, read-only documentation research; no active probing of live third-party MCP servers or unauthorized scraping).
>
> **Baseline:** Extends the verified ChainPulse v1.0 local MVP (`chainpulse/` — Python 3.12, HTTPX 0.29.0, DuckDB 2.0.1, `semver` 3.2.2, `cvss` 3.6, `packaging` 26.4, stdlib HTTP dashboard).

---

## Executive Summary

ChainPulse v1.0 already implements the deterministic core intelligence engine: independent OSV catalog imports (`npm`, `PyPI`) with transitive alias grouping and OpenSSF `MAL-` detection, CISA KEV and FIRST EPSS enrichment, CVSS versioned scoring (`triage-v1`), per-ecosystem coverage accounting, and immutable scan history in DuckDB.

Connecting that engine to the public Model Context Protocol (MCP) and AI agent ecosystem requires **zero recurring infrastructure spend** and **minimal authentication**, provided we build on the right canonical sources and avoid fragile intermediaries.

### Key Findings (Verified 2026-12-26)

1. **Anchor MCP discovery on the Official MCP Registry (`registry.modelcontextprotocol.io`), not Smithery.** The Official MCP Registry offers a public, unauthenticated REST API (`v0.1`) with OpenAPI specification, cursor pagination, `updated_since` incremental sync, immutable version records, and direct mappings from reverse-DNS server IDs to source repositories and npm/PyPI/OCI package identifiers. By contrast, **Smithery was acquired by Arcade.dev in August 2026 and shut down its hosted proxy, accounts, API keys, CLI/SDKs, and `run.tools` / `server.smithery.ai` endpoints on October 31, 2026**; do not make it an essential dependency.
2. **Treat package registries and Docker MCP Catalog as critical secondary discovery layers.** `npm` (`/-/v1/search`), `PyPI` (Simple/JSON APIs), `modelcontextprotocol/servers`, `docker/mcp-registry`, and curated lists (`punkpeye/awesome-mcp-servers`, `mcpservers.org`) catch servers absent from the Official Registry. **Glama** (`glama.ai/api/mcp/v1`) provides a structured API (100 req/s/IP) with strict visible-attribution licensing, while **PulseMCP** requires careful review of API-key/ToS constraints and **MCP.so** lacks a documented official public REST API.
3. **Prioritize MCP servers before AI agents.** AI agent ecosystems span five distinct artifact classes (frameworks, individual agents, tools/plugins, hosted services, and MCP servers) with no unified registry equivalent to `registry.modelcontextprotocol.io`. GitHub collections, Hugging Face Hub API (`/api/models`, `/api/spaces`), and ecosystem package dependencies on frameworks (`langgraph`, `crewai`, `autogen`, `google-adk`, `openai-agents`, `pydantic-ai`, `smolagents`, `mastra`, `llama-index`) offer the cleanest discovery path once MCP ingestion works.
4. **Combine GitHub REST/raw manifests with local lockfiles, GitHub Async SBOM, and `deps.dev` v3 metadata — NOT `deps.dev` transitive graphs for new releases.** GitHub supports unauthenticated reads (60 req/hr/IP; Search 10 req/min), authenticated PAT reads (5,000 req/hr; Search 30 req/min; code search 10 req/min), zero-cost `ETag`/`If-None-Match` (`304 Not Modified`) polling, and an **asynchronous SPDX SBOM API** (`generate-report` → `fetch-report/{sbom_uuid}`). **Critical December 2026 update:** Starting **December 14, 2026**, `deps.dev` stopped generating new pre-computed transitive dependency graphs (`GetDependencies`); existing graphs remain available until **May 20, 2027** (and in BigQuery). `deps.dev` still serves direct dependency requirements, SPDX licenses, advisories, and version metadata with zero auth. Real-world MCP repositories commonly use `pnpm-lock.yaml`, `yarn.lock`, `uv.lock`, `poetry.lock`, or unpinned `pyproject.toml`/`package.json`—making additional local lockfile parsers essential for transitive truth!
5. **Avoid redundant vulnerability importers; add provenance and malware gaps selectively.** OSV already aggregates GHSA (including OpenSSF `MAL-` reports). Before adding NVD API 2.0 (5 req/30s unauth; 50 req/30s with free key) or `CVEProject/cvelistV5` (midnight full + hourly delta ZIPs), measure actual coverage gaps against OSV. High-signal additions beyond v1.0 are **package provenance/integrity signals** (**OpenSSF Scorecard API**, **npm Sigstore attestations**, **PyPI PEP 740 integrity API**) and **lifecycle/script metadata** (e.g., `preinstall`/`postinstall`, `binding.gyp`).
6. **Draw a sharp credibility line between static public evidence and runtime visibility.** Static monitoring can identify known vulnerable/malicious dependencies (confirmed matches on lockfiles vs. potential exposure on ranges), `server.json` edits, repository commit diffs, declared permission/config changes, and provenance regressions. It **cannot** observe dynamic `tools/list` poisoning emitted at runtime by a remote server, live network exfiltration, or whether a dependency actually executed on a user's machine.
7. **Clear differentiation exists in the market.** Following Snyk's June 2025 acquisition of Invariant Labs (`snyk/agent-scan`) and Trail of Bits' **November 2026 archival** of `mcp-context-protector`, enterprise platforms (Snyk, Socket, Endor Labs, Semgrep, Cisco AI Defense, Runlayer, HiddenLayer, Astrix, Prompt Security) focus on IDE/CI gates, runtime gateways, or commercial SaaS dashboards. Open-source CLI tools (`osv-scanner`, `cisco-ai-defense/mcp-scanner`, `GuardDog`, OWASP Dependency-Track) cover point-in-time scanning or server-hosted SBOM tracking. A **free, local-first, DuckDB-backed historical exposure platform** tracking MCP server dependency snapshots against *retrospective* advisory timelines fills a distinct, defensible gap.

---

## Document Index

| Document | Focus |
|---|---|
| [01-mcp-registries.md](01-mcp-registries.md) | Official MCP Registry, Smithery (2026 transition), Glama, PulseMCP, MCP.so, Docker MCP Catalog, GitHub lists, npm & PyPI MCP discovery, sample `server.json` & `ServerResponse` |
| [02-ai-agent-ecosystem.md](02-ai-agent-ecosystem.md) | AI agent artifact taxonomy, GitHub collections, Hugging Face Hub API, LangChain/LangGraph, CrewAI, AutoGen/MS Agent Framework, Google ADK, OpenAI Agents SDK, PydanticAI, smolagents, Mastra, LlamaIndex |
| [03-dependency-intelligence.md](03-dependency-intelligence.md) | GitHub REST/GraphQL/Dependency Graph/async SBOM, `deps.dev` v3, Libraries.io, PURL (ECMA-427), CycloneDX 1.6/1.7 (ECMA-424), SPDX 2.3/3.0 (ISO/IEC 5962), npm & PyPI Registry/PEP 691/PEP 740 APIs |
| [04-threat-intelligence-sources.md](04-threat-intelligence-sources.md) | OSV, OpenSSF Malicious Packages, GHSA REST/GraphQL, CISA KEV, FIRST EPSS, NVD API 2.0, `CVEProject/cvelistV5`, Datadog GuardDog/dataset, Backstabber's Knife Collection, OpenSSF Scorecard, Sigstore/Rekor/SLSA provenance, deduplication |
| [05-mcp-security-research.md](05-mcp-security-research.md) | 11 threat categories mapped to OWASP MCP Top 10 (`MCP01`–`MCP10`), documented 2025–2026 incidents & CVEs (`CVE-2025-6514`, `CVE-2025-49596`, `CVE-2025-53109/53110`, `CVE-2025-68143`, `CVE-2025-53967`, `postmark-mcp`, `Shai-Hulud`), static vs. runtime visibility |
| [06-historical-monitoring.md](06-historical-monitoring.md) | Revision-based monitoring, commit/release history, advisory publication timelines, retrospective exposure analysis, tool metadata drift, evidence preservation, Confirmed Match vs. Potential Exposure vs. Confirmed Compromise |
| [07-competitor-analysis.md](07-competitor-analysis.md) | Socket, Snyk (+ Invariant Labs / `agent-scan`), Endor Labs, Semgrep, GitHub, Cisco AI Defense `mcp-scanner`, Trail of Bits `mcp-context-protector`, Runlayer, HiddenLayer, Astrix, Prompt Security, Dependency-Track, `osv-scanner`, GuardDog |
| [08-api-comparison.md](08-api-comparison.md) | Master 12-field **Data Source Integration Matrix**, authentication & rate-limit summary, licensing/redistribution constraints, sample API response reference |
| [09-recommended-architecture.md](09-recommended-architecture.md) | Concrete v2 architecture extending existing ChainPulse modules & DuckDB stores, proposed ER diagram & schemas, refined Phases 6–12 roadmap, risks, research gaps & open questions |
| [10-empirical-probe-2026-12-26.md](10-empirical-probe-2026-12-26.md) | **Live read-only measurements (2026-12-26):** Official MCP Registry sample (76% remote-only, `mcpb`, no `ETag`), GitHub root manifest/lockfile prevalence (59% non-root, `301` redirect), Scorecard `0/20`, OSV vs. GHSA malware alias gap (`100/100` PyPI pkgs already in `MAL-`!), `deps.dev` post-Dec-14 `404` confirmation, npm/PEP 740 provenance spot-checks |

---

## Deliverable Traceability Matrix

| # | Required Deliverable | Where Covered |
|---|---|---|
| 1 | Executive summary | `README.md` (this file), `09-recommended-architecture.md` |
| 2 | Comprehensive data source inventory | `01`, `02`, `03`, `04`, consolidated in `08-api-comparison.md` |
| 3 | API comparison matrix (12-field format) | `08-api-comparison.md` |
| 4 | Official documentation & endpoint references | `01`, `02`, `03`, `04`, `08-api-comparison.md` |
| 5 | Example publicly documented API response structures | `01`, `03`, `04`, `08-api-comparison.md` |
| 6 | Authentication & rate-limit requirements | `01`–`04`, consolidated in `08-api-comparison.md` |
| 7 | Licensing & permitted usage | `01`–`04`, consolidated in `08-api-comparison.md` |
| 8 | Recommended data collection architecture | `09-recommended-architecture.md` |
| 9 | Proposed database entities & relationships | `09-recommended-architecture.md` |
| 10 | Threat classification taxonomy | `05-mcp-security-research.md` |
| 11 | Existing competitor analysis | `07-competitor-analysis.md` |
| 12 | Recommended implementation phases | `09-recommended-architecture.md` |
| 13 | Research gaps & unresolved questions | Per-document sections + consolidated register in `09-recommended-architecture.md` |
| 14 | References with direct URLs & verification dates | End of every document (`01`–`09`), verified `2026-12-26` |

---

## Methodology & Evidence Standards

- **Fact vs. Assumption Separation:** Every claim sourced from official documentation or primary repositories carries a verification date (`2026-12-26`). Undocumented limits, post-transition statuses, or unverified terms are explicitly marked **Undocumented / Requires direct verification** rather than estimated.
- **No Active Probing:** Research was conducted exclusively through public documentation and secondary indexed references. No live third-party MCP servers were invoked or probed.
- **Existing Repo Integrity:** Saving these research documents under `docs/research/v2/` does not modify `chainpulse/` or `.planning/` artifacts. When ready to start v2 implementation, initiate milestone planning via `/gsd-new-milestone` in accordance with `AGENTS.md`.
