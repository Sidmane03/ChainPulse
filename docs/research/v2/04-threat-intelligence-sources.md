# 04 — Vulnerability, Malicious Package & Provenance Intelligence

> **Verification Date:** 2026-12-26 · **Scope:** Evaluate public threat intelligence datasets beyond ChainPulse v1.0 (OSV `npm`/`PyPI` incl. OpenSSF `MAL-`, CISA KEV, FIRST EPSS, CVSS) covering coverage gain, licensing, attribution, update cadence, and deduplication.

---

## 1. Strategic Recommendation

**Do NOT blindly duplicate existing sources.** ChainPulse v1.0's core stack—OSV bulk exports (`npm`, `PyPI`, which already ingest GHSA and OpenSSF `MAL-` reports), CISA KEV, and FIRST EPSS—already covers the highest-signal public vulnerability and malware datasets offline with zero API keys.

**Add new sources only where they deliver verified incremental intelligence:**

1. **High-value, zero-auth additions (Phase 8 / 10):**
   - **OpenSSF Scorecard API** (`api.securityscorecards.dev`) — repository security posture (signed releases, branch protection, binary artifacts, code review) **not** present in OSV/KEV/EPSS.
   - **npm Sigstore Provenance** (`/-/npm/v1/attestations/...`) & **PyPI PEP 740 Attestations** (`/integrity/.../provenance`) — package-to-build-workflow cryptographic provenance **not** present in OSV.
2. **Targeted gap-check additions (measure first in Phase 8):**
   - **GitHub Advisory Database REST API** (`GET /advisories?type=malware` or `reviewed`/`unreviewed`) — verify if any recently published `GHSA-` malware or unreviewed advisories lag behind OSV's ~15-minute sync cycle.
   - **`CVEProject/cvelistV5`** (CVE 5.1/5.1.1 hourly delta ZIPs & `deltaLog.json`) — beats NVD API rate limits if ChainPulse ever needs raw CVE records not yet mapped to OSV package ranges (e.g., freshly published MCP CVEs before ecosystem mapping completes!).
3. **Defer / Skip unless justified:**
   - **NVD API 2.0** — heavy rate limits (5 req/30s unauth; 50 req/30s with free API key) and redundant with OSV + `cvelistV5` for package-level matching; useful mainly for CPE-based metadata or legacy CVSS gap filling.
   - **Datadog Malicious Software Packages Dataset** — valuable for *offline detection research & regression benchmarks* (password-protected `infected` malware archives — **never extract/execute!**), NOT a drop-in runtime advisory feed since OpenSSF/OSV carries active `MAL-` records.

---

## 2. Existing ChainPulse v1.0 Sources (Baseline Audit)

| Source | Endpoint Used Today | License / Terms | Update Cadence | Notes |
|---|---|---|---|---|
| **OSV Bulk Exports** (`npm`, `PyPI`) | `https://storage.googleapis.com/osv-vulnerabilities/{eco}/all.zip` | Aggregator: **per-upstream-source license** (preserve individual record attribution/URLs!) | Continuous sync (~15 min target cycles, subject to upstream latency) | Includes GHSA, PyPA, and OpenSSF `MAL-` records; supports `ETag` conditional refresh |
| **OpenSSF Malicious Packages** (via OSV) | Ingested as `MAL-YYYY-*` inside OSV ZIPs (`database_specific.malicious-packages-origins`) | Repo `LICENSE`: **Apache-2.0** (verify upstream contributor notice obligations per origin!) | Continuous PRs / automated feeds | Multi-ecosystem: npm, PyPI, Maven, RubyGems, NuGet, Go, crates.io, Composer. Contributors include OpenSSF Package Analysis, GitHub, Amazon Inspector, ReversingLabs, Checkmarx |
| **CISA KEV** | `cisagov/kev-data` JSON mirror (`known_exploited_vulnerabilities.json`) | **U.S. Public Domain** (17 U.S.C. § 105) | Irregular (new actively exploited CVEs as added) | ChainPulse checks `collected` age (48h warning) |
| **FIRST EPSS** | `https://epss.empiricalsecurity.com/epss_scores-current.csv.gz` | Free public download/API without licensing restrictions blocking dashboards/scanners | **Daily** | ChainPulse checks `score_date` age (48h warning); model version stored |

### Known Gaps in OpenSSF `MAL-` / OSV Malware Coverage
- **Detection lag ("hit-and-run" window):** Ephemeral malicious packages can execute on developer workstations before automated sandboxing or researchers file a `MAL-` report.
- **Sandbox evasion:** Time bombs, environment checks, and obfuscated loaders (e.g., `binding.gyp` or `-setup.pth`) delay initial classification.
- **Ecosystem disparity:** Strongest on npm & PyPI; thinner on smaller registries.
- **Attribution / range noise:** Rapid bulk ingestion occasionally introduces imprecise version ranges or overlapping vendor entries—requiring ChainPulse's origin preservation and alias deduplication.

---

## 3. Candidate Additional Datasets

### 3.1 GitHub Advisory Database (`github/advisory-database` & REST/GraphQL API)

