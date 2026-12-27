---
id: 261227-rbl
status: complete
date: 2026-12-27
---

# Project dashboard review

Implemented the first step of the [interface plan](../../../docs/design/ui-redesign-plan.md) and stopped for user review. Kept the main roadmap unchanged. The later scan, history, coverage and watchlist redesigns remain pending. [Backend recommendations](../../../docs/design/backend-recommendations.md) are separate and unimplemented.

- `3321f9c` records the UI sequence and backend notes.
- `ad153a2` adds shared navigation, a scan-level recommendation, a comparison strip, version grouping, search, sorting and evidence inspection. Python, data storage, ranking, CSP and API contracts are unchanged.
- `91285e1` adds an isolated browser check and [desktop and phone screenshots](../../../docs/design/previews/).

## Verification

- All 85 tests passed with `python -m unittest discover -s tests -v`. JavaScript syntax, Ruff for the browser runner and whitespace checks passed.
- The optional `python -m tests.dashboard_browser` check passed in Chrome and Edge. It exercises the demo, filters, keyboard focus and scroll return, history comparisons, coverage, watchlist switching and real uploads to a temporary history database. Mixed changes, stale warnings, zero EPSS and long names use modified test responses.
- Verified the saved Example lockfile read-only. It showed 11 findings grouped into 5, 4 and 2 across three versions. A shared CVE search returned two distinct versions. All four recorded versions remained in Coverage. A simulated load error retained the previous scan and retry succeeded.
- Inspected 1440, 1024 and 390 pixel layouts and tested overflow down to 320 pixels. Phone checks used browser viewports. No physical phone or screen reader testing was performed.
