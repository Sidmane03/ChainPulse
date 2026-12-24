---
phase: 01-repeatable-osv-import
plan: 01
subsystem: ingestion
tags: [python, duckdb, osv]
requires: []
provides: [offline import, atomic replay, local inspection]
affects: [01-02]
tech-stack:
  added: [duckdb, httpx]
  patterns: [fixed sample, transactional publication]
key-files:
  created: [chainpulse/sample.py, chainpulse/store.py, chainpulse/__main__.py, chainpulse/data/npm.json, README.md]
  modified: []
key-decisions: ["Use UTC ISO strings to avoid Windows timezone database dependency"]
requirements-completed: [SYNC-01, SYNC-02]
duration: 4min
completed: 2026-12-24
---

# Phase 1 Plan 1 — Offline sample

Five public advisories persist in DuckDB and can be inspected offline. Tests reopen the database, reverse JSON key order and change two records with the same timestamp.

| Task | Commit | Result |
|---|---|---|
| Sample and dependencies | 1557c7a | Five attributed records, validation and virtual environment |
| Persistence | 3d27a25 | Atomic comparison, no writes on replay |
| Inspection | be0eed3 | CLI and local walkthrough |

## Verification

Six tests passed using python -m unittest discover -s tests -v. pip check passed. Separate CLI processes verified empty status, import, lookup, repeated refresh and unknown ID handling.

## Deviations and issues

DuckDB TIMESTAMPTZ conversion failed on this Windows installation because Python lacked Asia/Calcutta zone data. Store local times as ISO UTC strings ending in Z and retain source strings without truncation. No new dependency needed.

## Self-Check: PASSED

Next, reuse refresh with an HTTPX loader and test interruption handling.
