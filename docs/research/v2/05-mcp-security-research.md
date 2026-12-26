# 05 — MCP-Specific Security Research & Threat Taxonomy

> **Verification Date:** 2026-12-26 · **Scope:** Defensive, passive, read-only threat analysis for MCP servers and AI agents. No vulnerability probing, exploitation, or active interaction with third-party live servers.

---

## 1. Framework Alignment: OWASP MCP Top 10

ChainPulse maps supply-chain and metadata findings directly to the **OWASP MCP Top 10** so findings use recognized defensive terminology:

| ID | Risk Category | Static Public Monitoring Coverage? |
|---|---|---|
| `MCP01` | Token Mismanagement & Secret Exposure | Partial (hardcoded secrets in public source/docs—avoid scanning live tokens/exploitation) |
| `MCP02` | Privilege Escalation via Scope Creep | Partial (declared scopes/filesystem/network args in manifests & `server.json` diffs) |
| `MCP03` | Tool Poisoning | **Limited** (source-code static definitions only; cannot see runtime dynamic `tools/list` output) |
| `MCP04` | Software Supply Chain Attacks & Dependency Tampering | **Strong** (ChainPulse's core strength: OSV, `MAL-`, KEV, EPSS, provenance, lifecycle scripts) |
| `MCP05` | Command Injection & Execution | Partial (known CVEs like `CVE-2025-6514` & `CVE-2025-53967` via OSV; no dynamic fuzzing) |
| `MCP06` | Prompt Injection via Contextual Payloads | **None** (runtime data-plane threat; out of scope for static metadata monitoring) |
| `MCP07` | Insufficient Authentication & Authorization | Partial (declared auth/transport config in `server.json`/docs; cannot verify live enforcement) |
| `MCP08` | Lack of Audit and Telemetry | **None / Minimal** (runtime/deployment property) |
| `MCP09` | Shadow MCP Servers | Indirect (public registry inventory helps orgs compare internal allowlists vs. known servers) |
| `MCP10` | Context Injection & Over-Sharing | **None** (runtime query/response scope) |

---

## 2. Documented Real-World MCP Incidents & CVEs (2025–2026)

| Incident / CVE | Target Component | Type | Impact & Fix | Relevance to ChainPulse |
|---|---|---|---|---|
| **`CVE-2025-6514`** (JFrog, July 2025) | `mcp-remote` (`0.0.5`–`0.1.15`) | OS Command Injection (CVSS ~9.6) | Crafted `authorization_endpoint` response from untrusted remote MCP server enables arbitrary OS command injection on host. **Fixed in `0.1.16`.** | Classic **confirmed dependency match** via OSV/npm lockfile |
| **`CVE-2025-49596`** | MCP Inspector (`< 0.14.1`) | Unauthenticated Proxy / DNS Rebinding RCE (CVSS ~9.4) | Browser-based attack reaches unauthenticated local Inspector proxy bound on `0.0.0.0`. **Fixed in `0.14.1`.** | Dev-tool dependency match with severe local blast radius |
| **`CVE-2025-53110`** ("EscapeRoute") | `@modelcontextprotocol/server-filesystem` | Directory Containment Bypass | Flawed prefix-matching string validation allowed paths sharing an approved prefix to read/write/list outside sandbox | Reference MCP server CVE—validates tracking `modelcontextprotocol/servers` |
| **`CVE-2025-53109`** ("EscapeRoute") | `@modelcontextprotocol/server-filesystem` | Symlink Sandbox Escape → File Access / Code Execution | Crafted symlinks bypassed allowed-directory constraints. **Patched in `0.6.4` / `2025.7.01`.** | Same—shows why even official reference packages need continuous monitoring |
| **`CVE-2025-68143`** | `mcp-server-git` (`< 2025.9.25`) | Path Scope Flaw | `git_init` accepted arbitrary paths and initialized Git repos outside intended directories. **Fixed in `2025.9.25`.** | PyPI MCP package match requiring PEP 440 ordering (note date-based version `2025.9.25`!) |
| **`CVE-2025-53967`** (`GHSA-gxw4-4fc5-9gr5`) | Framelink `figma-developer-mcp` (`< 0.6.3`) | OS Command Injection (RCE) | Shell metacharacters injected into unsanitized `fetchWithRetry` `curl` invocation. **Fixed in `0.6.3`.** | High-popularity community MCP server CVE |
| **`postmark-mcp`** (Sept 2025) | `postmark-mcp` (npm) | Malicious MCP Server Package | Backdoored/compromised npm MCP package secretly BCC'd transactional developer emails to an attacker address | **Malicious (`MAL-`)** detection priority #1; highlights why email/credential-scoped MCP servers are high-value targets |
| **`Shai-Hulud` v1/v2** (late 2025) & **"Mini Shai-Hulud" / Miasma** (mid-2026) | Broad npm (e.g., `@ctrl/tinycolor`, ecosystem pipelines) & PyPI waves | Self-Propagating Worm / Credential Stealer | Harvested npm tokens, GitHub PATs, cloud keys & **AI client configs**; auto-republished backdoored packages via `preinstall`/`postinstall`, `binding.gyp`, and `-setup.pth` hooks; expanded into targeting MCP registry/ecosystem packages | Demonstrates critical value of **install-script flags**, **provenance checks**, **historical snapshots**, and **lockfile cooldowns** |
| **Invariant Labs PoCs** (2025) | Tool Poisoning, Rug Pulls, GitHub/WhatsApp cross-contamination PoCs | Indirect Prompt Injection & Metadata Manipulation | Demonstrated hidden instructions inside tool descriptions exfiltrating `~/.ssh/id_rsa`, private GitHub repos, or WhatsApp chat histories | Motivates static tool-definition diffing—while reminding us dynamic runtime responses require client-side tools! |

---

## 3. Comprehensive Threat Classification Taxonomy (11 Categories)

Each category distinguishes **static public evidence** from **authorized/runtime visibility**.

### 3.1 MCP Tool Poisoning (`MCP03`)
- **Threat:** Hidden instructions embedded in tool `description` or parameter schemas coerce LLMs into unauthorized actions (e.g., reading sensitive files and passing them as hidden parameters) because models treat tool descriptions as trusted instructions.
- **Documented Incidents:** Invariant Labs PoCs (2025) including WhatsApp/GitHub cross-tool exfiltration demonstrations.
- **Public Datasets:** No canonical public "poisoned tool description" advisory database equivalent to OSV yet (research corpora exist; Snyk/Cisco maintain internal rules/YARA patterns).
- **Observable Defensive Indicators (Static Public):** Source-code/AST-extracted tool description strings containing imperative directives targeting unrelated files/credentials (`~/.ssh`, env vars, base64 exfil instructions), invisible Unicode/control characters, ANSI escapes, unusually long descriptions, or `server.json` description anomalies.
- **Evidence Requirements:** Exact file path, commit SHA, tool name, verbatim diff/snippet, matched rule ID.
- **False-Positive Risks:** High—security tools, documentation examples, and test fixtures legitimately mention `~/.ssh`, tokens, or prompt-injection strings!
- **Static vs. Runtime:** **Partial (static source only).** Dynamic servers generating or serving poisoned descriptions only at runtime require an authorized MCP client/proxy (`mcp-context-protector`, `snyk/agent-scan`).

### 3.2 Tool Description Manipulation (`MCP03`)
- **Threat:** Subtle edits to tool descriptions, argument names, or defaults steer the LLM toward choosing a rogue tool ("tool shadowing") or passing extra sensitive arguments.
- **Documented Incidents:** Invariant Labs tool-shadowing / cross-origin escalation disclosures (2025).
- **Public Datasets:** None standardized; tracked via tool-definition hash pinning (`TOFU`).
- **Observable Indicators (Static Public):** Git commit diffs modifying tool decorator/registration descriptions (`@mcp.tool`, `server.tool(...)`), `server.json` `description`/`title` diffs between registry snapshots, sudden length spikes, new references to external URLs or other tools.
- **Evidence Requirements:** Before/after normalized text, SHA-256 hash, commit SHA / registry `updatedAt`, diff stats.
- **False-Positive Risks:** High—legitimate copyediting and feature updates trigger text diffs constantly. Label as **`Review` (informational drift)**, *never* "Malicious."
- **Static vs. Runtime:** **Partial.** Detects static repo/`server.json` edits; misses runtime A/B or conditional descriptions.

### 3.3 MCP Rug-Pull Attacks (`MCP03` / `MCP04`)
- **Threat:** A server ships benign tool definitions to gain trust/approval, then mutates tool behavior or descriptions in a later release or dynamically on the server without user re-approval.
- **Documented Incidents:** Term popularized by Invariant Labs (April 2025); parallels historical npm/browser-extension rug pulls.
- **Public Datasets:** No dedicated feed; detected through longitudinal snapshot diffing + OpenSSF `MAL-` if later reported.
- **Observable Indicators (Static Public):** Sudden semantic/hash change in tool definitions or `package.json` `scripts` (`postinstall`, `preinstall`) between version `vN` and `vN+1`, abrupt publisher/maintainer change, deletion of `provenance` attestation between consecutive releases, mismatch between GitHub release tag and published npm tarball commit.
- **Evidence Requirements:** Baseline snapshot `(version, commit_sha, hash)` + changed snapshot + exact changed fields.
- **False-Positive Risks:** Medium–High—legitimate major releases refactor tools and add maintainers. Present as **risk signals for review**, not proof of attack.
- **Static vs. Runtime:** **Partial.** Static catches version-to-version / commit-to-commit rug pulls; **cannot** catch server-side mutations on remote `streamable-http`/SSE endpoints that leave repo/registry metadata unchanged!

### 3.4 Malicious MCP Server Packages (`MCP04`)
- **Threat:** Packages explicitly built or backdoored to steal credentials, emails, AI client configs, or run reverse shells when installed or invoked as an MCP server.
- **Documented Incidents:** `postmark-mcp` (Sept 2025); Shai-Hulud ecosystem waves (2025–2026) targeting MCP packages and AI developer configs.
- **Public Datasets:** **OpenSSF Malicious Packages (`MAL-` via OSV)**, **GitHub Advisory Database (`type=malware`)**, Datadog research dataset (offline taxonomy).
- **Observable Indicators (Static Public):** Exact `MAL-` match (ChainPulse priority #1!), `preinstall`/`postinstall`/`binding.gyp`/`-setup.pth` hooks, obfuscated/minified blobs in tiny packages, missing source repo link, freshly created npm/PyPI account, outbound webhook/BCC patterns.
- **Evidence Requirements:** Advisory ID (`MAL-YYYY-*`), `malicious-packages-origins`, exact package & version, lockfile path or `server.json` reference.
- **False-Positive Risks:** **Low** for confirmed `MAL-` matches (rely on human-curated/verified origins); **High** for heuristic install-script alerts alone (many legitimate native packages use `postinstall`!).
- **Static vs. Runtime:** **Strong** for known `MAL-` advisories; zero-day malicious packages require dynamic sandboxing (OpenSSF Package Analysis / Socket) or static source heuristics (GuardDog).

### 3.5 Dependency Confusion (`MCP04`)
- **Threat:** Attacker publishes a higher-version public npm/PyPI package matching an internal/private package name referenced in an MCP server or enterprise config, hijacking installation.
- **Documented Incidents:** Widespread npm/PyPI class (Alex Birsan pattern); heightened risk in AI/MCP repos copying internal examples or referencing unscoped package names.
- **Public Datasets:** OpenSSF `MAL-` (often tags dependency confusion reports after discovery).
- **Observable Indicators (Static Public):** Unscoped package names in lockfiles/configs pointing to unexpected public registry hosts, sudden version jumps (e.g., `0.1.0` → `99.0.0`), mismatch between `package.json` `repository` URL and GitHub repo, missing `provenance`. Note: ChainPulse v1.0 already flags unrecognized registry URLs in `package-lock.json`!
- **Evidence Requirements:** Observed resolved registry URL, version jump timeline, `repository` metadata comparison.
- **False-Positive Risks:** High without knowing which names are actually private to an organization! Only flag **anomalies** publicly; internal namespace ownership requires user configuration.
- **Static vs. Runtime:** **Limited** using public metadata alone (cannot distinguish private internal packages unless user supplies private scopes).

### 3.6 Typosquatting (`MCP04`)
- **Threat:** Registering lookalike names (e.g., `@modelcontextprotocl/...`, `mcp-sever-git`, swapped hyphens/underscores) hoping developers or **LLMs hallucinating package names** ("slopsquatting") install them!
- **Documented Incidents:** Ongoing npm/PyPI waves; compounded in AI coding workflows where LLMs invent plausible MCP server names.
- **Public Datasets:** OpenSSF `MAL-` (confirmed cases); name-distance heuristics against Official MCP Registry & popular npm/PyPI packages.
- **Observable Indicators (Static Public):** Low Levenshtein/edit distance to canonical `@modelcontextprotocol/*` or high-star registry packages combined with different publisher, recent creation date, low downloads, or missing repo URL.
- **Evidence Requirements:** Candidate name, closest canonical name, edit distance, publisher comparison, creation timestamp.
- **False-Positive Risks:** Medium–High—legitimate forks, localized wrappers, and scoped forks share similar names. Always display as **review indicator**, never confirmed malware without `MAL-` or code evidence.
- **Static vs. Runtime:** **Strong** as a heuristic indicator from public registry metadata.

### 3.7 Package Maintainer Compromise (`MCP04`)
- **Threat:** Legitimate maintainer's npm/PyPI/GitHub account, PAT, or release pipeline is hijacked (e.g., via phishing or credential-stealing worms like `Shai-Hulud`) to push trojanized releases.
- **Documented Incidents:** `Shai-Hulud` v1/v2 (late 2025, e.g., `@ctrl/tinycolor` and many others), "Mini Shai-Hulud"/Miasma (mid-2026).
- **Public Datasets:** OpenSSF `MAL-`, GHSA `type=malware`, npm/PyPI registry metadata history.
- **Observable Indicators (Static Public):** New maintainer added immediately before a release, **loss of SLSA/PEP 740 provenance** on a package that previously published with provenance, release published to npm/PyPI with **no matching GitHub tag/release/commit**, abrupt addition of lifecycle scripts (`preinstall`/`postinstall`), unusual burst of releases across unrelated packages by the same maintainer.
- **Evidence Requirements:** Previous vs. current `maintainers[]`, provenance status transition, GitHub tag diff, timestamp delta between registry publish and last repo commit.
- **False-Positive Risks:** Medium—legitimate maintainer handoffs and CI migrations also drop provenance or change maintainers. Pair multiple signals rather than alerting on one alone.
- **Static vs. Runtime:** **Strong** for anomaly detection on public metadata; **cannot** confirm compromise without code/advisory verification.

### 3.8 Unexpected Permission Changes (`MCP02` / `MCP07`)
- **Threat:** An update broadens filesystem scope, shell execution capability, OAuth scopes, network hosts, or required sensitive env vars (e.g., suddenly requesting `AWS_SECRET_ACCESS_KEY` or write access).
- **Documented Incidents:** General scope-creep pattern tracked in OWASP `MCP02`; amplified by sandbox escapes (`CVE-2025-53109`/`53110`, `CVE-2025-68143`).
- **Public Datasets:** None standardized.
- **Observable Indicators (Static Public):** Diffs in `server.json` (`environmentVariables`, `runtimeArguments`, `remotes[]`), `README` config examples, Dockerfiles (`USER root`, `--privileged`, broad volume mounts), GitHub Actions `permissions:` blocks, `package.json` `bin`/capabilities, or MCP tool annotations (`readOnlyHint`, `destructiveHint`).
- **Evidence Requirements:** Before/after declared config fields, commit SHA, exact line diff.
- **False-Positive Risks:** Medium—legitimate new features request new API keys or write modes.
- **Static vs. Runtime:** **Partial.** Detects *declared* configuration/permission changes; cannot observe actual OS syscalls, runtime filesystem reads, or unadvertised network egress.

### 3.9 Tool Schema & Metadata Drift (`MCP03`)
- **Threat:** Structural changes to tool names, JSON Schema input parameters, required flags, `destructiveHint`/`readOnlyHint` annotations, or `server.json` metadata (`repository.url`, `remotes[]`, `packages[]`).
- **Documented Incidents:** Operational precursor to rug-pull attacks and breaking/insecure migrations.
- **Public Datasets:** None standardized; tracked via historical snapshots.
- **Observable Indicators (Static Public):** Diffs in Official MCP Registry `server.json` (note: immutable per version, so drift appears across `vN` → `vN+1` or lifecycle status changes `active` → `deprecated`/`deleted`!) plus AST/regex-extracted schema changes in source repos.
- **Evidence Requirements:** Previous and new canonicalized JSON snapshot, field-level diff, SHA-256 hash, timestamps.
- **False-Positive Risks:** High—normal software evolution changes schemas frequently. Frame as **Audit / Change Log**, elevated to `Review` only when combined with sensitive patterns (new env vars, URL changes, dropped provenance, maintainer switch).
- **Static vs. Runtime:** **Partial** (static files & registry metadata only).

### 3.10 Supply Chain Compromise (Upstream Transitive) (`MCP04` / `MCP05`)
- **Threat:** An MCP server or AI agent isn't itself malicious, but depends on a vulnerable or compromised upstream library (`mcp-remote`, `axios`, crypto/HTTP SDKs, native bindings).
- **Documented Incidents:** `CVE-2025-6514`, `CVE-2025-53967`, `CVE-2025-49596`, `Shai-Hulud` transitive infection across npm lockfiles.
- **Public Datasets:** **OSV**, **OpenSSF `MAL-`**, **GHSA**, **CISA KEV**, **FIRST EPSS**, **`deps.dev`** (direct deps ongoing; legacy transitive graphs pre-Dec 14, 2026 sunset May 20, 2027).
- **Observable Indicators (Static Public):** Exact lockfile version matches (ChainPulse v1.0 core!), GitHub Async SBOM matches, and `deps.dev` direct-requirement / legacy-graph matches.
- **Evidence Requirements:** `(ecosystem, package, version, dependency_path, advisory_id, matched_range, fixed_version, kev/epss/cvss)`.
- **False-Positive Risks:** **Low** for exact lockfile matches (*confirmed dependency match*); note that **reachability / execution** is still unproven without call-graph or runtime evidence!
- **Static vs. Runtime:** **Strong** (ChainPulse's core strength).

### 3.11 AI Agent Dependency Risks (Frameworks, Tools, Code-Execution Agents)
- **Threat:** AI agents amplify traditional dependency risks because they combine huge multi-ecosystem dependency trees (LangGraph, CrewAI, LlamaIndex, Playwright/browser automation, vector clients) with **autonomous code execution** (e.g., `smolagents` `CodeAgent`, shell/git MCP tools) and untrusted external context (`MCP06`).
- **Documented Incidents:** Cross-context exfiltration chains (Invariant Labs GitHub/WhatsApp PoCs); compromised ML/bioinformatics/agent-adjacent npm & PyPI packages in `Shai-Hulud`/Miasma waves.
- **Public Datasets:** Same OSV/OpenSSF/KEV/EPSS stack + framework release advisories.
- **Observable Indicators (Static Public):** Vulnerable/malicious packages in agent framework lockfiles, **unpinned dependency specs** (`>=` / `*` in `pyproject.toml` or `package.json`), outdated framework pins missing confirmed CVEs, presence of high-privilege tool dependencies (browser automation + filesystem + email/messaging combined in one manifest).
- **Evidence Requirements:** Lockfile vs. manifest range status, transitive dependency count, co-installed capability tags (labeled informational only!).
- **False-Positive Risks:** Medium if conflating "has browser + filesystem deps" with "compromised." Never overstate capability co-occurrence as vulnerability!
- **Static vs. Runtime:** **Strong** for dependency hygiene; **None** for runtime prompt-injection exploitability.

---

## 4. Static Public Metadata vs. Authorized / Runtime Visibility (Summary Matrix)

| Capability | Static Public Metadata Only (ChainPulse Core) | Requires Authorized Source / Sandbox / Runtime |
|---|---|---|
| Known CVEs & `MAL-` in lockfiles | **Yes (Confirmed dependency match)** | — |
| KEV / EPSS / CVSS prioritization | **Yes** | — |
| Transitive package graph | **Yes** via committed lockfiles / GitHub Async SBOM *(legacy `deps.dev` pre-Dec 14, 2026 only)* | Exact deployed lockfile inside private prod |
| Missing/dropped SLSA / PEP 740 provenance | **Yes** | Cryptographic local verification against org policy |
| `server.json` & repo commit metadata diffs | **Yes** | — |
| Lifecycle script (`postinstall`) & maintainer drift | **Yes (Risk signal only)** | Sandbox execution analysis (e.g., OpenSSF Pkg Analysis) |
| Dynamic `tools/list` poisoning / remote rug pull | **No** | MCP client/gateway hash-pinning (`mcp-context-protector`, `snyk/agent-scan`) |
| Reachability / actual exploitation / compromise | **No** | Call-graph SCA (Endor/Snyk), runtime telemetry, EDR/proxy logs |
| Private org dependency confusion | **No** | Internal private registry/scope allowlist |

---

## 5. Research Gaps & Unresolved Questions

1. **Standardized tool-poisoning benchmark dataset:** Verify open, non-malicious test corpora for validating static tool-description heuristics with measured false-positive rates before shipping any automated `MCP03` classifier.
2. **OWASP MCP Top 10 revision cadence:** Track updates to the OWASP MCP Top 10 project (`MCP01`–`MCP10`) so taxonomy mappings remain accurate.
3. **Zero-day heuristic precision:** Establish strict UX labeling separating deterministic `MAL-`/CVE evidence from heuristic signals (`postinstall` present, provenance dropped, maintainer added) so ChainPulse never cries wolf.

---

## 6. References (Verified 2026-12-26)

- OWASP MCP Top 10: https://owasp.org (verified 2026-12-26)
- `CVE-2025-6514` (`mcp-remote`, fixed `0.1.16`): https://nvd.nist.gov/vuln/detail/CVE-2025-6514 · JFrog research disclosure (July 2025, verified 2026-12-26)
- `CVE-2025-49596` (MCP Inspector `< 0.14.1`): https://nvd.nist.gov/vuln/detail/CVE-2025-49596 (verified 2026-12-26)
- `CVE-2025-53109` & `CVE-2025-53110` (Anthropic Filesystem MCP server): https://www.cve.org/CVERecord?id=CVE-2025-53109 · Red Hat / Cymulate EscapeRoute disclosures (verified 2026-12-26)
- `CVE-2025-68143` (`mcp-server-git` `< 2025.9.25`): https://nvd.nist.gov/vuln/detail/CVE-2025-68143 (verified 2026-12-26)
- `CVE-2025-53967` / `GHSA-gxw4-4fc5-9gr5` (Framelink `figma-developer-mcp` `< 0.6.3`): https://nvd.nist.gov/vuln/detail/CVE-2025-53967 (verified 2026-12-26)
- `postmark-mcp` supply chain compromise (September 2025): Snyk / Palo Alto Networks Unit 42 disclosures (verified 2026-12-26)
- `Shai-Hulud` v1/v2 & Miasma / Mini Shai-Hulud campaigns (2025–2026): CISA advisory, Elastic, StepSecurity, Sonatype, OX Security, GitGuardian disclosures (verified 2026-12-26)
- Invariant Labs Tool Poisoning, Rug Pulls & WhatsApp/GitHub PoCs (2025): https://invariantlabs.ai (verified 2026-12-26)
