# 06 — Historical Threat Intelligence & Retrospective Exposure Analysis

> **Verification Date:** 2026-12-26 · **Scope:** Architecture and epistemological standards for revision-based dependency monitoring, temporal advisory correlation, retroactive malware flagging, and metadata drift tracking—directly extending ChainPulse v1.0's `history.duckdb` foundation.

---

## 1. Why Retrospective Exposure Analysis Is ChainPulse's Standout Capability

Most free scanners answer only one question: *"Is my current lockfile vulnerable today?"*

Because ChainPulse v1.0 **already** preserves:
- Stable `project_id` + `project_type` independent of ecosystem
- Timestamped scan snapshots (`observed_at`) including **unmatched** dependency versions
- Advisory `published` and `modified` timestamps separate from local `collected` time
- Immutable historical rows (a new scan never overwrites older observations)

Version 2 can answer **temporal questions** almost no free local tool handles cleanly:
1. Which monitored MCP servers **introduced** a vulnerable dependency in their latest release commit?
2. Which **previously scanned** snapshots are affected by an advisory or `MAL-` report **published today**?
3. When was a potentially affected dependency **first observed** and **last observed** (and at which commit SHAs / versions)?
4. Did a server's `server.json`, tool schema, maintainer list, or provenance status change **around** the same window as a suspicious release—without falsely asserting causation?

---

## 2. Core Epistemic Discipline: Three Distinct Claim Levels

Credible threat intelligence depends on **never blurring evidence grades**. Extend ChainPulse's v1.0 two-claim rule into an explicit three-tier classification:

| Claim Level | Definition | Required Evidence | What It Does **NOT** Prove | UI Badge |
|---|---|---|---|---|
| **1. Confirmed dependency match** | An immutable lockfile (`package-lock.json` v3, `pnpm-lock.yaml`, `uv.lock`, `poetry.lock`, exact `requirements.txt` `==`) at a specific `commit_sha` (or published `pkg@version` tarball) records an **exact version** covered by the cited advisory or `MAL-` report. | `repo_url`, `commit_sha`, `manifest_path`, `manifest_sha256`, `purl`, exact version, `advisory_id`, matched range/event, source URL, `observed_at`, `published_at`. | Does **not** prove the package was installed, reachable, executed, or that the project/user was compromised. | `Confirmed Match` |
| **2. Potential exposure** | Evidence leaves the exact installed version or match uncertain—e.g., range constraint in `package.json`/`pyproject.toml` (`^1.2.0`, `>=1.0`), legacy pre-computed `deps.dev` graph (pre-Dec 14, 2026) differing from repo lockfile, gap between snapshots, unparseable Git-commit range in OSV, or incomplete/stale catalog. | All available partial evidence **plus** explicit `uncertainty_reason` (e.g., `unpinned_range`, `snapshot_gap`, `legacy_precomputed_graph`, `unresolved_osv_range`, `stale_catalog`). | Cannot confirm the affected version was actually resolved or present during unobserved intervals. | `Potential Exposure` |
| **3. Confirmed compromise** | Independent authoritative evidence establishes malicious execution, unauthorized data exfiltration, or hijacked behavior in a specific artifact/environment. | **External authoritative source required** (e.g., maintainer incident report, forensic logs, runtime EDR/proxy telemetry, verified `MAL-` code analysis explicitly covering the exact artifact hash). | ChainPulse static metadata alone **cannot** independently assert compromise of a downstream user's deployment! | `Confirmed Compromise` *(only if sourced from authoritative incident record; never inferred locally)* |

> **Golden Rule on Temporal Proximity:** If a maintainer change occurred on Tuesday, a tool description shifted on Wednesday, and a `MAL-` report landed on Friday, ChainPulse plots them on **one shared timeline** linked to their individual evidence and dates—**never** claiming *"Tuesday caused Friday."*

---

## 3. Revision-Based Monitoring Model (Bitemporal Design)

