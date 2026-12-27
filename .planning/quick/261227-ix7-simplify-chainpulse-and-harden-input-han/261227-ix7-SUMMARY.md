---
quick_id: 261227-ix7
date: 2026-12-27
status: complete
---

# ChainPulse maintainability and input review

The application has two resource directories. Both are used at runtime. No application folder needed removal. The changes preserve the database layout, command names and distinction between observation and publication dates. No runtime dependencies were added.

## Changes

- `ae9fe88` and `18c5814` route CLI commands through argparse handlers, sanitize output consistently, remove the second inventory status invocation and propagate the Python exit code. The wheel takes its dependency pins from `requirements.txt`. The build requirement now supports the existing SPDX license field.
- `fa9700b` shares download byte limits, snapshot metadata and refresh staging. A failed publication keeps the prior database and its warning marker. Parsing version boundaries separately keeps ambiguous evidence distinct from negative matches.
- `8e96c46` handles browser uploads in memory, reuses matching and ranking for a packaged fictional demo, and avoids repeated alias and change lookups. The demo no longer creates databases, patches clocks or changes the working directory. CI installs the project and checks the packaged demo in isolated Python mode.

## Input and privacy decisions

The scanner rejects duplicate JSON keys to prevent silent loss of a dependency. Malformed registry URLs and nonstandard registry ports count as skipped. Invalid repository subpaths containing nonprinting characters are excluded from canonical identities. The dashboard checks request framing and rejects incomplete bodies. On Windows it reads a size-limited body before returning an origin rejection to avoid a socket reset. Database and I/O warnings log the exception class without query strings, paths or input contents.

## Verification

- Python 3.12 compilation, dependency consistency and all 79 unit tests passed, up from 70 at `994b9bc`. All four offline examples passed. Reproduce the three-scan timeline with `python -m examples.dashboard_demo`.
- A differential check compared 17,550 generated npm and PyPI cases with the baseline. Matches and warnings agreed. The three demo reports retained their original findings, coverage and timestamps.
- Ruff 0.17.8 reported nine Python functions above complexity 10 before the change and zero afterwards. The application passed Ruff security checks. The earlier SQL warning involved fixed condition strings. The query now binds the filter directly.
- Verified the installed wheel outside the checkout on Windows using locally installed dependency versions. The installed dashboard served three demo scans, eight latest findings and all three assets. The MCP demo produced nine projects from fourteen listings. Checked launcher exit codes and a single inventory summary.
- Node syntax checks and rendering checks with a simulated DOM covered search, filters, counts, coverage and history. No interactive browser run, live source refresh or penetration test was performed.

The roadmap remains at Phase 7 planning.
