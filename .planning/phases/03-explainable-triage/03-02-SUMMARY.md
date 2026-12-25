---
phase: 03-explainable-triage
plan: "02"
subsystem: reports
requires: [03-01]
provides: [Ranked npm findings, attributed evidence, reproducible priority change]
affects: [04, 05]
key-files:
  created: [chainpulse/triage.py, tests/test_triage.py, examples/triage_demo.py]
  modified: [chainpulse/report.py, requirements.txt, README.md, chainpulse/feeds.py, chainpulse/__main__.py, tests/test_feeds.py]
requirements-completed: [INTEL-01, INTEL-02, INTEL-03, RISK-01, RISK-02]
completed: 2026-12-25
---

# Ranked npm reports

Commits e6ac058 and 83e75e0 added per-CVE evidence, triage-v1 ranking, text and JSON explanations, tests and an isolated demo. c732846 addressed review findings around snapshot metadata and display. Source-only matching prevents an unrelated alias from contributing a malicious report or score. The cvss dependency handles three generations of scoring vectors. The scan stores the policy, dated feeds and ordered findings with the existing JSON report. Existing historical rows stay unchanged.

All 34 tests, the offline replay, pip check, Ruff and Pyright passed. Older reports lack triage fields. Future consumers should account for those records.
