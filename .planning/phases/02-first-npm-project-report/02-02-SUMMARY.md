---
phase: 02-first-npm-project-report
plan: 02
subsystem: reporting
requires: [02-01]
provides: [v3 lockfile reader, local npm reports, dated scan history]
key-files:
  created: [chainpulse/npm.py, chainpulse/report.py, tests/test_npm.py, tests/test_report.py, examples/package-lock.json]
  modified: [chainpulse/__main__.py, requirements.txt, README.md]
requirements-completed: [NPM-01, NPM-02]
completed: 2026-12-24
---

# Phase 2 Plan 2 — First npm report

Phase 2 commits 2e3de4c and e3fd3d0 added exact-version matching, inspection and history.

The CLI reads a v3 lockfile without installing or contacting registry packages. A stable local project ID or an explicit user ID ties each saved report to its earlier observations. Each source match gives its version evidence. Unknown range types and unsupported sources generate gaps. The bundled example returned three demo matches and eleven matches in the full 2026-12-24 snapshot. Results will vary as public records change.

## Verification

24 tests passed. Pyright found no application or test diagnostics and Ruff passed. Direct and conditional public refreshes succeeded. JSON inspection showed four distinct package versions and no skipped entries for the full example.

## Self-Check: PASSED

The earlier store diagnostics were corrected in 1f398c4, cc335b5 and 75d5136. Ranking and score enrichment are reserved for Phase 3.
