# ChainPulse interface plan

## 1. Project dashboard and finding evidence

**Review point** — Run the local dashboard and inspect the desktop and phone previews before starting step 2. All changes in this increment are presentation, interaction or tests. The existing history, coverage, upload and ecosystem workflows remain available through the shared navigation.

Start with the question a developer has after a scan. Which dependency deserves attention first, and what supports that choice?

- Use the first ranked match in the selected scan. Explain the signal in plain language and give a direct path to evidence. Keep this recommendation stable while searching or sorting.
- Keep the selected project, observation date, demo status, scope and coverage visible. Show changes against the previous complete scan in one line. Preserve access to evidence from the older scan when a finding disappears.
- Show dependency, priority and a source summary together. Include change only when comparable. Keep a single toolbar for search, filters and ordering, following the [Carbon data table guidance](https://carbondesignsystem.com/components/data-table/usage/). Put priority counts inside filters.
- Filter records before grouping exact versions. Retain the server's order inside each group. Show the strongest matching priority, mixed changes when applicable and a way to inspect every match. Searching an advisory ID should reveal the matching records.
- Open evidence in context with a native dialog. Make it full screen on phones. Keep the close control reachable, support Escape and return focus to the opener, following the [WAI dialog pattern](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/).
- Separate what a file records, what the source reports and what remains unknown. Keep technical identifiers, paths, signal dates, ranges and scores available for verification. Treat missing estimates separately from zero.

**Architecture** — Keep the existing local Python server, CSP, vanilla assets and DuckDB. Group and filter the selected report in memory. This preserves historical ordering and avoids writes, network calls, runtime dependencies and changes to the ranking policy. Use the server's completeness and freshness flags at the time of observation. A saved report should not become incomplete as the clock advances.

**Acceptance** — Check the offline Atlas demo, a multi-advisory lockfile, incomplete and baseline scans, empty lists, keyboard operation, mobile layout, form submission and workspace switching. Verify that every displayed reason and path belongs to the selected finding. See [backend recommendations](backend-recommendations.md) for future data work.

## 2. Scan, history and coverage

After dashboard feedback, make input validation, scan selection and coverage gaps easier to act on. Link skipped inputs to specific next steps and show which complete observation sets the baseline. Preserve the upload limit, exact pins, local processing and historical evidence. Verify using a sequence of complete, partial and complete scans, including changes in input scope.

## 3. Ecosystem watchlist

Give package alerts a distinct workspace with advisories first and shared dependencies alongside. Keep the difference between a package alert and an exact project match explicit. Retain existing filters, ordering and drill-down. Verify capped results, missing download estimates and independent project filters before adding any claims about total matches.

## 4. Cross-view review

Check navigation, terminology, contrast, keyboard order, small screens, zoom, long identifiers, offline operation and errors across the approved screens. Recheck a real project alongside the fictional demo. Keep future inventory and monitoring features out of navigation until the relevant workflows exist.
