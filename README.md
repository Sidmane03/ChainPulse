# ChainPulse

Check an npm v3 lockfile, exact Python pins, or both against local OSV catalogs. Each finding links to the source and shows why the version matched. An input records a dependency version. It cannot establish installation, runtime reachability or compromise.

## Run locally

From the repository root with Python 3.12 in PowerShell, install the dependencies once.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$py = ".\.venv\Scripts\python.exe"
```

Existing installations should repeat the pip install command to pick up the Python `packaging` library. In a new terminal set `$py` again or use the interpreter path directly. Install only ChainPulse's own dependencies. The scanner never installs packages from the input files.

## Explore the MCP server inventory

Try the five synthetic sources without network access. The example has 14 listings for nine projects. Four listings point to the same notes repository. The two reference servers share a repository but use different directories.

```powershell
& $py -m chainpulse inventory-refresh --offline
& $py -m chainpulse inventory-status --demo --json
& $py -m chainpulse inventory-show demo.example/notes --demo
& $py -m examples.inventory_demo
```

The offline commands use `.chainpulse/inventory-demo.duckdb`. The standalone example works in a temporary directory and simulates HTTP 429 to show how the last successful data survives a failed refresh.

To try a limited live refresh and inspect locally saved results, run

```powershell
& $py -m chainpulse inventory-refresh --source official reference --max-pages 2
& $py -m chainpulse inventory-status
& $py -m chainpulse inventory-show filesystem
```

Omit `--source` to collect all five sources. The available names are `official` ([Official MCP Registry](https://modelcontextprotocol.io/registry/registry-aggregators), CC0 1.0 metadata), `reference` ([reference servers](https://github.com/modelcontextprotocol/servers)), `docker` ([archived Docker registry](https://github.com/docker/mcp-registry), historical data), `awesome` ([Awesome MCP Servers](https://github.com/punkpeye/awesome-mcp-servers)) and `npm` (the first 250 [npm search results](https://registry.npmjs.org/-/v1/search?text=mcp-server&size=250)). Secondary listings are discovery leads. Their presence does not verify that a package implements MCP or is still maintained. A missing entry in a later search does not imply deletion. Only explicit lifecycle changes update a listing's status.

The first full Official Registry refresh can take several minutes. A cap saves partial results and leaves the previous checkpoint intact. Rerun without `--max-pages` to finish. Subsequent full refreshes replay the last minute of source updates to cover timestamp boundaries. A failed source returns a nonzero exit code after the other sources finish. Check the latest warnings before retrying. The optional `GITHUB_TOKEN` environment variable is used only for the GitHub REST request for reference servers.

The live store is `.chainpulse/inventory.duckdb`, separate from advisory catalogs and scan history. Run one refresh at a time. Project counts combine GitHub and GitLab links by repository and subdirectory. Package counts include a type once per listing, so a project can contribute more than once. Look up a project by its ID or any of its listing names. Remote-only projects appear as `hosted_service`. Bundles, container images and Cargo packages are inventory metadata only. `pending_manifest` means dependency collection has yet to run. ChainPulse never contacts listed remote servers, downloads their packages or runs their commands.

## Open the local dashboard

After setup, run this from the repository root. No login, deployment or online refresh is needed to try the example.

```powershell
.\.venv\Scripts\python.exe -m chainpulse dashboard --demo
```

Open [ChainPulse on this computer](http://127.0.0.1:8765/). Keep the terminal running and press Ctrl+C to stop. If the port is busy, append `--port 8766` and use the address printed in the terminal. Without `--demo`, the dashboard starts with your most recent local project, falling back to the demo if history is empty.

### A two-minute walkthrough

1. **Overview** opens Atlas Checkout, a limited fictional project. Its latest scan checks 12 versions and shows eight findings. Open `atlas-sync@1.0.4` to see why a malicious package report ranks first even without a CVE. Choose **Guide** for the ranking rules.
2. Filter to npm and KEV **Listed**. Open `relay-router@3.1.2`. Two advisories share a CVE, so you see one finding. The matching range reports a fix at 3.1.5. Reset the filters to see all eight findings.
3. **Scan history** starts with seven findings on December 10. December 11 skips an unsupported Python constraint. December 12 compares against December 10 and shows two new, six persistent and one no longer observed. Select the earlier dates to inspect the baseline and the incomplete scan.
4. Choose **No longer observed** on the latest overview. The old report matched `legacy-cart@1.0.0`. **Coverage** shows 2.0.0 in the newer lockfile at the reported fixed boundary. In general a disappearance can reflect a change in inputs or advisories. It cannot prove remediation.

Run `python -m examples.dashboard_demo` with the environment activated to reproduce the counts in a terminal. [The example](examples/dashboard_demo.py) builds both input files, OSV records, KEV and EPSS fixtures with a frozen clock in a temporary directory. The dashboard retains the example reports in memory separately from personal scans. All demo IDs, package names, dates and scores are fictional. Only real reports link out to advisory pages.

### Inspect your project

Refresh local snapshots as shown below, then choose **New scan**. Enter a stable project name and select a package-lock.json v3, a requirements.txt with exact pins, or both. Repeat with the same name and input scope for a meaningful comparison. Use the project title to switch projects. The date menu selects a saved scan. Reload to pick up new CLI scans. The dashboard shows source dates and warnings captured at scan time. It never refreshes feeds automatically.

The browser sends UTF-8 file contents to the loopback server on this computer. The request limit is 16 MiB including JSON encoding. Use the CLI for larger files. The server reads temporary files with standard filenames and discards them after scanning. Saved reports retain dependency observations, input references and evidence. Keep the service on a trusted local machine. Anyone with local access can read reports. There is no account system.

The Python server uses built-in HTTP support and local browser assets. It binds to 127.0.0.1 and reuses the existing scanner and DuckDB snapshots. No separate web runtime or database service is required. History compares the same project, ecosystem, package, recorded version and overlapping advisory identifiers or aliases. Counts use the original priorities. Reports created before coverage tracking remain in the database and are excluded from the dashboard.

## Check a project

Try the offline example first. It uses the five bundled records and a synthetic lockfile. Expect four package versions and three findings. The report explicitly labels coverage as incomplete.

```powershell
& $py -m chainpulse scan examples/package-lock.json --demo
```

For current npm coverage, refresh the public [OSV npm archive](https://storage.googleapis.com/osv-vulnerabilities/npm/all.zip), then run a local scan. Replace the example path with your authorized project's lockfile.

```powershell
& $py -m chainpulse npm-refresh
& $py -m chainpulse kev-refresh
& $py -m chainpulse epss-refresh
& $py -m chainpulse scan examples/package-lock.json
& $py -m chainpulse scan examples/package-lock.json --project example --json
```

Only `npm-refresh` contacts OSV in this workflow. It checks the saved ETag and rebuilds the catalog when the snapshot changes. The initial archive was about 226 MB. Allow a few GB of free disk space while rebuilding. An existing download can be used with `npm-refresh --archive path/to/all.zip`. Use a complete, trusted npm export. A valid subset would replace the entire catalog. Failed imports retain the previous catalog. Withdrawn and absent records no longer contribute to active findings.

### Check Python or a mixed project

Try the synthetic example offline. It creates disposable catalogs, feeds and history in a temporary directory. Expect two findings for the same name across ecosystems, one for a Python prerelease, then zero at the fixed boundary. Adding an unsupported constraint still produces zero findings but makes coverage incomplete.

```powershell
& $py -m examples.coverage_demo
```

For current data, refresh the [OSV PyPI export](https://storage.googleapis.com/osv-vulnerabilities/PyPI/all.zip) independently. Refresh KEV and EPSS as above for ranking. Mixed scans also use the npm catalog.

```powershell
& $py -m chainpulse pypi-refresh
& $py -m chainpulse scan requirements.txt
& $py -m chainpulse scan --requirements path/to/pins.txt --json
& $py -m chainpulse scan path/to/package-lock.json --requirements path/to/requirements.txt --project my-app
```

Only the refresh commands contact public sources. For an offline import, use `pypi-refresh --archive path/to/all.zip` with a trusted complete PyPI export. Each ecosystem has its own replaceable DuckDB file and independent alias groups. A successful unchanged HTTP check advances the last check time while preserving collection time. Refresh one writer per catalog at a time.

ChainPulse reads plain `name==version` lines in UTF-8. Blank lines and comments are ignored. [Python packaging](https://packaging.pypa.io/en/stable/utils.html) normalizes names, so `Demo.Lib` and `demo_lib` match `demo-lib`. The report keeps the recorded version spelling and line numbers. [Python version ordering](https://packaging.python.org/en/latest/specifications/version-specifiers/) applies to listed versions and OSV ECOSYSTEM ranges. For example, `2.0rc1` precedes a fix at `2.0.0`, while `2.0` equals that boundary. npm uses its own SemVer rules.

The scanner skips ranges, wildcards, extras, markers, editable installs, URLs, includes, options and multiline requirements. It reports line numbers and reasons without echoing skipped Python lines. It never follows includes or infers unlisted dependencies. A pin describes a recorded version, even if the full file could not be installed.

### Read coverage before interpreting zero findings

Each ecosystem has its own `coverage_counts` in JSON. Repeated occurrences of the same normalized name and recorded version share an observation. The three version counts sum to `versions`. Skips count rejected input entries separately.

| Count | Meaning |
|---|---|
| Checked | ChainPulse could evaluate the recorded version against the snapshot. |
| Uncertain | Some evidence could not be evaluated, such as a Git commit range. Confirmed matches still appear. |
| Unchecked | The ecosystem catalog was unavailable. |
| Skipped | A lockfile entry or Python line was unsupported. |

Read `incomplete` and source warnings alongside counts. A failed refresh retains the last good catalog with a warning. An OSV check older than 48 hours, no supported versions in a supplied file, skipped entries or unresolved evidence also mark the report incomplete. Mixed scans keep usable findings when one catalog is unavailable. With no readable catalog for any requested ecosystem, the command exits nonzero without saving an empty scan.

### Which findings come first?

Read the priority and reason above each advisory. The labels describe the order for investigating recorded versions. The evidence cannot tell you whether the package ran or whether your project was compromised.

| Priority in order | Why it appears here |
|---|---|
| Malicious | A matching [OpenSSF](https://github.com/ossf/malicious-packages) MAL report via OSV, even without a CVE. |
| Known exploited | CISA lists a matching vulnerability identifier (CVE) in its [Known Exploited Vulnerabilities catalog](https://github.com/cisagov/kev-data). |
| High | [FIRST EPSS](https://www.first.org/epss/) estimates at least a 10% chance of exploitation in the wild over the next 30 days. |
| Medium | EPSS is at least 1% and below 10%. |
| Review | Likelihood is unknown. Inspect the advisory before moving to low-likelihood findings. |
| Low | EPSS is below 1%. A low estimate still warrants review. |

The 10% and 1% boundaries are ChainPulse policy choices. They let severity decide between similar likelihoods. Under `triage-v1`, higher [CVSS](https://www.first.org/cvss/user-guide) severity wins within a likelihood band, then higher exact EPSS. Missing scores sort after known values within that comparison. Package, version and group ID settle ties alphabetically. Within KEV, severity precedes exact likelihood. Within malicious reports, the same remaining rules apply.

Each CVE is ranked separately. The best-ranked CVE drives its group, and the report shows the other candidates too. Only matching records contribute scores. A package-specific CVSS vector takes precedence over record-level severity. ChainPulse uses [cvss](https://pypi.org/project/cvss/) to read vectors, preferring v4.0, then 3.1, 3.0 and 2.0, then the highest score for that version. JSON preserves vectors and sources. Unknown and numeric zero are distinct. EPSS describes a CVE across the population, so the percentage does not estimate your project's chance of compromise.

### Reproduce a priority change offline

```powershell
& $py -m examples.triage_demo
```

This temporary, synthetic example leaves your databases untouched. It replays the same four findings, checks the order and reasons, then changes just one score. A (35%, severity 6.5) starts ahead of B (0.2%, severity 9.8). Raising B to 34% puts both in the high band, so B moves ahead on severity. The malicious report and KEV entry stay first and second. The original five-record `--demo` stays isolated from live feeds and shows unknown enrichment.

### Refresh and recovery

The two new commands download the complete public [CISA JSON mirror](https://github.com/cisagov/kev-data) and [FIRST daily CSV](https://www.first.org/epss/data.html) independently. Scans read only local snapshots. To import trusted complete exports offline, use `kev-refresh --file path/to/kev.json` or `epss-refresh --file path/to/scores.csv.gz` (plain CSV also works). A valid subset can replace a full snapshot. Run one refresh per feed at a time.

Each refresh validates the input before replacing its own DuckDB file in `.chainpulse`. A failed command returns nonzero. Retry the same command. Scans display the previous snapshot with a warning, or unknown if none exists. A missing KEV entry means “not listed” only in a readable snapshot. An absent EPSS row has unknown likelihood. Source dates and local collection times are separate. After 48 hours, ChainPulse warns about old EPSS scores or a KEV copy that has not been refreshed. A feed warning on a scan with CVEs marks it incomplete. Inspect `feeds`, `policy`, and each finding's `driver`, `evidence`, `reason` and `sources` in JSON. Refreshes leave previously saved scans unchanged.

### Interpreting results

- The report groups matches by package, recorded version and explicit advisory aliases. Related IDs alone never merge. Inspect the listed versions or SemVer events and individual source URLs. A fix for one advisory may still leave other matches.
- ChainPulse checks exact SemVer versions in `packages`, including nested, scoped, development and optional entries. A package's explicit name takes precedence over its installation alias. Entries without a resolved URL are assumed to be registry packages. Only public npm and Yarn registry hosts are recognized when a URL is present.
- Links, local or Git sources, unrecognized registry hosts, unsupported versions and unresolved range evidence generate warnings. OSV explicit lists and SEMVER ranges are supported. A zero count with gaps requires further review. Refresh timestamps describe the local copy, which can become stale.
- Scan runs do not install dependencies, execute package code or upload project files. Exit 0 means a report was generated, even with findings or coverage gaps. Input or storage failure returns nonzero. Check `incomplete` in JSON before interpreting results.

### Local history

Each scan appends a JSON snapshot to the `scans` table in `.chainpulse/history.duckdb`. It includes the CLI input path or browser input filename, observation time, project identifier and type, catalog metadata, package versions, dependency paths, skipped entries and findings. Registry URLs from the input are omitted. Keep reports private. Use a consistent `--project` value across directory moves. Otherwise the CLI derives the project ID from the primary file's parent directory.

The replaceable catalogs are `.chainpulse/npm.duckdb` and `.chainpulse/pypi.duckdb`. The `inputs` and `catalogs` fields preserve per-ecosystem provenance. The legacy `input` and `catalog` fields refer to the primary file, which is the npm lockfile in a mixed scan. Keep the same `--project` value when combining files from different directories. All local databases are ignored by Git. Run from the repository root to reuse the same stores. The data comes from [OSV and its upstream contributors](https://google.github.io/osv.dev/data/). Consult their respective licenses before redistributing records.

## Phase 1 sample importer

The following commands operate on the original five-record stores independently of the npm catalog.

```powershell
& $py -m chainpulse
& $py -m chainpulse status
& $py -m chainpulse show GHSA-35jh-r3h4-6jhm
& $py -m chainpulse refresh
```

A fresh demo reports `inserted=5`. The second import reports `unchanged=5`. The default invocation is equivalent to `refresh`. Run commands from the same directory to use the same local DuckDB file in `.chainpulse/demo.duckdb`.

Fixed IDs make it possible to distinguish a record changing from the sample changing. Only new or changed advisory rows are written. JSON object key order and formatting do not count as changes. The local collection time records when the current content was saved. It stays separate from source publication and modification times and the most recent check.

## Data credits

[Five advisory records](chainpulse/data/npm.json) from the [GitHub Advisory Database](https://github.com/advisories) via [OSV](https://google.github.io/osv.dev/data/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retrieved 2026-12-24 UTC. The snapshot includes the individual URLs and a wrapper for provenance. JSON was reformatted without changing the records. Some advisories also describe other ecosystems. Simulated updates exist only in tests.

## Refresh from OSV

Only the first command below goes online. It checks the same five public IDs in order and saves the result in `.chainpulse/live.duckdb`. The other commands read that file offline. Nothing falls back to the demo file.

```powershell
& $py -m chainpulse refresh --live
& $py -m chainpulse status --live
& $py -m chainpulse show GHSA-35jh-r3h4-6jhm --live
```

A live refresh rechecks every sample ID and writes only changed records. It does not discover new advisories. The live loader rejects redirects, non-200 responses, invalid records and decoded payloads over 2 MiB. Each network operation has a ten-second timeout. One writer may access a store at a time.

## Recover a failed run

The last successful run is the checkpoint. All five records must pass validation before the store publishes changes. If the second lookup fails, expect `checked=2`, `failed=1`, `unfinished=3` and zero inserted or updated rows. The command exits nonzero. Check status in the same mode and repeat the original refresh command after resolving the error. A retry starts with the first ID. A terminated process may leave an unfinished attempt with unknown counts. The next refresh marks it interrupted.

Status shows the latest attempt, the last successful refresh and the most recent unsuccessful attempt when present. Earlier attempts remain in the local runs table. If a database is locked or inaccessible the command cannot record a new attempt. Close other writers and retry.

## Verify offline

```powershell
& $py -m unittest discover -s tests -v
& $py -m unittest discover -s tests -p test_recovery.py -v
```

The recovery tests use temporary databases and simulated changes. Two advisories share a modification timestamp. A child process stops after reading the first change. The old snapshot survives. Retry produces two updates, three unchanged records and five total, identical in content to a clean run. Another test interrupts publication after database writes and before commit. No user database is modified.