To avoid rewriting history when new advisories arrive, **separate four independent timestamps** on every record:

| Timestamp | Meaning | Example |
|---|---|---|
| `source_event_at` | When the upstream artifact/event happened (Git commit author/committer time, npm/PyPI `publish_time`, registry `publishedAt`) | Commit `a1b2c3d` pushed `2026-12-01T10:00:00Z` |
| `observed_at` | When ChainPulse read/recorded that immutable observation locally | Scanned `2026-12-02T04:00:00Z` |
| `advisory_published_at` | When the advisory or `MAL-` report was first publicly published (source-supplied) | `MAL-2026-9999` published `2026-12-06T18:30:00Z` |
| `advisory_modified_at` | Latest source modification timestamp on the advisory (e.g., range widened or withdrawn) | Updated `2026-12-07T09:00:00Z` |

### Why Bitemporal Separation Prevents Misleading Timelines
Suppose ChainPulse scans `example-mcp` on **Monday (`2026-12-01`)** and records `helper-pkg@1.4.2` with zero findings. On **Friday (`2026-12-05`)**, OpenSSF publishes `MAL-2026-9999` targeting `helper-pkg@1.4.2`.

When ChainPulse runs a **retrospective re-evaluation** on Saturday:
- It **preserves** Monday's original scan row intact (showing *"0 findings known under Monday's catalog"*).
- It writes a **derived evaluation row** (keyed by `(observation_id, catalog_snapshot_id)`) showing: *"On Friday `2026-12-05`, `MAL-2026-9999` was published covering `helper-pkg@1.4.2`, which was already observed on Monday `2026-12-01` (commit `a1b2c3d`)."*
- Exposure window is calculated strictly with uncertainty bounds:
  - `first_observed_at = 2026-12-01` (actual introduction may be earlier if unmonitored before Monday!)
  - `last_observed_at = 2026-12-05` (or latest snapshot still recording it)
  - `advisory_available_at = 2026-12-05` (never falsely implies the alert was actionable on Monday!).
  - `exposure_lag_days = observed_vs_published` — shows **retroactive exposure window**!

---

## 4. Tracking Key Historical Dimensions

### 4.1 Repository Commit & Release History
- Poll default branch HEAD SHA (using GitHub REST `ETag` conditional requests for zero quota cost when unchanged) and Git tags/GitHub Releases.
- Record **only when HEAD SHA or latest release tag changes** (no duplicate snapshot bloat!).
- Optional bounded backfill: on first onboarding of a high-priority MCP server, optionally inspect the last *N* tagged releases (e.g., last 5–10 tags) to populate immediate trend context without hammering GitHub rate limits.

### 4.2 Dependency Version Changes (Diffing)
Extend ChainPulse v1.0's `history.compare()` concept from *findings* to *all observed dependencies*:
- `added`: `(ecosystem, package, version)` absent in previous complete snapshot, present in current.
- `removed`: present in previous, absent in current (do **not** claim remediation unless replaced by fixed version or removed cleanly with complete coverage!).
- `upgraded` / `downgraded`: same `(ecosystem, package)` with version change (evaluated via `semver` or `packaging`, **never** string sorting!).
- **Introduced vs. Pre-existing finding:** Cross-joining dependency diff with finding diff lets ChainPulse distinguish:
  - *"Introduced in release `v1.4.0`"* (package version newly added/changed by author)
  - *"Newly disclosed on existing dependency"* (package version unchanged since `v1.2.0`; new advisory/MAL arrived!)
  That single distinction cuts alert fatigue massively!

### 4.3 Handling Withdrawn Advisories & Disappearing Findings
ChainPulse v1.0 already drops `withdrawn` OSV records from active matching and warns that disappearance does not prove remediation. In v2, classify every `gone` finding into an explicit **disappearance reason**:
- `version_upgraded_to_fixed` — same package now recorded at/past reported `fixed` boundary.
- `dependency_removed` — package no longer present in complete manifest.
- `advisory_withdrawn` — advisory carries `withdrawn` timestamp in newer catalog.
- `advisory_narrowed` — version still present; updated range no longer covers it.
- `scope_changed` / `unknown` — manifest removed, parser changed, or catalog incomplete (warn explicitly!).

