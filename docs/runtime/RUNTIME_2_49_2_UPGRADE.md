---
title: "Runtime 2.49.2 adoption"
last_verified: "2027-01-02"
api_version: "1.0"
status: current
owner: "app-team"
---

# Runtime 2.49.2 adoption

From `aindy-runtime/docs/upgrades/APP_HANDOFF_v2.49.2.md` (released 2027-01-02 UTC). A security patch. We come from
2.49.1, live on the server since 2026-12-29 (`RUNTIME_2_49_1_UPGRADE.md`). **No schema step:** Alembic stays `0022`,
schema contract `2026-11-09`. No route, scope or environment variable changed; no ui-kit or aindy-sdk release.
`PUBLIC_API_CONTRACT.md`'s module lists did not change, so the import guard's copy stands.

Pin: `constraints.txt` `aindy-runtime==2.49.2`, floor `>=2.49.2,<3.0`, moved together
(`test_runtime_dependency_contract.py`).

## 1. Memory feedback and child links check the node's owner (#1221)

Recording an outcome on a memory node, and linking the children named when one is saved, skip a node the caller does not
own. `MemoryFeedbackEngine.record_usage` now requires `user_id`. We call it nowhere, and nothing of ours saves a node
with `children`. No code change.

## 2. nodus-lang 6.7.0 → 6.8.0 (#1220)

An upstream security fix (GHSA-jcm2-32jj-vqcq); the runtime says it was not exposed. `nodus.services.api` is removed: we
import nothing from it, and run no `NodusRuntime` or `nodus serve` of our own in this stack. `nodus check` on 6.8.0: all
six `.nd` workflows OK.

## Verified locally

- Installed the published 2.49.2 with `-c constraints.txt`: `AINDY._version` 2.49.2 from site-packages, nodus-lang 6.8.0.
- The full `tests/unit` suite passed; ruff clean; `scripts/check_app_imports.py` 48 declared, 0 undeclared; API reference
  0 drift; `scripts/inventory.py` regenerated with no change.

## Live

Deployed 2027-01-02 08:14:36Z (image `ac9885f`, #752; pre-deploy backup `20270102T081402Z`). The handoff's confirm line
read `2.49.2 6.8.0` in both the `api` and `mcp` containers; heads `wv3challenges0001` and `0022`, unchanged; `/health`,
`/ready` and `/api/version` 200; no traceback in either log. Through the public address, `/mcp` answered 401 both without
a token and with a wrong one. Rollback: `deploy_stack.py 8b5f1a461c18e267c80b1b35d418388a347b91b8` (2.49.1, so public
MCP can stay up).
