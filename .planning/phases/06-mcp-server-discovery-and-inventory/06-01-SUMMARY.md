---
phase: 06-mcp-server-discovery-and-inventory
plan: "01"
subsystem: inventory
tags: [duckdb, httpx, mcp]
requires:
  - phase: 05-dashboard-and-project-trends
    provides: local CLI and isolated v1 stores
provides:
  - Transactional MCP inventory and Official Registry collector
  - Offline sample, lookup and summary helpers
affects: [06-02, 07]
tech-stack:
  added: []
  patterns: [staged DuckDB merge, per-source checkpoints]
key-files:
  created: [chainpulse/inventory.py, chainpulse/data/mcp_inventory_sample.json, tests/test_inventory.py]
  modified: []
key-decisions:
  - "Close DuckDB during network I/O and check run ownership again before publishing."
  - "Publish capped pages as partial without moving the last complete watermark."
requirements-completed: [DISC-01, DISC-03, DISC-04]
duration: 6min
completed: 2026-12-26
---

# Phase 6 plan 1 summary

The Official MCP Registry collector stores the latest listing per server name and reports distinct projects by repository and monorepo path. Nine synthetic records exercise the offline store.

## Performance

One task changed three files between 09:45 and 09:51 UTC on 2026-12-26.

## Task commits

- `ac324f6` implements the collector, fixtures and tests.

## Decisions made

- Preserve source dates separately from the first observation, latest check and content collection. A replay checks the project again without replacing identical listings.
- Fetch outside DuckDB. A superseded attempt cannot publish over the newer run. Rows, counts and the high-water mark commit together after a complete traversal. A capped run saves partial results and keeps the previous checkpoint for safe replay with a 60-second overlap.
- Separate live and demo files leave every v1 catalog unchanged. Only the fixed registry endpoint is contacted.

## Verification

Seven focused tests passed, including duplicate pages, lifecycle changes, recovery, rollback after writes, response limits, repository normalization and offline isolation. All 59 tests passed after compilation. A two-page live check in temporary storage returned 200 listings, 194 projects and no checkpoint.

## Deviations from Plan

None. The CLI portion of DISC-04 follows in plan 06-02.

## Issues Encountered

The initial isolation test reused a deliberately invalid placeholder file for a subsequent live-mode mock. The checks now run in separate temporary directories.

## Next Phase Readiness

The secondary adapters can call `listing` and `collect` with a source-specific fetcher. No additional setup is required.

## Self-Check: PASSED
