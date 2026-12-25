---
phase: 04-pypi-and-coverage
plan: "02"
subsystem: reports
requires: [04-01, 03-02]
provides: [Python pin scanning, mixed report, coverage counts, offline example]
affects: [05]
key-files:
  created: [chainpulse/pypi.py, chainpulse/versions.py, tests/test_pypi.py, tests/test_coverage.py, examples/coverage_demo.py]
  modified: [chainpulse/npm.py, chainpulse/catalog.py, chainpulse/report.py, chainpulse/triage.py, chainpulse/__main__.py, tests/test_pypi_catalog.py, README.md]
requirements-completed: [PYPI-02, COVER-01]
completed: 2026-12-25
---

# Python matching and mixed coverage

- af697d4 extracted OSV boundary handling to chainpulse/versions.py to avoid duplicating interval logic. SemVer and PEP 440 retain separate version comparators.
- fb48616 added mixed observations, per-source status and coverage counts. Single npm inputs retain their original fields.
- 48c813a clarified unsupported Git evidence and conflicting boundaries. 0736072 added documentation and the offline coverage demonstration.
- 07b268b fixed recovery when prior catalog metadata cannot be read.

All 45 tests passed. Coverage is per distinct observed name and recorded version per ecosystem. Unsupported entries are counted separately. Only complete scans should contribute to the Phase 5 baseline. Historical reports predate some fields and must remain unchanged.
