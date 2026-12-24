---
phase: 02-first-npm-project-report
plan: 01
subsystem: ingestion
provides: [npm catalog, transitive alias lookup]
key-files:
  created: [chainpulse/catalog.py, tests/test_catalog.py]
  modified: [chainpulse/__main__.py]
requirements-completed: [DATA-01, DATA-02]
completed: 2026-12-24
---

# npm catalog

842fc01 implemented atomic snapshot replacement and active alias groups. 29a052b added npm-refresh. Three tests passed for transitive aliases, related IDs, withdrawn or departed records, invalid archives and HTTP revalidation. The downloaded OSV npm export (225,782,722 bytes) imported 234,073 active records and excluded 780 withdrawals. A local two-package lookup returned 17 candidate records before version filtering. Raw package evidence remains in DuckDB. No ZIP member paths are extracted.

## Self-Check: PASSED

Rebuilds use temporary disk space on the same volume. The input limits and conditional refresh are documented in the phase research and user guide.
