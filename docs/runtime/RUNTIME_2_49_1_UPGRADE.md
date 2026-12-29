---
title: "Runtime 2.49.1 adoption"
last_verified: "2026-12-29"
api_version: "1.0"
status: current
owner: "app-team"
---

# Runtime 2.49.1 adoption

From `aindy-runtime/docs/upgrades/APP_HANDOFF_v2.49.1.md` (released 2026-12-29 UTC). A security patch. We come from
2.49.0, live on the server since 2026-12-28 (`RUNTIME_2_49_0_UPGRADE.md`). **No schema step:** Alembic stays `0022`,
schema contract `2026-11-09`. No route started enforcing a scope; no ui-kit or aindy-sdk release.
`PUBLIC_API_CONTRACT.md`'s module lists did not change, so the import guard's copy stands.

Pin: `constraints.txt` `aindy-runtime==2.49.1`, floor `>=2.49.1,<3.0`, moved together
(`test_runtime_dependency_contract.py`).

## 1. starlette 1.10.0 → 1.11.2 (four upstream advisories)

Checked in `apps/` and `scripts/`: no route parses a form or takes an upload, no route has two parameters in one path
segment, and nothing of ours decides access by comparing a request path. No code change.

## 2. The MCP token check is attached to the endpoint (#1217)

**This one applied to us.** The answer to the runtime's question: the `mcp` service (profile `public-mcp`) **was
running** on 2.49.0, as on every release since 2026-11-11. `mcp` and `mcp-tunnel` were stopped on 2026-12-29 05:02Z,
before this pin move was published, and stayed down until 2.49.1 was live and the check confirmed on the server.

## 3. Other dependencies

idna 3.22, jiter 0.21.0, tqdm 4.70.2, prometheus-fastapi-instrumentator 8.1.1. We pin none of them. No action.

## Verified locally

- Installed the published 2.49.1 with `-c constraints.txt`: `AINDY._version` 2.49.1 from site-packages, starlette 1.11.2.
- The full `tests/unit` suite passed; `ruff check apps/ tests/ alembic/` clean; `scripts/check_app_imports.py`
  48 declared, 0 undeclared; `scripts/inventory.py` regenerated with no change.

## Live

Deployed 2026-12-29 05:30:11Z (image `ce3f430`, #743; pre-deploy backup `20261229T052938Z`). The handoff's confirm line
read `2.49.1 1.11.2` in both the `api` and `mcp` containers; heads `wm3themes0001` and `0022`, unchanged; `/health`,
`/ready` and `/api/version` 200; no traceback in either log. The MCP endpoint refused every request without a token,
first inside the container and then through the public address, and `mcp-tunnel` was started again about 05:30Z.
Rollback: `deploy_stack.py 3043264…`, **with `mcp` and `mcp-tunnel` stopped**, because that image has the old check.
