---
phase: 02-first-npm-project-report
verified: 2026-12-24
status: passed
score: 5/5
requirements: [DATA-01, DATA-02, NPM-01, NPM-02]
---
# Phase 2 verification

1. The OSV npm export imported 234,073 active records and excluded 780 withdrawals. A second public refresh reported unchanged. The example contained four distinct versions covering nested and scoped entries.
2. Explicit lists, introduced and fixed boundaries, prereleases, gaps, limits and inclusive last affected versions passed in test_npm.py. The fixed release dropped out of the scoped fixture.
3. The grouped report retained two matching sources as one finding, kept a related finding separate and excluded the other package's evidence.
4. A withdrawal without package metadata removed that source from the next snapshot. An absent advisory also disappeared.
5. Three dated scans retained earlier observations, including an unmatched version, after the input changed. JSON inspection showed eleven full snapshot findings versus three in the intentionally limited demo.

All 24 tests passed with the project Python. Pyright, Ruff and pip check passed. No schema drift was detected. Test inputs are synthetic and public. No personal project was scanned.

## Handoff

Use [README](../../../README.md) to reproduce. Phase 3 can use the local candidate records in chainpulse/catalog.py and the per-source matches in chainpulse/report.py. Keep missing scores explicit and preserve historical reports. Do not interpret the order of Phase 2 findings as a risk ranking.
