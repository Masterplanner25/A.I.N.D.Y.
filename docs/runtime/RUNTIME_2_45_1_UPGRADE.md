---
title: "Runtime 2.45.1 adoption"
last_verified: "2026-12-22"
api_version: "1.0"
status: current
owner: "app-team"
---

# Runtime 2.45.1 adoption

From `aindy-runtime/docs/upgrades/APP_HANDOFF_v2.45.1.md` (released 2026-12-22). We come from 2.45.0, live on the
server since 2026-12-16. **A patch release for dependencies. No schema step:** Alembic stays `0022`, schema contract
`2026-11-09`. No runtime code changed, no route started enforcing a scope, no ui-kit or aindy-sdk release.

Pin: `constraints.txt` `aindy-runtime==2.45.1`, floor `>=2.45.1,<3.0`, moved together
(`test_runtime_dependency_contract.py`). nodus-lang stays 6.7.0 (the runtime's pin).

| Change | What it asks of us |
|---|---|
| **pymongo 4.19.0 → 4.20.3**: four upstream CVE fixes, one an over-read in the BSON C extension (needs a hostile Mongo server) | nothing: `apps/social` imports only `pymongo.errors` and `pymongo.database.Database`, none of the 4.20 removals |
| **cryptography 50.0.1 → 51.0.1** (major) | nothing: no code of ours imports `cryptography`; the runtime's sealed data opens under 51 |
| OpenTelemetry 1.46.2: a `grpcs://` / `tls://` OTLP endpoint now uses TLS | nothing: our compose files set no OTLP endpoint |
| uvicorn 0.56.0: access logs show the path as sent (`/one%2Ftwo`) | nothing: no log filter of ours matches decoded paths |
| httpx2 / httpcore2 2.18.1 (under the OpenAI and DeepSeek clients); click, charset-normalizer, setuptools, ruff; the runtime's own `/platform` UI | nothing |

## Verified locally

- Installed the published 2.45.1 with `-c constraints.txt`: `AINDY._version` 2.45.1 from site-packages, pymongo
  4.20.3, cryptography 51.0.1, uvicorn 0.56.0, nodus-lang 6.7.0.
- The full `tests/unit` suite passed; `ruff check apps/ tests/` clean; `scripts/check_app_imports.py` 43 declared,
  0 undeclared; `scripts/inventory.py` regenerated with no change.

## Live

Deployed 2026-12-22 (image `a90db9c`, with the Dependabot batch #690–#692 and #700). In the api container the
handoff's confirm line read `2.45.1 4.20.3 51.0.1`; heads `pr3proposals0001` and `0022`; `/health` 200, no traceback
in the api log, no stranded agent run and no agent continuation to resume.

The post-merge Nodus VM integration run failed on this merge, not because of 2.45.1: its teardown could not drop
`genesis_sessions` and `master_plans`, which refer to each other since #697. Fixed by naming that key with `use_alter`
(the fix PR); the run passes on the fix branch.
