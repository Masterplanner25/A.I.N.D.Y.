---
title: "Runtime 2.45.0 adoption"
last_verified: "2026-12-16"
api_version: "1.0"
status: current
owner: "app-team"
---

# Runtime 2.45.0 adoption

From `aindy-runtime/docs/upgrades/APP_HANDOFF_v2.45.0.md` (released 2026-12-11). We come from 2.44.0, live on the
server since 2026-12-07 05:33:20Z. **No schema step:** Alembic stays `0022`, schema contract `2026-11-09`. No ui-kit
or aindy-sdk release.

Pin: `constraints.txt` `aindy-runtime==2.45.0`, floor `>=2.45.0,<3.0`, moved together
(`test_runtime_dependency_contract.py`). nodus-lang comes from the runtime's pin, 6.7.0; `constraints.txt` does not
pin it.

| Change | What it asks of us |
|---|---|
| **A failed step now fails a `flow-graph` workflow's run** (#1064, DEC-149) | nothing in code: our callers already require success (§1) |
| **FR-71 fixed** (#1066): `GET /platform/observability/requests` returns ISO dates, and the event writer stores any payload value | close FR-71 after one live look at the Execution Console's request panel (§4) |
| **nodus-lang 6.4.0 → 6.7.0** (#1063): 6.7.0 is GHSA-v7q6-mggc-hf2m (medium, programs on several threads of one process); 6.6.0 stops a failed coroutine silently skipping later steps | `nodus check` on our six workflows (§2) |
| A failed Nodus run says why (#1065), in both Nodus routes, the CLI and the scheduled-job log | nothing; failures in the job log now carry a reason |
| starlette 1.10.0, OpenTelemetry 1.46.1 / 0.67b1, passlib 1.9.6, annotated-doc 0.0.7, pyphen 0.19.0 (#1061) | nothing: we compare no `QueryParams` / `FormData` and define no OTel metrics |

## 1. DEC-149: a failed workflow step fails the run

Through 2.44.0 a registered `flow-graph` workflow whose step threw was recorded `success`. Five of our six `.nd`
files are `workflow {}` (flow-graph): `infinity_recalc_v1`, `reasoning_apply_v1`, `archive_published_work_v1`,
`piece_answers_v1`, `share_drafts_v1`. `resolution_check_v1` is a plain script and is unchanged.

Each of the five callers (`nodus_recalc.py`, `nodus_apply.py`, `archive_nodus.py`, `answers_nodus.py`,
`share_nodus.py`) already accepts a run only when `data.nodus_status` is `success` **and** the step's stored envelope
is `success`, and falls back to Python otherwise (recording `nodus.fallback`). On a failure the run's data is now
`{"error", "failed_node"}`, which those checks read as "not a success", so the fallback still happens. None passes
`error_policy="retry"`.

What may change on the server: a step that failed and was hidden before now shows as a `failed` `FlowRun`, so failure
counts and `feedback.repeated_failure` may rise. The fallback path made such runs come out right for the user, so a
new failure here is a newly visible one, not a new fault.

Not done: the fallback reason is still "the VM run did not report success", because the callers return only the
outcome. `out["data"]["error"]` would name the step; that is a small follow-up, offered.

## 2. nodus-lang 6.7.0

`nodus check` on 6.7.0: all six OK. 6.7.0's advisory affects hosts that run nodus on several threads of one process;
the runtime runs each guest in its own worker process, and nothing of ours imports nodus directly. 6.6.0's change
(a failed coroutine no longer silently stops the later steps) cannot remove a step from our workflows: none spawns a
coroutine.

## 3. Verified locally

- Installed the published 2.45.0 with `-c constraints.txt`: `AINDY._version` 2.45.0, nodus-lang 6.7.0, starlette
  1.10.0, `AINDY.__path__` in site-packages (the local Python had been importing the sibling checkout).
- The contract test and the app-profile subset: passed. The full `tests/unit` suite: 2,133 passed, 1 skipped.
- `ruff check apps/ tests/` clean; `scripts/check_app_imports.py` 43 declared, 0 undeclared; `scripts/inventory.py`
  regenerated with no change.

## 4. Live

Released per `docs/operations/DEPLOYMENT.md` §7: CI publishes the image, then on the server `git pull` and
`python3 scripts/deploy_stack.py <sha>`. Confirm with
`docker exec <api> python -c "import AINDY._version as v, importlib.metadata as m; print(v.__version__, m.version('nodus-lang'))"`,
expecting `2.45.0 6.7.0`.

**Live 2026-12-16 04:08:17Z** on the server: image `d9c77ec` (main after #677), deployed by `deploy_stack.py` in
instance mode after App CI and `publish-image` passed on main. Backup first (`20261216T040724Z`). Confirm line:
`2.45.0 6.7.0` (starlette `1.10.0`); boot `default-apps`, 16 plugins; heads `rc1driver0001` / `0022`; `api` and
`mcp` healthy; `/health` 200; no traceback in the api log. Counters at the recreate (window opened 2026-12-13
00:37Z): 301 server-key OpenAI calls, 1 server-key Anthropic call, 66 gate reservations. Rollback:
`deploy_stack.py 5ecafde328f016d07ef8080dab8681ca7517b343`.

**FR-71 closed live:** `GET /platform/observability/requests` as the owner (an operator; a read-only GET) answered
200 with `summary`, `recent`, `recent_errors` and `execution_envelope`; `recent` held 50 rows with ISO
`created_at` (`2026-12-16T04:06:15.516385`). It had failed on every call since at least 2026-10-25.

**Owed, then read 2026-12-20 (~03:15Z):** after the next 07:00Z recalc, the five flow-graph workflows' runs are
`success` with no new `nodus.fallback` (DEC-149 would now show a hidden step failure as `failed`). **No hidden
failure surfaced.** Since the deploy: `infinity_recalc_v1` 16 runs (four users a day, 12-16..12-19),
`archive_published_work_v1`, `piece_answers_v1` and `share_drafts_v1` one each (12-19), all `success`; no `flow_runs`
row of any flow in another status; no `nodus.fallback`, and every `nodus.execute.completed` `success` (20 of 20).
`reasoning_apply_v1` has not run since the deploy, so it is unread.
