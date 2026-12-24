---
phase: 01
slug: repeatable-osv-import
status: verified
threats_open: 0
asvs_level: 1
created: 2026-12-24
---

# Phase 1 security verification

## Trust Boundaries

The bundled JSON and OSV network responses enter DuckDB. Stored advisory text reaches a local terminal. Two pinned direct dependencies enter a project virtual environment.

## Threat Register

| Threat ID | Category | Component | Disposition | Mitigation and evidence | Status |
|---|---|---|---|---|---|
| T-01-01 | Tampering | Sample and SQL | mitigate | sample.py checks membership, ID and timestamps. store.py binds record values. test_sample.py rejects mismatches. | closed |
| T-01-02 | Spoofing | Terminal | mitigate | Fixed source URL and validated IDs. clean removes control and format characters. test_terminal_controls verifies this. | closed |
| T-01-SC | Tampering | Dependencies | mitigate | Both direct pins matched documentation and PyPI, passed slopcheck and were installed from wheels in .venv. pip check passed. | closed |
| T-01-03 | Spoofing | HTTP | mitigate | live.py restricts IDs and HTTPS origin. HTTPX verifies TLS and refuses redirects. Tests cover wrong ID and redirect. | closed |
| T-01-04 | Denial of service | Transport | mitigate | Five sequential requests, ten-second operation timeouts and a 2 MiB decoded content limit. test_live.py exercises timeout and oversize. | closed |
| T-01-05 | Tampering | Persistence | mitigate | Validation precedes publication. test_rollback_even_after_writes proves changes and checkpoint roll back together. | closed |
| T-01-06 | Repudiation | History | mitigate | Persist the attempt before input, retain failure ID and bounded reason, sanitize terminal text. test_recovery.py and test_cli.py cover failed and interrupted retries. | closed |

## Accepted Risks Log

No planned threat was closed by accepting risk. Scope is the seven planned controls. This is not a full dependency vulnerability audit or compliance certification. Local users with write access can alter the database. There is no total elapsed time limit.

## Security Audit Trail

| Audit date | Total | Closed | Open | Method |
|---|---|---|---|---|
| 2026-12-24 | 7 | 7 | 0 | Inline source review and tests |

## Sign-Off

Verified against the Phase 1 threat register on 2026-12-24.
