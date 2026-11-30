---
title: "Runtime 2.43.0 adoption"
last_verified: "2026-11-29"
api_version: "1.0"
status: current
owner: "app-team"
---

# Runtime 2.43.0 adoption

From `aindy-runtime/docs/upgrades/APP_HANDOFF_v2.43.0.md` (tag `v2.43.0`, released 2026-11-29). We come from 2.42.0,
live on the server since 2026-11-29 15:36:56Z. **No schema step:** Alembic stays `0022`, schema contract
`2026-11-09`. No dependency change (`nodus-lang` stays `6.0.1`), no SPA, ui-kit or aindy-sdk release.

Pin: `constraints.txt` `aindy-runtime==2.43.0`, floor `>=2.43.0,<3.0`, moved together
(`test_runtime_dependency_contract.py`). The pytest-env hold stays: `python-dotenv` did not move.

| Change | What it asks of us |
|---|---|
| `AINDY_SYSCALL_IDEMPOTENCY_STRICT` defaults **on** (#1022, DEC-141); unset and empty both mean on | nothing: we have run it on since 2026-09-30 (§1) |
| Strict mode holds above the database pool size (#1017, DEC-140) | nothing; it protects `mcp`, whose pool is small (§2) |
| Cold concurrent tool calls start one capability-provider worker, not one each (#1019) | nothing |
| Importing `auth_service` off the main thread no longer fails (#1020) | nothing: `aindy-runtime serve` imports it on the main thread |

## 1. Strict idempotency is the default

On PostgreSQL a concurrent duplicate of an `EXACTLY_ONCE` syscall now waits for the first call and replays its
result, where before the default ran the handler again. Our soak row 2 (passed 2026-10-07) is the evidence the
runtime cites for the flip.

- **The server's `.env` sets `AINDY_SYSCALL_IDEMPOTENCY_STRICT=1`** (read on the server, 2026-11-29). Compose passes
  `${AINDY_SYSCALL_IDEMPOTENCY_STRICT:-}` to `api`, and to `mcp` through the `api-env` anchor, so both were already
  strict. Nothing changes on the instance.
- **The laptop's dev stack** gets strict mode even where its `.env` leaves the variable unset, since empty now means
  on. That is the behaviour we want; `0` turns it off.
- The tool seam is unchanged: `AINDY_TOOL_IDEMPOTENCY_STRICT` stays off by default (the runtime's `IDEM-13`).

## 2. Strict mode above the pool size

Before, a caller waiting on the strict lock held a pooled connection for its whole wait, so once concurrent
duplicates outnumbered `DB_POOL_SIZE` + `DB_MAX_OVERFLOW`, the effect ran anyway and the process queued behind the
exhausted pool. Waiting callers now hold no connection between attempts. Our soak's 8-way bursts never reached the
cliff, and `api`'s pool (20 + 40) kept it far away. **`mcp`'s pool (5 + 5) did not**, and this release closes that.

## 3. Verified locally

- venv: `AINDY._version` 2.43.0, `nodus-lang` 6.0.1, `AINDY.__path__` in the venv's site-packages.
- The contract test and the app-profile subset: 61 passed. The idempotency, nodus, MCP, compose, auth and deploy
  tests (`-k`): 163 passed, 67 skipped.
- `scripts/check_app_imports.py`: 43 declared, 0 undeclared. Inventory regenerated: unchanged. `lint_docs.py`,
  `check_api_contracts.py` and `ruff check apps/ tests/`: clean.

## 4. Live

Released per `docs/operations/DEPLOYMENT.md` §7: CI publishes the image, then on the server `git pull` and
`python3 scripts/deploy_stack.py <sha>`. Confirm with
`docker exec <api> python -c "import AINDY._version as v, importlib.metadata as m; print(v.__version__, m.version('nodus-lang'))"`,
expecting `2.43.0 6.0.1`.

**Live 2026-11-30 05:04:40Z** on the server: image `9bf1650` (main after #648–#652), deployed by
`deploy_stack.py` in instance mode after App CI and `publish-image` passed on main. Backup first
(`20261130T050410Z`, 134 tables). Confirm line: `2.43.0 6.0.1`; boot `default-apps`, 16 plugins; heads
`rc1driver0001` / `0022`; `api` and `mcp` healthy, `restarts=0`; no traceback, fallback or continuation line in the
api log. Counters at the recreate (window opened 2026-11-29 15:36:56Z): 53 server-key OpenAI calls, 155 gate
reservations. Rollback: `deploy_stack.py ab5f716696fe910f0869dbd30156d6739d8ddbf9`.
