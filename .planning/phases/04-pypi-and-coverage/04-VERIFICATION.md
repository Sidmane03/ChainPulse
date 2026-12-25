---
phase: 04-pypi-and-coverage
verified: 2026-12-25
status: passed
score: 3/3
requirements: [PYPI-01, PYPI-02, COVER-01]
---

# Phase 4 verification

1. **Independent refresh and exact matching.** The public PyPI export contained 26,808 active advisories and 657 withdrawals. A second refresh returned unchanged while advancing check time only. tests/test_pypi_catalog.py verifies alias isolation, failed publication, recovery and independence from npm. tests/test_pypi.py exercises normalization, equivalent releases, prereleases, epochs, affected lists, fixed boundaries, unsupported input and ambiguous events.
2. **Mixed projects.** tests/test_coverage.py verifies that the same package, version and advisory group yield separate findings across ecosystems. Repeated Python lines preserve locations without inflating counts. History retains both input paths and earlier reports. Scanning the repository requirements file against local catalogs returned four checked pins, one uncertain pin and no Python findings. The DuckDB pin had Git evidence in PYSEC-2024-203 that could not be resolved from a version. A mixed check with examples/package-lock.json also returned 11 npm findings. These checks used temporary history.
3. **Complete and incomplete zero.** The offline coverage demo produced 2, 1, 0 and 0 findings in order. Only the last scan was incomplete. Missing, stale, failed and unreadable catalogs and unsupported ranges are covered in tests.

All 45 tests passed, including all 34 earlier tests. The ranking replay, coverage demo, pip check, Ruff, Pyright and git diff --check passed. The existing history table needs no migration.

## Handoff

[CLI guide](../../../README.md). Phase 5 can consume inputs, catalogs, coverage_counts and ecosystem tags in saved reports. Older reports may lack those fields. Phase 5 has not started.
