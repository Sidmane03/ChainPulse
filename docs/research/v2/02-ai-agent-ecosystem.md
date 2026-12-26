# 02 — AI Agent Ecosystem & Discovery

> **Verification Date:** 2026-12-26 · **Scope:** Public, open-source AI agent discovery, ecosystem classification, and framework/tool mapping for ChainPulse Phase 9 (after MCP server monitoring stabilizes).

---

## 1. Strategic Recommendation

**Do not start with AI agents.** Unlike MCP servers—which have a canonical registry (`registry.modelcontextprotocol.io`), a structured manifest (`server.json`), and clean repository/package mappings—the AI agent ecosystem is fragmented across frameworks, templates, hosted SaaS platforms, demos, and tools.

In **Phase 9**, discover AI agent projects using three structured, zero-cost signals:
1. **Curated GitHub lists & topics** (`e2b-dev/awesome-ai-agents`, `slavakurilyak/awesome-ai-agents`, GitHub repository topics) to seed notable autonomous agents and frameworks.
2. **Core framework package metadata & official repositories** (LangChain/LangGraph, CrewAI, AutoGen / Microsoft Agent Framework, Google ADK, OpenAI Agents SDK, PydanticAI, Hugging Face `smolagents`, Mastra, LlamaIndex) — tracking both the frameworks themselves and downstream MCP adapter packages (e.g., `langchain-mcp-adapters`).
3. **Hugging Face Hub API** (`/api/models`, `/api/spaces`) for open-source agent Spaces/apps tagged with agentic frameworks, respecting its 5-minute rate-limit window and per-repo licenses.

---

## 2. Essential Artifact Taxonomy

Mixing these five artifact classes destroys signal quality in a security dashboard (for example, comparing a 500-dependency orchestration framework against a single-purpose browser agent or a closed SaaS endpoint). ChainPulse should assign every inventory record an explicit `project_type` label (reusing the field already preserved in v1.0 scan reports!):

| `project_type` Value | Definition | Dependency Visibility (Static Public) | Example | Primary Supply Chain Risk |
|---|---|---|---|---|
| `mcp_server` | Server exposing tools/resources/prompts via MCP (`stdio`, `streamable-http`, SSE) | High (repo manifests + npm/PyPI/OCI packages) | `modelcontextprotocol/servers`, `figma-developer-mcp` | Malicious package, tool poisoning, command injection, rug pull |
| `agent_framework` | Reusable SDK/library for building agents, orchestration graphs, handoffs, or evals | Very high (official GitHub repos + published PyPI/npm packages) | `langchain-ai/langgraph`, `crewAIInc/crewAI`, `google/adk-python`, `mastra-ai/mastra` | Huge transitive blast radius; every downstream agent inherits flaws |
| `agent_app` | Standalone or reference autonomous agent implementation targeting an end-user task | Medium–High (depends on committed lockfiles) | Open-source coding/browser/research agents from awesome lists or HF Spaces | Risky tool combinations, unpinned deps, leaked credentials, indirect prompt injection |
| `agent_tool` | Non-MCP plugin, adapter, wrapper, or skill consumed by a specific framework | High (npm/PyPI packages or framework tool dirs) | `langchain-mcp-adapters`, framework-specific search/DB tools | Typosquatting, dependency confusion, over-scoped permissions |
| `hosted_service` | Remote cloud/SaaS agent or remote-only MCP URL with no public source/lockfile | **None** (opaque backend dependencies) | Closed vendor endpoints listed in `remotes[]` | Unverifiable backend risk; monitor **only** metadata/TLS/URL changes—never claim "0 vulnerabilities" |

> **Credibility Rule:** Never label a `hosted_service` as "clean" or "checked." Mark its dependency coverage explicitly as `unchecked` (source unavailable).

---

## 3. Discovery Sources for Open-Source AI Agents

### 3.1 Curated GitHub Collections — **Essential (Phase 9)**

| Repository | Scope | Notes |
|---|---|---|
| `e2b-dev/awesome-ai-agents` | Autonomous agents, sandboxes, frameworks, developer tools | High-signal foundational directory; parse links via GitHub API rather than scraping web pages |
| `slavakurilyak/awesome-ai-agents` | Expansive community list of agents, terminal tools, and MCP servers | Cross-check deduplicated repo URLs against Phase 6 MCP inventory |
| GitHub Search API (topics/keywords) | Repos tagged with e.g. `ai-agent`, `agentic-ai`, `langgraph`, `crewai`, `google-adk`, `mcp-client` | **Verified limits:** **30 req/min** authenticated general search; **10 req/min** code search (auth required); **10 req/min** unauthenticated |

