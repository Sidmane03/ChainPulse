# Phase 1 codebase observations

No application modules, dependency manifests, test runner or data store exist in the tracked tree. The .agent and .codex directories contain developer tooling and are outside the application. Use [project constraints](../../PROJECT.md), [working instructions](../../../AGENTS.md) and [phase decisions](01-CONTEXT.md).

Keep transport, persistence and CLI responsibilities in small Python modules. Reuse the same refresh function and validation rules for demo and live inputs. Use temporary DuckDB files and standard-library tests. These are proposed conventions for the first implementation.
