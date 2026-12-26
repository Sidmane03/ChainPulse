# 07 — Competitive Landscape & Differentiation Analysis

> **Verification Date:** 2026-12-26 · **Scope:** Compare existing open-source and commercial tools across MCP security, AI agent security, and software supply chain monitoring. Pricing figures are approximate published starting tiers as indexed on 2026-12-26; verify directly with vendors before purchasing decisions.

---

## 1. Landscape Overview

Security tooling around MCP and AI agents has consolidated rapidly since 2025—most notably with **Snyk's acquisition of Invariant Labs in June 2025**—and splits into four categories:

1. **Commercial SCA & Supply Chain Platforms** (Socket, Snyk, Endor Labs, Semgrep, GitHub Advanced Security)
2. **Commercial AI/MCP Security & Gateways** (Cisco AI Defense, Runlayer, HiddenLayer, Astrix, Prompt Security)
3. **Open-Source Point-in-Time MCP Scanners & Client Wrappers** (`snyk/agent-scan`, `cisco-ai-defense/mcp-scanner`, `trailofbits/mcp-context-protector`, Bifrost gateway)
4. **Open-Source SCA / SBOM / Malware Scanners** (Google `osv-scanner`, OWASP Dependency-Track, Datadog `GuardDog`)

---

## 2. Detailed Competitor Matrix

| Product / Tool | Vendor / Maintainer | Open Source & License | Pricing (Approx., 2026) | API / Integration | MCP & AI Agent Capabilities | Key Limitations |
|---|---|---|---|---|---|---|
| **Socket.dev** | Socket | Commercial SaaS (proprietary engine; CLI/integrations) | Free: \$0 (limited scans); Team: ~\$25/dev/mo; Business/Ent: ~\$50+/dev/mo or custom | REST API, CLI, Socket Firewall, GitHub/PR integration, **MCP server** for agents | Proactive supply chain threat detection (malware, typosquats, install scripts, author anomalies), reachability (Team+), AI model scanning (higher tiers) | Paid for team/reachability/API scale; not focused on local-first historical MCP registry monitoring |
| **Snyk** (+ **Invariant Labs**, acq. June 2025) | Snyk | Commercial SaaS; **`snyk/agent-scan`** (formerly `mcp-scan`) OSS under **Apache-2.0** | Free: \$0 (limited monthly tests); Team: starts ~\$25/mo (small team cap, scales per contributor); Ent: custom (OSS maintainer programs available) | REST API, CLI, IDE/CI, Snyk Labs agent tools | Full SCA/SAST/Container/IaC + reachability; `agent-scan` auto-discovers MCP servers, skills & toxic flows, checks tool poisoning/rug pulls | Commercial platform for history/governance; `agent-scan` targets local client configs rather than ecosystem-wide retrospective DuckDB tracking |
| **Endor Labs** | Endor Labs | Commercial SaaS | Sales-led / custom quote (mid-market to enterprise) | REST API, CLI, **MCP server** for AI coding assistants | Deep call-graph reachability (reduces noise significantly), dependency governance, AI-generated code risk, Scorecard/metadata risk scoring | No free self-hosted tier; closed-source; enterprise procurement required |
| **Semgrep** | Semgrep | **Community Edition** OSS; paid cloud/rulesets (Semgrep Supply Chain / Code) | Community: free; Paid: contributor-based scaling | CLI, YAML custom rules, cloud API | Fast pattern-matching SAST + Supply Chain reachability rules; great for writing custom MCP static rules | Supply-chain reachability & managed historical tracking sit in commercial tiers; not an MCP registry monitor |
| **GitHub (Dependabot / GHAS)** | GitHub | Platform-native (proprietary; Advisory DB is **CC-BY-4.0**) | Dependabot alerts free for public repos; GHAS paid for private/enterprise | REST & GraphQL APIs, SPDX SBOM export, Advisory API | Native Dependency Graph, OpenSSF `MAL-` integrated across 8 ecosystems, CodeQL, secret scanning | Per-repo default-branch focus; no cross-registry MCP server discovery, no retrospective "Monday scan vs Friday `MAL-`" local timeline, no MCP metadata drift |
| **Cisco AI Defense** | Cisco | Commercial platform; **`cisco-ai-defense/mcp-scanner`** OSS under **Apache-2.0** | Commercial: enterprise quote; `mcp-scanner`: **free OSS** | `mcp-scanner` CLI (integrates YARA + LLM analyzer + `pip-audit` + VirusTotal + PyPI sandbox + AI Defense API) | Enterprise: AI BOM, algorithmic red teaming, runtime MCP shield; OSS scanner: static/semantic MCP tool scanning + Python vuln audit | Full LLM/API engines add external dependencies/cost; point-in-time scanner rather than local historical threat-intel DB |
| **Trail of Bits `mcp-context-protector`** *(Archived Nov 2026)* | Trail of Bits | OSS (**Apache-2.0**, **read-only archived Nov 2026**) | Free | Client-side MCP wrapper/proxy | TOFU server-config pinning, tool description validation, mitigates line jumping / ANSI escapes / history theft | **No longer maintained** (archived Nov 2026); local runtime wrapper, not a dependency threat-intel or registry monitoring platform (forkable under Apache-2.0) |
| **Runlayer** | Runlayer | Commercial SaaS / Gateway | Enterprise (custom; verify directly) | Governed inline MCP proxy | PBAC access control, agent identity/token brokering, shadow-MCP discovery (*Watch*), ML threat scanning (*Guard*) | Commercial gateway requiring inline traffic routing; out of scope for passive local-first OSINT |
| **HiddenLayer / Astrix / Prompt Security** | Commercial vendors | Proprietary commercial platforms | Enterprise custom | Enterprise APIs / runtime hooks | AI model/agent posture management, third-party integration visibility (Astrix), runtime prompt-injection interception (Prompt Security) | Closed, commercial, enterprise-deployed runtime/posture tools; zero fit for solo/OSS zero-cost workflows |
| **OWASP Dependency-Track** | OWASP | OSS (**Apache-2.0**) | Free (self-hosted infra cost) | REST API, CycloneDX/SBOM ingestion, OSV/NVD/GHSA/EPSS | Mature continuous SBOM vulnerability tracking & portfolio metrics | Heavy server stack (Java/DB/frontend); not tailored to MCP registries, `server.json` drift, provenance diffs, or lightweight local DuckDB CLI |
| **Google `osv-scanner`** | Google | OSS (**Apache-2.0**) | Free | CLI, JSON/SARIF output, offline DB support | Fast, accurate lockfile matching against OSV + OpenSSF `MAL-` | Stateless point-in-time scanner; **no** persistent local history, no KEV/EPSS ranking UI, no MCP registry discovery or metadata drift |
| **Datadog `GuardDog`** | Datadog | OSS (**Apache-2.0**) | Free | CLI | Heuristic + YARA static source/metadata scanning for PyPI/npm/Go malicious packages | Package-level point-in-time heuristic scanner; **no** advisory timeline history, dashboard, or MCP registry inventory |

