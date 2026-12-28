---
title: "Runtime 2.49.0 adoption"
last_verified: "2026-12-28"
api_version: "1.0"
status: current
owner: "app-team"
---

# Runtime 2.49.0 adoption

From `aindy-runtime/docs/upgrades/APP_HANDOFF_v2.49.0.md` (released 2026-12-28). We come from 2.48.0, live on the
server since 2026-12-28 (`RUNTIME_2_48_0_UPGRADE.md`). **No schema step:** Alembic stays `0022`, schema contract
`2026-11-09`. No route started enforcing a scope, no Python dependency moved, no ui-kit or aindy-sdk release.
`PUBLIC_API_CONTRACT.md`'s module lists did not change, so the import guard's copy stands.

Pin: `constraints.txt` `aindy-runtime==2.49.0`, floor `>=2.49.0,<3.0`, moved together
(`test_runtime_dependency_contract.py`).

## 1. In-request events follow the request's transaction (DEC-158)

`emit_system_event` given the request's session inside a route handler now rides the handler's transaction; an event
about something already final passes `independent=True`. **Our six call sites, checked:**

| Site | Where it runs | Result |
|---|---|---|
| `tasks/routes/task_router.py` (`task.created`) | after the pipeline, not inside the handler | unchanged |
| `tasks/services/task_service._emit_task_event` | its own `SessionLocal` | unchanged |
| `watcher.session_ended` (`automation/flows/flow_definitions.py`, `tasks/flows/tasks_flows.py`) | inside the handler, about this request's own ingest | now rides the transaction, which is right |
| `automation/services/release_handoff_service._emit` from `start_handoff` | inside the handler, **after `db.commit()`** | **changed: `independent=True`** |
| the same `_emit` from `process` (the watcher tick) | a job, after `db.commit()` | unchanged; the flag is harmless there |

Every release stage event follows a commit, so the flag is on `_emit` itself, pinned by
`test_stage_events_are_written_in_their_own_transaction`. `emit_error_event` and `queue_system_event` did not change.

## 2. Plugin signing (#1201) and the provenance summary (#1203)

`AINDY_TRUSTED_SIGNING_KEYS` and `AINDY_REQUIRE_SIGNED_PLUGINS` stay unset: we ship no signed bundles. We read none of
the `extension_provenance` counts.

## 3. The asks

1. **FR-15 confirmation:** done, in the register's FR-15 entry. Every Genesis turn since thread mode became the
   default (10, 2026-09-05 and 09-16) reached `execution.started` within 10.4 s and finished within 10.7 s, against
   the defect's 177 s gap. There have been no Genesis turns since 09-16, and a fresh one can't run while the OpenAI
   credits are out.
2. **ALEMBIC-TABLE-LIST-1 and API-CONTRACT-UNENFORCED-1** (asked again here): done in 2.48.0's adoption (#739), as was
   the `dev-key` check. The handoff was written before that PR landed.

## Verified locally

- Installed the published 2.49.0 with `-c constraints.txt`: `AINDY._version` 2.49.0 from site-packages, and
  `emit_system_event` takes `independent`.
- The full `tests/unit` suite passed; `ruff check apps/ tests/ alembic/` clean; `scripts/check_app_imports.py`
  48 declared, 0 undeclared; `scripts/inventory.py` regenerated with no change.

## Live

Deployed 2026-12-28 ~04:49Z (image `3043264`, #741; pre-deploy backup `20261228T044825Z`). In the api container the
handoff's confirm line read `2.49.0 True`; heads `wm3themes0001` and `0022`, unchanged; `/health` 200 and `/ready` 200;
no traceback in the api log, no stranded agent run. Every post-merge run passed, the Nodus VM integration included.
The worldview reader stays paused until the OpenAI credits return. Rollback: `deploy_stack.py 373c2f6…`.