### 3.2 Hugging Face Hub API — **Recommended (Phase 9)**

- **Official Website:** `https://huggingface.co`
- **Machine-Readable OpenAPI Docs:**
  - `https://huggingface.co/.well-known/openapi.json`
  - `https://huggingface.co/.well-known/openapi.md`
- **Core Public Endpoints:**
  - `GET https://huggingface.co/api/spaces` — List interactive apps/Spaces (Gradio, Docker, Streamlit, Static HTML); filter by `search`, `author`, `sdk`, etc.
  - `GET https://huggingface.co/api/models` — List models with `search`, `author`, `filter` (tags/libraries), `sort` (`downloads`, `likes`), `direction`.
- **Authentication:** Optional for public read-only queries (`Authorization: Bearer hf_...` for higher limits; free read token generated at `https://huggingface.co/settings/tokens`).
- **Rate Limits:** Fixed **5-minute windows** across distinct buckets (Hub APIs, `/resolve/` downloads, Inference). Exceeding returns `HTTP 429`. Documented free authenticated Hub API cap is ~**1,000 requests per 5 minutes** (subject to dynamic platform adjustments; unauthenticated ceiling is lower—verify exact current quota in HF docs before bulk polling).
- **Available Data:** Repo ID, author, tags, SDK (`gradio`/`docker`/`streamlit`), likes/downloads, timestamps, and YAML frontmatter license (`mit`, `apache-2.0`, `cc-by-nc-4.0`, OpenRAIL, etc.).
- **Relevance to ChainPulse:** Spaces frequently contain `requirements.txt`, `Dockerfile`, or `app.py` for public agent demos (note: inspect via Hub API/file metadata only; never execute downloaded Spaces!).
- **Licensing:** Per-repository license from `README.md` YAML frontmatter/API tags; respect non-commercial/proprietary licenses before redistributing metadata or code excerpts.

---

## 4. Major Open-Source AI Agent Frameworks to Track (Baseline Catalog)

Tracking these **core frameworks first** yields maximum supply-chain leverage because hundreds of downstream agents depend on them.

| Framework | Primary Repo / Package Ecosystem | Maintainer | Languages | Key MCP / Interoperability Notes |
|---|---|---|---|---|
| **LangChain / LangGraph** | `langchain-ai/langgraph` (PyPI, npm) | LangChain | Python, TypeScript | Stateful cyclic graphs; connects to MCP via `langchain-mcp-adapters` |
| **CrewAI** | `crewAIInc/crewAI` (PyPI) | CrewAI Inc. | Python | Role-based multi-agent crews; separate tool ecosystem (`crewai-tools`) |
| **AutoGen / Microsoft Agent Framework** | `microsoft/autogen` (PyPI, .NET) | Microsoft | Python, .NET | Multi-agent dialogue; transitioning core investments into Microsoft Agent Framework |
| **Google ADK (Agent Development Kit)** | `google/adk-python` (also Go, TS, Java, Kotlin) | Google | Python, TS, Go, Java, Kotlin | Built-in tool confirmation, sandboxed execution, OpenTelemetry, A2A (Agent-to-Agent) & MCP support |
| **OpenAI Agents SDK** | `openai/openai-agents-python` / `openai-agents-js` | OpenAI | Python, TypeScript | Lightweight multi-agent handoffs, guardrails, native MCP tool integration |
| **PydanticAI** | `pydantic/pydantic-ai` (PyPI, **MIT License**) | Pydantic | Python | Type-safe validation and dependency injection for agent workflows |
| **smolagents** | `huggingface/smolagents` (PyPI, **Apache-2.0**) | Hugging Face | Python | Minimalist code-executing agents (`CodeAgent`) — notable static-vs-runtime risk profile |
| **Mastra** | `mastra-ai/mastra` (npm) | Mastra | TypeScript | Full-stack TS agents, workflows, evals, native MCP server/client support |
| **LlamaIndex / Workflows** | `run-llama/llama_index` (PyPI, npm) | LlamaIndex | Python, TypeScript | Event-driven, RAG-heavy agent workflows with broad data connector dependencies |

