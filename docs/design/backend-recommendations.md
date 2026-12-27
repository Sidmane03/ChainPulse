# Optional backend work for the UI

The project dashboard uses the existing responses. No schema, endpoints, ranking rules or collection schedules change in this increment.

## Project labels

`GET /data` returns project identifiers and the selected report's input references. The scan form already uses a supplied name as the project key. CLI scans without a name may use a directory-derived UUID. Changing that key would split history.

If renaming is needed, store an optional display name keyed by the existing project ID. Return labels alongside the current project list with a filename-only fallback for unnamed projects. Preserve old clients, prevent accidental path disclosure and test duplicate labels. Until then the UI can shorten UUIDs and show the full key in project details.

## Advisory text

Project findings already contain `reason`, `driver`, `evidence` and `sources[].summary`. A second priority reason or title field would duplicate available information. Preserve nulls and historical source snapshots. For future source-specific titles, retain provenance and fall back to the recorded signal for old scans.

## Watchlist results

The current handler supplies a limit of 100 and accepts server-side filters and sorting. Before adding paging, return a filtered total and a stable cursor scoped to the snapshot, filters and ordering. Keep snapshot totals separate. Test ties, fewer than 100 matches, a full page, a second page and a refresh between requests.

## Demo selection

The server automatically selects the fictional demo for an empty history. It also supports an explicit demo launch. If a dedicated first-run page is desired, expose the selection mode so the browser can distinguish those cases without guessing. Keep the demo available offline.
