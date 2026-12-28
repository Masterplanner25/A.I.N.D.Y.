---
title: "Runtime 2.48.0 adoption (with 2.47.0)"
last_verified: "2026-12-27"
api_version: "1.0"
status: current
owner: "app-team"
---

# Runtime 2.48.0 adoption (with 2.47.0)

From `aindy-runtime/docs/upgrades/APP_HANDOFF_v2.47.0.md` and `APP_HANDOFF_v2.48.0.md` (both released 2026-12-27). We
come from 2.46.0, live on the server since 2026-12-25, and go straight to 2.48.0 as its handoff says. **No schema
step:** Alembic stays `0022`, schema contract `2026-11-09`. No route started enforcing a scope, no Python dependency
moved, no ui-kit or aindy-sdk release.

Pin: `constraints.txt` `aindy-runtime==2.48.0`, floor `>=2.48.0,<3.0`, moved together
(`test_runtime_dependency_contract.py`).

## What changed

| Change | What it asks of us |
|---|---|
| **2.47.0, DEC-155:** a provider with no API key is refused locally (`LLMProviderNotConfiguredError`, `fatal`, recorded as `external.call.rejected`), not sent with a placeholder key and answered 401 | nothing: the server sets every key we call; per-user keys (FR-59) are passed explicitly, unchanged |
| **2.47.0:** the `ENV=dev` startup step that made a `dev-key` platform key is removed | check for a leftover `dev-key`: **none on the server** (2026-12-27, read only; `ENV` is unset there, 4 platform keys, none named `dev-key`) |
| **2.47.0, DEC-152:** five modules we import are public (`agents.runtime_api`, `platform_layer.connector_service`, `email_channel`, `provider_keys`, `llm_client`); 19 others are listed as transitional | the import guard, below |
| **2.48.0, DEC-156 a:** `/ready` answers 503 with `syscall_registry` when domain registration did not finish | nothing: a healthy boot is unaffected |
| **2.48.0, DEC-156 b:** `AINDY_QUOTA_FAIL_CLOSED`, opt-in | not set. Over-admitting during a redis outage on one api process is not worse for us than refusing work |
| **2.48.0:** Nodus run counters include `sys()` writes and emits; `/platform/nodus/schedule` reports `next_run_at`; `SyscallResponseStatus` gains `PARTIAL` and `UNKNOWN`; `hostile-third-party` requires its declared services | nothing: we compare syscall statuses as strings (CLAUDE.md), and run the default profile |

## The asks, done

1. **ALEMBIC-TABLE-LIST-1 (app half): `alembic/alembic/env.py` imports the runtime's list.**
   `_RUNTIME_TABLES = set(runtime_owned_table_names())` from the public `AINDY.db.model_registry`. It is 39 tables;
   the hand-copied list had 32 and missed `effect_records`, `effect_reversals`, `mcp_oauth_clients`,
   `mcp_oauth_grants`, `nodus_workflows`, `user_provider_keys`, `memory_nodes` and `memory_links`, so app
   autogenerate would have treated them as ours. It also listed `nodus_trace_events`, which the derived list leaves
   out: runtime migration `0009` dropped it, and it does not exist on the server (`to_regclass` is null, 2026-12-27),
   so nothing would autogenerate a drop for it. Closes on this.
2. **API-CONTRACT-UNENFORCED-1: `tests/unit/test_runtime_public_api_imports.py`.** It fails on any `AINDY.*` import
   in `apps/`, `scripts/` or `alembic/` on neither of `PUBLIC_API_CONTRACT.md`'s lists. The lists are copied into the
   test, because the doc is not in the package; a runtime change to them is copied in that release's adoption PR.
   `from AINDY.x import y` counts as `AINDY.x.y` when `y` is a submodule. Today: 1,268 imports of 95 modules, 42
   public and 53 transitional, **0 on neither list**. Removing one listed module makes it fail (checked).

## Verified locally

- Installed the published 2.48.0 with `-c constraints.txt`: `AINDY._version` 2.48.0 from site-packages and
  `len(runtime_owned_table_names())` 39, the handoff's confirm line.
- The full `tests/unit` suite passed; `ruff check apps/ tests/ alembic/` clean; `scripts/check_app_imports.py`
  48 declared, 0 undeclared; `scripts/inventory.py` regenerated with no change.

## Live

Deployed 2026-12-28 (image `373c2f6`, #739). In the api container the handoff's confirm line read `2.48.0 39`;
heads `wm3themes0001` and `0022`, unchanged; `/health` 200 and `/ready` 200; no traceback in the api log, no stranded
agent run. The post-merge Nodus VM integration run passed. The worldview reader stays paused
(`AINDY_WORLDVIEW_READ_PER_TICK=0`) until the OpenAI credits return. Rollback: `deploy_stack.py 81c76c9…`.
