# Requirements: ChainPulse

**Defined:** 2026-12-24

**Core value:** A developer can identify which of their dependencies to investigate first and see the evidence behind that decision.

## v1 Requirements

### OSV refresh

- [x] **SYNC-01** — Import a documented npm OSV sample into a local store and inspect IDs, source links, available publication and modification dates, local collection time and run counts.
- [x] **SYNC-02** — Refresh changed records and repeat a run without creating duplicates or skipping equal timestamps.
- [x] **SYNC-03** — Resume an interrupted refresh without losing the last successful checkpoint or hiding failures.

### npm findings

- [x] **DATA-01** — Refresh the supported npm corpus and exclude withdrawn records from active results, including withdrawals that lose ecosystem metadata.
- [x] **DATA-02** — Group advisories by ID and explicit aliases while retaining original records and package-specific evidence. Keep merely related advisories separate.
- [x] **NPM-01** — Read local package-lock.json v3 registry versions, preserving scoped names, nested packages and distinct versions.
- [x] **NPM-02** — See which npm versions match explicit affected lists or supported ranges, including introduced and fixed boundaries.

### Priority and evidence

- [x] **INTEL-01** — See attributed OpenSSF malicious package reports from OSV on affected versions, including reports without a CVE.
- [x] **INTEL-02** — Refresh CISA KEV locally and show catalog membership by matching CVE, with the snapshot date.
- [x] **INTEL-03** — Refresh FIRST EPSS locally and show each matched CVE’s probability and score date.
- [x] **RISK-01** — See the source and version of available CVSS severity data and distinguish missing values from zero.
- [x] **RISK-02** — Get a stable order for the same inputs and policy, with reasons covering malicious reports, KEV, EPSS and severity.

### PyPI findings

- [x] **PYPI-01** — Refresh PyPI advisories independently and apply the same withdrawal and deduplication rules.
- [x] **PYPI-02** — Analyze exact name==version pins in requirements.txt using normalized PyPI names and Python version rules.
- [x] **COVER-01** — See unsupported inputs and ambiguous matches for either ecosystem, with coverage counts and explicit missing or stale source warnings.

### Local dashboard

- [x] **UI-01** — Open a local project report with ranked findings, input coverage and the last successful source refreshes.
- [x] **UI-02** — Filter findings by ecosystem, priority, KEV status and malicious package indicator, then clear filters.
- [x] **UI-03** — Inspect the version recorded in the input, affected range or list, advisory links, priority reasons and any source-reported fixed version.
- [x] **HIST-01** — Retain dated project snapshots of observed versions and findings. Show counts by priority over completed scans.
- [x] **HIST-02** — Compare consecutive complete scans to show new, persistent and no-longer-observed findings. Keep incomplete scans out of this comparison.
- [x] **DEMO-01** — Reproduce an end-to-end report from documented sample inputs and frozen public or synthetic data offline, without credentials or an LLM.

## Acceptance Criteria

- From a clean local checkout, reproduce two complete scans showing a known affected version, a fixed boundary, a duplicate advisory and a change in priority or presence. Run a separate incomplete example with an unsupported entry.
- Preserve the project ID and type, input reference, observation time, ecosystem, package and version for matched and unmatched dependencies. A later scan must leave the earlier snapshot intact. Missing publication dates remain unknown.
- Each delivery includes regression tests, an offline example and a short rationale for material architecture choices. Live feeds are optional for tests.
- No package installation or execution from analyzed files. Project manifests stay local. Core use requires no hosted infrastructure, credentials or model access.
- A sample run must label its limited scope. A missing feed, parse failure or unsupported range cannot silently produce a clean result.

## v2 Requirements

Deferred candidates, each subject to a separate scope decision.

- **META-01** — Enrich public package details via deps.dev on demand if it changes a developer decision. Keep private identifiers local.
- **FEED-01** — Add direct incremental OpenSSF ingestion only for demonstrated omissions or unacceptable delay in OSV.
- **MCP-01** — Compare authorized tool metadata snapshots, highlighting added or removed tools and changes to descriptions and input schemas without invoking tools.
- **MCP-02** — Provide read-only MCP access to scoped project findings and evidence.
- **REPO-01** — Monitor public or authorized MCP server and agentic AI repositories through revision-linked dependency manifests and metadata snapshots.
- **TIME-01** — Correlate historical versions with advisory publication dates, malicious package reports and metadata changes. Show evidence-linked timelines separating confirmed dependency matches from potential exposure.
- **CI-01** — Publish a deterministic report in GitHub Actions, with explicit behavior for incomplete analysis.
- **AI-01** — Optionally classify or explain findings from cited evidence, without changing the deterministic ranking.
- **TREND-01** — Explore cross-project or global threat trends only after defining population, retention and coverage.

## Out of Scope

| Exclusion | Reason |
|---|---|
| RAG, vector storage, mandatory LLMs | The evidence and priority rules should be directly inspectable. |
| Unapproved collection or executing dependency code | Read-only analysis uses authorized data. |
| Resolving arbitrary constraints, installing packages or claiming runtime reachability | An input version match alone supports none of these claims. |
| Hosted accounts, continuous scheduling, automatic remediation | These introduce operations and permissions beyond a local demo. |

## Evidence and interpretation

- Use [OSV data exports](https://google.github.io/osv.dev/data/) for change tracking and OpenSSF coverage. Respect individual upstream terms. Follow the [OSV schema](https://ossf.github.io/osv-schema/) for aliases, affected versions and withdrawal semantics.
- Treat [CISA KEV](https://github.com/cisagov/kev-data) as evidence of known exploitation and [FIRST EPSS](https://www.first.org/epss/) as a 30-day exploitation estimate for a CVE. Neither establishes compromise of the user's project. [CVSS](https://www.first.org/cvss/user-guide) describes severity. Avoid presenting a composite number as a calibrated probability.
- Bound file support using the [npm lockfile format](https://docs.npmjs.com/cli/v11/configuring-npm/package-lock-json/) and [Python version specifiers](https://packaging.python.org/en/latest/specifications/version-specifiers/). Only listed exact pins are checked for PyPI. No inference of unlisted transitive dependencies.

## Traceability

| Requirement | Phase | Status |
|---|---|---|
| SYNC-01 | Phase 1 | Complete |
| SYNC-02 | Phase 1 | Complete |
| SYNC-03 | Phase 1 | Complete |
| DATA-01 | Phase 2 | Complete |
| DATA-02 | Phase 2 | Complete |
| NPM-01 | Phase 2 | Complete |
| NPM-02 | Phase 2 | Complete |
| INTEL-01 | Phase 3 | Complete |
| INTEL-02 | Phase 3 | Complete |
| INTEL-03 | Phase 3 | Complete |
| RISK-01 | Phase 3 | Complete |
| RISK-02 | Phase 3 | Complete |
| PYPI-01 | Phase 4 | Complete |
| PYPI-02 | Phase 4 | Complete |
| COVER-01 | Phase 4 | Complete |
| UI-01 | Phase 5 | Complete |
| UI-02 | Phase 5 | Complete |
| UI-03 | Phase 5 | Complete |
| HIST-01 | Phase 5 | Complete |
| HIST-02 | Phase 5 | Complete |
| DEMO-01 | Phase 5 | Complete |

**Coverage** — 21 MVP requirements mapped once across five phases. No deferred features are included.
