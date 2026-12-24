---
phase: 02
slug: first-npm-project-report
status: verified
threats_open: 0
asvs_level: 1
created: 2026-12-24
---
# Phase 2 security review

## Trust boundaries and threat register

| Threat | Component | Disposition | Evidence |
|---|---|---|---|
| T-02-01 | Archive | Mitigated | Fixed HTTPS export, no extraction, byte and member limits, temporary staging. Invalid ZIP test preserves the last catalog. |
| T-02-02 | Identity | Mitigated | Only explicit active aliases join. Related and withdrawn records tested. |
| T-02-03 | Project privacy | Mitigated | Scan reads local inputs only. No package execution. Tests verify credentials in resolved URLs do not enter reports. |
| T-02-04 | Output | Mitigated | Terminal control filtering and JSON escaping. Missing version evidence and skipped entries mark coverage incomplete. |
| T-02-SC | Dependency | Mitigated | SemVer pin checked against PyPI and project links. pip check passed. |

## Accepted Risks Log

No planned control waived. A user-supplied local export must be trusted and complete. Scan history contains local paths and dependency names.

## Security Audit Trail

2026-12-24 — Inline review of five planned controls, all closed. No independent audit or compliance certification.
