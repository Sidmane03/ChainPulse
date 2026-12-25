# Local dashboard boundaries

The server binds only to 127.0.0.1. It restricts host and origin, provides no CORS access, serves fixed assets and requires same-origin JSON for scans. Browser files are bounded, written under fixed names in temporary storage and read as data. Saved reports can include private dependency names and CLI paths. Use on a trusted machine only. The service has no accounts or access controls between local users.

Report text is escaped. The only external navigation is an explicit link to OSV for non-fictional evidence. Demo catalogs run in disposable storage before the server starts. Tests exercise disallowed hosts and origins, malformed input, missing files, unknown routes and isolation from project history.
