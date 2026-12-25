---
phase: 05-dashboard-and-project-trends
plan: "02"
requirements-completed: [UI-01, UI-02, UI-03, HIST-01, HIST-02, DEMO-01]
---
# Local dashboard

The new dashboard command serves a browser interface and accepts local scans at 127.0.0.1. The project and date pickers switch between saved reports and the isolated demo. Overview keeps CLI rank order, filters and evidence. Scan history shows the baseline, changes and prior evidence. Coverage shows saved version paths, counts, source timestamps and warnings.

- e1ef303 retains matching ranges alongside listed releases.
- 740e50f adds the local server, assets, tests and walkthrough.
- 831570b fixes handler typing and a Windows connection reset on a rejected POST.

The browser request limit is 16 MiB. The CLI remains available for larger files. No infrastructure or runtime dependencies were added.
