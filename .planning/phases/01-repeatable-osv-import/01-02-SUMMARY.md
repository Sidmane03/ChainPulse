---
phase: 01-repeatable-osv-import
plan: 02
subsystem: ingestion
tags: [httpx, duckdb, recovery]
requires: [01-01]
provides: [explicit live refresh, visible failures, safe retries]
affects: [02]
tech-stack:
  added: []
  patterns: [bounded HTTP reads, separate mode stores, durable attempt log]
key-files:
  created: [chainpulse/live.py, tests/test_live.py, tests/test_recovery.py]
  modified: [chainpulse/store.py, chainpulse/__main__.py, tests/test_cli.py, README.md]
requirements-completed: [SYNC-02, SYNC-03]
duration: 3min
completed: 2026-12-24
---

# Phase 1 Plan 2 — Live refresh and recovery

The live store now reads fixed IDs independently of the offline snapshot. Repeating the same refresh recovers from an incomplete attempt and leaves earlier failures visible.

| Task | Commit | Observed outcome |
|---|---|---|
| Live transport | fa9ef21 | Five public responses on each of two real runs. First inserted five, second left five unchanged. |
| Recovery | 6fd370f | Abrupt child exit and pre-commit error both preserved the previous sample. A competing writer failed without interrupting the active run. |
| Examples and CLI | 9e61b29 | Status separates failed attempts from successful imports. README includes commands and expected counts. |
| Review fix | 0dfd170 | Moved bundled input loading inside the durable attempt. Added a regression check. |

## Verification

Fourteen offline tests passed. An isolated live smoke test also confirmed the stored GHSA-35jh-r3h4-6jhm matched the expected ID, retained nanosecond precision and left demo status empty. No user data was needed.

## Threat Flags

No new threat beyond the planned trust boundaries. The 2 MiB decoded limit and inactivity timeout bound normal transfers, without promising a total wall-clock deadline.

## Self-Check: PASSED

Full ecosystem discovery and lockfile matching remain in Phase 2.
