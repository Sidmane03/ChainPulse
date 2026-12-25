# Phase 5 research

- report.scan saves immutable JSON including dependencies, coverage, warnings, source dates and ranked findings. Reuse this data with read-only queries between writes. The local history includes older reports without coverage_counts. Count and disclose these and exclude them from comparisons. Never enrich a past observation with today's data.
- Compare only adjacent complete reports of one project. Match exact ecosystem, name, recorded version and any shared explicit ID, group or alias. Use the earlier evidence for disappeared rows. Warn when input scope changes. Preserve triage.ORDER and missing values.
- Reuse the example pattern of temporary catalogs before starting the HTTP listener. Freeze the fixture clock and use fictional identifiers. This avoids aging data, downloads and mixing local and sample history.
- A loopback Python handler with fixed routes and local assets can serve the existing CLI and a browser. Restrict writes to explicit same-origin scans of supplied contents. No filesystem path from HTTP, no external scripts or automatic network lookups. A new web stack or schema would duplicate existing functionality.