---

## 3. Where the Gaps Are (ChainPulse's Defensible Niche)

No single free, local-first tool combines all five of these properties:

| Capability | Typical OSS CLI (`osv-scanner`, `GuardDog`, `mcp-scanner`) | Commercial SaaS (Socket, Snyk, Endor, Cisco) | OWASP Dependency-Track | **ChainPulse v2** |
|---|---|---|---|---|
| Zero recurring cost, no login/cloud, no required LLM | Yes | No (paid/SaaS/API keys) | Requires server hosting | **Yes (local Python + DuckDB)** |
| Explainable ranking (`MAL-` > KEV > EPSS bands > CVSS) | Partial / raw lists | Yes (often opaque scores) | Partial | **Yes (`triage-v1`, deterministic)** |
| MCP registry inventory + `server.json` / provenance drift | No | Partial / enterprise | No | **Yes (Phase 6 & 10)** |
| **Retrospective exposure timeline** (bitemporal: Monday snapshot vs. Friday `MAL-`) | **No** | Enterprise only / limited | Partial (current portfolio) | **Yes (core design!)** |
| Strict epistemic separation (Confirmed Match vs. Potential Exposure vs. Unknown) | Partial | Varies | Partial | **Yes (core invariant)** |

### Strategic Positioning (Honest Assessment)
- **Do NOT try to out-build Snyk/Socket/Endor on call-graph reachability, zero-day malware sandboxing, or inline runtime MCP gateways.** Those require massive cloud infra, proprietary researcher teams, or runtime hooks that conflict with ChainPulse's zero-cost, passive, local-first constraints.
- **DO own the "Open-Source Local Supply-Chain Flight Recorder for MCP & AI Agents"** niche: transparent, reproducible, evidence-linked, bitemporal monitoring powered purely by free public feeds, deterministic rules, and DuckDB—ideal for security researchers, developers vetting MCP servers before installing them, and reproducible portfolio/academic threat intelligence!

### Smart Integration Opportunity (Zero Reinvention)
In Phase 10/12, ChainPulse can optionally **export/import CycloneDX** or consume static rule ideas inspired by Apache-2.0 tools (`GuardDog` lifecycle/typosquat heuristics, `mcp-scanner` YARA patterns)—without bundling heavy dependencies or requiring LLMs/cloud APIs.

---

## 4. Research Gaps & Unresolved Questions

1. **Exact vendor pricing & free-tier limits change frequently:** Re-verify Socket, Snyk, Semgrep, and Runlayer pricing directly if citing them in external publications.
2. **`trailofbits/mcp-context-protector` status (resolved):** Confirmed **Apache-2.0** and officially **archived read-only in November 2026**. Teams wanting TOFU pinning/wrapper logic must fork or move to active tools (`snyk/agent-scan`, `cisco-ai-defense/mcp-scanner`, or gateways).
3. **Emerging OSS MCP registries/scanners:** Re-check the landscape periodically (e.g., Bifrost gateway, OSS MCP security benchmarks) given rapid 2025–2026 consolidation.

---

## 5. References (Verified 2026-12-26)

- Socket.dev pricing & product: https://socket.dev (verified 2026-12-26)
- Snyk pricing, Invariant Labs acquisition (June 2025) & `snyk/agent-scan`: https://snyk.io · https://github.com/snyk/agent-scan · https://invariantlabs.ai (verified 2026-12-26)
- Endor Labs: https://www.endorlabs.com (verified 2026-12-26)
- Semgrep: https://semgrep.dev (verified 2026-12-26)
- Cisco AI Defense & `mcp-scanner`: https://github.com/cisco-ai-defense/mcp-scanner (verified 2026-12-26)
- Trail of Bits `mcp-context-protector`: https://blog.trailofbits.com · https://github.com/trailofbits/mcp-context-protector (verified 2026-12-26)
- OWASP Dependency-Track: https://dependencytrack.org (verified 2026-12-26)
- Google `osv-scanner`: https://github.com/google/osv-scanner (verified 2026-12-26)
- Datadog `GuardDog`: https://github.com/DataDog/guarddog (verified 2026-12-26)
- Runlayer, HiddenLayer, Astrix, Prompt Security: vendor product overviews summarized via web search (verified 2026-12-26; pricing/exact MCP feature tiers require direct vendor confirmation)
