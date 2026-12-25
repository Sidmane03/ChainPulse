---
phase: 04-pypi-and-coverage
reviewed: 2026-12-25
depth: standard
status: passed
---

# Phase 4 review

Reviewed changes since 772d40d in chainpulse/__main__.py, chainpulse/catalog.py, chainpulse/npm.py, chainpulse/pypi.py, chainpulse/report.py, chainpulse/triage.py, chainpulse/versions.py, requirements.txt, tests/test_coverage.py, tests/test_pypi.py, tests/test_pypi_catalog.py, examples/coverage_demo.py and README.md.

- Fixed a recovery gap where unreadable prior metadata prevented the recommended refresh. A test exercises unconditional replacement via a validated download.
- Checked both matchers for unsupported Git evidence, invalid lists, ambiguous event boundaries and definite positive evidence. The shared implementation preserves source events and exact listed spellings.
- Checked local-only scan paths, skip redaction, alias separation, withdrawal and immutable scan history. The demo uses a temporary directory. No project data goes to remote endpoints.
- Operational limits remain intentional. Trusted local imports must contain full exports. A supplied catalog can be unavailable in a mixed report. If none are readable the scan exits with an error.

No outstanding critical or warning findings. Ruff and Pyright passed after changes.
