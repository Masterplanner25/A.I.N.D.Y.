---
title: "Runtime 2.42.0 adoption"
last_verified: "2026-11-29"
api_version: "1.0"
status: current
owner: "app-team"
---

# Runtime 2.42.0 adoption (with 2.41.1)

From `aindy-runtime/docs/upgrades/APP_HANDOFF_v2.41.1.md` and `…v2.42.0.md` (tags `v2.41.1`, `v2.42.0`, both
released 2026-11-29). We come from 2.41.0, live on the server since the cutover (2026-11-26 18:00Z), and take both
releases in one move, which the 2.42.0 handoff allows. **No schema step in either:** Alembic stays `0022`, schema
contract `2026-11-09`. No ui-kit or aindy-sdk release.

Pin: `constraints.txt` `aindy-runtime==2.42.0`, floor `>=2.42.0,<3.0`, moved together
(`test_runtime_dependency_contract.py`). We do not pin `nodus-lang`; the runtime's `==6.0.1` decides it.

| Release | What moved | What it asks of us |
|---|---|---|
| 2.41.1 (security) | `nodus-lang` 5.17.0 → 5.21.0: the guest memory ceiling is checked on every exit from guest code, not only every 256 instructions | **We were exposed**: compose sets `AINDY_NODUS_MAX_MEMORY_MB=256`. Adopt promptly (§1) |
| 2.42.0 | `nodus-lang` 5.21.0 → **6.0.1** (a nodus major): seven staged warnings become refusals; SQLite the default workflow store | check our `.nd` files (§2); nothing to migrate in the state volume |

## 1. The memory ceiling (2.41.1)

Through nodus 5.17.0 a guest that grew past its ceiling in a few instructions and then ended reported `success`.
It now fails with `Memory limit exceeded`; the rest of the message now names the run's growth and the limit. The
api container's `mem_limit: 1536m` bounded us meanwhile and stays (the ceiling still cannot stop one allocation;
`test_compose_memory_bounds.py`).

- **None of our six scripts builds a large value** (the runtime read them, and so did we): each passes ids and short
  results between syscalls. The archive workflow's `fetch` step is the only one that handles an article, and the
  article body stays host-side.
- **Nothing of ours matches on the old message text** (grep for `MB ceiling`, `past its`, `Memory limit exceeded`
  across `apps/`, `tests/`, `scripts/`: no nodus match).
- If a script does now fail on the ceiling, it shows as a `nodus.fallback` (the owner notice from #519), and the
  Python path runs instead.

Also in 5.18–5.21: hot guest functions run as generated Python by default (`NODUS_COMPILE_FUNCTIONS=0` turns it
off; same results by nodus's contract); `register_function` refuses `__settle` and `str_join`, and we register
neither.

## 2. nodus 6.0.1 (2.42.0)

The seven refusals: unknown type names in annotations; two unordered workflow steps losing a `state` update;
`worker:` with no dispatcher; `run_loop()` from an imported module; records compare by value; SQLite default store
refusing beside stranded JSON runs; a resumed nodus run refusing to repeat a top-level effect (nodus's own durable
resume, which the runtime does not use). `.tl` files are gone. A workflow error's message now starts
`Workflow error at …` (was `Workflow_error error at …`); nothing of ours matches on it.

**Our six `.nd` files, checked with nodus 6.0.1's `nodus check` (scratch venv, 2026-11-29): all `OK`.**

| File | Shape |
|---|---|
| `apps/analytics/nodus/infinity_recalc_v1.nd` | one step |
| `apps/analytics/nodus/reasoning_apply_v1.nd` | one step |
| `apps/rippletrace/nodus/piece_answers_v1.nd` | one step |
| `apps/rippletrace/nodus/share_drafts_v1.nd` | one step |
| `apps/rippletrace/nodus/archive_published_work_v1.nd` | four steps, each `after` the one before: none unordered |
| `apps/masterplan/nodus/resolution_check_v1.nd` | a plain script, no workflow |

None uses a type annotation, `worker:`, `run_loop()`, a record or an import.

**The state volume** (`NODUS_RUN_STATE_ROOT=/var/lib/aindy/nodus-state`, 184 entries in the 11-29 backup): nothing
to do. The worker has declared `NODUS_WORKFLOW_STORE_BACKEND=sqlite` since runtime 2.11.0, and an explicit `sqlite`
keeps its old meaning, so stranded JSON records are left alone.

**The test suite.** The runtime found that in-process workflow tests wrote run records into the checkout's own
`.nodus/` and that nodus 6 refused every such test on a dev machine with old JSON records, while CI passed. Our
checkout had 282 files there. `tests/conftest.py` now gives each test session its own empty `NODUS_RUN_STATE_ROOT`
(an explicit value wins), as the runtime's does. **It did not reproduce here:** `test_real_vm_run_routes_through_nodus`
passes on 6.0.1 even pointed at the old `.nodus/`, which already holds a `workflow_framework.sqlite3`. The guard
stays because it is what makes a local run match a fresh CI checkout.

## 3. Verified locally

- venv: `AINDY._version` 2.42.0, `nodus-lang` 6.0.1, `AINDY.__path__` in the venv's site-packages.
- The app-profile subset, the contract test, the server-script and deploy tests: pass. The nodus tests (the six
  workflows, packaging, the job-process registration, MCP, compose bounds): 101 pass. The real-VM run: passes.
- `scripts/check_app_imports.py`: 43 declared, 0 undeclared. Inventory regenerated: unchanged.

## 4. Live

Released per `docs/operations/DEPLOYMENT.md` §7: CI publishes the image, then on the server `git pull` and
`python3 scripts/deploy_stack.py <sha>`. Confirm with
`docker exec <api> python -c "import AINDY._version as v, importlib.metadata as m; print(v.__version__, m.version('nodus-lang'))"`,
expecting `2.42.0 6.0.1`.

**Live 2026-11-29 15:36:56Z** on the server: image `ab5f716` (main after #645 and #646), deployed by
`deploy_stack.py` in instance mode after App CI passed on main. Backup first (`20261129T153627Z`, 134 tables).
Confirm line: `2.42.0 6.0.1`; boot `default-apps`, 16 plugins; heads `rc1driver0001` / `0022`; api `healthy`,
`restarts=0`; no continuation, fallback or traceback line in the api log; `mcp` healthy and answering the public
OAuth discovery. Counters at the recreate: 278 server-key OpenAI calls, 332 gate reservations. Rollback:
`deploy_stack.py 4ae855778d204ac9692eee6fd7215ac9ac6b9d65`.

**Owed, then read 2026-12-06:** the first scheduled `.nd` runs on nodus 6 show no `nodus.fallback`. None since
the deploy. The daily Infinity recalc ran at 07:00Z every day from 11-30 to 12-06, four users each, all
`nodus.execute.completed` `success`. The Resolution Check on Mon 11-30 started 07:30:53Z, resumed all five of its
waits (`nodus.event.wait_resumed`, 5/5), and completed `success` at 07:38:06Z.