### Emerging Adjacent Protocol: A2A (Agent-to-Agent)

Frameworks such as Google ADK increasingly expose **A2A** endpoints for agent-to-agent delegation alongside MCP for agent-to-tool communication. In v2, record declared A2A/MCP protocol markers as **discovery metadata** only—do not probe live remote A2A endpoints.

---

## 5. Practical Approach to Classifying Ambiguous Repositories

When a repository is discovered from an awesome list or GitHub search, use deterministic, read-only rules (no LLM required!) to classify it and preserve confidence:

1. **Present in Official MCP Registry or `package.json` contains `mcpName` / `server.json`** → `mcp_server` (high confidence).
2. **Matches curated framework seed list** → `agent_framework` (high confidence).
3. **Declares direct dependency on `@modelcontextprotocol/sdk` or `mcp` / `fastmcp` AND exposes server entrypoint metadata** → `mcp_server` (medium confidence; flag heuristic basis).
4. **Declares direct dependency on `langgraph`/`crewai`/`autogen`/`google-adk`/`openai-agents`/`pydantic-ai`/`smolagents`/`mastra`/`llama-index` AND lacks MCP server markers** → `agent_app` or `agent_tool` (reviewable heuristic).
5. **URL-only remote endpoint (`remotes[]`) with no public source repository** → `hosted_service`.

Always store both `project_type` and `classification_source` (`registry_explicit`, `curated_seed`, `manifest_heuristic`).

---

## 6. Research Gaps & Unresolved Questions

1. **No canonical AI Agent Registry:** Unlike MCP (`registry.modelcontextprotocol.io`), there is no single cross-vendor open registry for standalone AI agents as of 2026-12-26. Verify whether an open A2A Agent Card registry or Linux Foundation catalog gains traction before Phase 9.
2. **Framework-specific tool directories:** CrewAI, LangChain, and LlamaIndex each have community tool/integration collections; their exact structured APIs and redistribution terms were not individually audited in this pass and should be checked when scoping Phase 9.
3. **Hugging Face unauthenticated rate limit:** Only the approximate authenticated free-tier Hub API cap (~1,000 req / 5 min) was surfaced in search results; verify unauthenticated limits directly against `https://huggingface.co/.well-known/openapi.json` and HF docs before coding.
4. **Noise in GitHub Search:** Thousands of low-activity tutorials, forks, and prompt-only repos carry `ai-agent` tags. Define minimum quality/relevance filters (e.g., presence of dependency manifest, non-fork, commit activity, or listing in an established registry/framework) without creating blind spots for newly published malicious repos!

---

## 7. References (Verified 2026-12-26)

- Awesome AI Agents (E2B): https://github.com/e2b-dev/awesome-ai-agents (verified 2026-12-26)
- Awesome AI Agents (slavakurilyak): https://github.com/slavakurilyak/awesome-ai-agents (verified 2026-12-26)
- Hugging Face Hub OpenAPI: https://huggingface.co/.well-known/openapi.json · https://huggingface.co/.well-known/openapi.md (verified 2026-12-26)
- Hugging Face API endpoints: `https://huggingface.co/api/models` · `https://huggingface.co/api/spaces` (verified 2026-12-26)
- LangGraph: https://github.com/langchain-ai/langgraph (verified 2026-12-26)
- CrewAI: https://github.com/crewAIInc/crewAI (verified 2026-12-26)
- Microsoft AutoGen: https://github.com/microsoft/autogen (verified 2026-12-26)
- Google ADK (Python): https://github.com/google/adk-python · https://adk.dev (verified 2026-12-26)
- OpenAI Agents SDK: https://github.com/openai/openai-agents-python (verified 2026-12-26)
- Mastra: https://github.com/mastra-ai/mastra · https://mastra.ai (verified 2026-12-26)
- LlamaIndex: https://github.com/run-llama/llama_index (verified 2026-12-26)
- PydanticAI (**MIT**): https://github.com/pydantic/pydantic-ai (verified 2026-12-26)
- Hugging Face `smolagents` (**Apache-2.0**): https://github.com/huggingface/smolagents (verified 2026-12-26)
