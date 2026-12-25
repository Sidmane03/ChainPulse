---
phase: 04-pypi-and-coverage
plan: "01"
subsystem: catalogs
requires: [02-01]
provides: [PyPI OSV snapshot, per-ecosystem refresh status]
affects: [04-02]
key-files:
  created: [tests/test_pypi_catalog.py]
  modified: [chainpulse/catalog.py, chainpulse/__main__.py, requirements.txt]
requirements-completed: [PYPI-01]
completed: 2026-12-25
---

# Independent PyPI catalog

Commit 5df6218. Separate fixed public exports, files, markers and ETags share ZIP validation, withdrawal exclusion, alias grouping and atomic replacement. The packaging library normalizes PyPI names for indexing and will compare Python versions in plan 2. A 304 updates checked time without changing collected time.

Five catalog tests passed. The first public PyPI import indexed 26,808 active records and excluded 657 withdrawals. The archive includes ECOSYSTEM, version list and GIT evidence. Preserve uncertainty for unsupported evidence without inferring a match.
