# Phase 1 research — Repeatable OSV import

**Date** 2026-12-24 · **Scope** SYNC-01, SYNC-02, SYNC-03 · **Decision basis** [Phase context](01-CONTEXT.md)

## Recommended approach

Use Python 3.12 (3.12.10 observed locally), standard-library argparse and unittest, HTTPX for explicit live access and one DuckDB file per mode. Run from the checkout. No web service, job queue, ORM, package installation from advisories or separate data lake is needed. At execution, install and record tested dependencies in a project virtual environment. The planning pass did not install anything.

## Sample checked against OSV

Read-only GET requests returned the requested IDs and at least one npm package for each. These are sample selection checks, not project findings. They exercise overlapping package names, multiple ecosystems and different timestamp precision. Use this order for deterministic tests.

| Reference | Example npm package | Observation |
|---|---|---|
| [GHSA-35jh-r3h4-6jhm](https://api.osv.dev/v1/vulns/GHSA-35jh-r3h4-6jhm) | lodash | Also RubyGems, fractional time with nine digits |
| [GHSA-p6mc-m468-83gw](https://api.osv.dev/v1/vulns/GHSA-p6mc-m468-83gw) | lodash.pick | Multiple packages including RubyGems |
| [GHSA-29mw-wpgm-hmr9](https://api.osv.dev/v1/vulns/GHSA-29mw-wpgm-hmr9) | lodash.trim | Also RubyGems |
| [GHSA-hrpp-h998-j3pp](https://api.osv.dev/v1/vulns/GHSA-hrpp-h998-j3pp) | qs | Repeated affected entries |
| [GHSA-566m-qj78-rww5](https://api.osv.dev/v1/vulns/GHSA-566m-qj78-rww5) | postcss | Whole-second timestamp |

Use [individual lookups](https://google.github.io/osv.dev/get-v1-vulns/) for five IDs. A full npm index would add transfer and parsing work to a five-record demo. This approach does not discover new IDs. Revisit [ecosystem exports and the modification index](https://google.github.io/osv.dev/data/) for Phase 2. Document the GitHub Advisory Database attribution, links, retrieval date, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and any edits. Generate simulated changes in tests only.

## Interpretation and durability

- Follow the [OSV schema](https://ossf.github.io/osv-schema/). Require the expected ID and valid modified timestamp. Preserve original time strings, optional publication date, withdrawal and unknown fields. Never compare records using a rounded timestamp alone. Keep array order significant and compare JSON objects independently of formatting and key order.
- Preserve the last complete sample using [explicit DuckDB transactions](https://duckdb.org/docs/current/sql/statements/transactions). Start a durable attempt before reads. Fetch and validate all five in memory before publishing. Commit changed records and the successful run together. The latest successful run acts as the checkpoint. Log a failure outside a rolled-back transaction. Use one writer per file and keep its connection open for the attempt so another process cannot misclassify a live run as abandoned.
- Use [HTTPX timeouts](https://www.python-httpx.org/advanced/timeouts/) as per-operation limits, not an overall wall-clock guarantee. [MockTransport](https://www.python-httpx.org/advanced/transports/#mock-transports) allows the live path to run offline under test. Fixed HTTPS origin, no redirects, bounded response bytes and escaped terminal output limit dependence on untrusted input.
- Test with fresh temporary on-disk databases. Reopen after failures to prove persistence. Compare source records and counts across uninterrupted and recovered runs, excluding operational times and attempt IDs.

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | slopcheck | Disposition |
|---|---|---|---|---|---|---|
| [duckdb 2.0.1](https://pypi.org/project/duckdb/2.0.1/) | PyPI | Unmeasured | Unmeasured | [duckdb/duckdb-python](https://github.com/duckdb/duckdb-python) | [OK] | Approved for planned install |
| [httpx 0.29.0](https://pypi.org/project/httpx/0.29.0/) | PyPI | Unmeasured | Unmeasured | [encode/httpx](https://github.com/encode/httpx) | [OK] | Approved for planned install |

Confirmed names against [DuckDB installation](https://duckdb.org/docs/stable/guides/python/install) and [HTTPX installation](https://www.python-httpx.org/), checked pip index and PyPI wheel metadata. Used isolated uvx slopcheck scan with the PyPI option for each package because this version supports JSON output on scan. Both returned OK with no flags. This checks identity signals only. Compatibility and functional tests await execution.

## Remaining limits

Live data may change after selection. Keep fixtures frozen and attributed. A missing or invalid live record fails the batch. No attempt history can be guaranteed if the database itself cannot be opened or written. Return an explicit error in that case.
