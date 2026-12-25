---
phase: 03-explainable-triage
verified: 2026-12-25
status: passed
score: 3/3
requirements: [INTEL-01, INTEL-02, INTEL-03, RISK-01, RISK-02]
---

# Phase 3 verification

1. **Independent sources and provenance.** Live kev-refresh stored 1,867 entries released 2026-12-23. Live epss-refresh stored 434,330 scores dated 2026-12-25. A scan of examples/package-lock.json against the existing npm snapshot returned 11 findings across four versions with dates, reasons and source IDs. tests/test_feeds.py checks recovery and tests/test_triage.py checks package overrides, CVSS v2, v3 and v4, source conflicts, alias isolation and dated JSON history.
2. **Missing evidence.** The offline run displays a synthetic OpenSSF example without a CVE first. Tests distinguish zero from absent or malformed evidence, preserve last good data on failure and label unavailable first loads. The original limited demo excludes live data.
3. **Deterministic policy.** Running `python -m examples.triage_demo` produced identical findings on replay. Changing only B's EPSS from 0.2% to 34% moved B ahead of A on severity. The first two positions were unchanged. Tests also cover band boundaries, exact probability, ties and per-CVE ranking.

All 34 tests passed, including the previous 24. Ruff, Pyright, pip check and git diff --check passed. No new service or change to existing history schema. Only repository examples were scanned.

## Handoff

[CLI guide](../../../README.md) · [Policy decisions](03-CONTEXT.md). Phase 4 can reuse the evidence and enrichment logic with exact Python pins. Keep previous reports intact and preserve attribution and incomplete flags.
