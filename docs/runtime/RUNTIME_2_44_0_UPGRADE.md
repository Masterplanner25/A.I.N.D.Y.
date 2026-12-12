---
title: "Runtime 2.44.0 adoption"
last_verified: "2026-12-06"
api_version: "1.0"
status: current
owner: "app-team"
---

# Runtime 2.44.0 adoption

From `aindy-runtime/docs/upgrades/APP_HANDOFF_v2.44.0.md` (tag `v2.44.0`, released 2026-12-07 04:37Z). We come from
2.43.0, live on the server since 2026-11-30 05:04:40Z. **A security release: adopt promptly.** **No schema step:**
Alembic stays `0022`, schema contract `2026-11-09`. No ui-kit or aindy-sdk release.

Pin: `constraints.txt` `aindy-runtime==2.44.0`, floor `>=2.44.0,<3.0`, moved together
(`test_runtime_dependency_contract.py`).

| Change | What it asks of us |
|---|---|
| **nodus-lang 6.0.1 → 6.4.0** (#1026, #1043, #1046): GHSA-q4rf-c4xg-8hf5 (critical), GHSA-6qxw-vwfr-mxqv, GHSA-23q4-82vg-4x2v, and 6.1.0's VM-flag fix | a prompt deploy; our `.nd` files checked against the non-additive changes (§1) |
| **New passwords over 72 UTF-8 bytes are a 400** (#1044, DEC-147); bcrypt 4.0.1 → 5.1.0; passlib 1.9.5 is the libpass fork (DEC-146) | the three set-password forms check bytes before sending (§2) |
| `AINDY_TOOL_IDEMPOTENCY_STRICT` defaults on (#1045, DEC-148) | nothing: we declare no `EXACTLY_ONCE` tool, and the tool gate (`AINDY_TOOL_IDEMPOTENCY`) stays off |
| **python-dotenv 1.2.3 → 1.2.4**, with fastapi 0.165.0, httpx 0.29.0, cloudpickle 3.1.3 (#1043) | the pytest-env hold is released (§3) |
| `sys.v1.memory.similar` (#1027, DEC-142): `POST /memory/nodes/search` dispatches; registry 24 | inventory regenerated: runtime syscalls 23 → 24 |
| Trace Graph page in the operator console (#1030, DEC-144); strong-sandbox attestation says `requested_in_argv` (#1028, DEC-143) | nothing: our RippleTrace viewer is unchanged; no deployment can select the strong runner |

FR-71 (filed 2026-12-06, after the runtime's last commit for this release) is not in it and stays open.

## 1. nodus-lang 6.4.0

Three upstream changes are not additive for code that uses nodus directly. None reaches our six workflows:
- **An import outside the project root fails:** no `.nd` file of ours imports anything.
- **`syscall(...)` with a `nil` or list payload is an error:** every `sys(...)` call passes either a map literal or
  `input_payload["args"]`. All six Python callers (`nodus_recalc.py`, `nodus_apply.py`, `resolution_nodus.py`,
  `answers_nodus.py`, `archive_nodus.py`, `share_nodus.py`) pass `{"args": {...}}`, a dict literal, so `args` is
  never `nil` or a list.
- **nodus's `nodus_execute` tool runs with only its caller's authority:** we use the runtime's syscalls, not nodus's
  tool (the handoff says so too).

`nodus check` on 6.4.0: all six OK. The 6.0.2 fix also means a raising guest workflow is recorded `failed` in the
worker's store, not left `running`; we read results from the reply, so nothing changes for us.

## 2. Passwords: 72 bytes, not characters

The runtime refuses a new password over 72 UTF-8 bytes on register, change and reset. Login is unchanged, and no
stored hash is invalidated. Our three forms already showed the server's refusal (`refusalMessage` in the change
dialog, `err.message` on register and reset). They now also check before sending, from one helper:
`client/src/lib/password.js` (`newPasswordProblem`: the 8-character minimum the forms already mirrored, and the
72-byte maximum, counted with `TextEncoder`). The sign-in field is deliberately left alone.
`client/src/test/password-rules.test.js` covers both bounds and the runtime's own example: 25 CJK characters are 75 bytes
and are refused.

## 3. The pytest-env hold is released

pytest-env 1.8.0 requires `python-dotenv>=1.2.4`; the runtime pinned `==1.2.3` from 2.28.0 to 2.43.0, so the bump was
`ResolutionImpossible` (#475). 2.44.0 pins `1.2.4`. The Dependabot ignore is removed; the bump (to 1.9.0) comes as
its own PR.

## 4. Verified locally

- venv: `AINDY._version` 2.44.0, `nodus-lang` 6.4.0, bcrypt 5.1.0, passlib 1.9.5, python-dotenv 1.2.4; `AINDY.__path__`
  in the venv's site-packages.
- The contract test and the app-profile subset: 61 passed. The idempotency, nodus, MCP, compose, auth, password,
  deploy, provider-key and memory tests (`-k`): 226 passed, 68 skipped. Client: the password tests, 10 passed.
- `scripts/check_app_imports.py`: 43 declared, 0 undeclared. Inventory regenerated (runtime syscalls 23 → 24).
  `ruff check apps/ tests/`: clean.

## 5. Live

Released per `docs/operations/DEPLOYMENT.md` §7: CI publishes the image, then on the server `git pull` and
`python3 scripts/deploy_stack.py <sha>`. Confirm with
`docker exec <api> python -c "import AINDY._version as v, importlib.metadata as m; print(v.__version__, m.version('nodus-lang'))"`,
expecting `2.44.0 6.4.0`.

**Live 2026-12-07 05:33:20Z** on the server: image `7fdaf4a` (main after #661), deployed by `deploy_stack.py` in
instance mode after App CI and `publish-image` passed on main. Backup first (`20261207T053249Z`, 134 tables).
Confirm line: `2.44.0 6.4.0` (bcrypt `5.1.0`); boot `default-apps`, 16 plugins; heads `rc1driver0001` / `0022`; `api`
and `mcp` healthy, `restarts=0`; no traceback in the api log; `/health` 200; the public MCP answers OAuth discovery
(200) and refuses an unauthenticated `/mcp` (401). Counters at the recreate (window opened 2026-11-30 05:04:40Z): 676
server-key OpenAI calls, 1 server-key Perplexity call, 555 gate reservations. Rollback:
`deploy_stack.py 9bf165053c31e7b636ba0380bfebd6486773ea13`.

**Owed, then read 2026-12-11:** the first scheduled `.nd` runs on nodus 6.4.0 show no `nodus.fallback`. None since
the deploy, and no fallback or traceback line in the api log (api still up since the deploy, `restarts=0`). The daily
Infinity recalc ran at 07:00Z every day from 12-07 to 12-11, four users each, all `nodus.execute.completed` `success`.
The Resolution Check on Mon 12-07 started 07:30Z, resumed all five of its waits (`nodus.event.wait_resumed`, 5/5;
each resume logs another `nodus.execute.started`, hence 26 started to 21 completed), and completed `success` at
07:38Z.
