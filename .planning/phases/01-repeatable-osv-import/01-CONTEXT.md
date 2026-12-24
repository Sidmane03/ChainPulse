# Phase 1: Repeatable OSV import - Context

**Gathered:** 2026-12-24

**Status:** Ready for planning. Implementation still requires explicit approval of the Phase 1 plan.

<domain>

## Phase Boundary

Import and inspect a small sample of npm advisories locally (SYNC-01), refresh changed records without duplicates or missed timestamp ties (SYNC-02), and recover after interruptions (SYNC-03). This phase reports the state of the import. It cannot establish whether a project is affected.

</domain>

<decisions>

## Implementation Decisions

The user delegated all three areas for this discussion. These are recommended defaults for planning. The earlier choice of fixed IDs was reopened and reconsidered.

### Sample selection

- **D-01:** Follow five fixed public OSV advisory IDs affecting npm. Document their provenance and selection. Five records allow two simultaneous changes and three unchanged controls in a small, readable demo. Label every report as a limited sample.
- **D-02:** Make the first run offline and reproducible with a bundled, dated sample. Require an explicit live refresh. Keep demo and live data, checkpoints and run history separate. Never silently fall back to demo data after a failed live request.
- **D-03:** For this sample, check each ID on refresh and write only new or changed records. Compare by ID and record content, treating formatting and object key order as irrelevant. Keep one current record per ID. Equal modification times must never suppress a change. This limits incremental work to local writes while keeping network reads bounded.

### Local inspection

- **D-04:** Use a local command line with a short human-readable summary. Show mode, sample size, status, collection time and counts for checked, inserted, updated, unchanged and failed records. Count only committed writes. Identify unfinished checks on a failed run.
- **D-05:** Allow offline inspection of a saved advisory by ID. Include the source link, available summary, publication and modification dates and local collection time. Show absent optional dates as unknown. Preserve source evidence even when a record is withdrawn.
- **D-06:** Show the latest attempt separately from the last successful refresh. If no complete import exists, say so. Never turn missing data into a claim of zero threats.

### Recovery

- **D-07:** Publish all changes and the success checkpoint together only after all five checks succeed. A timeout, missing record, malformed response or mismatched ID leaves the previous complete sample available. Do not infer withdrawal from a failed lookup.
- **D-08:** Keep a small persistent run history independent of data rollback. Record failures with the affected ID when known and an actionable reason. Return a nonzero exit status for handled failure. Recognize an interrupted attempt on the next run even if the process stopped before logging the error.
- **D-09:** Retry by repeating the same command. Recheck all five IDs against the last committed sample. Restarting five checks is simpler than managing partial progress. Preserve the failed attempt and avoid duplicate records.

### Agent discretion

The planner may choose the specific IDs, safe fixture representation, command names, storage layout and timeout values. Prefer Python, HTTPX and a local DuckDB file as proposed in the project brief. Avoid extra services and generalized import frameworks. Explain significant trade-offs in the plan.

</decisions>

<canonical_refs>

## Canonical References

Read before planning or implementation.

- `.planning/ROADMAP.md` — Phase 1 boundaries and acceptance examples.
- `.planning/REQUIREMENTS.md` — SYNC-01 through SYNC-03 and shared acceptance criteria.
- `.planning/PROJECT.md` — Local operation, provenance, costs and historical evidence.
- `.planning/STATE.md` and `AGENTS.md` — Approval gates and working conventions.
- [OSV individual advisory lookup](https://google.github.io/osv.dev/get-v1-vulns/) — Live retrieval by ID.
- [OSV schema](https://ossf.github.io/osv-schema/) — Record fields, dates and withdrawals.
- [OSV data sources](https://google.github.io/osv.dev/data/) — Attribution and future ecosystem coverage.

</canonical_refs>

<code_context>

## Existing Code Insights

- **Reusable assets** — No application code, fixtures or tests exist yet.
- **Established patterns** — Sequential development, offline examples and focused tests. The existing .agent and .codex directories contain tooling.
- **Integration points** — The local advisory store will supply the Phase 2 npm report. Keep the five-ID limit in sample selection so later coverage can grow independently.

</code_context>

<specifics>

## Specific Ideas

A reproducible offline demonstration starts with five inserts. Replay yields five unchanged records. A controlled update changes two IDs with the same modification timestamp. Interrupt it after one change has been read and verify that the old five records remain visible. Retry and expect two updates, three unchanged records and five total. Compare advisory data with an uninterrupted run, allowing local run times and history to differ. Keep simulated changes clearly labeled.

</specifics>

<deferred>

## Deferred Ideas

Full npm synchronization and project matching belong in Phase 2. Ranking, PyPI and dashboard history follow in Phases 3–5. MCP repository monitoring and correlation timelines remain post-MVP. No additional scope was requested.

</deferred>

---

*Phase 01 — Repeatable OSV import · 2026-12-24*
