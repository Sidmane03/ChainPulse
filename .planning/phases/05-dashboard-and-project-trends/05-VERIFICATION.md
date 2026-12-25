---
phase: 05-dashboard-and-project-trends
verified: 2026-12-25
status: passed
score: 4/4
requirements: [UI-01, UI-02, UI-03, HIST-01, HIST-02, DEMO-01]
---
# Phase 5 verification

1. **Triage and inspect.** Headless Edge rendered the demo at desktop and phone widths. Combined npm, Known exploited, KEV Listed and Malicious No reduced eight findings to relay-router. The drawer showed both sources and fix 3.1.5. Search produced an empty result and Reset restored all eight. A separate local scan of examples/package-lock.json used the existing public catalogs. The browser showed 11 findings and the first linked to OSV with a 6.10.3 fixed boundary.
2. **Project history.** The fixture produced seven then eight findings across complete scans. Two appeared, six persisted and one disappeared. Earlier evidence showed legacy-cart 1.0.0. Automated tests cover alias changes, project separation, differing versions and immutable observations.
3. **Incomplete and baseline.** Browser checks opened the incomplete middle scan, inspected the skipped Python line and returned to the first baseline. A headless Chrome check submitted two Python files to a disposable local server and verified that reaching the fixed boundary produced zero matches and one disappearance.
4. **Offline reproduction.** Run the [walkthrough](../../../README.md#open-the-local-dashboard) or python -m examples.dashboard_demo. The demo uses no credentials, external services or LLM.

All 52 unittest cases passed including the 45 previous cases. The three HTTP tests passed again independently. Ruff, Pyright, pip check, JavaScript syntax, GSD key links and schema drift checks passed. Browser checks used temporary local test tooling. The desktop browser integration was unavailable. No production deployment or MCP collection was attempted.