### 4.4 Tool Metadata & Supply Chain Posture Drift
Store canonicalized JSON + SHA-256 content hashes for:
- `server.json` (version, `description`, `repository.url`, `packages[]`, `remotes[]`, lifecycle `status`)
- `package.json` / `pyproject.toml` sensitive fields (`scripts`, `maintainers`, `bin`, `dependencies`, `requires-python`, `mcpName`)
- Provenance state (`has_npm_provenance`, `has_pep740_attestation`, `scorecard_score`)
- Static AST-extracted tool definitions (Phase 10, if source available): `(tool_name, description_sha256, schema_sha256, annotations)`

Store **unchanged** checks by advancing `last_checked_at` on the current snapshot pointer (mirroring ChainPulse `catalog.py`'s ETag behavior) rather than duplicating full payloads every day.

---

## 5. Evidence Preservation & Auditability

1. **Content-addressed raw artifacts (optional compact local store):** Retain SHA-256 hashes of every fetched manifest and `server.json` (and optionally compressed raw JSON snapshots in `.chainpulse/artifacts/` if small) so any historical claim can be re-parsed when a parser bug is fixed!
2. **Preserve `parser_version` & `policy_version`:** ChainPulse v1.0 already stamps `"policy": "triage-v1"`. Stamp `"parser": "npm-lock-v3@1"` / `"uv-lock@1"` on every observation so future parser upgrades never silently change historical comparisons without warning.
3. **Immutable source attribution:** Retain advisory IDs, aliases, upstream URLs, `malicious-packages-origins`, and license notices per snapshot.
4. **Never overwrite history during retrospective scans:** Append-only `evaluations` table links `(scan_snapshot_id, catalog_snapshot_id, feed_snapshot_ids)` — enabling replay of *"what did we know on Date X?"* vs. *"what do we know today about Date X's code?"*

---

## 6. Research Gaps & Unresolved Questions

1. **Storage growth at scale:** Measure DuckDB disk growth for 500–2,000 monitored MCP servers × 365 days with deduplicated unchanged pointers vs. full JSON blobs (`scans.report`). Define retention/compaction rules (or optional Parquet export, already noted as deferred in `PROJECT.md`) only once actual size warrants it.
2. **Clock skew & force-pushes:** Git author/committer timestamps can be forged or skewed; treat **commit SHA + ChainPulse `observed_at`** as authoritative for monitoring integrity, and label Git timestamps as *self-reported repo metadata*. Force-pushed branches can invalidate previously referenced SHAs—gracefully handle `404` on re-fetch!
3. **Retroactive `deps.dev` resolution:** **Critical update (2026-12-26):** `deps.dev` stopped generating new pre-computed transitive graphs on **December 14, 2026** (existing API graphs sunset **May 20, 2027**, retained in BigQuery). Treat committed lockfiles and SBOMs as the sole durable ground truth for transitive dependency history; label any legacy pre-computed `deps.dev` graph explicitly as *pre-computed historical snapshot*.

---

## 7. References (Verified 2026-12-26)

- Existing ChainPulse v1.0 architecture & history model: [chainpulse/history.py](../../../chainpulse/history.py) · [chainpulse/report.py](../../../chainpulse/report.py) · [.planning/PROJECT.md](../../../.planning/PROJECT.md) (inspected 2026-12-26)
- Official MCP Registry immutable version & `updated_since` semantics: https://registry.modelcontextprotocol.io/openapi.yaml (verified 2026-12-26)
- OSV schema (`published`, `modified`, `withdrawn`, `aliases`): https://google.github.io/osv.dev/data/ (verified 2026-12-26)