- **Official URL:** `https://github.com/advisories` · `https://github.com/github/advisory-database`
- **REST Endpoint:** `GET https://api.github.com/advisories`
  - **Critical pitfall:** The `type` query parameter **defaults to `reviewed` only** — silently excluding `unreviewed` and `malware`! Pass `type=malware` or `type=unreviewed` explicitly.
  - Other filters: `ghsa_id`, `cve_id`, `ecosystem` (`npm`, `pip`, `maven`, `rubygems`, `rust`, `go`, etc.).
- **GraphQL Alternative:** `securityAdvisories(first:, ecosystem:, type: REVIEWED|UNREVIEWED|MALWARE)`.
- **Auth & Rate Limits:** Public unauthenticated REST = **60 req/hr/IP**; authenticated PAT (no repo scopes required for global public advisories) = **5,000 req/hr**.
- **License:** **CC-BY-4.0** (attribution required).
- **Incremental Value over OSV:** **Low–Moderate.** OSV already mirrors GHSA (and OpenSSF `MAL-` syncs bidirectionally with GitHub). Useful primarily for (a) freshness verification, (b) explicitly distinguishing `reviewed` vs `unreviewed` vs `malware` flags, or (c) fast delta polling when avoiding a 226+ MB full ZIP rebuild.

#### Documented REST Request Example

```http
GET https://api.github.com/advisories?ecosystem=npm&type=malware
Accept: application/vnd.github+json
```

### 3.2 NVD API 2.0 (NIST)

- **Official URL:** `https://nvd.nist.gov/developers/vulnerabilities`
- **Base Endpoint:** `https://services.nvd.nist.gov/rest/json/cves/2.0`
- **Auth & Rate Limits:**
  - Unauthenticated: **5 requests per rolling 30-second window**.
  - Free API Key (`apiKey` **HTTP header**, NOT query param): **50 requests per rolling 30-second window**.
- **License:** U.S. Federal Government work (**Public Domain**; NIST requests proper attribution and polite spacing).
- **Incremental Value over OSV:** **Low for npm/PyPI package matching** (CPE strings map poorly to package names compared to OSV ecosystem ranges). Useful *only* if investigating CPE-only software or filling missing CVSS vectors not present in OSV records.

### 3.3 CVE List V5 (`CVEProject/cvelistV5`) — **Preferred Raw CVE Alternative to NVD**

- **Official URL:** `https://github.com/CVEProject/cvelistV5`
- **Format:** **CVE Record Format 5.1 / 5.1.1** (supports CVSS v4.0 and expanded product identifiers including `purl`!).
- **Update Cadence:** Upstream CVE Services updates repo ~**every 7 minutes**. Daily midnight UTC bulk ZIP (`_all_CVEs_at_midnight.zip`), **hourly delta ZIPs**, and rolling 30-day `deltaLog.json`.
- **Auth / Rate Limits:** Standard GitHub / release download access (no NVD 5-req/30s bottleneck!).
- **Incremental Value over OSV:** Catches newly published CVEs (e.g., fresh MCP server CVEs using CVE 5.1 `purl` fields) during the lag before downstream OSV/GHSA curation finishes.

### 3.4 Additional Malicious Package Datasets & Open-Source Scanners

| Resource | Maintainer | Type | License | Role for ChainPulse |
|---|---|---|---|---|
| **Datadog Malicious Software Packages Dataset** (`Datadog/malicious-software-packages-dataset`) | Datadog Security Labs | Research dataset of confirmed malicious packages (intent vs. compromised-legitimate; password-protected archives `infected`) | **Apache-2.0** (citation requested; individual samples may retain original legitimate package licenses) | **Offline testing / taxonomy research only** — never download/extract live malware on user machines! |
| **Datadog GuardDog** | Datadog | OSS CLI scanner (metadata + YARA/heuristic source rules for PyPI, npm, Go, etc.) | **Apache-2.0** | Reference rule patterns (typosquatting, suspicious install scripts) for static metadata checks in Phase 10 |
| **Backstabber's Knife Collection** | Academic / community | Historical dataset of real-world malicious npm/PyPI/RubyGems packages | Verify repo license before redistribution | Historical threat taxonomy reference (not a live feed) |
| **Socket / ReversingLabs / Checkmarx / Amazon Inspector reports** | Commercial vendors | Proprietary scanners (some contribute downstream to OpenSSF `MAL-`!) | Commercial (except reports contributed to OpenSSF `MAL-`) | Consumed indirectly via OpenSSF `MAL-` without paid APIs |

### 3.5 Package Provenance, Integrity & Repository Posture Datasets — **High Incremental Value**

