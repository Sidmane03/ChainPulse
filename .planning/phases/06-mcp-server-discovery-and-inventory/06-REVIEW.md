---
phase: 06-mcp-server-discovery-and-inventory
reviewed: 2026-12-26T10:02:15Z
depth: standard
files_reviewed: 9
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
status: clean
resolved: [CR-01, WR-01]
---

# Phase 6 code review

Reviewed both plan summaries against the diff from `7aa3fa1`. Scope included `inventory.py`, `mcp_seeds.py`, `__main__.py`, the JSON fixture, the example, README and all three changed test modules.

## Resolved findings

### CR-01 — A long traversal can skip a concurrent update

**BLOCKER** in `chainpulse/inventory.py`, `collect`. A test run starting at 01:00 UTC accepted a source update from 01:10 as the checkpoint. An early page changed at 01:02 would fall outside the next 60-second overlap. Cap the observed high-water mark at the run start, preserving any later prior checkpoint. Verify the next request starts at 00:59.

The fix in `2a6ba58` caps the next watermark. The slow traversal test now verifies the exact next query.

### WR-01 — Older replay can undo lifecycle changes

**WARNING** in `chainpulse/inventory.py`, `upsert_listings`. After saving a deprecated row timestamped 01:10, an active row timestamped 01:09:30 replaced it and counted as one update. Exclude stale official rows before changing project or listing state, comparing instants across UTC offsets. Test the project ID, status and replay counters.

The same commit ignores older observations before changing either table. A regression test uses different UTC offsets and a different repository to verify that the newer listing survives.

## Other checks

The fixed endpoints, credential scope, source isolation, byte limits, DuckDB transaction, metadata-only Docker parsing and CLI output paths are covered by the focused tests. The demo uses a temporary directory and simulated HTTP responses. Progress reporting in `e7dd555` is limited to page and row numbers on stderr. No findings remain open.
