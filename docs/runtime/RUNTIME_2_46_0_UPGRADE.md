---
title: "Runtime 2.46.0 adoption"
last_verified: "2026-12-25"
api_version: "1.0"
status: current
owner: "app-team"
---

# Runtime 2.46.0 adoption

From `aindy-runtime/docs/upgrades/APP_HANDOFF_v2.46.0.md` (released 2026-12-25). We come from 2.45.1, live on the
server since 2026-12-22. **It answers our FR-72 and changes one default. No schema step:** Alembic stays `0022`, schema
contract `2026-11-09`. No route started enforcing a scope, no Python dependency moved, no ui-kit or aindy-sdk release.

Pin: `constraints.txt` `aindy-runtime==2.46.0`, floor `>=2.46.0,<3.0`, moved together
(`test_runtime_dependency_contract.py`).

| Change | What it asks of us |
|---|---|
| **FR-72 (DEC-151, runtime #1100)**: the embedding sweep stops at the first call an open circuit refuses; a refused call is `external.call.rejected` (operational class) with no `error.*` event; a `429` `insufficient_quota` is not retried | the live report below, while the OpenAI credits are still out. Ask 3 (a switch to pause the sweep) was declined: with 1, an open circuit costs about one refused call a minute |
| **DEC-150 (runtime #1098)**: `AINDY_MEMORY_EXPAND_SIMILAR` defaults on, so `POST /memory/nodes/expand` and recall with `expand_results: true` fill `similar` | nothing: our code calls neither path |
| The runtime's own `/platform` UI type-checks and uses ui-kit 2.1.2 | nothing: not our `client/`. ui-kit 2.1.2 is optional for us |

## Verified locally

- Installed the published 2.46.0 with `-c constraints.txt`: `AINDY._version` 2.46.0 from site-packages, and
  `retention_class_for('external.call.rejected')` is `operational`.
- The full `tests/unit` suite passed; `ruff check apps/ tests/` clean; `scripts/check_app_imports.py` 48 declared,
  0 undeclared; `scripts/inventory.py` regenerated with no change.

## Live

Owed after the deploy:
- The handoff's confirm line (`2.46.0 operational`).
- One hour of counts for `external.call.rejected`, `external.call.failed` and `error.external_call` with the circuit
  still open (the OpenAI credits are out from 2026-12-25 10:38Z until about 2027-01-07). The handoff expects about 60
  rejected and 30 to 60 failed/error pairs an hour, down from about 3,000 audit rows. FR-72 closes on that report.

The rows the outage already wrote stay: audit rows are never pruned. Deleting them is the owner's call; the handoff
gives the count-then-delete query.
