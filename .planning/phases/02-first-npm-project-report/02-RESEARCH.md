# Phase 2 research · 2026-12-24

[OSV exports](https://google.github.io/osv.dev/data/) separate ecosystem data from records that lose ecosystem metadata. A HEAD request returned 225,782,722 bytes for npm/all.zip. A validated complete replacement naturally drops departed IDs. Use conditional HTTP with ETag. Unchanged archives need no rebuild. Changed ones cost a full download. Stream ZIP members without extraction into a temporary DuckDB catalog, indexed by package, and replace the active file only after validation. Keep raw source evidence. The catalog is reconstructible. Store scan history separately.

The [OSV schema](https://ossf.github.io/osv-schema/) distinguishes transitive aliases from related IDs. Only union explicit aliases on active records. Match by npm package before combining evidence. Respect inclusive introduced and last_affected, exclusive fixed and limit boundaries and explicit version lists. Treat unknown range types as gaps. Use a maintained SemVer comparator for prereleases and build metadata.

Read the [npm packages map](https://docs.npmjs.com/cli/v11/configuring-npm/package-lock-json/) for lockfileVersion 3. Ignore the root. Extract the last node_modules component and use the package's real name for aliases. Preserve repeated paths. Local links and ambiguous sources require warnings. Never run npm or contact a URL from the input.

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | slopcheck | Disposition |
|---|---|---|---|---|---|---|
| [semver 3.2.2](https://pypi.org/project/semver/3.2.2/) | PyPI | unmeasured | unmeasured | [python-semver](https://github.com/python-semver/python-semver) | OK | Approved |

PyPI and pip index agree. The scan returned OK with a NO_REPO informational flag. PyPI project metadata links the GitHub homepage and documentation directly. No other new runtime packages.
