---
phase: 06-mcp-server-discovery-and-inventory
reviewed: 2026-12-26T09:59:50Z
depth: standard
files_reviewed: 9
findings:
  critical: 1
  warning: 1
  info: 0
  total: 2
status: issues_found
---

# Phase 6 code review

Reviewed both plan summaries against the diff from `7aa3fa1`. Scope included `inventory.py`, `mcp_seeds.py`, `__main__.py`, the JSON fixture, the example, README and all three changed test modules.

## Critical issues

### CR-01 — A long traversal can skip a concurrent update

**BLOCKER** in `chainpulse/inventory.py`, `collect`. A test run starting at 01:00 UTC accepted a source update from 01:10 as the checkpoint. An early page changed at 01:02 would fall outside the next 60-second overlap. Cap the observed high-water mark at the run start, preserving any later prior checkpoint. Verify the next request starts at 00:59.

## Warnings

### WR-01 — Older replay can undo lifecycle changes

**WARNING** in `chainpulse/inventory.py`, `upsert_listings`. After saving a deprecated row timestamped 01:10, an active row timestamped 01:09:30 replaced it and counted as one update. Exclude stale official rows before changing project or listing state, comparing instants across UTC offsets. Test the project ID, status and replay counters.

## Other checks

The fixed endpoints, credential scope, source isolation, byte limits, DuckDB transaction, metadata-only Docker parsing and CLI output paths are covered by the focused tests. The demo uses a temporary directory and simulated HTTP responses.
