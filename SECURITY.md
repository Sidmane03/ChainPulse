# Security Policy

## Scope and threat model

ChainPulse is a **local-only** developer tool:

- It reads dependency manifests (`package-lock.json` v3, exact `requirements.txt` pins) locally and never installs packages or executes code from scanned inputs.
- The local dashboard binds to `127.0.0.1` with no authentication layer; run it only on a trusted machine.
- Optional live refreshes contact only fixed public catalog endpoints (OSV, CISA KEV, FIRST EPSS, Official MCP Registry, GitHub reference servers, archived Docker MCP registry, Awesome MCP Servers, and npm search).
- An optional `GITHUB_TOKEN` environment variable is used only for the GitHub REST request to the reference MCP servers repository.

## Reporting a vulnerability

If you discover a security issue in ChainPulse (for example, path traversal, unsafe parsing, credential leakage, or dashboard binding/injection bugs):

1. **Do not** open a public issue with exploit details or sensitive data.
2. Use GitHub's **Private Vulnerability Reporting** ("Security" tab -> "Report a vulnerability") on this repository once enabled, with a clear description, affected commit/file, and minimal reproduction steps.

## Local secrets

Never commit `.env`, API tokens, or `.chainpulse/` database files. Use `.env.example` as a reference only.