| Source | Endpoint / Interface | Auth & Rate Limits | License / Terms | What It Adds Beyond ChainPulse v1.0 |
|---|---|---|---|---|
| **OpenSSF Scorecard API** | `GET https://api.securityscorecards.dev/projects/{platform}/{org}/{repo}` (also `api.scorecard.dev`) | **None**; public unauthenticated REST (cache locally; respect backoff) | **Apache-2.0** (Scorecard project; verify data usage terms) | 0–10 automated posture checks: `Signed-Releases`, `Branch-Protection`, `Code-Review`, `Binary-Artifacts`, `Token-Permissions`, `Pinned-Dependencies`, `Vulnerabilities` |
| **Sigstore / Rekor** | `rekor.sigstore.dev` (public immutable transparency log) | None for public read lookups | Open infrastructure (Linux Foundation / OpenSSF) | Tamper-proof log timestamping keyless OIDC signing & SLSA provenance events |
| **npm Provenance Attestations** | `GET https://registry.npmjs.org/-/npm/v1/attestations/{pkg}@{version}` | None (npm fair-use limits) | Public registry metadata | Proves tarball was built by specific CI workflow/commit (SLSA v1) vs. unverified local laptop upload! |
| **PyPI PEP 740 Integrity API** | `GET https://pypi.org/integrity/{project}/{version}/{filename}/provenance` | None (Warehouse fair-use limits) | Public registry metadata | in-toto/SLSA v1 & PyPI Publish attestation bundle verifying Trusted Publisher CI origin |

> **Why provenance matters specifically for MCP servers:** Incidents like `postmark-mcp` and `Shai-Hulud` exploit *unverified* or hijacked publishing pipelines. Recording `has_provenance = true | false | unknown` alongside `scorecard_score` immediately flags high-risk MCP servers lacking CI-bound publishing—using **zero code execution and zero paid APIs**!

---

## 4. Deduplication & Attribution Strategy

ChainPulse v1.0 already groups explicit OSV `aliases` transitively (`catalog.alias_groups`) and keeps distinct-but-related IDs separate. Extending to additional feeds requires four strict rules:

1. **Preserve every source record verbatim with origin attribution.** Keep `MAL-` `database_specific.malicious-packages-origins`, `GHSA-`, `CVE-`, and `PYSEC-` identifiers and URLs separately so CC-BY-4.0 and per-upstream-source attribution remain intact.
2. **Never merge on fuzzy text similarity or CVSS score.** Merge *only* on explicit cross-references (`aliases[]`, `GHSA` ↔ `CVE` mapping, or exact `CVE-YYYY-NNNN` match inside the same `(ecosystem, normalized_package, version)`).
3. **Separate "advisory available date" from "local observation date" and "source modified date".** If a `MAL-` report appears on Friday covering a version observed Monday, keep Monday as `observed_at` and Friday as `published_at`.
4. **Guard against conflicting severity/status:** Retain ChainPulse v1.0's policy—package-specific CVSS overrides record-level CVSS; prefer CVSS v4.0 > 3.1 > 3.0 > 2.0; track `withdrawn` status so retracted advisories stop driving active alerts without erasing historical scan snapshots!

---

## 5. Research Gaps & Unresolved Questions

1. **OSV vs. GHSA malware freshness delta:** Measure empirically whether `GET /advisories?type=malware` returns any npm/PyPI entries not yet present in OSV's `all.zip` archives (and vice versa, e.g., ReversingLabs/Amazon Inspector entries that hit OpenSSF first).
2. **`ossf/malicious-packages` per-origin redistribution notices:** The repository `LICENSE` is Apache-2.0, while individual upstream contributors may expect notice preservation; confirm attribution expectations before redistributing bundled reports outside local use.
3. **Scorecard coverage for small/new MCP repos:** OpenSSF Scorecard primarily indexes popular/tracked repositories; many brand-new community MCP servers return `404`. Always represent missing Scorecard data as `unknown` (never `0/10`!).
4. **Datadog dataset license (resolved):** Verified as **Apache-2.0** with citation request (noting individual real-world package samples may fall back to their original package licenses). Retain safety guardrails against extracting password-protected `infected` archives.

---

## 6. References (Verified 2026-12-26)

- OSV data dumps & docs: https://google.github.io/osv.dev/data/ · https://osv.dev (verified 2026-12-26)
- OpenSSF Malicious Packages: https://github.com/ossf/malicious-packages (verified 2026-12-26)
- GitHub Advisory Database & REST API: https://github.com/github/advisory-database · https://docs.github.com/en/rest/security-advisories/global-advisories (verified 2026-12-26)
- CISA KEV catalog mirror: https://github.com/cisagov/kev-data (verified 2026-12-26)
- FIRST EPSS data: https://www.first.org/epss/data.html (verified 2026-12-26)
- NVD API 2.0: https://nvd.nist.gov/developers/vulnerabilities (verified 2026-12-26)
- CVE List V5 (CVE 5.1/5.1.1): https://github.com/CVEProject/cvelistV5 (verified 2026-12-26)
- Datadog Malicious Software Packages Dataset & GuardDog: https://github.com/Datadog/malicious-software-packages-dataset · https://github.com/DataDog/guarddog (verified 2026-12-26)
- OpenSSF Scorecard API: https://api.securityscorecards.dev · https://github.com/ossf/scorecard (verified 2026-12-26)
- Sigstore Rekor & SLSA Provenance: https://rekor.sigstore.dev · https://slsa.dev (verified 2026-12-26)
- PyPI PEP 740 integrity endpoint: https://peps.python.org/pep-0740/ (verified 2026-12-26)
