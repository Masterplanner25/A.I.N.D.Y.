# Technical Debt

> **Reconciliation note (2026-07-17).** The act-on-insight + Infinity-hygiene arc closed a
> batch of items tracked below; each is updated inline. Resolved this arc: ARM self-tuning
> (#80), Search Execution Layer (#81), Freelance Revenue Intelligence + consumption wires
> (#82/#83), rippletrace LLM content (#88), `register_nodus_workflow` adoption (#90),
> task-completion idempotency (#91), ARM analysis-quality signal → Infinity (#92), social
> metrics read-through (#93). The learned REFLECT recursion shipped **shadow + advisory**
> (#85/#86), default-off (Phase 2 gated on the 3b-full decision + a soak). Runtime feature
> requests filed + triaged (#87/#89, `docs/runtime/RUNTIME_FEATURE_REQUESTS.md`): FR-2
> (`register_nodus_workflow`) and FR-3 (Next-Action acting) were already shipped upstream;
> **FR-1 (connectors) is the net-new runtime work.** Still open app-side: Search v4, identity
> inference, SYLVA, frontend lint residuals, Freelance agent-tools (Phase 2).

> **Reconciliation note (2026-08-22).** Audited the whole register. **Seven items were marked
> RESOLVED in their body while their heading said nothing** — scanning headings suggested 13 open
> items where there were about 6. Markers are now on the headings, so the contents page tells the
> truth: `RUNTIME-GUEST-CONFINE-1`, `APP-DEPLOY-1`, `RIPPLETRACE-CONTENT-LLM-1`,
> `TASK-COMPLETE-IDEMPOTENCY-1`, `INFINITY-RUNTIME-HANDOFF-1`, `LINT-VERSION-GAP-1`,
> `DOCS-MIGRATION-1`. Two of those resolutions were re-verified in code rather than taken on trust
> (the `complete_task` status guard, and rippletrace's restored LLM path with its `source` field).
>
> **Six deferred items were being tracked nowhere.** Three came from the frontend walk log — a
> *log*, not this register — including a **security** item (`ARM-PATH-CONFINE-1`), which
> `docs/GOVERNANCE_INDEX.md:98` says belongs here. Two had full defect write-ups but no register
> entry (`GENESIS-TURN-LATENCY-1`, `INFINITY-RECALC-DEBOUNCE-1`), and one was found the same day
> (`HEALTH-EVENT-VOLUME-1`). This gap matters more now that session handoffs are no longer tracked
> documentation: anything parked only in a handoff is invisible to everyone else.
>
> **One accepted item had drifted:** `LINT-WARNINGS-RESIDUAL-1` said 68 warnings; a live count
> returned **78**. Accepted debt means *held at this level*, not unbounded.
>
> **`APP-DEBT-MIGRATED-1` was audited too** (it had been carried as an unexamined bundle). Of its
> eleven domain rows: four are closed, two are built and waiting only on a flag flip, one is closed
> app-side with external gates, one was never app debt, and **three are genuinely open** —
> RippleTrace depth, Infinity loop autonomy Phase 2, and Infinity support-system depth. Four
> closure claims were re-verified in code and all held.
>
> That audit surfaced a cross-cutting item now tracked as **`SOAK-THEN-FLIP-1`**: five features are
> built, default-off, and waiting on a soak that `SOAK_AUDIT_2026-08-15` found cannot produce
> evidence. Several older rows still prescribe "soak, then flip" as routine ops; they predate the
> audit and are superseded.

## PUBLISHED-WORK-CHUNK-URL-STALE-1: ✅ CLOSED 2026-11-11 — a piece's memory chunks keep its old URL when only the URL changes (app-owned, was P3)

**Closed:** `upsert_drop_point` (`content_ingest.py`) marks a remembered piece's memory due when its URL, title,
platform or date changes, so the next archive pass rewrites its chunks. A cross-posted copy's change reaches the
earliest copy's header through `collapse_cross_posts`. An unchanged re-ingest (every feed poll) leaves memory alone.
Tests in `test_rippletrace_content_ingest.py`. The original entry follows.

**Found 2026-11-11.** `remember_piece` (`apps/rippletrace/services/content_archive.py`) writes each
`published_work` chunk with the piece's `url` in its `extra`, and `remember_content` rewrites a piece's chunks
only when `content_hash != content_memory_hash`. A URL change leaves the text, and so the hash, unchanged,
so the chunks keep the old URL. The `?source=rss` trim (#513) showed it: 19 chunks still carried the tag
and were cleaned by hand on 11-11. Chunks written since #513 were already clean.

**Fix (owner's call, offered 11-11):** when a piece's `url` changes, mark its memory due
(`content_memory_hash = None`) so the next archive pass rewrites the chunks, or update the chunks' `url` in
place. Until then, a URL change needs a hand cleanup of its chunks.

---

## JOB-LOG-MIRROR-STALE-1: ✅ CLOSED 2026-11-07 — `automation_logs` keeps `pending` after the runtime marks the job `failed` (app-owned, was P3)

**Closed 2026-11-07 on a code read (owner's call), not on a live stale row.** No row has gone stale
since 2.29.2 went live on 11-04, and waiting for one may take a long time. The installed runtime's
`_cleanup_stale_logs` calls `_emit_job_log_written` for each row it fails, and
`apps/automation/bootstrap.py` registers `_handle_job_log_written` for that event. On 11-07 `job_logs`
and `automation_logs` showed 0 status drift and no missing rows, and no row was `pending` or `running`.
**If a stale row is ever seen stuck `pending` in the mirror, reopen this.**

**Found 2026-11-02** at the 2.29.1 adoption, after it sent FR-56 the wrong way. `automation_logs` is
our mirror of the runtime's `job_logs`: `apps/automation/services/job_log_sync_service.py` copies a row
when the runtime hands it one. The runtime's `scheduler_service._cleanup_stale_logs` marks a `job_logs`
row `failed` when it has stayed `pending` for an hour, and it writes `job_logs` directly. The sync
never sees it, so the mirror says `pending` forever.

**Cost:** 2,387 `memory.generate_embedding` rows read `pending` in `/apps/automation/logs` while
`job_logs` had them `failed`. That count was taken for the admission caps' count and filed as FR-56's P2
reason; the caps read `job_logs`, so they were never at risk (`RUNTIME_2_29_1_UPGRADE.md` §4).

**Done:** the 2,387 rows were copied from `job_logs` on 2026-11-02 (owner's OK), 0 drift after. Since
2.29.1 the embedding path writes no row **on the instance holding the scheduler**, where the sweep owns
embedding. A process with no scheduler, such as the Nodus worker, still submits the job, which writes
a row and closes it itself: 15 on 2026-11-05, all `success` within about a second and all in the
mirror. Such a row can strand only if its process dies mid-job.

**Fixed upstream in 2.29.2 (#882, DEC-105):** the stale cleanup now fires `job_log.written` for each
row it fails, and `_handle_job_log_written` syncs it (`RUNTIME_2_29_2_UPGRADE.md` §2).

**Fix, if it had stayed ours:** a step in an existing scheduled job that copies `job_logs` state onto mirror
rows whose status differs. **Still count `job_logs` for anything about admission or job health;
`automation_logs` is a view for the client.**

## RELEASE-NO-RUN-FROM-REQUEST-1: ✅ CLOSED 2026-11-01 — a handoff requested before its tag is pushed fails although the release succeeds (app-owned, was P2)

**Closed 2026-11-01 by #516, live in the api recreated at 20:27Z.** The watcher now checks the tag
(`GET /repos/{repo}/git/ref/tags/{tag}`) and records a `tagged` history entry on its first sight; the
`no_run` limit counts from that entry. A tag that never appears fails as `no_tag` after the stall
limit, saying the tag was never pushed. The 2.29.0 timeline is a test in `test_release_handoff.py`.
The first real proof is the next runtime release.

**Found by `AUDIT_2026-11-01` (#4).** The v2.29.0 handoff was requested at 03:11Z on 10-30. The tag
was pushed at 03:47Z, and the publish run succeeded. The watcher's no-run timer
(`AINDY_RELEASE_NO_RUN_MINUTES`, 30) counts from the request, so it marked the handoff `failed`
(`no_run`) at 03:41Z and emailed "release stopped". The owner then approved the gate on GitHub, outside
A.I.N.D.Y. **Fix:** count from the tag's first sight, or keep waiting while the tag doesn't exist.

## LLM-OUTAGE-SILENT-1: ✅ CLOSED 2026-11-01 — a provider outage reaches the owner only through the log (app-owned, was P2)

**Closed 2026-11-01 by #519, live in the api recreated at 22:11:59Z.** `scheduled_job_count` went from 14 to 15, and a run by hand probed OpenAI (200) and returned `openai: ok`, sending nothing. The first real notice is the next outage.

**What #519 built:** A
15-minute job probes OpenAI with one embedding of "ok", no retries. A code that needs a person
(`insufficient_quota`, `credit_balance_exhausted`, a 401) sends a notice on the first failure; any other
failure sends one on the second probe in a row. The first passing probe afterwards sends "recovered". The
state is kept in `system_events`, because the job runs in a fresh process each tick and the breakers are
per process. DeepSeek and Anthropic are not probed yet.

**Found by `AUDIT_2026-11-01` (#3).** At 04:38Z on 2026-11-01 OpenAI answered 429
`credit_balance_exhausted`. The `openai` circuit stayed open about 90 minutes and refused 1,500+ calls
(drafts, embeddings), and one share-drafts piece was marked `failed`. Nothing told the owner. The
release handoff already sends mail over the same SMTP. **Fix:** one notice when a provider circuit
stays open past a threshold, naming the provider's error code. `credit_balance_exhausted` needs a
person, not a retry.

## NODUS-FALLBACK-SILENT-1: ✅ CLOSED 2026-11-01 — a `.nd` falling back to Python is one WARNING line (app-owned, was P3)

**Closed 2026-11-01 by #519, live in the api recreated at 22:11:59Z** (same job and checks as `LLM-OUTAGE-SILENT-1`). No `nodus.fallback` event yet. The 07:00 UTC recalc on 11-02 is the first scheduled `.nd` run on this image; with #510 it should leave none.

**What #519 built:** Each of the four callers now
writes a durable `nodus.fallback` event (`apps/_shared/nodus.py::record_nodus_fallback`, with the
workflow and the reason). Three in a day for one workflow send the owner one email, at most once a day
(`owner_notices.py`, the same job).

**Found by `AUDIT_2026-11-01` (#2).** Every scheduled Nodus run from 10-22 to 11-01 fell back to
Python, with `nodus workflow '…' is not registered`, and nobody saw it for 10 days. The cause is fixed
in #510. The fallback is correct, since a VM fault must not cost the work. Its invisibility is the
debt. **Fix:** count fallbacks by workflow and reason, and show a run of them to the owner. The
runtime may already have a metric to hang this on.

## DOCKER-PIP-LAYER-INVALIDATION-1: ✅ CLOSED 2026-09-20 — every source-only rebuild re-downloaded the whole dependency tree; `COPY apps` sat above `pip install` (app-owned, was P3)

**Found 2026-09-20, the third rebuild of the day:** each of #392, #393 and #394 was a source-only
change, and each rebuild spent 10–15 minutes in `pip install` re-resolving and re-downloading
every wheel (numpy 17 MB at ~70 kB/s, and the rest). The Dockerfile's own comment on that layer
said *"layer-cached on source-only changes"*. It was the opposite: `COPY apps ./apps` came
**before** the `RUN pip install .`, so any change under `apps/` changed the install layer's
inputs and busted it. The BuildKit pip cache mount was meant to soften a miss and evidently
retained nothing between builds either — every build showed `Downloading …` for the whole tree.

**Fix (#395):** two layers. The first copies only `pyproject.toml`, `README.md` and
`constraints.txt`, creates a placeholder `apps/__init__.py` so `pip install . -c constraints.txt`
can build and resolve, installs the dependency tree, and removes the placeholder. The second
copies the real `apps/` and runs `pip install --no-deps .` — seconds. pip reinstalls a local
directory project unconditionally, so the placeholder package is replaced although the version
string is unchanged. `-c constraints.txt` is on both installs (`RUNTIME-PIN-FLOAT-1`;
`test_build_paths_install_with_the_constraints_file` still holds).

**Measured on this host, same link:** first build after the change (dependency layer
populated) **17 min 59 s**; a rebuild after a one-line change under `apps/` **35 s**. A
pin move (`constraints.txt`) still rebuilds the dependency layer, as it should.

---

## ROUTE-PIPELINE-ORM-RETURN-1: ✅ CLOSED 2026-09-20 — RippleTrace handlers returned ORM rows; once the pipeline had a session to commit, the page got 214 `{}`s and the api wedged (app-owned, was P1 — a regression from #393, same day)

**Found by the owner, minutes after the #393 rebuild:** *"all of the rippletrace tracked content
shows unknown in the UI"*. `GET /apps/rippletrace/drop_points` returned `[{},{},…]` × 214 —
title empty, platform "unknown", date unknown — and before that the api had been unreachable
for ~15 minutes (`/api/version` included; main thread idle in `epoll_wait`, 1 % CPU, one
connection `idle in transaction`, 0 postgres reinits, host memory fine).

**Mechanism, reproduced on a SQLite session in the test:** the RippleTrace services hand back
ORM instances (`q.all()`), and the handlers returned them raw. With no session in `metadata`
(before #393) the pipeline never committed, so the encoder read the loaded rows by accident.
With the session (after #393) the pipeline commits after the handler — the events ride the
transaction, `EVENT-OUTBOX-1` — and `expire_on_commit` empties every instance before
`jsonable_encoder` sees it: `{}`. Each attribute the encoder then touched was a lazy refresh
on a post-commit session, which is the wedge. Every other domain returns dicts / pydantic
models from its handlers; RippleTrace was the one that had never been under a real pipeline.

**Fix (#394, same day):** `apps/_shared/serialization.py` — `materialize()` walks lists /
dicts and converts SQLAlchemy instances to dicts of their column attributes *while the session
is live*, never following a relationship; `materialized(handler)` applies it before the
pipeline can commit. All 44 RippleTrace calls go through it; `_run_legacy` wraps once for the
27 legacy surfaces. Response bodies are what they were before #393 (column attributes — the
same thing `jsonable_encoder` used to read off a live instance). **Test:**
`tests/unit/test_handler_returns_data_not_rows.py` reproduces the failure on a real session
(`jsonable_encoder(rows)` after `commit()` **is** `[{}, {}]`), shows `materialize` survives
the commit, and AST-checks every RippleTrace pipeline call is wrapped.

**The lesson, filed where it can be read next time:** *a pipeline handler returns data.* A
handler that returns rows only works while nothing commits behind it — and the runtime now
does, by design. The wire, once connected, found the next missing one.

---

## ROUTE-PIPELINE-NO-SESSION-1: ✅ CLOSED 2026-09-20 — 80 pipeline call sites handed the pipeline no session; RippleTrace, its legacy surface, scores and three social reads ran outside the execution ledger (app-owned, was P1)

**Found 2026-09-19, scanning after `ROUTE-NAME-EVENT-SOURCE-1`.** `execute_with_pipeline*` takes the
request session from `metadata["db"]`. Without it the runtime marks nothing as required
(`_requires_route_side_effects`), writes no `execution.started` / `execution.completed`
(`_safe_emit_event` returns with no session), attaches no execution unit (`_safe_require_eu`),
and skips the tenant quota check. The route answers normally. **80 of ~285 call sites did not
pass one**, and it was whole files, not stragglers:

| file | sites | what was missing |
|---|---|---|
| `rippletrace_router.py` | 44 / 44 | no `db`, **no `user_id`**, and every response re-wrapped by a local `_with_execution_envelope()` hard-coding `eu_id=None, trace_id=None` — dead code, since `raw_json_adapter` had already returned a finished `JSONResponse` it passed straight through |
| `legacy_surface_router.py` | 27 / 27 | `_run_legacy` / `_wrap_legacy` never took a session (the first scan saw 2; the other 25 sat behind a wrapper of the wrapper) |
| `score_router.py` | 5 / 5 | no `db`; same dead envelope helper (`scores` uses `raw_json_adapter` too) |
| `social_router.py` | 3 / 8 | the reads — `profile.get`, `post.comment.list`, `analytics.get`; the five writes passed `sql_db` |
| `authorship_router.py` | 1 | `_execute_authorship` never took a session or user; same dead helper |

Twenty router files passed a session on every call. Live, before the fix: `system_events` held
**zero rows with a rippletrace source, ever**; a masterplan route's response carried a real
`eu_id` / `trace_id` while `/apps/rippletrace/recent` was a bare list. The domain the owner was
about to record citations into had never been in the ledger. Built-one-wire-short, at domain
scale (`RECURRING_DEFECT_PATTERNS.md`).

**Fix (#393):** every site passes `metadata={"db": db}` — and `user_id=str(current_user["sub"])`
where it was missing — through the wrappers where a wrapper exists (`_run_legacy` / `_wrap_legacy`
take `db=`, `_execute_authorship` takes `db=` and `user_id=`; `list_post_comments` and
`get_social_analytics` gain a `sql_db` dependency). The three dead `_with_execution_envelope`
helpers are deleted; no response body changes (each of those routers registers
`raw_json_adapter`, which had already produced the body they passed through).
**Test:** `tests/unit/test_pipeline_routes_pass_session.py` walks every call to the pipeline —
direct, or through any app wrapper, transitively — and asserts a session is handed over; it
names all 80 against the old code and sees 285+ sites. Live check at the next rebuild: a
RippleTrace request leaves `execution.started` / `completed` with a rippletrace source and an
execution unit; `/scores/me` likewise.

**Not changed:** the response adapters (bare JSON is what the client reads), and the legacy
surface's sentinel user id.

---

## ROUTE-NAME-EVENT-SOURCE-1: ✅ CLOSED 2026-09-19 — eight routes had never had an execution record: their names did not fit `system_events.source varchar(32)` (app-owned, was P2; runtime half FR-41)

**Found 2026-09-19 reading the api log while the owner used the MasterPlan page** (the first
session anyone has used the strategy layer live for more than a probe):

```
[SystemEvent] Failed to emit execution.started trace=… user=<owner>: (psycopg2.errors.StringDataRightTruncation)
  value too long for type character varying(32)
  … 'source': 'masterplan.strategy.conclusion.propose' …
execution.event_emit_skipped
```

The pipeline writes every request's `execution.started` (and its `completed` / `failed`) with
`source = metadata["source"] or route_name`; the runtime's `SystemEvent.source` is `String(32)`.
**Eight of our 230 route names were longer** — `masterplan.strategy.conclusion.{propose,dismiss}`
(38), `rippletrace_recommendations_{summary,system}` (35/34), `rippletrace_containers_{performance,
candidates}` (34/33), `analytics.policy_thresholds.adapt` (33), `freelance.pricing.recommendations`
(33) — so every request on those routes failed its INSERT, the runtime rolled the request session
back and continued at WARNING (`required` event, `event_emit_skipped`), the route answered
normally, and **no execution record was ever written for them**: not in `system_events`, not in
the per-route metrics' event trail, not for the Infinity loop's telemetry. Since each route's
creation — the RippleTrace four since 2026-09-10, the conclusion pair since #382, the other two
older. The only trace was a per-request log line. Not a 2.21.0 regression (`EVENT-OUTBOX-1`
changed *when* the event commits, not the width); it was the first time the log was read while
those pages were in use.

**Fix (same day):** the eight renamed under the width (`masterplan.conclusion.{propose,dismiss}`,
`rippletrace_recs_{summary,system}`, `rippletrace_containers_perf`,
`rippletrace_container_candidates`, `analytics.thresholds.adapt`, `freelance.pricing.history`) —
route names are a metrics label and the event source, nothing else keys on them (0 other
references; the `freelance.pricing.recommendations` hits elsewhere are the URL path). **Test:**
`tests/unit/test_route_names_fit_event_source.py` AST-scans every string handed to
`execute_with_pipeline*` / our `_execute_*` wrappers / `route_name=` and asserts each fits the
width **read from the runtime's model** (`SystemEvent.__table__.c.source.type.length`), so a
widening upstream relaxes it automatically; it names all eight against the old code. Live check
at the next rebuild: zero `Failed to emit execution.started` while the MasterPlan and RippleTrace
pages are in use.

**Runtime half — FR-41:** 32 is narrow for dotted route names (the runtime's own longest is
close), and a *required* event failing on a valid, registered name should fail once and loudly —
at registration or first emit — not once per request at WARNING with the request proceeding
unrecorded. The metric label (`route=`) carried the full name the whole time; only the event
source could not.

---

## AGENT-PLANNER-CONTEXT-BOUNDARY-1: ✅ CLOSED 2026-09-23 — the planner has never seen the Infinity context; FR-39 shipped in 2.22.0 and the provider now builds it (app-owned, was P1)

**Closed 2026-09-23 on runtime 2.22.0, verified in the container** (`RUNTIME_2_22_0_UPGRADE.md` §3):
the runtime's own `_get_planner_context` path, through the boundary, for the test account —
`has_kpi_block True`, `has_reasoning_block True`, `context_block_len 680` (score 48.1, the ARM
guidance line, the `review_plan` recommendation). The first plan built with the Infinity context
is the next one anybody makes. The original record follows.

**Found 2026-09-17 reading an agent run's log at WARNING during the 2.20.0 adoption
(`RUNTIME_2_20_0_UPGRADE.md` §7.1):**

```
get_user_kpi_snapshot failed for {'_redacted_type': 'UUID'}: 'NoneType' object has no attribute 'query'
```

`apps/agent/agents/runtime_extensions.py::build_planner_context` is our
`register_planner_context_provider("default", …)`. It reads `db` and `user_id` from the context
the runtime hands it and builds the three blocks the planner's system prompt is supposed to carry:
the Infinity KPI block, the reasoning recommendation, and the memory enrichment. The runtime
routes the call through the extension boundary (`registry.get_planner_context` →
`_sanitized_extension_input`), which drops `db` at the root **by design** and redacts the
`uuid.UUID` that `agents/agent_runtime/shared.py:81` passes as `user_id`. So on every invocation
since the boundary landed (2026-05-20; the provider dates from the 05-17 extraction) the provider
has had `db=None` and `{"_redacted_type": "UUID"}`, all three blocks took their `except: return ""`
path, and **every plan to date was made from the base prompt plus the tool catalog — blind to the
score it exists to steer by.** The provider's `system_prompt` is what reaches the model
(`planning.py:173-176`, `planner_anthropic.py:159`), so the gap is real, not cosmetic.

Third instance of one shape: `INFINITY-COMPLETION-HOOK-BOUNDARY-1` (the hook expected `db`),
`AGENT-COMPLETION-HOOK-USERID-1` (the hook got a redacted tenant), and now the planner-context
provider, both at once. Runtime 2.20.0 fixed the completion-hook builder only (#708, FR-36) and
tested only that builder's keys; `shared.py:81` (planner context) and `:90` (tools-for-run) still
pass a `uuid.UUID`.

**Fix, ours:** open our own `SessionLocal()` inside the provider (the pattern
`handle_agent_run_completed` already uses) and take the tenant through `_hook_user_id`, which
treats a redacted dict as absent. Until FR-39 lands there is nothing to identify the user by at
planning time — no `run_id` exists yet to re-fetch — so the fix makes the provider *correct*, and
FR-39 makes it *effective*. Test: hand the provider the boundary's exact shape (no `db`, redacted
`user_id`) and assert it neither raises nor logs the failure; hand it a real string and assert the
KPI block is built against a session it opened itself.

**Not affected:** `get_tools_for_run` ignores its context, so tool selection never was — which is
why runs kept choosing the right tools while the prompt carried nothing of the user.

**Fixed, app half (same day):** `build_planner_context` takes the tenant through `_hook_user_id`;
with none usable it returns the base prompt and logs one WARNING naming FR-39 (visible, not
swallowed — the completion hook's WARNING is the only reason its twin was ever found); with a
string it opens its own `SessionLocal()`, builds all three blocks against it, and closes it in a
`finally`. An in-process caller's real session is used as given and left open.
`tests/unit/test_planner_context_boundary.py` hands it the boundary's exact shape (no `db`,
`{"_redacted_type": "UUID"}` → no jobs called, no session opened, WARNING logged) and FR-39's
shape (a string → one session opened, passed to both jobs, closed; the KPI heading in the
prompt); both fail against the old body. **What remains is the runtime's one line** at
`shared.py:81` — until then every plan logs the WARNING and is still made bare. Live check at the
next rebuild: the WARNING replaces `get_user_kpi_snapshot failed for {'_redacted_type': 'UUID'}`.

---

## AGENT-COMPLETION-HOOK-USERID-1: ✅ CLOSED 2026-09-16 — the Infinity loop after an agent run never ran: the hook read a redacted tenant (app-owned, was P1)

**Every completed agent run on the live stack (8 of 8) logged `[AgentRuntimeExtensions] Agent
completion orchestrator failed for <run>: user_id is required`, at WARNING, and moved on. None
carries `loop_enforced`; no `NEXT_ACTION_CHOSEN` was ever recorded from the app.** Found reading
the log of the first successful `arm.analyze` run (`RUNTIME_2_19_0_UPGRADE.md` §6).

The runtime builds the completion-hook context with `"user_id": user_db_id` — a `uuid.UUID` —
directly under its own comment explaining that `run_id` is passed as a *string* so it survives
the extension-boundary sanitizer. The sanitizer redacts every non-primitive to
`{"_redacted_type": "UUID"}`; `handle_agent_run_completed` passed that dict to the Infinity job
and `require_user_id` raised. The one primitive that does cross — `run_id` — is the one the hook
already uses to re-fetch the run, and `run.user_id` is on that row.

**Fix (#377):** the hook takes the tenant from the re-fetched run; the context value is a
fallback for a caller that passes a real string, and a redacted dict is treated as absent.
**Test:** `test_agentics_app_levers.py::test_completion_hook_takes_the_tenant_from_the_run_not_the_redacted_context`
hands the hook exactly the boundary's shape; the old hook fails it. **Runtime half:** FR-36 (pass
`str(user_db_id)`, and assert no documented key is ever redacted). Same defect family as
`INFINITY-COMPLETION-HOOK-BOUNDARY-1`, one key over.

**Verified live 2026-09-17 on image `15633d24267f`:** the next agent run completed with
`loop_enforced: true`, `next_action: review_plan`, and zero hook WARNINGs since boot
(`RUNTIME_2_19_0_UPGRADE.md` §7).

**Runtime half shipped, 2.20.0 (#708, FR-36):** the hook context's `user_id` is now a `str`. The
fix above is kept — the re-fetched run is the right source of the tenant whether or not the
context is trustworthy — but it is no longer load-bearing. `RUNTIME_2_20_0_UPGRADE.md` §2.

---

## ARM-MODEL-NAME-PROVIDER-MISMATCH-1: ✅ CLOSED 2026-09-16 — ARM asked DeepSeek for `gpt-4o`, so it had never produced an analysis (app-owned, was P1)

**Found by the first agent run that reached `arm.analyze` with a valid `file_path`** (after #375
gave the planner the argument contract): `step 0 (arm.analyze) failed: Error code: 400 — The
supported API model names are deepseek-flash, deepseek-v4-pro, but you passed gpt-4o`. ARM's
client is DeepSeek and only DeepSeek (`_build_deepseek_client` → the runtime's
`DeepSeekLLMClient`, `base_url=api.deepseek.com`), and `config_manager_deepseek.DEFAULT_CONFIG`,
the `ArmConfig` column defaults and the autotune "faster model" suggestion (`gpt-4o-mini`, which
`arm.autotune` can *apply*) all spoke OpenAI's model vocabulary. `analysis_results` had **zero
rows** on the live stack before this run — the ARM module, its self-tuning loop (#80), its
learning-close (#122) and its Infinity signal (#92) were all built on an engine that had never
returned once. The 2026-07-22 walk log (item 19, point 3) saw exactly this failure and filed it as
"a local provider-key/config matter, not an ARM bug"; corrected there.

**Second half, found while fixing the first:** both current DeepSeek models are reasoning models.
With ARM's request shape (`max_tokens`, JSON object, temperature 0.2) every completion token went
to `reasoning_tokens` and `message.content` came back empty — 200 of 200 on both, measured — so a
correct model name alone would have handed `json.loads` an empty string on any chunk where the
think exceeded the budget. `reasoning_effort="none"` (== `thinking: {type: disabled}`) answers
the same prompt in 5 tokens.

**Fix (#376):** defaults → `deepseek-v4-pro` for all three model slots (the analysis is the
product; `deepseek-flash` is the cheap alternative and is what the autotune suggestion now names);
every ARM call passes `extra_body={"reasoning_effort": AINDY_ARM_REASONING_EFFORT or "none"}`.
**Test:** `tests/unit/test_arm_model_names_match_provider.py` pins the three vocabularies to
`deepseek-*` and the per-call `reasoning_effort`; the old code fails three of four.

**What it does not fix:** any existing `arm_config` row still carries whatever it was saved with
(there were none on this stack); a name the provider retires later fails the same way — the
defaults are the account's `models.list()` on 2026-09-16, and nothing re-derives them.

---

## COMPOSE-REDIS-URL-UNCONDITIONAL-1: ✅ CLOSED 2026-11-25 — the documented single-instance `up` serves 500 on every rate-limited route, `/health` included (app-owned, was P2)

**Closed 2026-11-25 (off-laptop phase B):** the second option, inverted: redis left the `full` profile, so it
runs whenever the api does, and `api` and `mcp` wait for it healthy. `REDIS_URL` stays unconditional. Redis idles at
about 6 MB, so making it optional bought nothing. `docker compose config --services` with no profile now lists it;
`tests/unit/test_compose_deploy_shape.py` guards it, and `DEPLOYMENT.md` was rewritten as the runbook. OPS-001 retired.

**Found 2026-09-16 during the 2.19.0 adoption, and it was first read as the release.** The
stack was brought up as `DEPLOYMENT.md` line 47 documents — `docker compose -f
docker-compose.prod.yml up -d`, plus the mongo overlay, no profiles — and the api sat `unhealthy`
for 26 minutes with `/health` answering `{"error":"internal_error"}` while `/api/version` was
fine. The traceback runs `slowapi._check_request_limit → limits → redis`: `docker-compose.prod.yml`
sets `REDIS_URL: "redis://redis:6379/0"` **unconditionally** while the `redis` service is
`profiles: ["full"]`, and the runtime's rate limiter (`platform_layer/rate_limiter.py`) takes
`storage_uri=REDIS_URL` whenever it is set, with slowapi's default `swallow_errors=False` and no
in-memory fallback. So every `@limiter.limit` route — `/health`, `/health/deep`, every route with
a limit — raises on a name that does not resolve, and the healthcheck never passes. Same behaviour
on the 2.18.0 image, A/B'd in-process against the same network (`RUNTIME_2_19_0_UPGRADE.md` §6):
this is the compose file, not the runtime release.

**Why nobody saw it:** every live stack since the 2.13.0 adoption was brought up with
`--profile full --profile mail` (`RUNTIME_2_13_0_UPGRADE.md` §5, `RUNTIME_2_14_0_UPGRADE.md`
§5), which starts redis. The documented default path has been broken for as long as the limiter
has read `REDIS_URL` (2026-08-14, runtime #402 dropped the alias; the storage line itself is
older) and no one has taken it. The scheduler-saturation line was in the log too — `[Scheduler]
job 'scheduler_wait_tick' skipped a run` — because `RedisWaitRegistry.get_all_specs` retried the
same unresolvable name for ~11 s per one-second tick. Per `CLAUDE.md`, that line named the victim.

**Side effect worth knowing:** 88 `error.unhandled_request` system events from the healthcheck's
500s put `compute_current_state()` at `failure_rate 0.77 → health_status critical` for the hour
that followed, which our `triggers.py` and `goal_service.py` read. It aged out with the window.

**Fix (not taken in the adoption PR — a compose change is its own PR):** either make `REDIS_URL`
conditional on the profile (`"${REDIS_URL:-}"` and have the `full` profile set it), or drop it
from the single-instance environment and document that `full` adds it. Then run the documented
single-instance `up` once and watch `/health` go `healthy` without redis. `DEPLOYMENT.md` line 47
and `local-stack-operations` should say which. Until then: **always `--profile full --profile
mail`** on this host.

---

## TASK-EU-NOT-PERSISTED-1: ✅ CLOSED 2026-09-16 — a task's own execution unit is created by the hook and never lands in the table (app-owned, was P2)

**Closed 2026-09-16, same day, traced rather than guessed.** The session the `task_create` node
runs on is one the *syscall handler owns*: `make_syscall_ctx_from_flow` carries no `_db` (its
docstring lists `db`; its body does not pass it), so `_session_from_context` in
`apps/tasks/syscalls/syscall_handlers.py:37` falls to `SessionLocal()` with `owns_session=True`,
and the handler's `finally: db.close()` rolls back whatever the service left flushed. The service
commits the task row itself (`:496`) and the EU hook runs *after* that — so the row landed and the
unit was the last, uncommitted write. Same for start / pause / complete. The registry contract
(`AINDY/kernel/syscall_registry.py:22`) is explicit that a handler owning its session owns its
transaction; the hooks were relying on a commit that had already happened.

**Fix:** `_commit_eu_hook(db)` after the unit write in all four hooks in
`apps/tasks/services/task_service.py` — consistent with the module, which already commits the
caller's session for the task row. Plus one edge the persistence exposed: the runtime's transition
table has no `waiting → completed`, so completing a *paused* task would log
`[EU] invalid transition` and strand the unit; the complete hook now steps `waiting → executing`
first. *(Amended 2026-09-16 after runtime DEC-021, 2.19.0: the missing edge is by design —
`waiting` means parked on an event, work unfinished — and the hook now takes the runtime's own
wake path, `resume_execution_unit` → `waiting → resumed → executing`, before `completed`. The
direct `waiting → executing` step worked but skipped `resumed` in the trail; the test now pins the
full sequence, not just the end state.)* **Test:** `tests/unit/test_task_execution_unit_persistence.py` runs the real handler path
(a flow-style ctx with no `_db`) against a file-backed engine and reads the unit back through a
*separate* session — the shared `db_session` fixture (one StaticPool connection, one transaction)
reads a flush as a commit and cannot see this class, which is the same reason the runtime's FR-30
tests passed on broken code. Both tests fail on the old code; the transition step is
mutation-checked. The eight `pending` rows from ≤2026-09-06 and the 09-16 probe task stay as they
are.

### Original entry (2026-09-16) — retained

Found 2026-09-16 while verifying the runtime 2.16.0 handoff's "not touched, correctly" row
(`RUNTIME_2_16_0_UPGRADE.md` §3). The row says our pause hook's `update_status(_eu.id, "waiting")`
(`apps/tasks/services/task_service.py:582`) is followed by our own commit. It is not — the
commit is at `:570`, before it — and that turned out to be moot, because **the unit the hook
would move does not exist**:

```
create → start → pause  (POST /apps/tasks/{create,start,pause}, test account, 200/200/200; task 27 → paused)
select … from execution_units where source_type='task' and created_at > now() - interval '5 minutes'  → 0 rows
select status, count(*), max(created_at)::date from execution_units where source_type='task' group by 1
  pending | 8 | 2026-09-06                                                       ← all time
```

`create_task` (`task_service.py:506–515`) calls `ExecutionUnitService(db).create(source_type="task",
status="pending", …)` inside a try/except that logs `[EU] task create hook` at WARNING on failure.
No such line is logged; the task row itself persists (`task_service.py:496` `db.commit()` runs
*before* the hook). `ExecutionUnitService.create` is `add` + `flush`, no commit — the FR-30 shape
on our side of the seam — and whatever session the `task_create` flow node runs on, nothing
commits that flush: not the flow runner (which commits `runner.db` at nine sites) and, on 2.16.0,
not the pipeline's new finalize commit either. So either the node runs on a session that is not
the request's, or something rolls it back between the flush and the response. Not traced further
in that session; the eight `pending` rows from ≤2026-09-06 say it *did* work once, which dates the
break to a change after that.

**Consequence:** `start_task`'s `update_status(_eu.id, "executing")` (`:552`) and `pause_task`'s
`update_status(_eu.id, "waiting")` (`:582`) both do `get_by_source("task", …)` → `None` → silently
skip. The per-task execution-unit lifecycle this domain claims to keep (`pending → executing →
waiting → completed`) has been a no-op since early September; `ExecutionConsole`'s task rows come
from `flow|route` units, not from these.

**To close:** (1) find which session the `task_create` node's `db` is and where the flush is lost
— boot the app in-process against Postgres, call `run_flow("task_create", …, db=db)`, and read
the unit back through a *separate* connection (the runtime's FR-30 lesson: the same session
reads a flush as a commit); (2) commit at the hook, or move the hook after a commit that carries
it; (3) a test that reads the unit back through a second connection after each of create / start
/ pause. Re-verify the pause row of `RUNTIME_2_16_0_UPGRADE.md` §3 once the unit exists.

## SCHEMA-DEFAULT-PARITY-1: ✅ CLOSED 2026-09-16 — a fresh deploy and a migrated deploy build different DB defaults (app-owned, was P2)

**Closed 2026-09-16 — measured, not grepped, and it was 72, not nine.** The entry below guessed
the count from a 16-revision window and a naive grep (it got `strategies.*` wrong: a later
revision, `f1a2b3c4d5e6`, deliberately `ALTER … server_default=None`s those three, so they
*matched* at head). The instrument that could answer for the whole history did not exist, so it
was built: the app migration chain turns out to be self-contained from an empty database (160
revisions; it predates the runtime split and creates what it needs), which gives a purely
*migrated* schema to reflect against `Base.metadata`. Against that, **72 app-owned columns** across
24 model modules had a DB default in the migration and only a client `default=` on the model —
every `user_kpi_weights` / `user_policy_thresholds` / `user_scores` column, `goals`, `goal_states`,
`plan_*`, `ripple_*`, `seo_*`, `tasks.depends_on` / `dependency_type`, `pings.strength` /
`connection_type`, `genesis_sessions.synthesis_ready`, three `now()` timestamps, and so on. The
local `postgres_data` database could not have shown this: it was rebuilt by `create_all` on
2026-08-22, so it carries *model* defaults for everything older than that and *migration*
defaults only for September's columns — a hybrid that agreed with the model exactly where the
model was wrong.

**Fix:** `server_default=` added to all 72 model columns, values taken from the migrated schema
(`text("true")`, `text("'[]'")`, `func.now()`, or the literal). `create_all` from the patched
models and `alembic upgrade head` from empty now reflect identically for every app-owned column,
default and nullability both (`pings.strength` `'1'` vs `1.0` is the same value).

**The durable part:** `scripts/check_schema_default_parity.py` + deploy-bootstrap guard **Step 6**,
which builds `parity_scratch` from the migrations alone and fails on any app-owned column whose
reflected default or nullability disagrees with the model — whole history, both directions,
every PR. Step 5's round trip still covers types and indexes inside its window. Rule written into
`MIGRATION_POLICY.md` §2 ("Default Parity"). Not touched: runtime-owned tables the pre-split chain
happens to create (`dynamic_flows`, `platform_api_keys` — their `create_all` has no server
defaults either, theirs to decide) and two dead tables only the migrations know (`arm_configs`,
`arm_logs`).

### Original entry (2026-09-13) — retained

**Found 2026-09-13 by the deploy-bootstrap guard on its first real run** — `#342` shipped it
with an unquoted colon in a step name and GitHub could not parse the workflow for a day, so its
step 5 (replay the newest revisions over populated tables) had never executed (#349).

**The shape.** Nine NOT NULL columns in the guard's 16-revision window are declared twice, and
the two declarations disagree on where the default lives:

| column | migration | model |
|---|---|---|
| `pings.verification` | `server_default="unverified"` | ~~`default=` only~~ **fixed #349** |
| `pings.connection_type` | `server_default` | `default="direct"` only |
| `pings.strength` | `server_default` | `default=1.0` only |
| `genesis_sessions.synthesis_ready` | `server_default` | `default=False` only |
| `strategies.score` / `success_count` / `failure_count` | `server_default` | no `server_default` |
| `tasks.depends_on` | `server_default` | `default=list` only |
| `tasks.dependency_type` | `server_default` | `default="hard"` only |

A database that reached these columns by `alembic upgrade` has a DB-level default; a database
built by `scripts/deploy_bootstrap.py` (`Base.metadata.create_all` from the model, then stamp
head) does not. ORM inserts never notice — SQLAlchemy fills `default=` client-side. Anything
that writes without the ORM does: raw `INSERT`s, `COPY`, a future bulk loader, and the guard's
own seed, which omits the column on purpose to prove "existing rows accept the arriving
default". `pings.verification` was simply the first such write to run.

**Why it is P2 and not a sweep in #349.** No production writer today bypasses the ORM for these
tables, so nothing is wrong on either running database; the exposure is a fresh deploy plus a
future non-ORM writer. The remedy is mechanical — add `server_default=` to each model column so
`create_all` and the migration agree — but `strategies.*` did not match on a naive grep and the
right fix may be a test that diffs `create_all` metadata against `alembic upgrade head` on the
same engine, which would catch the next one instead of the next nine. That test is the item.

**Rule until then:** a migration that adds a NOT NULL column with `server_default` must put
the same `server_default` on the model in the same PR. `MIGRATION_POLICY.md` should say so.

---

## MASTERPLAN-NO-SCORING-1: ✅ CLOSED 2026-09-05 — the lock is declined, and the other three triggers are unused features, not broken ones

> ### ✅ Trigger-coverage half resolved — no defect
>
> The entry warned that `score_history` cannot distinguish *"the trigger is broken"* from
> *"the feature has never been used"*, and said to check for domain activity before concluding
> anything. Checked. **All three are the second case:**
>
> | trigger | domain evidence | verdict |
> |---|---|---|
> | `memory_{workflow}` | `memory_execute_loop` / `memory_execution`: **0 `flow_runs` ever** (25 distinct workflows have run; neither is among them). No caller anywhere — not `client/`, not `@aindy/ui-kit`, not `apps/`. | never invoked |
> | `freelance_delivery` | `freelance_orders`=0, `client_feedback`=0, `freelance_payment_records`=0 | domain never used |
> | `session_ended` | `watcher_signals`=0, watcher `flow_runs`=0 | domain never used |
>
> **So "only 3 of 7 wired triggers have ever fired" was true but misleading.** The other four are
> not broken wiring; they are features nobody has exercised on this stack. That is a materially
> different — and much less alarming — statement than the one this entry opened with, and it is
> why the check-before-concluding instruction was written into it.
>
> The one real consequence is recorded against `MEMORY-EXECUTE-LATENCY-1`, whose severity this
> changes: it describes a defect on a code path that has never executed and has no caller.
>
> **Nothing to do. Re-open only if a trigger fails to fire while its domain is demonstrably
> active** — that is the observation this entry could not make, and the only one that would mean
> broken wiring.

> ### ✅ Decision — do not give the MasterPlan lock its own trigger
>
> **Owner's call, 2026-09-05, the same day it was filed.** A plan lock *should* be reflected in
> scoring "within itself", but it is a rare event and **should not be treated any differently
> from any other chat**. The initialisation conversation is a Genesis chat; Genesis chats already
> score. Adding a `masterplan_lock` trigger would attribute a second scoring event to the same
> stretch of user activity.
>
> **The evidence supports it.** The synthesis conversation scored three times — `genesis_message`
> rows at 19:34:19, 20:11:43 and 20:44:47 — and the plan row was created and locked together at
> 21:08:02, producing no fourth row. So the *work* was scored as it happened; only the commit of
> that work was not. That is the intended shape, not a hole.
>
> **What this closes:** the masterplan-specific question. No code change. Do not re-file it —
> the asymmetry with `genesis_message` is deliberate, and this paragraph exists so the next
> person who notices it does not re-derive the question.
>
> **What it does NOT close:** the trigger-coverage finding below. Three *other* wired triggers
> have still never fired, and that is a separate question with a separate answer.

**Status of the remainder: OPEN.** Found 2026-09-05 after a real synthesise-and-lock on the live
stack produced no scoring activity of its own.

### The specific gap — retained as the record of what was decided, not as open work

Nothing in `apps/masterplan/` calls `sys.v1.analytics.execute_infinity` or submits
`analytics.infinity_recalc` — a grep for either across the whole domain returns nothing. So
synthesising and locking a plan does not recalculate Infinity, and never has:

```sql
SELECT count(*) FROM score_history
 WHERE trigger_event ILIKE '%master%' OR ILIKE '%plan%' OR ILIKE '%lock%';
-- 0
```

A Genesis *chat message* scores. Locking the plan that the chat exists to produce does not.
Given the owner's thesis that the Infinity algorithm is the product and MasterPlan is one of the
domains feeding it, that asymmetry is at least worth a deliberate answer.

**It was correct — answered above.** The reasoning that landed was not the one guessed here. It
is not that the schedule covers the plan; it is that **the conversation that produced the plan
already scored, three times, as `genesis_message`**. The lock is the commit of work that was
scored while it happened, so a `masterplan_lock` trigger would count the same user activity
twice. Filed at 2026-09-05, answered the same day.

### The wider finding, which is the more useful half

Auditing what has *ever* produced a scoring row, against what the code can emit:

| `trigger_event` | in code | rows in `score_history` |
|---|---|---|
| `scheduled` | yes | **84** |
| `genesis_message` | yes | **16** |
| `task_completion` | yes | **3** |
| `freelance_delivery` / `freelance_delivery_confirmed` | yes | **0** |
| `session_ended` (watcher ingest) | yes | **0** |
| `memory_{workflow}` (`memory_execution_orchestrate`) | yes | **0** |
| anything masterplan | **no** | 0 |

**Only three of the seven wired triggers have ever fired**, and one of those three
(`scheduled`) accounts for 80% of all rows. The algorithm is being fed overwhelmingly by a clock
rather than by events.

Note this is *not* the same defect as `MEMORY-EXECUTE-LATENCY-1`. That entry is about the memory
trigger running on the wrong thread; this is the observation that it has apparently never run at
all. Both readings should be checked together — a trigger that is slow and a trigger that is
never invoked look identical from `score_history`.

### Why P2 and a Gap rather than a Defect

Nothing is broken: no error, no crash, no wrong number. Scores are still produced on a schedule.
This is an **absence** — the kind that is invisible until someone asks what fed a number. It is
also exactly the shape `docs/specs/WORLDVIEW_AND_KNOWLEDGE_SPEC.md` was filed about ("the
machinery exists and has never been fed"), which is why it is worth a register entry rather than
a passing note.

### To close the rest

MasterPlan is decided (declined, see the box at the top). **Three questions remain, one per
trigger that exists in code and has never produced a row:**

| trigger | the question |
|---|---|
| `memory_{workflow}` | Never fired — but `MEMORY-EXECUTE-LATENCY-1` says it runs synchronously on `POST /memory/execute`. Those cannot both be true. Resolve that contradiction first; it is the most likely of the three to be an actual defect rather than an absence. |
| `freelance_delivery` / `_confirmed` | Plausibly just unexercised — has a freelance delivery ever been confirmed on this stack? Check before treating it as broken. |
| `session_ended` (watcher ingest) | Same shape: does watcher ingest ever run here? |

**Two of these three may be "the feature has never been used", not "the trigger is broken."**
That distinction is the whole work, and `score_history` cannot tell them apart — a trigger that
never fires and a code path that is never reached produce identical evidence. Check for domain
activity (a confirmed delivery, a watcher batch, a `/memory/execute` call) before concluding
anything.

If any of them *should* score, the machinery is proven — `analytics.infinity_recalc` is
registered and three Genesis turns have queued and completed it — so each is a
`sys.v1.job.submit` call. **Stringify the user id** when you do; see the ★ warning in
`MEMORY-EXECUTE-LATENCY-1`.

---

## MASTERPLAN-GOALS-UNLINKED-1: a goal belongs to a user, never to a plan (app-owned, P3 — Question)

**Status: ✅ CLOSED 2026-09-11 (owner) — answered by the strategy layer, not by linking.** The
plan-scoped thing is `plan_objectives`: seeded from Genesis's `core_domains`, housing strategies,
and since #335 reporting their own hours (`objective_rollup`). Goals stay user-scoped and outlive
plan versions, which is what `STRATEGY_LAYER_SPEC` §6 Q1 intended when it kept the two apart. The
alternative — `goals.masterplan_id` seeded from `success_criteria` — was declined for the reason
the attainment spec gives: five permanently-`unresolved` goals with no unit. 0 goals exist and
that is now fine. The original entry is retained below.

*Original:* **OPEN, and it is a question before it is a defect.** Found 2026-09-05 while mapping how
Genesis, MasterPlan and Tasks relate for walk-log item 17.

### The observation

`Goal` is defined in `apps/masterplan/goals.py` — the MasterPlan domain owns it — and its only
foreign key is `user_id`:

```python
class Goal(Base):
    __tablename__ = "goals"
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    # ... name, description, goal_type, priority, status, success_metric
    # no masterplan_id
```

Confirmed against the live database: the only FKs touching `goals` are `goals.user_id → users`
and `goal_states.goal_id → goals`. Nothing connects a goal to the plan it presumably belongs to.

For contrast, everything else in that neighbourhood *is* linked:
`tasks.masterplan_id`, `canonical_metrics.masterplan_id`, `freelance_orders.masterplan_id`, and
`master_plans.linked_genesis_session_id`.

### Why this is a question and not a bug

**There is a good reason it might be right.** `master_plans.parent_id` exists, so plans are
versioned. A goal that outlives a plan revision — "reach $10k MRR" surviving v1 → v2 — is
sensibly user-scoped rather than re-created per version. If that is the intent, the model is
correct and this entry closes as declined.

**The reason to ask anyway:** `MASTERPLAN_GOAL_ATTAINMENT` work exists to make the plan measure
achievement rather than activity, and "which goals does *this plan* claim" is not currently a
question the schema can answer. It can only answer "which goals does this user have".

### Current state, for whoever picks this up

**0 goals exist** against **1 locked plan**, so nothing is broken today and no migration is
urgent. That also means the answer costs nothing to act on right now — the cheapest moment to
add a nullable `masterplan_id` is while the table is empty.

### To close it

Decide whether a goal is scoped to a user or to a plan. If plan-scoped, it is one nullable
column and a backfill of zero rows. If user-scoped, write the reason down here and close it —
the point is that the next person mapping these surfaces should not have to re-derive the
question.

---

## SYSCALL-SILENT-ERRORS-1: ✅ CLOSED 2026-09-16 — three syscalls fail with no log line and no durable event (app-owned, was P2)

**Closed 2026-09-16. One mechanism for all three, and the entry's own exclusion table had
ruled it out: `TENANT_VIOLATION: syscall requires authenticated tenant context`.** Each of the
three is dispatched with an EMPTY `user_id` — `system_state_service` (runtime) passes
`user_id=None` for `count_runs` and `list_recent_durations`; our `infinity_loop.
evaluate_pending_adjustment` called `update_loop_adjustment_record(...)` without one, so the
adapter built the context from `""`. Inside a request the pipeline's tenant context covers an
empty ctx (which is why every route-level probe below succeeded and the counters "did not
move"); outside one — a scheduled job, an async job, a health probe — the dispatcher refuses
before the handler runs, on one of the eleven paths that logged nothing until FR-25 shipped.
The table below says *"tenant violation — that check only fires when `metadata["_extension_call"]`
is set"*: that is a different tenant check. Reproduced in-process in one line each: the same
dispatch, no request, all three → `error: TENANT_VIOLATION`; `count_runs` with a real user →
the handler runs.

**Why it mattered more than three counters:** the Infinity recalc has run as an async job since
the debounce work, so **no loop adjustment has ever been evaluated** — 115 `loop_adjustments`
rows since 2026-07-23, `actual_outcome` NULL on every one, no `actual_score` in any payload. The
expected-vs-actual ledger that `SOAK-THEN-FLIP-1` and the learned calibrator wait on was empty by
construction, and the swallow rendered that as "nothing to evaluate". The `count_runs` /
`list_recent_durations` half is the runtime's (`system_state_service`, `user_id=None`); on 2.17.0
three polls of `/platform/observability/system` produce no error outcome — request-scoped — and
if a job path ever dispatches it again, FR-25's WARNING now names it.

**Runtime half closed in 2.19.0 (#692, `SYSTEM-STATE-TENANT-1`), and it corrected two inferences
above.** *"Inside a request the pipeline's tenant context covers an empty ctx"* — nothing does; no
ContextVar fills `SyscallContext.user_id`, so `count_runs` / `list_recent_durations` were refused
on **every** dispatch, request or job, since 2.0.0. The route probes "succeeded" only because no
runtime route calls `compute_current_state` — our three callers (`triggers.py:92`,
`dependency_adapter.py:138`, `ranking.py:39`) are the only ones anywhere. And passing a tenant was
not the fix: both syscalls scope to one user, the snapshot is whole-system, so the runtime now
reads `AgentRun` directly (as `FlowRun` always was) and `list_recent_durations` is removed. Effect
on us: `active_runs` / `avg_execution_time` include agent runs for the first time, so
`system_load` / `health_status` read higher where there is agent traffic — the true reading. See
`docs/runtime/RUNTIME_2_19_0_UPGRADE.md` §2. Our half (`update_loop_adjustment`) stands as below.

**Fix:** `dependency_adapter.update_loop_adjustment` takes `user_id` explicitly as the dispatch
tenant (it used to be read out of `**kwargs` AND forwarded into the patch, where the automation
service `setattr`s every key), and `evaluate_pending_adjustment` passes it. **Test:**
`tests/unit/test_loop_adjustment_evaluation_tenant.py` runs the real dispatcher with no request
context — the job shape — and reads the row back; a second test pins the refusal shape so the
reason for the fix cannot move silently; a third pins the caller (mutation-checked: drop the
kwarg, it fails). The 115 unevaluated rows stay as they are; evaluation resumes from the next
recalc.

### Original entry (2026-09-05 → 2026-09-11) — retained

**Status: OPEN, mechanism not identified.** Found 2026-09-05 by runtime 2.9.0's new
`aindy_syscall_outcome_total` metric. Nothing else was measuring this, and there is no log line
to find — the metric is the only reason anyone knows.

### The observation

After one Genesis turn on a healthy stack:

```
aindy_syscall_outcome_total{status="error",syscall="sys.v1.agent.count_runs"}              1.0
aindy_syscall_outcome_total{status="error",syscall="sys.v1.agent.list_recent_durations"}   1.0
aindy_syscall_outcome_total{status="error",syscall="sys.v1.automation.update_loop_adjustment"} 1.0
```

The counter's `_created` timestamps place the first two at **19:34:19 UTC**, which falls inside a
Genesis turn's window (19:34:11 → 19:34:20). That coincidence initially read as "failed within the
turn" — see the correction below; it does not hold.

**`docker logs` contains no ERROR line for any of them.** Not a truncation artifact: a grep for
the syscall names across the whole container log returns nothing.

### What is ruled out

- **Not unregistered.** All three are present after `apps.bootstrap.bootstrap()` — 90 syscalls
  total, matching `CLAUDE.md`. (A first probe suggested `update_loop_adjustment` was missing;
  that was wrong — a bare `python -c` imports the runtime without running the app bootstrap and
  sees only the 24 runtime-owned syscalls. Anyone re-checking this must bootstrap first.)
- **Not broken handlers.** Dispatched directly with a real `user_id` and a live session, both
  agent syscalls return `status=success`. Whatever fails is contextual to the turn.

### Why it matters more than "one error each"

The callers swallow it correctly. `identity_boot_service._count_user_agent_runs` does
`if result.get("status") != "success": return 0`, and `get_recent_agent_runs` returns `[]`. That
is the right shape — and it means **a failing syscall renders as a legitimate-looking zero**.
Any surface showing agent run counts or durations reports "none" rather than "unavailable", with
nothing in the log to contradict it.

This is the same family as `GENESIS-CLIENT-FABRICATES-FAILURE-1`: the system tells the user
something false and confident.

### Investigated 2026-09-05. Two corrections and one architectural finding.

**Correction 1 — not specific to the Genesis turn.** The counters moved `1.0 → 2.0` with no turn
in between, so the original "failed within the turn" reading was wrong: the timestamps merely
coincided with a busy second in the log. Whatever calls these does so on ordinary traffic.

**Correction 2 — a first probe reported `sys.v1.automation.update_loop_adjustment` unregistered.
That was a false negative** and is now corrected in the header above: a bare `python -c` imports
the runtime without running `apps.bootstrap`, seeing only 24 of the 90 syscalls.

### Ruled out, each by direct test

| hypothesis | how it was excluded |
|---|---|
| unregistered | all three present after `apps.bootstrap.bootstrap()` (90 total) |
| capability mismatch | required vs `_infer_dispatch_capability` both `agent.read` / `automation.write` — exact match |
| tenant violation | that check only fires when `metadata["_extension_call"]` is set; this path never sets it |
| data-dependent | dispatched for a user with **0** agent runs and one with runs — both `success` |
| the route itself | `GET /apps/identity/boot` with a minted token → **200, counters did not move** |

Every out-of-process reproduction succeeds. The failure needs some state the probes do not have.

### ★ Why there is nothing to find in the log — and this is the useful part

Every dispatcher error funnels through one method, `_error_envelope`
(`AINDY/kernel/syscall_dispatcher.py:859`). It increments the metric and returns. It does **not**
emit a `SYSCALL_EXECUTED` SystemEvent, and it does **not** log.

Thirteen call sites reach it. **Eleven emit no log line at all** — only lines 375 (generic handler
exception) and 526 log. So a syscall failing in any of the other eleven — unknown version, unknown
syscall, permission denied, tenant violation, quota-backend unavailable, input validation, handler
contract, outcome contract, output validation — is **invisible in both the log and
`system_events`**, and appears solely as a metric increment.

That is confirmed against our own data: `system_events` holds `syscall.executed` rows with
`status="error"` from August but **none** from today, because `_error_envelope` never emits one.

**So these three failed in one of the eleven silent paths.** Combined with the exclusions above,
the live candidates are quota-backend unavailability, input validation, output validation, or a
handler/outcome contract violation.

### Next step

Reproduce under concurrency — every successful reproduction so far was a quiet single call, and
the failures appear on a loaded system. Then read the envelope's `error` string, which carries the
exact message and ~~is currently thrown away by the caller~~.

**★ 2026-09-11 — the caller no longer throws it away.** `apps/_shared/syscall.py`: `failed()` +
`swallowed()` keep every early return exactly as it was (a zero is still a zero) and add one
WARNING with the syscall name, the envelope status, and the `error` string. Applied at the two
app-owned sites — `identity_boot_service` (`count_runs`, `list_recent_runs`) and
`dependency_adapter._dispatch_syscall`, which is the funnel for *every* analytics syscall
including `update_loop_adjustment`. `sys.v1.agent.list_recent_durations` has no caller in
`apps/` at all; that one is dispatched by the runtime and is FR-25's alone.

So the mechanism no longer has to be found from outside: the next occurrence on live traffic
writes its own reason to the api log. Grep for `[syscall]` after a busy session. The remaining
twelve `!= "success"` swallows in `apps/` either already log or raise; they were left alone.

Worth noting the caller is not at fault: `identity_boot_service` returning `0` on non-success is
correct defensive code. It is the combination of a correct swallow with a silent dispatcher that
produces a confident wrong number.

**Filed upstream as FR-25** — 11 of 13 error paths emitting neither a log line nor a durable event
is a runtime observability gap, not something this repo can fix.

**P2**: still no user-visible incident reported. Raise it if the zeros are confirmed reaching a
surface someone reads.

---

## APP-FLOW-STATUS-DEADBRANCH-1: ✅ RESOLVED 2026-09-05 (#271) — all 18 sites now use one shared helper

> ### ✅ Fixed, and the duplication that caused it is gone
>
> All eighteen sites in `arm_router`, `score_router`, `goals_router` and `task_router` now call
> `run_flow_or_raise` from **`apps/_shared/flow.py`**. So do the four routers that already had it
> right — `automation`, `autonomy`, `dashboard`, `health_dashboard` — so the decision exists once
> instead of eight times, which is how four of the eight came to be wrong.
>
> **The fix carried a second one.** The shared version adopts `automation`'s error extraction, the
> only one of the four correct copies that looked past the top level for a message; and it maps a
> node's `HTTP_<code>:<msg>` onto that status code, which none of the eighteen did. That is very
> likely part of **walk-log item 3** — *"a 404 surfaces to the user as Internal Server Error"* —
> and that item should be re-checked against a live 404 before being assumed fixed by this.
>
> **`WAITING` / `QUEUED` / `DEFERRED` are deliberately still not handled.** They are not failures
> and not success; no flow has ever entered one here (0 of 349 `flow_runs`, and the eight flows
> behind these routes have no wait nodes), so there was nothing to write against. They pass
> through, the extension point is documented in the module, and a parametrised test pins the
> current behaviour so that adding the 202 branch fails that test and forces the decision to be
> made rather than drifting into place.
>
> **Two `== "error"` sites in `apps/` remain and are correct**, as the original entry said:
> `social_router.py:196` reads the canonical HTTP envelope (the runtime tests it identically at
> `AINDY/core/response_adapter.py:60`) and `content_ingest.py:555` checks `poll_source()`, which
> is ours. Do not sweep them into a future cleanup.
>
> `CLAUDE.md`'s `run_flow()` section now points at the helper rather than at this entry.

### Original entry (2026-09-05) — retained

**Was: OPEN, unmeasured.** Found 2026-09-05 while classifying `== "error"` sites for the
runtime 2.9.0 adoption. Not caused by that release — 2.9.0 is what made someone look.

### The defect

Four routers call `run_flow(...)` and then test the result like this:

```python
result = run_flow("task_create", {...}, db=db, user_id=user_id)
if result.get("status") == "error":     # never true
    raise RuntimeError(...)
data = result.get("data")               # a FAILED flow arrives here
```

`run_flow()` does not return a lowercase `"error"` status. Both of its paths return the **flow**
envelope: the direct path returns `runner.start(...)`, and the syscall path raises on a failed
`sys.v1.flow.run` and otherwise returns `result["data"]["flow_result"]`. Its statuses come from
`_format_execution_response` and are **`SUCCESS` / `FAILED` / `SKIPPED` / `WAITING` / `QUEUED` /
`DEFERRED` — all uppercase**.

So a flow that fails returns `status="FAILED"` with
`result={"error": ..., "failed_node": ...}`, the test does not match, and the route returns
**200 with whatever `data` holds** instead of raising. The failure is real, recorded, and
invisible to the caller.

**Independent confirmation:** the runtime's own `memory_router._mem_run_flow` tests
`result.get("status") == "FAILED"`.

### Inventory — 18 sites, verified individually

| file | sites |
|---|---|
| `apps/arm/routes/arm_router.py` | 5 |
| `apps/masterplan/routes/score_router.py` | 5 |
| `apps/tasks/routes/task_router.py` | 5 |
| `apps/masterplan/routes/goals_router.py` | 3 |

Each was checked to actually follow a `run_flow(` call rather than matched by grep alone.

**Two other `== "error"` sites in `apps/` are correct and must not be swept into a fix:**
`social_router.py` reads the canonical HTTP envelope (the runtime's own
`AINDY/core/response_adapter.py:60` tests it identically), and `content_ingest.py` checks
`poll_source()`, which is ours.

### The one path that makes the wrong test look right

`_format_execution_response` *does* have an `if str(status).upper() == "ERROR"` branch that
produces a lowercase envelope via `execution_error(...)`. It is reachable only through
`_extract_async_handoff`, i.e. an async-handoff `202` whose `_http_response` declares an error
status. That is an edge case, not the ordinary failure path — but it is almost certainly why the
pattern was written and why it has never looked obviously wrong.

### Why P2 and not higher

It is a silent-wrong-answer bug on four core routers, which argues for P1. It is rated P2
because **nothing has been observed firing**: no trace, no bug report, no 200-with-empty-data
incident is on record. Rating it by reach rather than by evidence is the mistake the 2026-08-22
reconciliation note in this file was written about. **What would raise it to P1:** one observed
instance of a `FAILED` flow returning 200 to a client.

### Why it is not fixed here

Mechanically rewriting 18 tests to `!= "SUCCESS"` is wrong. `WAITING`, `QUEUED` and `DEFERRED`
are not failures — a route that raises on them would break async handoff. The right behaviour is
per-route and needs a decision about which non-`SUCCESS` statuses each endpoint should surface,
which is a piece of work rather than a find-and-replace.

### Related documentation defect — fixed 2026-09-05

`CLAUDE.md`'s "`run_flow()` return structure" section documented the envelope as
`{"status": "SUCCESS"|"error", ...}`. The `"error"` half was wrong and is the likely origin of
the pattern. Corrected in the same change that filed this entry, with the real status set, the
`_syscall_node` contrast (lowercase syscall status and uppercase flow status inside the same
function), and a pointer here.

---

## RUNTIME-PIN-FLOAT-1: ✅ RESOLVED 2026-09-06 — builds now install a pinned runtime

**Status: RESOLVED.** Both halves are now closed. The adoption half ran on 2026-08-23; the
reproducibility half — the one this entry kept open — landed 2026-09-06.

`constraints.txt` pins `aindy-runtime==2.9.0`, and every build path installs with
`-c constraints.txt`: the `Dockerfile` and **five** CI workflows (`app-ci`,
`deploy-bootstrap-guard`, `nodus-vm-integration`, `security-audit`, `serve-run-completion`).
An image no longer depends on the date it was built.

**The fifth workflow was found by the test, not by grep.** A `grep | head -10` while wiring
this up truncated the list and missed `serve-run-completion.yml`; the guard below caught it.
That is the argument for asserting the property rather than checking it by hand.

### What keeps it closed

`tests/unit/test_runtime_dependency_contract.py` gained four tests:

| test | catches |
|---|---|
| `..._pins_the_runtime_exactly` | a range, or a missing pin, in `constraints.txt` |
| `..._satisfies_the_declared_range` | a pin outside `pyproject.toml`'s compatibility range |
| `..._equals_the_floor` | a pin that merely *satisfies* the floor instead of **being** it |
| `..._build_paths_install_with_the_constraints_file` | a Dockerfile or workflow that does not pass `-c` |

The third is the subtle one and is deliberately stricter than the second: a pin above the
floor satisfies the range while shipping a runtime no adoption pass covered. Verified by
setting the pin to 2.9.5 — the range test passes, the equality test fails.

### Verified, not assumed

- `pip install --dry-run . -c constraints.txt` resolves to `aindy-runtime-2.9.0`, no conflicts.
- The constraint **binds**: a deliberately contradictory pin (2.7.0) produces
  `ERROR: ResolutionImpossible` rather than being ignored. `-c` is load-bearing, not decoration.

### Scope, deliberately narrow

Only `aindy-runtime` is pinned. `aindy-sdk` and `anthropic` stay ranged — neither touches the
schema, and pinning them would imply a lockfile's guarantee a constraints file does not provide
(no hashes, no transitive closure). If full reproducibility is wanted, that is `pip-compile`
and a different artifact. The file says so, so it does not grow into a half-lockfile.

*Original entry below, retained — its second consequence (the self-migrating schema) is what
made this worth closing rather than living with.*

**Status: PARTIALLY ADDRESSED 2026-08-23 — the adoption pass ran; the float remains.**
2.5.0 and 2.6.0 were adopted deliberately (`docs/runtime/RUNTIME_2_6_0_UPGRADE.md`), and the floor
moved to `>=2.6.0,<3.0` in `pyproject.toml` and the contract test together. **The underlying issue
is unchanged:** the range still floats, so the next published minor is what a rebuild installs. What
this proves is only that an adoption pass is cheap when the runtime ships a handoff doc per release.
The reproducibility half — a constraints file or build arg — is still open.

*Original entry:* `pyproject.toml` pins `aindy-runtime>=2.4.1,<3.0`. PyPI
published **2.5.0 on 2026-08-20T12:38:14**, so every build since — local *and* CI — resolves to
2.5.0 while the repo's docs, upgrade notes and `RUNTIME_2_4_1_UPGRADE.md` all describe 2.4.1.
Rebuilding the api image on 2026-08-22 installed 2.5.0 unasked; there is no
`RUNTIME_2_5_0_UPGRADE.md`, and every prior minor (2.0.1, 2.1.0, 2.2.0, 2.3.0, 2.4.1) has one.

**Undocumented is not untested here:** CI runs at 13:14 (`main`) and 13:43 on 2026-08-20 both
post-date the publish and both passed. What is missing is the adoption pass, not evidence.

Two consequences: *"matches `main`"* and *"matches what `main` was adopted against"* have
diverged; and trying a new minor is **not** a free experiment, because `docker/entrypoint.sh:99`
has `aindy-runtime serve` **self-migrate the runtime schema at boot** — recreating onto a newer
image migrates the database with no clean path back. (2.3.0 -> 2.4.1 happened to need no
migration; `alembic_version_runtime` stayed at `0016`. That is luck, not a guarantee.)

**Resolve by either:** running the 2.5.0 adoption pass and moving the floor, or making builds
reproducible (constraints file / build arg) so an image stops depending on the date it was built.
The 2.5.0 image is kept locally as `aindy-apps-monolith-api:runtime-2.5.0` so the adoption pass
does not have to rebuild it.

---

## POSTGRES-CRASH-RESIDUAL-1: the cluster crash-restarts under host memory pressure, on a machine whose RAM cannot be upgraded (environmental, P2)

**Status: DIAGNOSED as host-bound 2026-09-08/10 — see the last observation. Not fixable by code.
Kept open as an operating constraint, not a bug.** Originally found 2026-08-22.

PR #234 fixed mongo's `mongosh` healthcheck, which was
driving the Docker VM into OOM and taking postgres with it. It helped a great deal — cluster
reinitialisations fell from **76/day** to roughly **11/day** — but it did **not** end them, and
the claim that it did should not be relied on. Reinits per day with the fix demonstrably live:
08-20 **10 after** the 03:40 fix, 08-21 **1**, 08-22 **11**.

**The OOM mechanism is not visible in the evidence.** Across the postgres container's whole life
its log holds **185 `exited with exit code 2`, 4 `terminated by signal 13`, and zero
`terminated by signal 9`.** A kernel OOM-kill is reported as signal 9; exit code 2 is a backend
`_exit(2)` from its `SIGQUIT` handler. The Docker VM's `dmesg` has no OOM records either — but it
resets when the VM restarts, so that is absence of evidence only. Carry the OOM story as
**plausible, not established**, and the residual killer as **unknown**.

Next step is observation, not a fix: catch a burst (they cluster in the morning) with `dmesg`
retained and host paging counters sampled, before theorising.

### ★ Observation 2026-09-05 — a burst was caught, with the counters. Not stale; advanced.

Checked whether this entry had gone stale. **It has not** — but the observation it asked for
arrived incidentally, and it narrows the mechanism.

**A burst, with host counters attached.** During a bring-up on **2026-09-02** the postgres
container logged reinitialisations at 19:11:13, 19:12:17, 19:13:59 and 19:25:11 — 14 cumulative
in that container's life. Host counters sampled across the same window:
**`Available MBytes` 104–126**, **`Pages/sec` 40,000–58,000**, against 7.7 GB of physical RAM
with a 23.6 GB commit charge. Containers were using ~443 MB in total, so the pressure was
host-side, not the stack's. (That container has since been replaced, so its log is gone; this is
the session record, which is why it is written down here rather than left to be re-derived.)

**A clean window, for contrast.** The current container has been up **6h38m** (16:02:07 →
22:40 UTC) with **zero** reinitialisations, zero `exit code 2`, zero signals, and one benign
`FATAL: the database system is starting up` eight seconds into boot. 183 log lines covering the
full uptime, so the zero is trustworthy rather than a truncation artifact. At the entry's stated
rate of ~11/day you would expect roughly 3 in that window.

**The refinement, and the reason this is worth recording.** At the time of that clean window
`Pages/sec` was **22,386** — comparably high — with **726 MB** available. So a high paging *rate*
alone does not produce reinitialisations. What differed on 09-02 was **available memory**
(104 MB vs 726 MB). On this evidence the discriminator looks like available memory rather than
paging rate, which matters because `Pages/sec` is the counter `CLAUDE.md` tells you to sample and
the more alarming-looking number of the two.

**Still `undiagnosed`, and the heading keeps that word.** This is a correlation across one caught
burst and one clean window. It does not establish the killing mechanism, and the original
evidence still stands against the simple story: no `signal 9` anywhere, and the exit-2 pattern is
a backend `SIGQUIT` handler rather than a kernel OOM-kill. Carry the memory-pressure story as
**better supported, still not established**.

**Sharper next step than "catch a burst":** sample `Available MBytes` alongside the reinit count
over a normal working day. If reinits only ever appear below some availability floor, that floor
is the actionable number — and it is a host-capacity fact, not a postgres bug.

### ★ Observation 2026-09-08 → 2026-09-10 — the floor, measured across a reboot

The step above asked for availability alongside reinits. This is that, from three windows, with
the thing that reframes the whole entry at the end.

**09-08, uptime 15.8 days, 11 reinits that day (`exit code 2`, the usual shape).** Sampled with
the containers **already down**, so this is the host's idle baseline, not the stack's load:

```
physical               7.7 GB
private commit        25.1 GB   (374 processes; 3.2x physical)
resident               4.5 GB   → ~15 GB living in the page file
available               457 MB
standby cache           190 MB   (squeezed to nothing)
hard page reads      1,738/sec  sustained, at idle
page file             23 GB allocated
```

**09-10, 27 hours after a reboot, containers still down:**

```
private commit        10.3 GB
available             1,178 MB
standby cache           889 MB
hard page reads          4.6/sec   ← down 99.7%
processes              274
```

**Three points on the availability curve now:**

| date | available | hard reads/s | reinits |
|---|---|---|---|
| 09-02 | 104–126 MB | (pages/s 40–58k) | burst of 4 in 14 min |
| 09-08 | 457 MB | 1,738 | 11 that day |
| 09-05 | 726 MB | (pages/s 22k) | **0** in 6h38m |
| 09-10 | 1,178 MB | 4.6 | (stack down; no container to count) |

The 09-05 refinement holds: it is availability, not paging rate, that tracks the reinits. On this
evidence the floor sits somewhere between **457 MB and 726 MB**. Below it, the cluster reinits;
above it, it does not.

**What was eating the 25 GB on 09-08 — and none of it was the stack:**

| | commit | note |
|---|---|---|
| `vmmemWSL` + Docker Desktop | 3.8 GB | with zero containers running; `.wslconfig`'s 3 GB cap **is working** — the VM was pinned to it, not the 3.85 GB default |
| stray `node` ×4 | 2.0 GB | two Vite dev servers, 3.5 and 3.1 days old, 30 MB resident — paged out and doing nothing |
| `explorer` | 1.1 GB | one process; a 15.8-day leak |
| browsers + VS Code + webview hosts | ~4 GB | 11 Chrome, 11 Code, 24 `msedgewebview2` |
| `claude` ×3 | 2.0 GB | |

### ★ The fact that reframes the entry: the RAM is soldered

```
Controller0-ChannelA/B/C/D     2 GB each, LPDDR5-8400
slots 4/4 populated · platform max capacity 8 GB
```

Four channels, all populated, max capacity equal to what is installed, and `Controller0-Channel`
naming rather than `DIMM`/`SODIMM`. **This machine is permanently 7.7 GB.** The one remedy that
would actually close this entry — more memory — does not exist for this hardware.

So the entry changes character. It is not a bug in postgres, in the stack, or in `.wslconfig`
(which is correct and doing its job). It is an operating constraint: **this workload on this
machine will reinit the cluster whenever host availability falls below roughly 500 MB**, and
the levers are all about what else is running.

**What is still genuinely unknown, and does not matter for action:** why the backends die with
`exit code 2` (the `SIGQUIT` handler) rather than `signal 9`. The original puzzle stands. But
the trigger condition is now measured well enough to act on without resolving it.

### Observation 2026-10-10 — the same floor, and a tray app nobody opened

During the 2.27.0 adoption (`docs/runtime/RUNTIME_2_27_0_UPGRADE.md` §3), with the stack up and
nothing open but one Claude Code terminal and Docker, **`Available MBytes` read ~440–530**: at the
floor above. The containers were ~650 MB in total; again the pressure was host-side.

| | memory | note |
|---|---|---|
| Docker's WSL VM | 0.7 GB resident, 3.1 GB committed | `.wslconfig`'s 3 GB cap, still working |
| Chrome ×15 | ~1.7 GB | a minimized window, tabs and helpers |
| `msedgewebview2` ×17 | 0.45 GB | web views embedded in desktop apps |
| Docker Desktop UI + backend | 0.44 GB | |
| **ChatGPT desktop ×6** | 0.17 GB resident, **0.63 GB committed** | **never opened**; see below |

**ChatGPT's desktop app launches itself at sign-in.** It is a Store (MSIX) app with its own startup
task (`OpenAI.ChatGPT-Desktop_…!ChatGPT`, `State=2` = enabled), so it starts under the Windows shell
(`sihost.exe`) a few minutes after boot (boot 10-09 22:28, ChatGPT 22:32) and sits in the tray with
no window. **It is not in the `HKCU\...\Run` key or the Startup folder**, which is where the
Docker Desktop rule below looks; it shows only under *Settings → Apps → Startup*. Closing its window
does not stop it: all six processes survived the window being closed and had to be ended in Task
Manager. Using ChatGPT in a browser does not involve this app.

After closing Chrome's windows and ending ChatGPT, availability went from ~530 MB to **1,348 MB**
and `Pages/sec` to ~1, with the stack still up. Nothing about the stack changed.

### Operating rules, since there is no fix

- **Stop Vite when done.** Two forgotten dev servers were 2 GB of commit doing nothing.
- **Quit Docker Desktop when the stack is down.** 3.8 GB idle, and it autostarts (`HKCU\...\Run`).
- **Turn off Store apps' startup tasks** (*Settings → Apps → Startup*), ChatGPT desktop first.
  They are invisible to the `Run` key, start at sign-in, and survive closing their window.
- **Reboot on a cadence.** 15.8 days produced a 1.1 GB Explorer process; the reboot alone took
  hard faults from 1,738/s to 4.6/s.
- **Know the budget.** Chrome + VS Code + Docker + one Claude session is roughly this machine's
  entire working set. A second browser or a second stack tips it under the floor.
- **Reclaim Docker disk, but never `--volumes`.** `docker builder prune` + `docker image prune -a`
  returned 13.65 GB on 09-08. The 1.17 GB of volumes reads "100% reclaimable" only because the
  containers are down — `aindy-apps-monolith_postgres_data` is in there.

**Consequence for measurement work:** anything measured while availability is under the floor is
suspect. The first ping-verification numbers (`RIPPLE-PINGS-NOT-ECHOES-1`, 59 checked / 0
verified) were taken during the 09-08 window. Re-run 09-10 on the rebooted host: still 0, so
the zero was the web's answer and not the host's.

---

## IDEMPOTENCY-CONTENTION-UNVERIFIED-1: the effect gate is on, and unmeasured under load (P2 → now a flip decision)

**Status 2026-09-12: the fix SHIPPED in `aindy-runtime==2.12.0` (FR-27) as
`AINDY_SYSCALL_IDEMPOTENCY_STRICT` — opt-in, default off, PostgreSQL only — and we adopted it
OFF.** So the measurement below still describes the running stack: N−1 of N concurrent
duplicates run, and the app-side single-flight guards remain the protection that holds. This
is no longer a runtime defect; it is our deployment decision, and the reasons it is off are in
`docs/runtime/RUNTIME_2_12_0_UPGRADE.md` §3 — a blocked duplicate holds a pooled connection for
the wait (300 s default) against `DB_POOL_SIZE=20`, on a host already inside the postgres-reinit
band after builds, to protect paths we already single-flight. **Acceptance when it flips:** the
09-11 probe below, expecting `reserved 1, replayed N−1, rows written 1`, and
`aindy_effect_gate_outcomes_total{outcome="degraded_lock_timeout"}` staying at 0. Also note the
metric's `degraded` now means "lock not attempted", not "lost the race".

*Entry as it stood 2026-09-11, retained:* **MEASURED — at-most-once does not hold under
contention AT ALL, and the runtime already says so. Filed as FR-27; nothing to change here until
it ships.**

Measured on the live stack (runtime 2.11.0, PostgreSQL, the test account), `sys.v1.event.emit`
(`EXACTLY_ONCE`) with one run scope and one payload, N callers released on a barrier:

| callers | reserved | degraded | rows written |
|---|---|---|---|
| 2 | 1 | 1 | **2** |
| 4 | 1 | 3 | **4** |
| 8 | 1 | 7 | **8** |
| 8 | 1 | 7 | **8** |
| 16 | 1 | 15 | **16** |

And sequentially, the same call four times: `reserved 1, replayed 3, rows written 1`.

So the gate is exactly what the runtime documents and nothing more: **a replay cache for
sequential duplicates, and no protection at all for concurrent ones.** Every caller that loses
the insert race is downgraded to `AT_LEAST_ONCE` and runs the effect; `degraded` is not "a
meaningful fraction of reserved" — under contention it is N−1 of N, every time. The runtime's
own measurement (8 callers → handler ran twice) understated it; on this stack it ran eight
times.

**What this means for us, concretely:** any app path that can issue the same effect
concurrently under one run scope — a double-submitted completion, a retried flow node, two
scheduler ticks overlapping — gets no dedup from the gate. The app-side single-flight guards
(`task_orchestrate`'s repeat check, the task screen's in-flight set) are the protection that
actually holds, which is why they exist. `AINDY_SYSCALL_IDEMPOTENCY=0` changes nothing for
this case and is not recommended.

**The fix is the advisory lock the runtime already names** (`syscall_dispatcher.py:223`,
"strict at-most-once needs advisory locking, which has not landed"). Filed as **FR-27** with
the table above. Closes on the release that ships it, re-measured with the same probe.

*Original entry, 2026-08-23, retained:* **OPEN — unverified, which is not the same as clean.**
Registered with the runtime 2.6.0 adoption.

`AINDY_SYSCALL_IDEMPOTENCY` defaulted **on** in runtime 2.5.0 and now dedups 8 syscalls —
`memory.write`, `memory.link`, `event.emit`, `flow.run`, `flow.execute_intent`, `nodus.execute`,
`job.submit`, `agent.undo` — scoped to the execution unit id.

**The runtime is explicit that this is not exactly-once under contention.** A call that loses the
insert race against a live pending row degrades to `AT_LEAST_ONCE` and logs a warning; the runtime
measured 8 concurrent identical calls running the handler twice. Strict at-most-once needs advisory
locking, which has not landed.

**We have measured nothing.** `aindy_effect_gate_outcomes_total` produced no samples after the
upgrade, because an idle stack dispatches nothing under contention. So the guarantee we actually
have is unknown, not verified.

**What would close it:** watch `outcome="degraded"` against `reserved` once there is real traffic.
If degraded is a meaningful fraction, the guarantee is weaker than the flag's name suggests, and for
a genuinely non-idempotent effect `AINDY_SYSCALL_IDEMPOTENCY=0` is the documented lever until
advisory locking ships.

**This is the same shape as `SOAK-THEN-FLIP-1`** — a behaviour that only real, varied usage can
evaluate. Filed separately because this one is **on by default**, so the exposure exists now rather
than waiting behind a flag.

---

## RIPPLE-PINGS-NOT-ECHOES-1: ✅ DECIDED 2026-09-16 — the sweep is retired; citations are recorded by the author and verified by the system (app-owned, was P1)

**Amended 2026-09-23 (owner): the three citations will not be recorded.** On looking at them
again, none is a citation of an article in the sense the verifier checks. The closest, verbatim:

> Shawn Knight's 2025 critique in The Masterplan Infinite Weave articulates the core objection:
> "Measuring AI in IQ points is an arbitrary and misleading way to describe its development."

That names the author, the publication and a verbatim sentence, but not the piece. The owner
knows which article it came from; the page does not say. `page_cites` accepts a page only if it
contains the drop point's URL or its distinctive title, so *Verify & record* would refuse all
three (422). So "record the three citations" is withdrawn as an open item, not deferred. The
recording path (#381) stays as built for a real citation when one arrives. RippleTrace still has
**zero verified pings**.

Noted, not built, and not a decision: an attributed verbatim quote is arguably stronger evidence
than a title match, since the sentence is traceable to exactly one piece. A verifier that matched
quoted text against the drop point's stored content would accept this example. It would need the
article text stored per drop point, which `RIPPLETRACE-NO-CONTENT-1` records we do not have.


**Decided 2026-09-16 (owner): no provider. The automated sweep is retired as a product decision,
and the paid instrument with it.** The field had narrowed on its own — Bing Search APIs retired
2025-08-11, Google Custom Search JSON closed to new customers and ending 2027-01-01 — leaving
Brave ($5/1k, exact-phrase index) and Exa ($7/1k). At the sweep's cadence (215 drop points,
1–2 queries each, re-checked daily) that is ~13k queries/month, **~$65/month**, and the owner's
own record is three citations in eighteen months of publishing, every one found by accident:
roughly $390 per citation found, for a signal that arrives on its own. *"This is the point where
that part of the pitch breaks."* Paying to search for a rare thing is the pitch breaking, not
the code — the pipeline was proven (§6–6c), and what it proved is that the thing it is pointed
at is rare.

**What replaced it (#381): the author records the citation; the system verifies it.**
`POST /apps/rippletrace/drop_points/{id}/citations {url}` fetches the page and applies the SAME
verifier the sweep used (`page_cites`: contains the drop point's URL or distinctive title). It
cites → a `verified` ping, `ping_type="citation"`, and it scores. It does not → **422, nothing
written**; the author's say-so is not evidence, the page is. It cannot be read (403, JS body) →
kept `unverified` with the reason, does not score. Same ping identity as detection
(`ping_id_for`), so a hand-recorded page and a later-found one are one row. One button on each
tracked piece: *I found a citation → Verify & record*. Discovery was the rare, expensive half;
recording is the half this system can do honestly and for nothing — the same shape as #369's
hand-entered contact. ~~The owner's three citations, recorded, become the first verified pings this
domain has ever had~~ — withdrawn 2026-09-23, see the amendment above: none names the piece, so
none would verify.

**Kept, inert:** `mention_search` (Perplexity), `ripple_detection`, the 6-hourly job and the
per-drop-point *Check* button — behind `AINDY_RIPPLE_MENTION_DETECTION`, off. Nothing removed;
a provider could still be dropped in behind `mention_search.search()` if the economics ever
change. The 256 legacy pings stay `unverified`, as decided. For discovery itself the honest
recommendation is the free one a regular author would use anyway — a Google Alert on the piece's
title — not a paid API.

*The entry as it stood before the decision:* **the CODE is fixed; the sweep is PAUSED (owner,
2026-09-11); the INSTRUMENT is the open decision, deferred until a phrase-indexing provider is
chosen.** `AINDY_RIPPLE_MENTION_
DETECTION` is off in the local `.env` so the 6-hourly job stops spending ~200 fetches proving
the same zero. Nothing built is removed: ingestion, containers, verification and settlement all
stay, and flipping the flag back on resumes exactly where it stopped (168 debts owed, drop
points due). Candidates when the owner is ready: Brave Search, Bing Web Search, Exa, Google CSE
— anything that returns pages *containing a phrase* rather than answering a question. A second
adapter behind `mention_search.search()` is the build; the key and the cost are the decision.
Verification shipped 2026-09-07 (§6); budget debts made payable 09-10 (§6b) and then actually
paid — off the table, not off the search — on 09-11 (§6c), after the debt was measured
*growing* under the 09-10 fix. Three measurements on three different days, the last one a
200-fetch run on a quiet host: **0 verified of 620.** 117 pages fetched and read that run
demonstrably do not cite the work; 146 rows across the table are publishers that refuse
scripted fetches (403). The pipeline is no longer the suspect. The answer engine's citations
do not point at these pieces, and search-then-verify has found no echo of any of the 214
drops. **Next step is remedy 3 — a different instrument, one that indexes pages containing a
phrase — which is a provider/cost decision for the owner, not a code change.** Full write-up:
`docs/verification/DEFECT_RIPPLE_PINGS_ARE_NOT_ECHOES.md` §6–§6c.

Detection now fetches each candidate and checks it for the drop point's URL or title. Three
states — `verified` (scores), `unverified` (could not be fetched, or predates the check; does
NOT score), and rejected (demonstrably not a citation; never written). Scoring counts verified
alone. **All 256 existing pings are labelled `unverified` by the migration, so every score in
the domain reads 0 until detection re-runs** — which is the correct state, not a regression.

Found by the owner asking one question about a number that had just been quoted at them —
*"what are we actually measuring here?"* — after being told the Case Study Series "travels five
times better per piece". **That claim is not supported by anything in this system.**

`ripple_detection` searches for a drop point's URL plus its distinctive title as an exact phrase.
That method is correct. The provider is **Perplexity, an answer engine**: it does not return
pages containing the phrase, it answers the question and returns the sources it used. Those are
topically related by construction and are almost never the piece being searched for.

```
1 of 256 live mention-pings points at a URL plausibly connected to the author.
openai.com 36 · arxiv.org 10 · LinkedIn 10 · Medium 9 · support.google.com 8
```

`narrative_score = pings x ln(pings+1)` (every live ping is `direct`, so both bonuses are zero),
so `SUCCESS_NARRATIVE_THRESHOLD = 15.0` means **about 8 topical citations**. 18 drop points clear
it, `build_strategies` selects those 18 as "what worked", and five strategies are ranked from it.

**★ Why nothing caught it.** A ping row is byte-identical whether it is a real echo or a topical
citation — no field distinguishes *"this page cites you"* from *"this page is about the same
thing"*, and no consumer checks. `SOAK_AUDIT_2026-08-15` §3 again (a system with no real signal
producing confident output), except the output is plausible: Substack genuinely is the highest-
volume platform and 25 days genuinely is the cadence, so the structure being right is what kept
the content unexamined.

**Not a tuning problem.** `MIN_DISTINCTIVE_TITLE_CHARS`, `MAX_RESULTS_PER_DROP_POINT` and the
threshold are all downstream of a wrong instrument. Remedies, in order of how much they fix:
verify each candidate by fetching it (`content_fetch.fetch_url` exists); or record `verified` on
`PingDB` and score only verified pings; or change provider to a search index; or accept "topically
adjacent pages" as a different signal and stop gating `build_strategies` with it.

**Unaffected:** ingestion (215 drops, correctly deduped), the container work (detection reads
titles, confirmation is a human decision), and the detection *method*. The existing 256 rows
should be **labelled, not deleted** — they are correctly-recorded answers to a different question,
and silently rewriting history the engines have reasoned over is its own defect.

---

## RIPPLETRACE-NO-CONTENT-1: five engines reason about what your work is about, from tags and title words (app-owned, P2 — RESOLVED 2026-12-25)

**Status: RESOLVED 2026-12-25** (WORK_MODEL_SPEC §11.5, decision 3). The text has been stored since phase B
(2026-09-30); a piece's themes now come from it (`services/piece_themes.py`: words and phrases scored against the
owner's other pieces, no model), and the publisher's tags are kept apart as `declared_themes`. On the owner's
catalogue the pairs of pieces sharing a theme fell from 67% to 3%. Pieces with no text (YouTube) keep ingest's
themes. `content_generator`, named below, was already deleted by #501 (2026-10-25).

Found 2026-09-07, the night RippleTrace produced its first three strategies
and all three said the same thing:

```
Chatgpt Momentum Play  | Combine chatgpt focus with platform Substack within 25.2 day(s)
Case Momentum Play     | Combine case focus with platform Substack within 25.2 day(s)
Series Momentum Play   | Combine series focus with platform Substack within 25.2 day(s)
```

`chatgpt`, `case`, `series` are the words shared by *"2025 ChatGPT Case Study Series: …"* —
a naming convention, reported as a finding.

**`drop_points` has no content column.** The feed summary reaches `derive_themes` at ingest,
is used once and discarded. And `derive_themes` returns publisher tags when they exist, so
for **168 of 214** drops the "themes" are labels the author typed — declared intent, not
discovery. Only Substack (46, no tags in feed) falls through to word frequency, which returns
the title template.

**It does not stay in one field.** `influence_graph` links drops by theme overlap,
`causal_engine` emits `"shared_themes"` as a causal reason, `playbook_engine` advises writing
about them, `content_generator` drafts from them. A theme on nearly every piece links
everything to everything and turns a title word into a claim about causality.

**Echo detection is unaffected and works** — 205 pings from 214 drops in one night. This is
about the layer built on top of it.

Write-up and options: `docs/specs/RIPPLETRACE_CONTENT_REPRESENTATION_SPEC.md`. Filed as a
Question because the fix is a decision about what a drop point *is* — a reference to your
work, or a representation of it — not a tuning change.

---

## SOAK-THEN-FLIP-1: five features are built, default-off, and waiting on a soak that cannot produce evidence (P1)

**Status: OPEN, and it is the single largest block of built-but-not-on work in the repo.**
Registered 2026-08-22; the underlying audit is `docs/verification/SOAK_AUDIT_2026-08-15.md`.

Five features shipped behind default-off flags with the same plan attached — *ship shadow → ship
advisory → soak → flip*:

| Flag | Feature |
|---|---|
| `AINDY_INFINITY_THREE_AXIS_SHADOW` / `_ADVISORY` | Volume/Worth/Trajectory blend (Phase D) |
| `AINDY_INFINITY_LEARNED_ADVISORY` | Learned REFLECT calibrator (Phase 2) |
| `AINDY_SEARCH_OUTCOME_WEIGHTING` | Outcome-weighted search ranking |
| `AINDY_REASONING_NODUS_NATIVE` | Reasoning via the Nodus VM (behaviour-neutral). **Flipped ON 2026-10-22** (owner; compose default `1`) |
| `AINDY_MASTERPLAN_GOAL_ATTAINMENT_SHADOW` / `AINDY_MASTERPLAN_GOAL_ATTAINMENT` | Attribution-based attainment in `masterplan_progress` (added 2026-09-11). **The shadow half defaults ON** — it records and moves nothing — so this one accrues evidence without anyone flipping anything. Gate: `mean_divergence` on `GET /analytics/goal-attainment/shadow` over real score events |
| `AINDY_NEXT_ACTION_ACTING` | Bounded autonomous dispatch (FR-3) |

All five flags were verified present in `apps/` on 2026-08-22, read from the environment and
default-off when absent.

**Why this is one item and not five.** Each was tracked separately, inside domain rows, with the
same one-line remedy — "soak, then flip". The 2026-08-15 audit examined the accumulated data and
found the remedy unreachable: **294 three-axis records, 269 expectation predictions and 285 loop
decisions were almost entirely the same measurement repeated.** The soak had been accumulating
rows, not evidence. Its verdict — *do not flip any of them, not because the data says no, but
because there is no data* — applies to all five at once, which is what makes it one problem.

**So the blocker is not time, and running the soak longer does not help.** It is real, varied usage
by real users; the gate opens on that or not at all. Any plan that reads "wait for the soak" is
mis-specified.

**Measured again 2026-09-06, and the picture is worse than "294 records".** The three-axis shadow
ledger holds **104 rows carrying ~20 distinct measurements** across 4 users and 45 days, and until
2026-09-06 **not one row had a trajectory score at all** — no task had ever been completed with
both an estimate and an actual. There is now exactly **one** such sample (53.82, 7.6% ahead).
Part of the inflation was a defect: `TASK-COMPLETE-ORCHESTRATE-REFIRE-1` double-wrote every task
completion until it was fixed the same day. The data path is clean going forward; the ledger
before that date is not.

### ★ Update 2026-09-06 — one of the four gates was a bug, not a usage gap

Measured per gate rather than treating "soak" as one thing:

| gate | needs | state |
|---|---|---|
| Trajectory | completed tasks **with estimates** | **1 sample.** Estimates became mandatory 2026-09-06, so future tasks all count |
| Learned calibrator | ≥30 distinct `actual_score` per decision type | `review_plan` 19/30 · `create_new_task` **1**/30 · `continue_highest_priority_task` **3**/30 · `reprioritize_tasks` **2**/30 |
| Worth | value declarations | **0** — defect fixed and the Genesis entry point shipped 2026-09-07; it now asks once per plan, so this should start moving (below) |
| Search outcome weighting | search usage | `search_history`, `search_result_feedback`, `research_results` all **0** — never exercised once |

**261 `review_plan` predictions carry 19 distinct actual scores.** That ratio is the audit's
"rows, not evidence" in one line: distinct values only appear when `master_score` actually
moves, and completing a task is what moves it.

**Worth was not a usage gap at all.** `SOAK_AUDIT §2b` — Worth summing three incommensurable
kinds through one saturation scale, so a single $5,000 declaration pinned the axis at 100.0
forever and drowned every non-monetary declaration — was still unfixed. Collecting declarations
against those maths would have produced a *confidently wrong* Worth score, which is worse than
an empty one and undetectable downstream. **Fixed 2026-09-06** (per-kind scales, mean over
declared kinds); §2b is now closed and declaring is safe.

**So the honest summary:** three of the four gates advance on one action — completing tasks with
honest estimates. Search should arguably leave the soak list entirely until the feature is used
at all. What remains built-but-unreachable for Worth is the entry surface: the API exists and is
routed, but no UI calls it.

### Worth 2026-09-06 — the maths is fixed; the entry point is specced, not built

The Worth gate is no longer blocked on a defect. Per-kind scoring (#287), ordinal levels for
`intrinsic`/`strategic` with a float kept for `monetary_potential`, and several kinds per target
(#289) all landed. Declaring is now safe.

**The entry point shipped 2026-09-07.** Genesis now extracts declared worth from the
conversation and materialises it at lock, on the owner's call: *"probably in Genesis, as that's
where you could say how much each means to you or the actual value worth."* The defence the spec
called mandatory was built first: **every declaration carries the user's words and is dropped
unless those words are found in a user turn of the transcript** — enforced in
`apps/masterplan/services/genesis_worth.py`, not in prompt text.

**Genesis now asks, once, on the readiness turn** (owner's call 2026-09-07). The question is
anchored to the moment `synthesis_ready` first flips, which is already a once-only event, and an
unanswered question leaves the field null and still locks the plan.

Asking opened a hole that volunteering had kept shut: the likely reply to *"is the framework
critical?"* is *"yeah, that one"* — 14 characters, from a genuine user turn, whose entire meaning
lives in the assistant's question. Closed by rejecting quotes made **entirely** of agreement and
pointing words; one content word passes, so *"that one is critical"* still counts. This is why
quote-or-drop had to ship before the ask rather than alongside it.

The failure mode this was built around, for the record: an LLM asked to fill in a worth field
will fill it in, and a fabricated declaration is indistinguishable from a real one. Same shape
as the calibrator in §3 of the audit that "won"
by memorising a constant.

**Do not treat the individual domain rows as authoritative on this.** Several rows in
`APP-DEBT-MIGRATED-1` predate the audit and still read "soak, then flip the flag" as though it were
an ops chore. This item supersedes them.

---

## ARM-PATH-CONFINE-1: ARM has no project-root confinement — WITHDRAWN 2026-08-22, already fixed

**Status: NOT A DEFECT. Filed in error earlier the same day and withdrawn within hours.**

The concern was real when the frontend walk found it (item 20, 2026-07-22): `validate_file_path`
guarded with a blocked-segment list and an extension allowlist and never checked containment, so
any authenticated user could read any allowlisted-extension file anywhere on the server and its
contents went to an external LLM.

**It was fixed on 2026-08-05 by PR #194**, three weeks before this entry was written.
`apps/arm/services/deepseek/security_deepseek.py:95` now resolves the path first and calls
`_within_project_root()` **before** the other guards; `.resolve()` collapses traversal and follows
symlinks, and containment is checked before existence so it cannot be used as an existence oracle.
A byte-identical `SecurityValidator` in `deepseek/__init__.py` — importable as a different class
object, and therefore a bypass — was deleted in the same change.

### Why it was filed anyway, which is the part worth keeping

The walk log's summary table listed item 20's status as *"hardening recommended"* while the item's
own body said **`✅ FIXED (#194)`**. The row sat in a table headed **"Open"**. Filing this entry
took the table at its word and never read the body.

That is precisely the defect this register was audited for a few hours earlier — seven items whose
bodies said RESOLVED while their headings said nothing. **The same failure was live in the walk
log, and reading the summary instead of the entry reproduced it.** Both mismatched rows in that
table (items 18 and 20) are now corrected.

**The lesson is cheap to state and was expensive to relearn: a summary row is a claim about a
document, not the document.** When a status matters — and a P1 security item is exactly when it
matters — read the entry.

---

## GENESIS-TURN-LATENCY-1: ✅ CLOSED 2026-09-16 — one chat message takes the whole API down for ~14 minutes (app-owned, was P0 → P2) — placement removed (#294); stall not reproduced in 8 turns, 5 under memory pressure

**Closed 2026-09-16 on the soak this entry asked for.** Five more Genesis turns on runtime 2.18.0
(test account, real `gpt-4o-mini` replies), `/health` probed around each, five-minute watch after:
**3.9–4.6 s per turn, `/health` 200 in 0.04–0.46 s throughout, no stall** — while the host sat at
164–384 MB available with page-fault bursts to **46k/s**, the band the original outage was
measured in. Eight clean turns across two dates now. Postgres reinits 0, saturation 0, tracebacks 0.
The placement half closed by *removal* in the meantime (#294 — a turn is not a scoring event;
`test_genesis_turn_no_recalc.py` pins it), so the ~47 s → ~9 s → ~4.5 s line is: inline recalc →
queued recalc → no recalc. The stall stays attributed to host starvation, which has now produced
the same fingerprint with zero Genesis traffic on three occasions (§8.1 here; the 2026-09-15
06:00 cron burst). Full table and reading in `DEFECT_GENESIS_MESSAGE_LATENCY.md` §9.

**Reopens on:** a stall *following* a turn, on any host — not the fingerprint alone.

### Original entry (2026-08-23 → 2026-09-05) — retained

**Status: PARTIALLY RESOLVED 2026-09-01 (#257). Do not close it.** The placement half is fixed:
`genesis_message_orchestrate` now submits `sys.v1.job.submit` for `analytics.infinity_recalc`
instead of calling `sys.v1.analytics.execute_infinity` inline, so the ~32s of scoring work that
ran *after* the reply was already persisted is off the request path. The node also returns
SUCCESS when the submission fails, so a turn that produced a reply is no longer reported as
failed because scoring could not be queued.

**What is NOT fixed, and is the reason this stays open:** the ~14–18 minute whole-API stall was
never traced to the scoring work. The entry below says so explicitly — a `py-spy` dump mid-stall
showed MainThread idle in `select()` with executor workers parked, i.e. nothing executing app
code — and that warning is the whole point. #257 removed *a* plausible cause from the request
path; it did not demonstrate that it was *the* cause. Closing this on the strength of the fix
would convert an unexplained outage into an assumed-solved one.

**To close it:** run a real Genesis turn against the live stack and confirm both that turn
latency drops to roughly the reply-persist time, and that the stall does not recur. Until then
this is a P1 open question about the outage, not a P0 about placement.

### ★ The live turn was run 2026-09-05. Read both halves.

On a healthy box (65 page-faults/sec, all containers healthy, runtime 2.9.0):

| | 2026-08-24 | 2026-09-05 |
|---|---|---|
| turn wall time | ~47s | **~10.0s** (16:51:41.356 → 16:51:51.378) |
| API stall afterwards | 14–18 min | **none** — `/health` 200 in 0.10s |
| postgres cluster reinits | — | **0** |
| scheduler saturation | 232 and climbing | 76, all inside a 99s boot window, **0 after** |

**The stall did not recur.** That is real evidence and it is the half worth having.

**But the latency number does not mean what it looks like.** The recalculation did not run
*anywhere* — it was not deferred, it was **skipped**. `job_logs` holds **zero**
`analytics.infinity_recalc` rows, while `memory.generate_embedding` queued twice in the same
turn, so the async machinery was working and the payload was not.

`genesis_message_orchestrate` passed `context["user_id"]` — a UUID object — into
`sys.v1.job.submit`, which is effect-gated. The dispatcher JSON-serialises the payload in
`execution_gate.compute_action_id` **before the handler runs**, so it raised
`TypeError: Object of type UUID is not JSON serializable` inside dispatch and the syscall never
executed. The node's fail-soft `except` then reported the turn as successful — which is that
half working exactly as designed, and also what hid the defect.

Fixed by stringifying the id (#263), with regression tests that assert the payload survives
`json.dumps` (verified to fail against the old line).

### ★★ The deferral is now proven — turn 3, 2026-09-05 19:34, on the fixed image

```
19:34:11.217   turn starts
19:34:18.764   analytics.infinity_recalc queued
19:34:18.849   job starts
19:34:20.069   turn's last log line          <-- request path ends here
19:34:22.401   job completes                 <-- 2.33s LATER, off the request path
```

`job_logs` holds the row: `analytics.infinity_recalc | status=success | source=genesis_message`.
Independently corroborated by 2.9.0's new metric,
`aindy_syscall_outcome_total{status="success",syscall="sys.v1.job.submit"} 1.0`.

**The scoring work outlived the turn by 2.33 seconds.** That is the deferral demonstrated
rather than inferred, and it is what this entry was waiting for.

| turn | wall time | recalc |
|---|---|---|
| 2026-08-24 (original defect) | ~47s | inline, on the request path |
| 1 — 2026-09-05 16:51 (broken payload) | ~10.0s | skipped |
| 2 — 2026-09-05 18:59 (broken payload) | ~7.1s | skipped |
| **3 — 2026-09-05 19:34 (fixed)** | **~8.85s** | **queued, ran off-path** |

The turn that actually does the work sits in the same band as the two that skipped it, so
queueing costs essentially nothing on the request path. ~47s → ~8.85s with the scoring still
performed.

### The stall: not reproduced, and the likely explanation is not this defect

No stall followed any of the three turns. `/health` answered 200 in 0.10–0.56s immediately
after each; postgres cluster reinits stayed at 0; scheduler saturation warnings were confined to
a 99-second boot window and stopped entirely.

**But the honest reading is stronger than "three clean turns".** The original 14–18 minute
outage was measured on 2026-08-23 on a host that we now know was independently pathological:
7.7 GB RAM against a 23.6 GB commit charge, 40–58k hard page faults/sec, producing dead
`/health`, zero restarts and no log output *with no app traffic at all*. `CLAUDE.md` already
records that this exact fingerprint has two unrelated causes. The three clean turns were run at
**65** page-faults/sec.

So the most defensible account is that the stall was host starvation and the latency was the
placement defect — two problems that shared one fingerprint, which is precisely what the entry's
`py-spy` evidence (MainThread idle in `select()`, workers parked, nothing executing app code)
pointed at all along.

**What would still reopen it:** the stall recurring on a host with healthy
`\Memory\Available MBytes`. Downgrade to P2 rather than closing outright, because three turns
on one afternoon is not a soak.

### FR-15 remains untested, for a corrected reason

`aindy_execution_dispatch_total` is **declared but has zero samples** after all three turns —
checked at `/metrics` (307 → `/metrics/`). Earlier readings of "not emitted" in this session
were taken against `/platform/observability/metrics`, which returns the platform SPA's HTML, so
they were grepping a web page and proved nothing either way. The corrected check gives the same
conclusion on real evidence: the queued job ran through `async_job_service`'s executor, not
through the scheduler tick, so 2.7.0's async scheduler dispatch is still unexercised.

**A candidate mechanism arrived 2026-09-02 with runtime 2.7.0 — as a hypothesis, not a finding.**
FR-15's defect was that `schedule()` was the only queue drainer, ran each item synchronously, and
was registered `max_instances=1`, so one slow flow blocked every other queued item along with wait
expiry and stale-wait cleanup, which share that 1-second tick. That is the scheduler saturation
trap `CLAUDE.md` describes, and it is a plausible mechanism for the stall this entry could not
explain. 2.7.0 hands queued work to a thread pool instead
(`AINDY_ASYNC_SCHEDULER_DISPATCH`, default on).

It applies to us: we run `EXECUTION_MODE=thread`. Our `docker-compose.prod.yml` does **not** set
`EXECUTION_MODE` — only the runtime's own compose does, which is what the 2.7.0 handoff's table
refers to. See `docs/runtime/RUNTIME_2_7_0_UPGRADE.md` §1.

**Nothing here measures it.** Two unrelated causes have already produced this fingerprint (a slow
Genesis request and pure host memory starvation), and the py-spy evidence above still says the
mechanism was never identified. Treat FR-15 as the first thing to check when the live turn is run,
via `aindy_execution_dispatch_total{mode="async"}` — not as the answer.

Twin still open: `MEMORY-EXECUTE-LATENCY-1` below — the same synchronous call on
`POST /memory/execute`.

### Original entry (2026-08-23) — retained; its py-spy caveat is still the operative one

**Was: OPEN, fully specified, writable now — and measured on 2026-08-23, which raised it from
P1 to P0.** No longer blocks the V4 import: that landed (Genesis session 7, 23,124 chars, HTTP 200
in 6.3s). The import is `sys.v1.genesis.import_plan`; this defect is `genesis.message`. Those were
conflated in the old blocker note, and acting on it would have deferred the import for no reason.

### The measurement — first real conversational turn, 2026-08-23

One user message produced, inside minute 17:26: `genesis.message.started/completed`, a full Infinity
loop (`loop.started`, `loop.decision`, four `reasoning.*` events), four `external.call.*` pairs, and
the system emitting **its own `feedback.latency_spike`**. The reply persisted at 17:26:41.

**Then the API was unavailable from 17:27 to 17:45** — `unhealthy`, **zero restarts**, no log output,
**zero `system_events` written**, 118% CPU — and recovered on its own. That is the exact fingerprint
`CLAUDE.md` documents, produced here by a single chat message.

A `py-spy` dump taken mid-stall showed **MainThread idle in `select()`** and the executor workers
parked on the queue wait — nothing executing app code. So the stall is measured but its mechanism is
**not identified**; do not assume it is the scoring work without confirming.

**This is not "turns are slow".** It is a whole-API outage triggered by one conversational turn, and
it is the strongest argument in the register for doing the fix.

### Original entry

The defect is **placement plus destination**, not a product decision: the scoring work runs
synchronously on the one serialised dispatch slot, and the orchestration result is written to the
response copy rather than the persisted one (`Genesis.jsx:185` reads `data.reply` /
`data.synthesis_ready` and never references `orchestration`).

**Two corrections are already baked into the write-up and must survive any re-reading of it:**
a conversational turn *is* a scoring event — `score_history` is append-only and already carries
`trigger_event` and `score_delta`, so "recalculate on lock" would delete real signal. And the
remedy is **new code, not wiring**: `analytics` registers no async jobs at all,
`analytics.infinity_execute` is `register_job` (a synchronous callable lookup), and
`register_async_job("genesis.message")` would run the whole workflow including the LLM call, so it
cannot serve a turn whose reply the client awaits.

Write-up: `docs/verification/DEFECT_GENESIS_MESSAGE_LATENCY.md` (see §8).

---

## MEMORY-EXECUTE-LATENCY-1: ✅ CLOSED 2026-09-16 — `POST /memory/execute` recalculates Infinity on the request path — but that path has never executed (app-owned, was P3)

**Closed 2026-09-16 by removal, not by going async.** The entry's fix ("submit
`analytics.infinity_recalc` instead") was the Genesis fix's *first* shape (#263); the Genesis
precedent then moved again (#294) — the recalculation was removed outright, because a turn is
not a scoring event and 14 of 16 recalcs had a delta of exactly 0. A memory-loop execution is
the same shape: `POST /memory/execute` runs a `leadgen` search or a `genesis_message` through the
memory loop and changes neither the task graph nor the pillars, so there is nothing for the score
to move on. Re-verified before deciding: still **0 `flow_runs`** for either graph, **0
`score_history` rows** with a `memory_*` trigger, and no code anywhere consumes a `memory_*`
trigger event.

**What changed:** `memory_execution_orchestrate` no longer dispatches anything — it passes the
response through with `orchestration: None`, `orchestration_skipped: "not_a_scoring_event"`. Our
own `memory_execution` graph and its plan end at `memory_execution_run`. The node *function*
stays registered because the runtime's `memory_execute_loop` graph (registered before plugins
load, built entirely from our nodes) names it as its terminal; overriding a runtime-owned
registry entry from the app is the wrong side of the boundary, so the ask to drop it is
**FR-32**. `tests/unit/test_memory_execute_no_recalc.py` pins all of it, #294-style: the node
dispatches nothing (mutation-checked — reinserting the call fails two tests), the body names no
recalc, our graph and plan agree, and the runtime's graph still resolves its terminal.

**Not done, deliberately:** the "stringify the user id" and "queued-job acknowledgement" notes
below describe the async shape that was not taken. `watcher_ingest_orchestrate` is still not a
third instance — it consumes the result synchronously and already runs off the request path.

**FR-32 shipped in 2.20.0 (option 2) and taken on adoption, 2026-09-17:** the runtime's
`memory_execute_loop` is a default registered *after* plugin flows, so this app now registers
the graph itself, ending at `memory_execution_run`, and **`memory_execution_orchestrate` is
deleted** — the pass-through body above no longer exists. `test_memory_execute_no_recalc.py`
now pins the node's absence, both graphs and the plan ending at `run`, no recalc reachable from
the two nodes that remain, and that `register_default_memory_execute_loop()` stands down to ours.
`RUNTIME_2_20_0_UPGRADE.md` §2.

### Original entry (2026-09-01 → 2026-09-05) — retained

> ### ★ Downgraded — the defect is real, the exposure is zero
>
> Established 2026-09-05 while resolving a contradiction between this entry and
> `MASTERPLAN-NO-SCORING-1`: this entry said the memory trigger runs synchronously on the request
> path, while `score_history` held no `memory_*` row at all. Both could not be true.
>
> **The resolution is that the node has never run.** `memory_execute_loop` and `memory_execution`
> have **0 `flow_runs`** — 25 distinct workflows have executed on this stack and neither is among
> them. And nothing calls the endpoint: no reference in `client/`, none in `@aindy/ui-kit`, none
> in `apps/` beyond a result-extractor mapping at `apps/automation/bootstrap.py:199`.
>
> So the code below is accurate and the defect is genuine — it is simply **latent**. The
> synchronous `execute_infinity` sits on a route with no caller in this repo.
>
> **Downgraded P2 → P3, not closed.** The code is still wrong, `POST /memory/execute` is
> runtime-owned and may have consumers outside this repo, and the moment anything here calls it
> the original P2 framing applies unchanged.
>
> **It becomes P2 again the day `flow_runs` shows a `memory_execute_loop` row.** That is a cheap,
> specific trigger to watch for, and better than a periodic re-read of this entry.

**Status: OPEN (P3, latent).** Found 2026-09-01 while fixing `GENESIS-TURN-LATENCY-1` (#257). This
is the same defect in a second flow, and it is filed because the Genesis fix deliberately changed
only the one flow the outage was measured on.

### The call site

`apps/automation/flows/flow_definitions.py:400` — `memory_execution_orchestrate`:

```python
orchestration = _syscall_data(
    "sys.v1.analytics.execute_infinity",
    {"user_id": context.get("user_id"), "trigger_event": f"memory_{workflow}"},
    context,
    "score.recalculate",
)
```

It is on a real user request path, not a background one. `POST /memory/execute` (runtime
`memory_router.py:811`, authenticated, rate-limited 30/min) runs the `memory_execute_loop` flow,
whose terminal node is `memory_execution_orchestrate`. The caller waits for the full Infinity loop
before getting a response, exactly as a Genesis turn did.

**The graph is runtime-owned, which is worth knowing before touching it.** `memory_execute_loop`
is registered in `aindy-runtime` at `AINDY/runtime/flow_definitions_memory.py:467-478`, behind an
`if "memory_execute_loop" not in FLOW_REGISTRY` guard. The app separately registers a
*same-shaped* graph under a *different* name, `memory_execution`
(`apps/automation/flows/flow_definitions.py:766-774`). Both chains end in the same app-owned node,
so fixing the node fixes both callers — but do not go looking for a `memory_execute_loop` graph in
this repo, because there isn't one.

### Two ways it is *milder* than the Genesis case — do not copy the P0 framing

1. **It already fails soft.** The `except` branch returns `SUCCESS` with
   `orchestration_error` set, so a scoring failure does not fail the caller's request. Genesis
   returned `FAILURE` and told the user the turn failed. That half of the bug is absent here.
2. **It is unmeasured** — and as of 2026-09-05 we know *why*: the path has never executed
   (see the ★ box above). No latency trace, no stall, no outage has been attributed to this
   endpoint because nothing has ever called it. The Genesis P0 rating came from an observed
   ~14-minute API outage; nothing comparable has been recorded here. Rating it P2 on the strength
   of the shared root cause was deliberate — inflating it to P0 by analogy would repeat the
   mistake the 2026-08-22 reconciliation note calls out — and the same discipline is why it is
   now P3 rather than left at P2.

### What the fix looks like

The machinery now exists — `analytics.infinity_recalc` is registered with the runtime's
`async_job_service` (`apps/analytics/bootstrap.py`), so this is a two-line change to submit
`sys.v1.job.submit` with `trigger_event: f"memory_{workflow}"` rather than new plumbing.

**★ Stringify the user id when you do, or this silently does nothing.**
`flow_definitions.py:420` currently passes `context.get("user_id")` — a raw UUID — and that
is fine *today* because `sys.v1.analytics.execute_infinity` is not effect-gated.
`sys.v1.job.submit` **is**: the dispatcher JSON-serialises the payload in
`execution_gate.compute_action_id` before the handler runs, so a UUID raises
`TypeError: Object of type UUID is not JSON serializable` inside dispatch and the job is never
queued. The node's `except` branch then reports success and nothing looks wrong.

That is not hypothetical — it is exactly what the Genesis fix (#257) shipped with, and it took
a live turn on 2026-09-05 to find it. Every contract check passed, because the difference is
the gate path rather than the payload shape. `tests/unit/test_job_submit_payload_serializable.py`
now pins the Genesis side; extend it when this one moves.

**One thing to check first that did not apply to Genesis.** This node attaches its result to
`response["orchestration"]` on `memory_execution_response`, which *is* returned to the caller
(`apps/automation/bootstrap.py:198-199` maps both `memory_execution` and `memory_execute_loop` to
that key). For Genesis it was verified that nothing read the equivalent value. Here the check was
narrower: no client file references `memory_execution_response`, and the `orchestration` reads in
the client belong to the `task_completion` flow (`MasterplanProjectionContext.jsx`). That is
suggestive, not conclusive — confirm no API consumer reads it before dropping it, or keep
returning a queued-job acknowledgement in its place.

### Explicitly NOT a third instance

`watcher_ingest_orchestrate` (`flow_definitions.py:584`) makes the same synchronous
`execute_infinity` call and is **not** part of this item. It runs only in the `watcher_ingest`
flow, which is dispatched through `register_async_job("watcher.ingest")`
(`apps/tasks/bootstrap.py:226`) — already off the request path. The HTTP endpoint
`POST /watcher/signals` runs a different flow (`watcher_signals_receive`) that does not include
that node. It also *consumes* the result synchronously (`next_action = orchestration["next_action"]`),
so it could not be made async without a redesign. Checked and ruled out rather than left
ambiguous, because a grep for the syscall name returns it and it looks like a twin.

---

## GENESIS-CLIENT-FABRICATES-FAILURE-1: ✅ RESOLVED 2026-09-05 (#275) — the UI no longer invents an assistant turn

> ### ✅ Fixed
>
> `role: "ai"` is gone from every error path. A transport failure is now a status line on the
> **user's own turn** with a Retry link, so the AI never speaks unless the server said it did and
> the rendered transcript cannot diverge from the persisted one.
>
> **The 408 case does what the fix shape asked for.** On timeout the client re-fetches the session
> via the existing `getGenesisSession` / `restoreMessages` path; if the transcript now ends with an
> assistant turn, that turn is adopted — the reply had landed and the request was merely slow.
> Recovery is best-effort, and when it fails the turn is marked rather than declared lost, because
> at that point we genuinely do not know.
>
> Wording is distinguished per the entry's point 1: a timeout reads *"Still sending — the reply may
> arrive on reload"*, never *"try again"*, because re-sending risks duplicating work that already
> succeeded.
>
> **Regression tests verified against the old code** — `client/src/test/genesis-turn-failure.test.jsx`,
> 5 tests, all 5 failing on the previous catch block. One of them initially passed for the wrong
> reason (asserting the absence of a string is also true of a test that never sent anything), so it
> now asserts `sendGenesisMessage` was actually called first.
>
> **Still upstream, and unchanged:** the 30s ceiling itself lives in `@aindy/ui-kit`. Raising it was
> never this entry's ask. Worth noting the exposure dropped independently — turns now complete in
> 7–10s against that ceiling (`GENESIS-TURN-LATENCY-1`), so this path should fire rarely. That is
> mitigation, not a fix, and the fix is what shipped.

### Original entry (2026-08-23) — retained

**Was: OPEN.** Found 2026-08-23 during the first real Genesis conversation, and it is a separate
defect from the latency that caused it.

`@aindy/ui-kit` aborts a request at a hardcoded **30 seconds** and raises
`ApiError(408, "Request timed out after 30 seconds.")`. `Genesis.jsx:196` catches **any** error and
does this:

```js
setMessages(prev => [...prev, { role: "ai", content: "Protocol error. Sync failed. Please try again." }]);
```

Three problems, in increasing order of seriousness:

1. **The message is wrong.** A timeout is not a protocol error, and "try again" invites a duplicate
   submission of work that already succeeded.
2. **The work had succeeded.** The server persisted the real reply at 17:26:41; the client gave up at
   30s. The user was told it failed while the answer sat in the database.
3. **It fabricates an assistant turn.** The UI transcript now contains a message the model never
   produced and the server never stored, so the rendered conversation **diverges from the persisted
   one** until reload. A synthetic turn attributed to the AI is worse than an error banner.

**Fix shape (all three shipped in #275):** render transport failures as a *status on the user's own
turn* (retryable), never as an assistant message; distinguish 408 from other errors; and on timeout
re-fetch the session rather than assuming the turn was lost — it usually was not.

**Related but not the same:** the 30s ceiling lives in ui-kit, so raising it is an upstream change,
while not inventing a turn is entirely ours.

---

## GENESIS-USER-BUBBLE-UNSELECTABLE-1: user messages cannot be copied, assistant messages can (P3)

**Status: OPEN — reported, not reproduced, cause unknown.** Reported by the owner on 2026-08-23.

Searched and found **no cause in our code**: `Genesis.jsx:318-330` renders both roles with identical
markup differing only in Tailwind colour/alignment classes, there is no `select-none` or
`user-select` rule in `client/src/**/*.css`, and none in the `@aindy/ui-kit` bundle.

So this needs to be reproduced in a browser with devtools rather than diagnosed from source —
computed styles on the user bubble are the first thing to read. Filed at P3 because it is a
papercut, and filed at all because "I could not find it in the code" is not the same as "it is not
happening".

---

## TASK-COMPLETE-ORCHESTRATE-REFIRE-1: ✅ RESOLVED 2026-09-06 — a repeat completion re-ran the full orchestration

**Status: RESOLVED. Found by measurement, not by reading code** — the owner completed one real
task and the ledger showed the duplicate.

### What happened

One task completion (task 17, "Fix Nodus Issues") reached the API as **four `tasks.complete`
calls**, producing **four `task_completion` flow runs** and duplicate rows in both score tables:

```
score_history:
  04:35:25.83 | 34.71 | task_completion | delta -11.05
  04:35:36.50 | 34.71 | task_completion | delta 0        <- a recalc that could not change anything
```

### Why the existing idempotency guard did not stop it

`complete_task` **is** idempotent — `TASK-COMPLETE-IDEMPOTENCY-1` (resolved 2026-07-17) added the
`if task.status == "completed": return` guard, and it worked correctly, no-op'ing three of the
four calls.

**But the orchestration is a sibling flow node, not a callee.** The flow plan is
`task_validate → task_complete → task_orchestrate`, and `task_orchestrate` dispatched
`sys.v1.task.orchestrate` unconditionally — it had no way to see that `task_complete` had been a
no-op. `orchestrate_task_completion` guards only on `not task or not owner_user_id`, and by the
time it runs, `task.status == "completed"` in *both* the genuine and the repeat case, so status
alone cannot distinguish them. Everything downstream re-fired: memory capture, downstream
unlock, ETA recalc, and a full `calculate_infinity_score`.

The comment on the guard claimed it prevented "the Infinity re-score". It did not, and that
wrong comment is why this looked covered. Corrected in place.

### Why it mattered more than a duplicate row

It polluted the evidence base of `SOAK-THEN-FLIP-1` (P1). That ledger holds **105 rows carrying
only 20 distinct measurements**, and the 2026-08-15 audit's verdict — *the soak accumulated rows,
not evidence* — is partly this defect. Only 2 rows have ever carried a trajectory score, and they
are this duplicate pair: the entire trajectory evidence base was **one measurement, written twice**.

### The fix — two layers

1. **Server (authoritative).** `task_orchestrate` skips the chain when `task_complete` returned
   the no-op sentinel, matching on a shared `TASK_ALREADY_COMPLETED_PREFIX` constant so the two
   files cannot drift. Returns `SUCCESS` with `{"skipped": true, "reason": "already_completed"}` —
   a repeat is a legitimate no-op, not a failure.
2. **Client.** `TaskDashboard`'s Done button had no disabled state and no pending label, and
   `velocityMessage` is only set *after* the await resolves — so a ~14s completion gave no sign
   the click had registered, which is what invited the re-clicking. Now single-flight per task,
   with the flag cleared in `finally` so a genuine failure can still be retried.

### Follow-up 2026-09-06: the estimate was optional, and TaskDashboard was the only unguarded surface

Verifying the fix on the rebuilt image produced **one** score row where it previously produced
two — confirmed. But the same completion showed a second, larger problem:

```
04:35  volume 2.47  effort_hours 1  completed_count 1  trajectory 53.82  pace 1.076
06:53  volume 2.47  effort_hours 1  completed_count 2  trajectory 53.82  pace 1.076
```

Real work was done and **two of the three axes did not move at all**. The task was created with a
blank estimate, so `Task.duration = 0` — and `duration` is what Volume *sums*, while
`compute_trajectory` does `if est_hours <= 0: continue` and skips the task outright. Only
`completed_count` moved.

`estimated_hours` was optional in the create form. That is a data-loss default: a task can be
logged, worked and completed while remaining invisible to the exact measurement
`SOAK-THEN-FLIP-1` is blocked on. **Now required** (native `required` + `min="0.25"`, with a JS
backstop for programmatic submits).

The owner also reported the create button "takes a second to actually enter and then come up —
that's why I made it twice", which produced duplicate tasks 18 and 19. Same root cause as the
Done button: no in-flight feedback. ADD is now single-flight with an `ADDING…` state.

**Is this frontend-wide? No — checked, and TaskDashboard was the outlier.** The other live
mutating surfaces already disable their controls while in flight:

| surface | guard |
|---|---|
| `Genesis` | `loading`, `resuming`, `synthesizing` |
| `MasterPlanDashboard` | `saving`, `activating === plan.id` |
| `PostComposer` | `loading` |

The 11 components with no in-flight state at all are the `*Panel.jsx` manual-KPI calculators —
the known-dead formula surface — so they are not worth guarding. A first pass at this survey
inspected handler bodies and wrongly flagged all six live surfaces as unguarded; the guards are
on the buttons, not in the handlers. Check the JSX, not the handler.

### The polluted rows were removed 2026-09-06

The two duplicate rows this defect produced were deleted by id after the fix merged, so the
ledger reflects one completion rather than two:

| table | kept | deleted |
|---|---|---|
| `score_history` | `a293eab4…` 04:35:25.83, `score_delta = -11.05` | `f4c13b8a…` 04:35:36.51, `score_delta = 0` |
| `three_axis_shadow_records` | `728bcadd…` 04:35:23.94 | `1c1aa8a2…` 04:35:36.37 |

The kept row of each pair is the one carrying the real delta; the deleted one is the no-op
recalculation. Both were exported to CSV before deletion.

**Scope was deliberately narrow — only these two rows.** The ledger still holds 104 records with
about 20 distinct measurements, and that repetition is *not* this defect: it is the scheduled
recalc honestly recording "nothing changed" on an idle stack. Those rows are legitimate and were
left alone.

**★ The trajectory evidence base is now exactly one sample** (`shadow_with_trajectory = 1`).
Anyone reading `SOAK-THEN-FLIP-1` should take that literally — one completed task with both an
estimate and an actual, scoring 53.82 at 7.6% ahead of estimate. It is the first such sample the
system has ever had, and it is not a soak.

### Not the same as INFINITY-RECALC-DEBOUNCE-1

That entry (still open) describes *alternating* triggers defeating a debounce keyed on
`trigger_event`. Here the triggers **matched** and no debounce was involved: four separate
submissions each ran a legitimate flow. Fixing this does not close that one, and this defect is
one reason it had never been reproduced — the duplicates it predicted were arriving by a
different route.

---

## INFINITY-RECALC-DEBOUNCE-1: ✅ RESOLVED 2026-09-06 — a Genesis turn no longer recalculates the score

**Status: RESOLVED.** The owner answered the question this entry had been reduced to:

> *"I'm gonna go with a no, as it would happen or could happen way too often. We're already
> calculating the turn itself, but then recalculating on every turn is a bit much… my overall
> point is I don't think it needs to be recalculated on each turn specifically."*

`genesis_message_orchestrate` is **removed**, and the `genesis_message` flow now ends at
`genesis_message_execute`. Deleted rather than emptied — an empty pass-through in a flow graph is
the dead-surface shape this repo keeps rediscovering.

**Both original defects are now unreachable rather than fixed**, which is what the verification
below predicted: the debounce's trigger-mismatch short-circuit and the per-trigger lease each
required a `genesis_message` recalculation to collide with another trigger, and there is no
longer one.

**The score is not stranded** — checked before removing anything. Eleven other triggers remain,
including `masterplan_goal_state_changed`, which covers what a Genesis session actually
*produces* (a changed plan) as distinct from the conversation about it — plus the daily
`scheduler.infinity_scores` cron at hour 7. That cron is the "polling recalculation" the owner
floated as an idea; it already existed, and it is what this removal leans on.

**One deletion worth flagging.** `tests/unit/test_job_submit_payload_serializable.py` guarded the
UUID serialization defect (#263) and tested only this node, so it had no subject left. Deleting
tests that assert nothing is right; losing the lesson is not — and `sys.v1.job.submit` has no
other caller in `apps/`, so nothing else covers it. The effect-gate JSON trap is now
`RECURRING_DEFECT_PATTERNS.md` §6.

*Reframing evidence retained below — it is what made the question answerable.*

**Status: OPEN, REFRAMED. Verified against a running stack 2026-09-06 — and the mechanism below
has never fired.** The entry was filed "grounded in code, not reproduced"; the write-up's §5 asked
for three checks before fixing anything. They are done (write-up §7), across 109 `score_history`
rows spanning 2026-07-23 → 2026-09-06.

**Both original claims are accurate in code. Neither has occurred.**

- The debounce short-circuits on a trigger mismatch (`infinity_orchestrator.py:99`) — real, but in
  46 days **every** pair of recalculations under 60 s apart has the **same** trigger on both sides.
  The alternating traffic the entry describes does not exist; real traffic arrives in bursts of one
  trigger, because that is what a conversation is. **This inverts the stated remedy**: the entry
  says "raising the window would not help", when the 1-second window is in fact the only thing
  letting the real duplicates through.
- The lease embeds the trigger (`analytics.infinity:{user}:{trigger}`) — real, and only reachable
  via the alternating pattern that does not occur. Still unverified; still a genuine race.

### ★ What the measurement actually found

`score_delta = master - previous_master`. Of **16** `genesis_message` recalculations, **14 produced
a delta of exactly 0** — including four consecutive turns 10–15 s apart, all scoring 42.140:

| | |
|---|---|
| `calculate_infinity_score` alone | 0.03 – 0.61 s |
| full per-user recalculation | **1.8 – 4.1 s** (almost entirely `gather_support_state`) |
| information produced by 14 of 16 | **none** |

**So this is not a throttling problem.** The question is whether a conversational turn should
trigger a score recalculation at all. A turn changes the transcript — not the task graph, the
metrics, or the pillars — so the score has nothing to move on until something is *done*. The
write-up's §3 already noticed somebody decided a turn is a scoring event "and then did not finish
the decision"; this is the evidence that finishes it.

### To close it

**Do not build a better debounce** — tuning a window to suppress recalculations that should not be
requested is the wrong layer, and it would bury the real decision. The open question is the
owner's: *should a Genesis turn recalculate the score?* If no, the change is at the call site
(`flow_definitions.py`), and both original defects become unreachable rather than fixed.

*Original entry, retained — its code reading was correct and is what made the measurement
targeted:*

**Status: OPEN. Grounded in code, not reproduced.** Low severity today, high at real usage — which
is the point, since every measurement gate is currently usage-blocked.

`user_scores` stores `trigger_event` only for the **most recent** run, so in alternating traffic the
debounce cannot fire: scheduled stamps `scheduled`, a chat turn mismatches and recalculates, stamps
`genesis_message`, and the next scheduled run mismatches again. Raising the window would not help —
`_ANALYTICS_DUPLICATE_DEBOUNCE_SECONDS = 1` is a double-submit guard, and the mismatch
short-circuits first. Separately, the **lease embeds the trigger**, so two different-trigger recalcs
for one user take different leases and may overlap, both upserting one row.

Write-up: `docs/verification/DEFECT_INFINITY_RECALC_DEBOUNCE.md`.

---

## HEALTH-EVENT-VOLUME-1: liveness telemetry regrowth — RESOLVED upstream in runtime 2.6.0 (FR-18)

**Status: RESOLVED 2026-08-23 — runtime 2.6.0 adopted.** Measured across the upgrade boundary on
the live stack: **160 liveness rows in the final hour of 2.4.1 → 1 row in the first 3 minutes of
2.6.0**, with the stored payload dropping from ~28 kB / 26 keys to **356 bytes / 10 keys**.
`/health/detail` still serves the full snapshot on demand.

**Two corrections to what this entry originally claimed.** The rate was recorded as ~98 MB/day,
derived from a 34-day total; measured live, the database went **182 MB → 232 MB in about seven
hours**, i.e. closer to **170 MB/day**. The 34-day figure understated it because the stack was not
running continuously across those days. And the entry said pruning was "a mitigation, not a fix" —
correct at the time, and the fix has now landed at source, so no periodic re-pruning is needed.

*Original entry below, retained because the diagnostic it records (a `pg_dump` dominated by one
table) is the thing that found it.*

The runtime persists the entire `/health` response on every liveness probe, and the container
healthcheck probes every 15s. On 2026-08-22 this was **3653 MB of a 3796 MB database** —
120,444 `health.liveness.completed` rows. Pruned to 182 MB the same day (stop the api, delete the
rows, `VACUUM (FULL, ANALYZE) system_events` — VACUUM FULL takes ACCESS EXCLUSIVE, so the api must
be down).

**Pruning is the mitigation, not the fix: it regrows at ~98 MB/day.** Until FR-18 lands, this needs
periodic re-pruning, and a `pg_dump` of this stack will be dominated by that one table (a plain
dump exceeded 4.3 GB; `--exclude-table-data=system_events` produced 17 MB).

Runtime request: `docs/runtime/RUNTIME_FEATURE_REQUESTS.md` FR-18. The app-side lever not taken is
raising the healthcheck interval, which trades write volume for slower failure detection.

---

## TEST-INFRA-GAPS-1: coverage is never measured, migrations are never replayed, no E2E (P2)

**Status: OPEN.** Registered 2026-08-22 from an audit of the 2026-05-25 gap report
(`docs/archive/2026-05-25-missing-tests-gap-report.md`, archived the same day). Eleven of that
report's fourteen recommendations are done and one was superseded; these three are what is left.

**1. Coverage is inert.** `pytest-cov` is in the test extras and has never been invoked: zero
`--cov` flags across every workflow, and no `.coveragerc` exists. The repo has 95 test files and no
idea what they cover. Starting point is a floor (say 40%) ratcheted upward, not a target.

**★ Item 1 CLOSED 2026-09-11 — measured, and a floor set.** First measurement, `pytest tests
-m app_profile` (the CI suite), 23,658 statements under `apps/`: **56%**. `.coveragerc` sets
`fail_under = 55`; `app-ci.yml` enforces it on the same step and uploads `coverage.xml`. The
ratchet rule is in `.coveragerc`: raise the floor to one point under any higher measurement,
never lower it to make a PR pass. The spread is the useful number — it is not one repo at 56%,
it is:

| app | covered | app | covered |
|---|---|---|---|
| `_shared` | 100% | `authorship` | 54% |
| `autonomy` | 94% | `masterplan` | 51% |
| `dashboard` | 79% | `freelance` | 50% |
| `network_bridge` | 73% | `social` | 50% |
| `search` | 72% | `agent` | 48% |
| `analytics` | 62% | `tasks` | **46%** |
| `identity` | 61% | `automation` | **43%** |
| `arm` | 58% | `_bootstrap_validator.py` | **0%** |
| `memory` | 56% | `rippletrace` | 56% |

`tasks` at 46% is a core domain (startup fails without it) and the one this week's work leaned
on hardest; `automation` at 43% owns the loop-adjustment path `SYSCALL-SILENT-ERRORS-1` is
watching. Those two are where a raised floor should come from. `_bootstrap_validator.py` at 0%
is a validator CI runs directly (`validate_bootstrap_deps`) rather than through pytest, so it
is exercised, just not counted.

**2. `alembic upgrade head` is never run in CI — found during this audit, and the narrowest of the
three.** There are **154 app-owned revisions** and nothing replays them. `deploy-bootstrap-guard.yml`
does exercise a real pgvector service on any PR touching `alembic/**`, but it mirrors
`docker/entrypoint.sh`: bootstrap-schema, then `deploy_bootstrap.py`, then a `serve` boot — a
**stamp** path on a *fresh* database. That is the correct guard for a fresh deploy, and deliberately
so: a bare `upgrade head` on a fresh DB replays the pre-split revisions and drifts the runtime-owned
tables, which is the exact failure `APP-DEPLOY-1` fixed.

The gap is the *other* path. Upgrading an **existing** database is what a real deployment does, and
it is the one path CI never takes. A revision that breaks only on replay against populated tables
would reach production unchallenged. Any fix must respect `docs/operations/MIGRATION_POLICY.md` and
the runtime/app split of `alembic_version_runtime` vs `alembic_version`.

**★ Item 2 CLOSED 2026-09-11.** `scripts/replay_app_migrations.py`, run as Step 5 of
`deploy-bootstrap-guard.yml` after the fresh path: seeds a user, plan, task, drop point and ping;
snapshots the schema; downgrades the newest 16 app revisions; `upgrade head`; requires the schema
to come back identical (tables, columns with types and nullability, indexes) with the seed rows
intact and their defaults applied (`pings.verification = 'unverified'` on a pre-existing row is
the exact case). First run on a throwaway pgvector: 16 down, 11 tables removed, 16 up, 105 tables
identical. It refuses a `DATABASE_URL` that looks like the local stack's, because it downgrades.
**Bound:** it is a round trip over the newest revisions, not a fixture from production — it
proves reversibility and replay over rows, not that the box's database matches. Runs on any PR
touching `alembic/**`. Items 1 (coverage) and 3 (E2E) remain open.

**3. No E2E job.** No Playwright anywhere in CI. Unit tests catch component failures and the build
smoke catches compile failures; neither catches a broken user flow. `README.md` already records this
as a deliberate deferral pending a stable CI auth/backend fixture story, so this is the least urgent
of the three — but it should be a decision that gets revisited, not one that silently sticks.

---

## CLIENT-ERROR-TELEMETRY-1: client error reporting has never worked — WITHDRAWN 2026-08-22, route now exists

**Status: NOT A DEFECT.** Filed in error the same day and withdrawn hours later, alongside
`ARM-PATH-CONFINE-1`, for the same reason: the walk log entry describes 2026-07-22 and nobody
re-checked it against the running stack before filing.

At the time of the walk, `reportClientError` POSTed to `/client/error` and every call 404'd. The
runtime has since shipped the route. Verified live on 2026-08-22:

```
POST /client/error                  -> 204
POST /client/definitely-not-a-route -> 404      (so 204 is a real route, not a catch-all)
```

`/client/error` appears in `/openapi.json` with `post` as its only method. The runtime-or-app
question the walk log posed — *"either the route belongs in the runtime and is missing, or the
client should stop pretending to report"* — was answered upstream in the runtime's favour.

**Not verified:** whether the client's reports now arrive intact and are readable anywhere. Only
that the endpoint exists and accepts them.

---

## TRACE-ID-DUAL-1: every response carries two different trace ids (runtime-owned, P2) — CLOSED in aindy-runtime 2.12.0

**Status: ✅ CLOSED 2026-09-12 in `aindy-runtime==2.12.0` (FR-26 shipped), adopted in
`docs/runtime/RUNTIME_2_12_0_UPGRADE.md`.** Re-measured with the same request rather than
taken from the handoff: `tests/unit/test_trace_id_envelope_contract.py` posts
`/apps/tasks/create` and asserts body `trace_id == X-Trace-ID`. It **fails on 2.11.0** with two
ids and passes on 2.12.0, and it stays in the suite so the next adoption re-checks it. The
runtime did not start honouring a client-sent `X-Trace-ID` (their trust-boundary call), and no
client-side workaround existed to remove. The ~40-site app workaround was never taken.

*Entry as it stood 2026-09-11, retained:* **VERIFIED and ROOT-CAUSED — runtime bug, one line,
filed as FR-26.**
Reproduced with an authenticated `POST /apps/tasks/create` on 2.9.0: the `X-Trace-ID` header
and `data.trace_id` agree (16 events — the flow, syscalls, memory, `task.created`); the body's
top-level `trace_id` is a different uuid holding only the route's `execution.started/completed`
(4 events). Cause: `ExecutionContext.from_request` (`core/execution_pipeline/context.py:38`)
reads only *incoming* request headers — which a browser never sends — and mints its own id,
ignoring the `request.state.trace_id` the `log_requests` middleware set two frames earlier. Still
present at v2.11.0. The app-side workaround (`metadata={"trace_id": …}` at ~40 call sites) was
deliberately not taken; see FR-26 for why. **Closes on the runtime release that adopts it.**

*Original entry, 2026-07-22, retained:* Found during the Phase 2b trace-continuity check. Two
sibling items filed from the same walk log turned out to be long fixed, so this was treated as
unconfirmed until re-verified.

A single `POST /apps/tasks/create` returns an `X-Trace-ID` header and a `data.trace_id` that agree,
plus an **envelope `trace_id` that differs** — and both resolve to *different* execution graphs
(12 entries vs 2). Anyone debugging from a trace id gets a different picture depending on which of
the two they picked up, with nothing indicating there was a choice.

---

## RUNTIME-GUEST-CONFINE-1: Nodus guest scripts run unconfined (runtime-owned, P0) — CLOSED in aindy-runtime 2.2.0

**Status: ✅ CLOSED in `aindy-runtime==2.2.0` (2026-08-16).** The guest VM was being built with
none of the confinement arguments it accepts. The fix denies all three classes — **31 builtins**
now raise `SandboxError` naming the flag: 7 subprocess, 18 network (all `http_*` and `_async`
variants), 6 host environment (including the writes `env_set` / `env_unset`).

**Our exposure was zero, verified app-side rather than taken on trust.** Scanned every Nodus
source in this repo — `apps/analytics/nodus/reasoning_apply_v1.nd` and the `.nodus/` tree — for
any denied builtin: no matches. Also confirmed **nothing generates Nodus source at runtime**
(`analytics/bootstrap.py:225` registers packaged `.nd` files from disk and nothing else), which
was the runtime team's one caveat on their own measurement.

**The app-side posture below is therefore retired.** If a future script needs one of the denied
builtins, the mediated seams are `call_tool(...)` for outbound effects (enforces the run's scoped
capability token) or bare `sys(...)` for runtime capabilities; configuration should arrive via
flow state or `input_payload` rather than host env. There is deliberately **no env var to disable
the confinement** — per-execution declaration is `EXEC-ENV-BIND-1`, still open upstream.

---

### Original entry (2026-08-15) — retained for context

**Status:** Open upstream, recorded here 2026-08-15 because **we run Nodus scripts** and the
mitigation until it ships is an app-side posture, not a code change.

Reported by the runtime team in `APP_HANDOFF_v2.1.0.md` §7. A guest script executed through the
runtime reaches `subprocess`, network and the host environment **without passing the syscall
dispatcher, the capability token, the effect ledger or the egress guard**. Demonstrated, not
inferred: a guest script created a file on the host filesystem.

**Do not read the sandbox-escape gate as covering this.** That suite (17/17 PASS) certifies the
Tier-2 extension sandbox reached through `plugin_host.py`. The guest VM is a different seam and
has never been in its scope, so "17/17 PASS" and "the guest runs unconfined" are both true.

**Mitigation until the fix ships: treat Nodus script content as trusted input.** Scripts arrive
through an authenticated route, but they are *data*, not deployed code — the same distinction that
made the ARM file-path issue (#194) a real exposure rather than a theoretical one. Concretely:
do not add a surface that accepts `.nd` content from an untrusted party, and keep
`AINDY_REASONING_NODUS_NATIVE` soak-gated as it already is.

The runtime team reports the fix is three keyword arguments and that no first-party script in
either repository uses the affected modules, so adoption should be a version bump with no app
change. **Revisit on the release that closes it.**

---

## APP-DEPLOY-1: server deploy artifact (app-consuming-the-framework image) — RESOLVED (2026-07-13)

**Status:** Resolved (2026-07-13). App-owned. Scaffold + a real Linux build/boot test done; the
fresh-DB schema-guard bug found and fixed; the clean-ownership split is now wired to the runtime's
`bootstrap-schema` command (shipped in aindy-runtime 1.7.0); and a CI regression guard
(`.github/workflows/deploy-bootstrap-guard.yml`) exercises the fresh-DB path end-to-end on Linux —
`bootstrap-schema` (runtime tables + baseline) → `deploy_bootstrap.py` (app tables + baseline) →
`serve` boots app-profile (guard accepts) → idempotency re-run — on every deploy-path PR. It runs
the entrypoint's exact steps, so a dedicated Docker image rebuild is no longer needed to catch a
regression here.

**Schema-guard bug — FOUND + FIXED (2026-07-11).** A real Linux build/boot test (deploy image on
the test network, driving one agent run over HTTP) showed the entrypoint's `alembic upgrade head`
**fails on a fresh DB**: the 100+ pre-split app revisions rebuild the *runtime-owned* tables
(`agent_runs`, `execution_units`, `users` …) at a drifted schema, and `aindy-runtime serve`'s
startup guard then refuses to boot (`RuntimeError: Runtime-owned schema is incompatible with
packaged metadata`). `alembic/alembic/env.py`'s `include_object` only excludes those tables from
*autogenerate* — replaying the historical revisions still builds them drifted. The runtime is
behaving correctly (the guard is doing its job). **Fix:** the entrypoint now calls
`scripts/deploy_bootstrap.py` — fresh DB → `Base.metadata.create_all` from packaged metadata (so
runtime tables match the guard) + `alembic stamp head`; existing DB → `alembic upgrade head`.
Verified: with `create_all` (skipping the drifted alembic build), serve boots app-profile
(default-apps, 17 apps) and drives a run through plan→approve→execute on Linux.

**Clean-ownership split — WIRED (2026-07-13, aindy-runtime 1.7.0).** The requested runtime command
shipped: `aindy-runtime bootstrap-schema` builds the runtime-owned tables from packaged metadata AND
stamps `alembic_version_runtime` (idempotent; `--reconcile` for additive drift). The entrypoint now
runs it FIRST, then `scripts/deploy_bootstrap.py` handles only the app side (fresh: create_all — the
runtime tables already exist and are skipped — + `alembic stamp head`; existing: `alembic upgrade head`).
This gives both version lines a proper baseline, so a future runtime schema upgrade has a stamped
`alembic_version_runtime` to migrate from (the gap the interim app-side create_all couldn't close).
Running `bootstrap-schema` on an existing DB also back-fills that baseline on DBs first built by the
interim create_all-only path. (Previously-failed old-entrypoint deploys never booted past the guard,
so there are no successfully-deployed pre-fix DBs to migrate; a fresh redeploy picks up the split.)

**Context:** The apps repo shipped only `client/Dockerfile` (frontend) and
`docker-compose.test.yml` (datastores for the test runner). It had no server deployable for the
app profile — an image that installs the pinned `aindy-runtime` and provides the app plugin
manifest so `apps.bootstrap` registers the domain apps into the runtime via the plugin ABI.

**Delivered (this change):**
- `Dockerfile` — installs the app package (pulls `aindy-runtime>=1.9.0,<2.0`), copies the
  app-profile inputs (`aindy_plugins.json`, `apps/`, `alembic/`, `alembic.ini`), and serves via
  `aindy-runtime serve` from the repo root (shape follows the runtime's own `aindy-runtime init`
  scaffold: `libpq-dev`, `AINDY_HOST=0.0.0.0`).
- `docker/entrypoint.sh` — runs `scripts/deploy_bootstrap.py` (fresh DB: `create_all` from
  packaged metadata + `alembic stamp head`; existing DB: `alembic upgrade head`), then execs
  `aindy-runtime serve`. A `PRE_SERVE_CMD` hook is available for a runtime pre-serve step if the
  deploy contract adds one. (Originally a bare `alembic upgrade head`; see the schema-guard fix above.)
- `docker-compose.prod.yml` — `api` (built app image) + Postgres/pgvector (persistent) with a
  `/health` healthcheck; Redis under a `full` profile and Mongo optional, mirroring
  `aindy-runtime init`.

**Verified so far (2026-07-05):** against the pinned runtime `1.5.3` (the local venv was stale at
`1.5.1` and was upgraded), the app boots app-profile (boot_profile=default-apps,
app_plugin_count=17) and `scripts/check_api_reference.py` reports 0 drift. The Docker image itself
is still unbuilt/untested here (no Docker in the dev env).

**Open items:**
1. **App-tree migration ordering — RESOLVED (2026-07-13).** The entrypoint splits ownership:
   `aindy-runtime bootstrap-schema` (1.7.0) builds + stamps the runtime tables first, then the app
   builds its own — no ordering hazard vs the runtime guard, and both Alembic baselines are stamped.
2. **Build/boot test — DONE (2026-07-11).** Built the image and ran it against a live
   Postgres/Redis/Mongo stack on Linux: serve boots app-profile (`/api/version` → default-apps,
   17 plugins) and drives a real agent run register→plan(Claude)→approve→execute over HTTP. This
   surfaced (and fixed) the fresh-DB schema-guard bug above.
3. **Env-name/driver confirmation.** `DATABASE_URL` uses the psycopg2 scheme; `REDIS_URL` /
   `EXECUTION_MODE=distributed` are assumed from the runtime scaffold — confirm against the
   runtime config surface.
4. **CI + hardening.** Add a container build-smoke to CI (mirroring the frontend one); consider a
   multi-stage build to drop the toolchain; the listen port is `AINDY_PORT`.

**Related doc fix (2026-07-05, done):** the pinned runtime exposes `aindy-runtime serve`, not
`aindy-runtime-api` (which ships in no package). Corrected across `CLAUDE.md`, `README.md`,
`docs/runtime/RUNTIME_DEPENDENCY.md`, `docs/archive/APPS_MONOLITH_REPO_SHAPE.md`,
`LIVE_VERIFICATION_SCOPE.md`, the `apps/agent/bootstrap.py` comment, and `.env.example`
(the last three `.env.example` occurrences swept 2026-07-15).

**Reopen trigger:** productionizing the app profile, or a runtime release that changes the boot
entrypoint / migration contract.

---

## INFINITY-COMPLETION-HOOK-BOUNDARY-1: agent completion hook no-op'd across the extension boundary — RESOLVED (aindy-runtime 1.6.1)

**Status:** **RESOLVED (2026-07-09).** Fixed runtime-side in aindy-runtime 1.6.1 (PR #209);
the app hook was adapted to the boundary-preserving contract and the Next-Action ledger work
landed on top. See Resolution below.

**Symptom (as found):** `apps/agent/agents/runtime_extensions.py::handle_agent_run_completed`
(registered via `register_agent_completion_hook("default", …)`) returned immediately at its
`if run is None or db is None: return None` guard, so it never ran the `analytics.infinity_execute`
orchestrator on agent completion — post-agent-completion Infinity loop enforcement was silently
dead, and the runtime recorded its default NextAction instead of the app's decision.

**Root cause (runtime-owned; NOT a 1.6.0 regression):** the runtime invokes completion hooks
through `run_agent_completion_hooks`, which passes the context through `sanitize_extension_context`
(`AINDY/platform_layer/extension_boundary.py`) — dropping `db` (a `_BLOCKED_ROOT_KEYS` entry) and
redacting the `run` ORM object. Per the runtime team this sanitize has been latent **since v1.0.0**
(commit 93d9c84, 2026-05-20); before 1.6.0 the hook ran with `db=None` too, but its return was
discarded, so nothing surfaced. 1.6.0's Gap-4 change (`execution.py:220` began *consuming* the
hook's returned NextAction) is what made the long-standing gap **visible** — the app's "dead since
we adopted 1.6.0" was right about visibility, wrong about cause. Compounding it, the
`agent_completion_hook` surface was not in `_STATEFUL_IN_PROCESS_CALLBACK_SURFACES`, so it was also
subprocess-isolated (PLANNER-SUBPROC-1) — the same gap already closed for `run_tool_provider` /
`planner_context` (which survive because they read live registry state, not the DB). Completion
hooks are the one surface that genuinely needs the run + a session.

**Resolution — runtime (aindy-runtime 1.6.1 / PR #209, Option A: boundary-preserving):**
- the completion-hook context now carries `run_id` (a string → survives the sanitizer;
  `execution.py:231`); the hook re-fetches the run with its own session;
- `agent_completion_hook` is added to `_STATEFUL_IN_PROCESS_CALLBACK_SURFACES` (runs in-process,
  no longer subprocess-isolated);
- the sanitizer is untouched — the runtime still never hands out a `db`/session/ORM handle; only a
  string id crosses.

**Resolution — app (this change):** floor bumped to `>=1.6.1`; `handle_agent_run_completed` now
reads `run_id` + `user_id`, opens its own `SessionLocal()`, re-fetches the `AgentRun`, runs the
orchestrator, stamps `run.result`, and returns a runtime-coercible NextAction — mapping the loop's
4 decision verbs to canonical verbs (continue / reprioritize / create_new_task →
`trigger_execution`, review_plan → `ask_user`) so `NEXT_ACTION_CHOSEN` records the app's real
decision. Verified end-to-end on 1.6.1 through the real `compat._run_completion_hooks` path.

**Reopen trigger:** any change to the completion-hook context contract, or the runtime moving from
record-first Next-Action to autonomous pre-dispatch action.

---

## RIPPLETRACE-CONTENT-LLM-1: rippletrace content generation is template-only (LLM path dropped in the port) — RESOLVED (2026-07-17)

**Status:** RESOLVED (2026-07-17). App-owned. Found comparing the standalone RippleTrace MVP
(`C:\dev\Rippletrace`) against this app's port; the LLM path was restored 2026-07-17 (Resolution below).

**Context:** The standalone `content_generator` generated post drafts via OpenAI
`gpt-4o-mini` (platform-aware prompt: LinkedIn short-form / Medium long-form / general) with
a deterministic template **fallback** and a `source` provenance field, and
`generate_variations` produced genuinely different variants. This app's
`apps/rippletrace/services/content_generator.py` kept only the template path
(`_build_title` / `_build_hook` / `_build_body` string templates), and `generate_variations`
merely appends "(1)/(2)/(3)" to the title/CTA (cosmetic, not real variation). The
`/generate_content*` and `/generate_variations` endpoints therefore return canned copy, not
model-authored drafts. Documented in `docs/domains/RIPPLETRACE.md` §7.

**Fix when triggered:** route generation through the runtime LLM abstraction rather than a
direct `openai` call — register a rippletrace content tool via `register_tool` (as
analytics/search/arm do) or call the runtime LLM primitive, keeping the existing template
output as the deterministic fallback (and under `settings.is_testing`) so app-profile runs
stay offline/deterministic. Preserve a `source` field so callers can distinguish model vs
template output.

**Resolved (2026-07-17):** `apps/rippletrace/services/content_generator.py` now authors
`generate_content` / `generate_variations` through the runtime LLM abstraction
(`perform_external_call` + `chat_completion`, the same seam search/ARM use), with the
existing template as a deterministic fallback and a `source` field ("llm" | "template") on
every response. The LLM path is skipped under `settings.is_testing` (app-profile / CI stay
offline + deterministic) and on any LLM error. `generate_variations` produces genuinely
distinct model variants when the base is model-authored, else the template "(1)/(2)/(3)"
behavior. Covered by `tests/unit/test_rippletrace_content_generator.py`. No agent-tool
surface was added (rippletrace has none); a `register_tool` content tool remains an optional
follow-up. `narrative_engine.generate_story_summary` (a factual timeline summary, not
creative copy) is intentionally left as deterministic assembly.

**Reopen trigger:** productizing rippletrace content generation beyond post drafts, or
adding an agent-invocable content tool.

---

## TASK-COMPLETE-IDEMPOTENCY-1: `complete_task` has no prior-status guard — repeated completion re-fires side effects — RESOLVED (2026-07-17)

**Status:** RESOLVED (2026-07-17). App-owned correctness issue in `apps/tasks`; guard added
2026-07-17 (Resolution below). Flagged during the Infinity docset review.

**Context:** `complete_task` (`apps/tasks/services/task_service.py:568`) sets
`task.status = "completed"` without checking the task's current status. A second completion
call on an already-completed task re-runs the full side-effect chain: downstream unlock
(`_unlock_downstream_tasks`), a `TASK_COMPLETED` `SystemEvent`, the `ExecutionUnit` status
update, and — via the task-completion orchestration path — an Infinity re-score and memory
capture. Only the `time_spent` accrual is guarded (runs solely when `start_time` is set).
Documented in `docs/infinity/INFINITY_ALGORITHM_FORMALIZATION.md` (State Transition Diagram:
"Completed → Completed … repeated completion is allowed by implementation").

**Impact:** duplicate `TASK_COMPLETED` events, duplicate downstream-unlock effects, and
duplicate Infinity loop runs / memory writes for one logical completion — double-counting the
signal substrate the Infinity Algorithm depends on. Low frequency (needs a repeated complete
call) but a real skew in analytics/loop signal counts.

**Resolved (2026-07-17):** `complete_task` (`apps/tasks/services/task_service.py`) now early-returns
`"Task already completed: <name>"` when `task.status == "completed"`, before any mutation or emit —
so a repeated completion re-fires none of the side-effect chain (TASK_COMPLETED event, downstream
unlock, ExecutionUnit update, the Infinity re-score + memory capture, and the `time_spent`
re-accrual). The `sys.v1.task.complete` syscall and `/tasks/complete` route pass the string through
unchanged, so the idempotent return is non-breaking. Regression coverage in
`tests/unit/test_task_complete_idempotency.py` asserts side effects fire exactly once per logical
completion, an already-completed task is an immediate no-op, and `time_spent` is not re-accrued.

**Reopen trigger:** a need to treat other terminal states (e.g. `cancelled`) as idempotent, or a
completion path that bypasses `complete_task`.

---

## INFINITY-RUNTIME-HANDOFF-1: runtime-side Infinity loop closure + cross-doc linkage (handoff to aindy-runtime) — RESOLVED (2026-07-08)

**Status:** **RESOLVED (2026-07-08).** Items 1 & 2 were runtime-side done (PR #160);
item 3's runtime half shipped in **aindy-runtime 1.6.0** (`sys.v1.observability.support_metrics`,
INFINITY-RUNTIME-1 item 3) and the app lever is now wired — `dependency_adapter`
fetches the aggregate into the Infinity support state. See Verification below. The app-side
Infinity docs (`docs/apps/INFINITY_ALGORITHM{,_CANONICAL,_FORMALIZATION,_SUPPORT_SYSTEM}.md`)
were reviewed to complete-or-tracked.

**Context:** The Infinity scoring/orchestrator/loop is app-owned
(`apps/analytics/services/{scoring,orchestration}/`). The runtime owns a complementary audit at
`aindy-runtime/docs/runtime/INFINITY_LOOP_AUDIT.md` covering loop closure at the execution
altitude (`Intent→Plan→Execute→Observe→Memory→Recall→Score→Improve`). Neither docset
cross-references the other, and the runtime-side gaps gate the app-side "force execution through
Infinity" phases.

**Handoff items (all in `aindy-runtime`):**
1. **Reciprocal cross-links** — link `INFINITY_LOOP_AUDIT.md` ↔ the app docset so the two
   altitudes (runtime loop closure vs app KPI/scoring/support layer) are navigable. The app side
   points at the runtime audit; the runtime side now points back (done — see Verification below).
2. **The 5 structural runtime gaps** named in `INFINITY_LOOP_AUDIT.md` — recall→planning link
   broken (Gap 1); event ledger missing `RecallUsed` / `ScoreComputed` / `NextActionChosen`
   (Gap 2); no execution-level score record (Gap 3); no runtime-owned Next-Action engine
   primitive (Gap 4); async jobs outside the loop (Gap 5). Gap 4 in particular gates the
   app-side Infinity Phase 2 ("force major execution through the orchestrator" / pre-dispatch
   control). Confirm they are tracked in `aindy-runtime`'s own TECH_DEBT.
3. **Runtime-gated support inputs** (`INFINITY_ALGORITHM_SUPPORT_SYSTEM.md` Steps 3 & 4) —
   observability aggregates (`AINDY/routes/observability_router.py`) and agent/async execution
   metrics (`AINDY/agents/agent_event_service.py`, `AINDY/platform_layer/async_job_service.py`)
   have no app-facing aggregate syscall/job. The app lever is a `dependency_adapter` fetch once
   the runtime exposes the aggregate — a runtime feature request.

**App-side dependencies:** the app-owned loop-depth residual is tracked separately in
**APP-DEBT-MIGRATED-1** ("Infinity loop autonomy still shallow"); the watcher (a core support
signal) is runtime-owned (`aindy-runtime`: `AINDY/platform_layer/watcher_service.py` +
`AINDY/routes/watcher_router.py`).

**Verification (2026-07-05, updated):** the runtime reciprocated this session — items 1 & 2 are
now **runtime side done**; item 3 remains open.
- #1: **Runtime side done.** `docs/runtime/INFINITY_LOOP_AUDIT.md` now cross-links the app
  docset, so the two altitudes are navigable both ways.
- #2: **Runtime side done.** The 5 structural gaps are now tracked runtime-side as
  **INFINITY-RUNTIME-1** in `aindy-runtime/TECH_DEBT.md` (PR #160 merged). Gap 4 (Next-Action
  engine primitive) — which gates app-side Infinity Phase 2 — is on that board.
- #3: **Resolved (2026-07-08).** aindy-runtime 1.6.0 exposes the aggregate as the
  `sys.v1.observability.support_metrics` syscall (capability `execution.read`; Step 3 request/
  health + Step 4 agent-run/async-job/Infinity-loop-event distributions over an optional
  `window_hours`). The app lever is wired: `dependency_adapter.fetch_observability_support_metrics`
  dispatches it and `orchestration/support_state.gather_support_state` threads the rollup into
  `SupportState.support_metrics` → `loop_context` → `run_loop` → the reasoning engine. It degrades
  to `{}` on an older runtime lacking the syscall, so the floor bump to `>=1.6.0` (not the code)
  is what guarantees the signal.

**Reopen trigger:** a re-triage of the app-side Infinity phases as further runtime loop-closure
capabilities land (e.g. the runtime moving from record-first Next-Action to autonomous
pre-dispatch action — see `AINDY/core/next_action.py`), which would let the app consume the
`NEXT_ACTION_CHOSEN` ledger and align its completion-hook return to the runtime NextAction
contract (app-side Infinity Phase 2 follow-on, not yet scoped).

---

## SOCIAL-IDENTITY-1: social profile ↔ canonical user (username bound; metrics/lifecycle deferred)

**Status:** Username-binding slice DONE (2026-06-28); metrics-duplication slice DONE
(2026-07-17, #93 — `metrics_snapshot` now a read-through projection of analytics, see
Deferred item 1). Remaining items 2–3 deferred (below).

**Context:** Three stores key off the same user UUID — `users` (SQL, runtime-owned:
`id`, `email`, unique-but-nullable `username`), `UserIdentity` (SQL, runtime-owned:
inferred behavioral prefs — *not* a profile), and `SocialProfile` (Mongo, social app:
username, tagline, bio, `metrics_snapshot`, tags). The social username and the
denormalized post `author_username` were set independently of the canonical
`users.username` and could drift/collide.

**Done (apps-only):** `users.username` is now the source of truth. On profile upsert
and post creation the social username is sourced from it (lazy reconcile on write);
when `users.username` is null the social value is kept and flagged
`username_verified=false`. The social app never writes the runtime-owned `users`
table. See `apps/social/services/identity_binding_service.py`.

**Deferred:**
1. **Metrics duplication — RESOLVED (2026-07-17).** The analytics-owned scores
   (`infinity_score` = analytics `master_score`, `execution_speed_score`) are now
   projected **read-through** from `apps.analytics.public.get_user_score` when the
   social profile is served (`social_router._project_profile_metrics`, applied in
   `get_profile` + `upsert_profile`), and `apps/tasks/services/task_service.py` no
   longer writes those into the Mongo profile — it keeps only the task-owned
   `execution_velocity` `$inc` counter (which analytics does not own). The
   social/task-owned fields (`twr_score`, `trust_score`, `execution_velocity`) are
   left untouched. Covered by `tests/unit/test_social_metrics_read_through.py`.
2. **Profile lifecycle** — no `SocialProfile` is created at signup (only `users` +
   `UserIdentity`). Ensure one exists per user; coordinate with the runtime signup
   path (`signup_initialization_service`).
3. **Full canonical profile (cross-repo)** — a runtime-owned canonical profile both
   social and identity project from; requires `aindy-runtime` changes.

**Reopen trigger:** any of the three deferred items, or a runtime task to make
`users.username` non-nullable / guaranteed at signup (which would let the social
layer drop the unverified path).

---

## TASK-TIME-SPENT-UNITS-1: `Task.time_spent` is seconds, not hours (documented; normalization deferred)

**Status:** Documented (2026-06-30). The column stays in **seconds**; the misleading
"hours" comment and a name-colliding metric were corrected. True-hours
normalization is deferred (below).

**Context:** `apps/tasks/models.py::Task.time_spent` was commented `# in hours` but
the write path accrues **seconds** (`time_spent += (now - start_time).total_seconds()`
in `task_service.py`), and every consumer already treats it as seconds — the client
shows `time_spent / 60` as minutes, and completion memory labels it `"s"` /
`"time_spent_seconds"`. There is no live miscalculation: the analytics TWR/effort
formulas read `TaskInput.time_spent` (a **caller-supplied API payload in hours**), a
separate path that never touches the DB column; and the Infinity `execution_speed`
KPI is a 0-100 velocity score computed in `infinity_service.py`, unrelated.

**Done (2026-06-30):** Corrected the model comment to state seconds and cross-ref
`duration` (estimated **hours**, added for continuous-time ETA) and the analytics
hours input; added a clarifying note to `TaskInput`; renamed the completion-time
`save_calculation` metric from `"Execution Speed"` (collided with the KPI) to
`"Task Time Spent (seconds)"`. No behavior/data change.

**Deferred (Option B — normalize to true hours):** convert the write path to hours
(`/ 3600`), update the client display (drop the `/60` minutes rendering), fix the
completion memory labels, and add an Alembic migration converting existing rows
seconds→hours. User-visible and touches the integration-tier timing path (not
app-profile testable), so it was not taken now.

**Reopen trigger:** any consumer needing `Task.time_spent` in hours (e.g. feeding
it into the analytics TWR/effort formulas), or a decision to unify the effort unit
across `duration` (hours) and `time_spent` (seconds).

---

## RTR-1-NODUS-COMPLETION: nodus_vm execute-to-completion — RESOLVED (aindy-runtime 1.5.3)

**Status:** **RESOLVED in aindy-runtime 1.5.3 (2026-07-05).** nodus_vm execute-to-completion
was blocked by two stacked, PG-only, transaction-poisoning runtime bugs (SQLite masked both);
both are now fixed and published, and Gate 2 of `tests/integration/test_nodus_vm.py`
hard-asserts the resumed run reaches a terminal state (pin floor `aindy-runtime>=1.9.0,<2.0`):

1. **#152** (PR #155, v1.5.2) — `ExecutionPipeline.run()` emitted its own `execution.started`
   *before* marking itself active, so the nested flow-runner pipeline reached during a
   scheduler-driven resume tripped the ExecutionContract guard at `system_event_service.py:453`
   ('execution.started emitted outside pipeline'); the swallowed error poisoned the PG txn.
   Fixed by setting `pipeline_active` before the first emit. Verified: zero occurrences in CI
   run 28734012605 on 1.5.2.
2. **#157 / RTR-1-NODUS-IDEMPOTENCY-UUID** (PR #158, v1.5.3) — with #152 cleared, the syscall
   dispatcher's **idempotency gate** cast the run-scoped `execution_unit_id` (`run_<uuid>`, e.g.
   `run_897ef792-...`) to the `ExecutionUnit.id` UUID column
   (`psycopg2.errors.InvalidTextRepresentation`, `syscall_dispatcher.py:511`); the caught error,
   lacking a savepoint, left the txn aborted, so the subsequent `INSERT INTO flow_runs` failed
   with `InFailedSqlTransaction` (`syscall_dispatcher.py:591` → `nodus_execution_service.py:871`)
   and the run never completed. Fixed by only looking up bare-UUID ids and SAVEPOINT/rollbacking
   the lookup. Reproduced on CI runs 28734012605 + 28734198382 (1.5.2); closed in 1.5.3.

**Gate 1 (app-manifest tool in the subprocess) — RESOLVED, full hard pass (2026-07-05):**
reworked from an LLM-driven proof to the deterministic `stub_app_tool` planner (emits a
high-risk `task.create` step — an app-manifest-only tool with no runtime default),
mirroring Gate 2's park→resume→scheduler-drive path with no LLM/key/network. It
**hard-asserts** that `task.create` resolves, dispatches to its syscall, AND its DB write
**completes end-to-end** inside the `nodus_worker` subprocess — the core §5 question,
answered YES. The DB-visibility artifact (`tasks_user_id_fkey`) was closed by committing the
test user via `testing_session_factory` so the subprocess's committed-only connection sees
it (`_login_committed_user`). See **RTR-1-NODUS-APPTOOL-500** below.

**History (the reopened-then-fixed arc for #152):** on 1.5.1 the symptom looked gone on
the passive re-run (run 28727775436) only because, with no scheduler heartbeat, the
resume callback was never dispatched. Driving the scheduler in-process
(`get_scheduler_engine().schedule()`, run 28728594828, 2026-07-05) actually RAN the
resumed segment — and it **still raised** `execution.started emitted outside pipeline`
(`pipeline.py:326` → `system_event_service.py:453`). The 1.5.1 fix wrapped the resume
*callback* in an async-execution context (`nodus_execution_service.py:617-631`), but the
inner **flow-runner pipeline** that emits `execution.started` ran in a context that did
not inherit it. 1.5.2 closed exactly that gap — and surfaced the idempotency-gate bug
above.

**Context:** RTR-1 shipped the opt-in `nodus_vm` agent-execution backend
(`AINDY_AGENT_EXECUTION_BACKEND=nodus_vm`). §5 asked whether tools registered via
this repo's plugin manifest resolve **and execute** inside the `nodus_worker`
subprocess. The first live-Postgres CI run (2026-07-04, runtime 1.5.0) established:

- ✅ Plan generation under nodus_vm (stub + `anthropic_chat` planners).
- ✅ WAIT parking — `AINDY_AGENT_WAIT_BEFORE_HIGH_RISK` inserts an approval WAIT before
  the first high-risk step; the run parks at `status="waiting"` with `wait_state` /
  `correlation_id` / `granted_tools` set.
- ✅ The app-owned resume route (`POST /apps/agent/runs/{id}/resume`, §4) returns 200
  and publishes `agent.approval.granted` scoped to the run's correlation.
- ✅ No tool-resolution failure surfaced in the subprocess (no `"tool not found"`),
  i.e. the app manifest loaded there.
- ❌ **Execute-to-completion does not run under the TestClient integration harness.**
  After resume the run stays `waiting`, and the runtime repeatedly raises
  `RuntimeError: ExecutionContract violation: execution event 'execution.started'
  emitted outside pipeline` (`AINDY/core/system_event_service.py:453`, from
  `AINDY/core/execution_pipeline/pipeline.py:326`). The plan continuation appears to
  run outside the ExecutionPipeline wrapper.

**Root cause (confirmed — runtime-owned bug):** the resumed segment is dispatched by
the scheduler and runs **inline with no enclosing `ExecutionPipeline` context**
(`AINDY/runtime/nodus_execution_service.py` `_execute_agent_segment_chain` never calls
`execute_with_pipeline` / `set_pipeline_active` / `activate_async_execution_context`,
unlike the initial run which enters via `ExecutionPipeline().run`). When the resumed
segment emits `execution.started`, the guard at `AINDY/core/system_event_service.py:453`
sees neither `is_pipeline_active()` nor `is_async_execution_active()` and, with the
default `ENFORCE_EXECUTION_CONTRACT=True`, raises. A live server (scheduler running)
fixes event *delivery* but **not** this — the callback still runs without a pipeline
context. This is not a harness limitation; it is an `aindy-runtime` defect.

**Filed:** `aindy-runtime` issue **#152** (full file:line diagnosis and repro). Local
report: `HANDOFF-runtime-nodus-resume-pipeline-context-bug.md`.

**Partial fix in aindy-runtime 1.5.1 (INCOMPLETE):** the resume callback now wraps
`_execute_agent_segment_chain` in `activate_async_execution_context()`
(`AINDY/runtime/nodus_execution_service.py:617-631`, comment cites #152). But the
`execution.started` that raises is emitted one layer deeper — the inner flow-runner
`ExecutionPipeline` reached via `run_nodus_script_via_flow` → `sys.v1.nodus.execute`
(`nodus_execution_service.py:482,239`) — and that pipeline runs in a context where
`is_async_execution_active()` is still False, so the guard at
`system_event_service.py:453` fires. The async context must be established at (or
propagated into) the inner flow-runner emission, not only around the outer callback.
Empirically shown by driving the scheduler (run 28728594828). **Reopened upstream.**

**Current handling:** `test_nodus_vm.py` Gate 2 (deterministic `stub` planner →
`memory.recall`) hard-asserts parking + resume acceptance + delivery
(`waiters_notified>=1`), then drives the scheduler in-process to run the resumed segment
and **hard-asserts** it reaches a terminal status. On `aindy-runtime>=1.5.3` (both #152
and #157 fixed) this passes end-to-end; a regression of either fix would poison the run's
PG transaction and fail it red. Tool *resolution* in the subprocess and
execute-to-completion are both now proven.

**RTR-1-NODUS-APPTOOL-500 — §5 resolution PROVEN; two blockers retired, one harness
artifact remains (2026-07-05).** Gate 1 (deterministic `stub_app_tool` planner,
`apps/agent/agents/runtime_extensions.py`, emitting a high-risk `task.create` step) now
**hard-asserts** that an app-manifest-only tool (no runtime default) resolves AND dispatches
to its syscall inside the `nodus_worker` subprocess — the core §5 question, answered YES,
with no LLM/key/network. Two things this retired:
- the **egress blocker** (the old LLM-driven Gate 1's create-500 was an
  `anthropic.APIConnectionError` — the runner can't reach `api.anthropic.com`; plan-gen is
  in-process so an LLM was never needed — see History below). The
  `nodus-vm-integration.yml` `ANTHROPIC_API_KEY` preflight gate is removed; the job runs
  unconditionally.
- the **subprocess-boundary hypothesis** (debunked — plan-gen never enters the subprocess).

**`RTR-1-NODUS-APPTOOL-500-DBVIS` — RESOLVED (2026-07-05).** After resolving+dispatching,
`task.create`'s DB write initially failed on `tasks_user_id_fkey` (CI run 28744121782). Root
cause was in the integration harness (`tests/fixtures/client.py`), **not** the product: on
PostgreSQL it registers the test user in a **transactional session that rolls back**
(`db_session_factory` → `db_connection.rollback()`) and monkeypatches `SessionLocal`
**in-process** to that transaction. The `nodus_worker` subprocess uses a **separate,
committed-only** DB connection the in-process monkeypatch cannot reach, so the uncommitted
test user was invisible to it → FK violation. (Same cause as the non-fatal
`system_events_user_id_fkey` violations seen in every completion run — masked there because
those events are non-fatal and `memory.recall` writes no user-FK'd row. In production users
are committed, so a real subprocess sees them.) **Fix:** Gate 1 now creates the test user
**committed** via `testing_session_factory` (engine-bound, commits independently of the
app's rolled-back outer transaction) in `_login_committed_user`, then logs in — so the
subprocess connection sees the user and the write completes. `cleanup_committed_test_state`
TRUNCATEs it between tests. The `task.create` step is now a **hard assert**.

**History — why the old LLM-driven Gate 1 skipped:** it drove `task.create` via the
`anthropic_chat` planner, but `POST /apps/agent/run` returned a generic **500**
`{"message":"Failed to generate plan"}` (`AINDY/agents/runtime_api.py:146` — `create_run`
returned falsy), so it `skip`ped.

**ROOT CAUSE (confirmed 2026-07-05, runtime 1.5.3, CI run 28743569180):** the create-500
is `anthropic.APIConnectionError` — **the CI runner cannot open an outbound HTTPS
connection to `api.anthropic.com`.** The exact skip-surfaced reason:
`AnthropicPlannerError: Anthropic API connection error for model 'claude-opus-4-8':
Connection error.` The SDK already retries connection errors twice by default, so this is
a hard egress block, not a transient blip. The app backend IS entered, constructs the
client (key present, else `_make_client` raises a different error), and the outbound call
fails.

**The prior subprocess-boundary hypothesis is WRONG.** Runtime trace (aindy-runtime 1.5.3):
`create_run` → `compat.generate_plan` runs plan generation **in-process** on the request
thread (`AINDY/agents/agent_runtime/creation.py:36`); the execution backend only affects
`apply_wait_policy` **after** the plan is generated (`planning.py:307`). Plan-gen for
`anthropic_chat` therefore never enters the `nodus_worker` subprocess, and this 500 would
occur identically under `agent_flow` — it is **not** nodus_vm-specific.

**Why the reason stayed invisible across three sessions (triple blind spot):**
1. `generate_plan` catches all backend exceptions and stores the reason on a
   `threading.local` (`_plan_failure`, `AINDY/agents/agent_runtime/shared.py:19`), set on
   the FastAPI threadpool worker and unreadable from the test thread.
2. Its backup `required` `agent_plan_generation` SystemEvent (`creation.py:39-49`) can be
   lost to the `system_events_user_id_fkey` violation observed in the same runs.
3. pytest discards captured logs for **skipped** tests, so the app backend's entry-log
   (PR #48) never displayed — which is why "backend never entered" was recorded, wrongly.

The model id (`claude-opus-4-8`) and forced-tool request shape are valid (claude-api
reference: current `/v1/messages` model; `planner_anthropic.py` omits the
`temperature`/`top_p`/`budget_tokens` that 400 on Opus 4.8). Gate 2's `stub` planner works
because it needs no key/network; `anthropic_chat` needs egress the runner doesn't have.

The model id (`claude-opus-4-8`) and forced-tool request shape were themselves valid
(claude-api reference: current `/v1/messages` model; `planner_anthropic.py` omits the
`temperature`/`top_p`/`budget_tokens` that 400 on Opus 4.8) — the failure was purely the
runner's lack of egress. **How it was diagnosed:** a temporary in-thread diagnostic
(`_diagnose_anthropic_planner`, since removed with the LLM path) called the backend
directly and folded the real exception into the skip reason (CI run 28743569180). The fix
sidesteps it entirely — the `anthropic_chat` backend and `planner_anthropic.py` stay
registered/available for real use, but the §5 gate no longer depends on them.

**nodus_vm is now the app default (2026-07-05).** §5 is fully proven (both gates
hard-assert), so `nodus_vm` was promoted to this monolith's default agent-execution backend:
`apps/agent/bootstrap.py::_select_execution_backend()` does
`os.environ.setdefault("AINDY_AGENT_EXECUTION_BACKEND", "nodus_vm")` on every **non-test** boot
(`settings.is_testing` gate — the integration harness runs no scheduler heartbeat, so it stays
on `agent_flow`; the §5 suite opts in via `pytest.nodus.ini`). An explicit env value (ops, or a
pytest ini) always wins. Production `aindy-runtime serve` boots run the scheduler heartbeat
(`AINDY.startup._start_scheduler_and_jobs`), which drives nodus_vm continuation to completion;
approval-parking stays off unless `AINDY_AGENT_WAIT_BEFORE_HIGH_RISK=true` (runtime default
`False`). Documented in `.env.example`; the `settings.is_testing` gate is regression-locked by
`tests/unit/test_agent_execution_backend_default.py` (if it broke, the test suite would flip to
nodus_vm and hang for lack of a scheduler). The `anthropic_chat` LLM planner remains available
for real (non-CI) use; exercising it in CI would require runner egress to `api.anthropic.com`.

**Reopen trigger:** any regression of either §5 gate (CI red); a decision to revert the default
to `agent_flow` (set the env explicitly, or drop `_select_execution_backend`); or broadening
nodus_vm validation beyond the two §5 gates to the full agent surface (real multi-step LLM
plans, completion hooks, infinity orchestration) under nodus_vm-as-default.

**LITERAL CLAUDE-PLANNED RUN → `completed` — PROVEN (2026-07-19).** The one thing the CI gate
cannot cover (egress) was driven end-to-end on a provisioned host: `docker-compose.prod.yml`
booted with `AINDY_AGENT_PLANNER_BACKEND=anthropic_chat` on a **native-Linux Docker engine**,
and the full loop ran `register → create (Claude 6-step plan) → approve → execute →`
**`completed`** — 6× `AGENT_STEP_COMPLETED`, real side-effects (3 tasks in Postgres). So the
mechanism is now proven *with the real LLM planner*, not just `runtime_local`. The CI-runner
egress block itself is unchanged (GitHub-hosted runners still can't reach `api.anthropic.com`);
the literal loop belongs on a self-hosted/cloud egress host, per `DEPLOYMENT.md`.

---

## NODUS-WARMPOOL-1: per-execution Nodus worker cold-starts the full app stack — RUNTIME FIX SHIPPED (1.10.0)

**Status:** **Runtime fix SHIPPED in aindy-runtime 1.10.0** (warm `nodus_worker` pool, Phases
1–3) — opt-in via `AINDY_NODUS_WARM_POOL=true` (default off). App-side had already mitigated
(2026-07-19) by widening the per-execution budget/pool in the prod compose. **Follow-up (ops,
post-soak):** flip `AINDY_NODUS_WARM_POOL=true` on the deployed stack, then the app-side budget
inflation (`AINDY_NODUS_MAX_EXECUTION_MS`/`_BOOT_ALLOWANCE_MS`, `DB_POOL_SIZE`) can be relaxed
back toward the runtime defaults. Original diagnosis + the app-side mitigation retained below.

`nodus_runtime_adapter` spawns a **fresh `nodus_worker` subprocess per agent execution**, and on
the app profile that subprocess **cold-starts the whole ~17-app stack (~12s+ of imports)** before
the script runs. Against the runtime's default budget (`AINDY_NODUS_MAX_EXECUTION_MS=30000` +
`AINDY_NODUS_BOOT_ALLOWANCE_MS=15000`) a real run on any non-fast host fails with
`Nodus worker exceeded 45000ms hard limit — worker or plugin cold-start hung`. A second amplifier:
every `execution.started` fires memory auto-capture → an embedding-enqueue DB write, and the
fan-out **exhausts the connection pool** (`QueuePool limit … reached`) when each pg round-trip is
slow (the Docker-Desktop-on-Windows failure mode — its VM pg is slow enough that even 20+40
connections can't drain).

**App-side mitigation (shipped in `docker-compose.prod.yml`):** widen the budgets + pool for the
app profile — `AINDY_NODUS_MAX_EXECUTION_MS=120000`, `AINDY_NODUS_BOOT_ALLOWANCE_MS=60000`,
`DB_POOL_SIZE=20`/`DB_MAX_OVERFLOW=40`, and the DB reap timeouts to 120s (see "Tuning for slower /
cold-start-heavy hosts" in `DEPLOYMENT.md`). With those + a **native-Linux** pg (fast round-trips),
the full run reaches `completed`. Bigger pools against a *slow* pg make it worse — a faster
datastore, not larger limits, is the real lever.

**Runtime-owned fix (the real one):** a **warm `nodus_worker` pool** (or a persistent worker) so
executions don't each pay the app-stack cold-start, making the tight default budgets adequate and
removing the per-run import storm. Filed as a runtime feature request. Referenced from
`BUILD_PLAN.md` (validated foundation).

**Reopen trigger:** runtime ships a warm-pool / persistent worker (then the app-side budget
inflation can be relaxed back toward the runtime defaults).

---

## MASTERPLAN-CONNECTOR-RUNTIME-1: automation connectors registration + capability-enforcement surface (FR-1) — ADOPTED

**Status:** RESOLVED (2026-07-18). The runtime shipped the FR-1 surface in
aindy-runtime **1.8.0** (`register_connector` + `connector_service.dispatch_connector`
+ `authorized_external_call`), and the app has adopted it.

**What shipped app-side:** the hardcoded `if/elif` ladder in
`apps/automation/services/automation_execution_service.py::execute_automation_action`
is gone. The six outbound connectors (social, crm, email, webhook, stripe,
subscription) are registered via `register_automation_connectors()` (called from
`apps/automation/bootstrap.py::_register_connectors`) with capabilities
`outbound.<type>`, and dispatched through `dispatch_connector`, which runs each
handler under its capability's authorization scope (recipient/domain allowlist, rate
limit, socket-level egress guard, JIT credential vaulting). Each handler performs
outbound I/O through `ctx.call` (the enforcement-enabled successor to
`perform_external_call`). `execute_automation_action` unwraps the `{success, result,
error, denied}` envelope: success → result; `denied` → `PermissionError`; other
failure → `ValueError` (preserving the pre-FR-1 caller contract).
`content_generation` stays internal (no outbound I/O), handled locally rather than as
a connector.

**Behavior unchanged by default:** enforcement is vacuous until an operator registers
a `CapabilityPolicy` / secret scope / enables egress for a capability — registering a
connector changes dispatch routing only. Adopting policies per capability is an
operator/ops step, not app code.

**Original gaps (all now closed by 1.8.0):** (1) connector registration hook; (2)
capability-enforced outbound I/O; (3) shared authorized outbound path replacing raw
`perform_external_call` observe-only wrapping.

**Tests:** `tests/unit/test_automation_connectors.py` (registration, per-connector
branch/auth/payload, envelope→exception contract incl. capability denial).

---

## MONGO-DB-NAME-1: social layer split across two Mongo databases (RESOLVED)

**Status:** RESOLVED (2026-06-27). Code unified; no data migration required
(production runs `MONGO_DB_NAME=aindy_social_layer`, confirmed with the owner).

**Context:** The social layer selected its Mongo database two different ways. The
`social_router` endpoints (profile/post/feed/interact/comments) used the runtime
dependency `get_optional_mongo_db`, which yields `client[MONGO_DB_NAME]`
(`MONGO_DB_NAME` defaults to `aindy_default`). Four services instead hardcoded
`client["aindy_social_layer"]`: `social_performance_service`,
`social_metrics_history_service`, `automation_execution_service` (apps/automation),
and `task_service` (apps/tasks). `MONGO_DB_NAME` was never set in the repo and
undocumented in `.env.example`.

**Impact (when `MONGO_DB_NAME` is unset):** `posts` and `profiles` were written
and read under two different databases — analytics read an empty
`aindy_social_layer.posts` while user posts lived in `aindy_default.posts`;
masterplan-automation posts and task-completion profile velocity bumps landed in
`aindy_social_layer` but were invisible to the router serving `aindy_default`.
The system only worked if an operator separately knew to set
`MONGO_DB_NAME=aindy_social_layer`.

**Fix:** All four call sites now resolve `client[MONGO_DB_NAME]` (single source of
truth, matching the router). Safe in both directions: with the prod value
`aindy_social_layer` it is a no-op; if unset, services now agree with the router on
`aindy_default`. `MONGO_DB_NAME` is documented in `.env.example`.

**Residual / reopen trigger:** If any environment historically ran with
`MONGO_DB_NAME` unset *and* accumulated Mongo data, that data is split across
`aindy_default` and `aindy_social_layer` and needs a one-time merge of the `posts`
and `profiles` collections. Production was confirmed on `aindy_social_layer`, so no
merge is needed there; revisit only if a split-data environment surfaces.

---

## LINT-VERSION-GAP-1: eslint trails @aindy/ui-kit by one major version — RESOLVED (2026-06-27, PR #4)

**Status:** RESOLVED (2026-06-27, PR #4). `eslint` ^9.36 → ^10.4, `@eslint/js` → ^10.0.1,
`eslint-plugin-react-hooks` ^5.2 → ^7.1.1 (required for eslint 10 — 5.x peers cap at eslint 9),
`react-refresh` → 0.4.24. Frontend lint is now gated in CI (`npm run lint` in the Frontend Unit
Tests job) and `main` is branch-protected requiring it.

The upgrade surfaced a pre-existing, un-enforced lint debt (frontend lint had never been green or
CI-gated): 612 problems at the start. Errors were driven to zero — notably **94 rules-of-hooks**
violations fixed by extracting the bodies of 7 admin-gated platform pages into inner components so
hooks run unconditionally (behavior preserved; 121 unit tests + production build pass). Two new
react-hooks 7.x rules and the HMR-only `only-export-components` rule were set to `warn` rather than
adopted wholesale, per the original scoping below. Residual non-blocking warnings are tracked as
**LINT-WARNINGS-RESIDUAL-1**.

Original context retained below for history.

**Context:** A.I.N.D.Y. is on `eslint@^9.36.0`. The `@aindy/ui-kit` library it consumes is on `eslint@^10.4.0`. Both use flat config; shared plugin overlap is `eslint-plugin-react-hooks` (this repo on `^5.2.0`, ui-kit on `^7.1.1` — independent version tracks).

**Posture:** Consumer trails library by one major version. The library's choice to lead is structurally correct; this entry is the consumer's side of the same finding.

**Cross-ref:** Same finding tracked in `aindy-runtime/TECH_DEBT.md` as LINT-VERSION-GAP-1 (runtime side, covering ui-kit).

**Upgrade scope when triggered:**
1. Bump `eslint` from `^9.36.0` to `^10.x` in `client/package.json`.
2. Verify `eslint-plugin-react-refresh@^0.4.22` is compatible with eslint 10 — this is the plugin most likely to require a coordinated bump.
3. Verify `eslint-plugin-react-hooks@^5.2.0` continues to work under eslint 10 (it should — react-hooks 5.x supports both eslint 9 and 10).
4. Verify the custom `no-restricted-syntax` rule enforcing `safeMap()` over `.map()` still parses under eslint 10's rule-config schema (flat config shape is stable across 9 → 10, low risk).
5. Run lint against the full `client/` source. Fix any new rule findings or silence with documented inline disables.

**Reopen trigger:** (a) any maintenance pass in this repo with budget for ~30 minutes of side-task work, OR (b) a desired ui-kit rule or react-hooks rule becomes eslint-10-only and back-pressures the upgrade.

**Estimated effort:** ~30 minutes assuming no plugin breakage. Add 30–60 minutes if `eslint-plugin-react-refresh` requires its own upgrade for compatibility.

**Out of scope for this entry:**
- Adopting `eslint-plugin-react-hooks@^7.x` is independent of the eslint version bump and should be evaluated separately. Hooks 7.x dropped support for eslint 8, so it's only available after this upgrade lands.
- Porting the `safeMap()` invariant to ui-kit was considered and rejected — ui-kit's `"strict": true` TypeScript config handles the bug class the rule guards in plain-JS apps-monolith code.

---

## LINT-WARNINGS-RESIDUAL-1: frontend lint passes with deferred warnings (78 as of 2026-08-22)

**Status:** Tracked, accepted. Address opportunistically; no single forcing event.

> **Count drift, measured 2026-08-22: 68 -> 78.** The breakdown below is the 2026-06-27
> snapshot and no longer sums to the live count. Ten warnings were added since the item was
> accepted, which is the failure mode an "accepted" debt item is supposed to prevent: accepted
> means *held at this level*, not *unbounded*. Re-count with `npx eslint . -f json` before
> quoting a number from this entry, and treat a rising count as the forcing event this item
> says it lacks.

**Context:** The eslint 10 upgrade (LINT-VERSION-GAP-1) drove lint errors to zero, but three
rule categories were set to `warn` rather than fixed wholesale, leaving `npm run lint` green
(exit 0) with 68 warnings. These are intentionally non-blocking — the CI lint gate fails only
on errors.

**Breakdown:**
- `react-hooks/set-state-in-effect` (38) — new in react-hooks 7.x. Flags `setState` called
  synchronously inside an effect body (mostly mount-time data-loading effects: `useEffect(() =>
  { load() }, [load])`). Fixing each requires per-effect review; some are legitimate. Adopt
  incrementally.
- `react-hooks/exhaustive-deps` (17) — pre-existing missing-dependency warnings (existed under
  react-hooks 5.x; never enforced because frontend lint wasn't gated until now).
- `react-refresh/only-export-components` (11) — HMR-only DX rule. Context/primitive files
  (`AuthContext`, `SystemContext`, `SurfacePrimitives`, `button`, `AdminApiErrorBoundary`)
  co-locate a hook/helper with a component. "Fixing" means splitting files — churn for no
  runtime benefit.
- `react-hooks/immutability` (2) — new in react-hooks 7.x; flags mutating values defined
  outside a component (e.g. `window.location.href = …` in a redirect component).

**Reopen trigger:** (a) a render-performance issue traced to a `set-state-in-effect` cascade,
(b) a stale-closure bug traced to a missing dependency, or (c) a deliberate pass to ratchet any
of these rules back to `error` (would pair well with `--max-warnings 0` in the CI lint step).

**Estimated effort:** `exhaustive-deps` and `immutability` are small (~1–2h). `set-state-in-effect`
is the bulk (38 sites, each needs judgment); budget a half-day if driving to zero.

---

## UIKIT-ROUTE-DRIFT-1: client called 18 backend routes that 404 (missing router prefix) — RESOLVED

**Status:** RESOLVED (2026-07-18). 17 app-domain routes corrected app-side (`_routes.js`); the 1
runtime/platform route fixed upstream in `@aindy/ui-kit@1.0.6` and adopted here (dep bumped
`^1.0.0` → `^1.0.6`). 1.0.6 also broadened the platform fix (all `OPERATOR.*` → `/platform/*`) and
moved `AGENT.*` → `/apps/agent/*`; the app's existing `/tasks/*`, `/leadgen/`, etc. still resolve.
**Effective client→backend drift is now 0** (139 routes cross-checked vs the live `/openapi.json`;
frontend build + 136 tests green). Found by the live-frontend verification.

**Context:** The client reaches the backend via `@aindy/ui-kit`'s `ROUTES`. A cross-check of all
135 client route definitions against the live backend (566 routes from `/openapi.json`) found
**18** that resolve — through `buildApiUrl` (verbatim `API_BASE` prepend, no domain routing) — to a
path the backend never registers. All 18 **omit their router-prefix segment**. The other 117 resolve
correctly (routes with no intermediate prefix like `/tasks/list`, `/agent/run` work).

**Ownership split (runtime-side review):** 17 of 18 are **app-domain** routes (this monolith's
own endpoints, not runtime routes); 1 is **runtime/platform**:
- `ROUTES.ANALYTICS.CALCULATE_*` (14) — `/calculate_twr` → `/compute/calculate_twr`, etc. **App-owned.**
- `ROUTES.SEARCH.{ANALYZE_SEO,GENERATE_META,SUGGEST_IMPROVEMENTS}` (3) — `/analyze_seo/` → `/seo/analyze_seo/`, etc. **App-owned.**
- `ROUTES.OPERATOR.FLOW_STRATEGIES` (1) — `/flows/strategies` → `/platform/flows/strategies`. **Runtime-owned.**

**Confirmed live break (now fixed):** `AiSeoTool` (mounted at `/search/seo`) called all three SEO
wrappers → 404. The 14 compute routes back the KPI panels.

**Resolution (app-side):** per the runtime/app split applied at the frontend layer — the shared kit
owns runtime/platform routes, each app owns its own app routes — the 17 app-domain routes are
corrected in this repo's **app-owned route map**, `client/src/api/_routes.js` (re-exports ui-kit
`ROUTES`, overrides the app-domain paths; self-healing — only prepends a missing prefix, so a future
ui-kit that drops these app routes makes it a no-op; frozen-map contract preserved). This is the
**correct end-state**, not a stopgap — the app owning its own routes mirrors the backend split.
Guarded by `client/src/api/__tests__/routes-app-owned.test.js`.

**Remaining (upstream):** `/platform/flows/strategies` is a genuine runtime/platform route — fixed in
`@aindy/ui-kit` (every consumer benefits), then bump the dependency here. Spec + the optional ui-kit
hygiene ask (remove the app-domain paths from the shared `ROUTES`) in `docs/archive/UIKIT_ROUTE_FIXES.md`.

**Reopen trigger:** ui-kit ships the `/platform/flows` fix (bump the dep), or a new app-domain route
family lands behind a backend router prefix (extend the `_routes.js` override).

---

## CLIENT-DEAD-SIDEBAR-1: orphaned `Sidebar.jsx` with stale nav links — RESOLVED

**Status:** RESOLVED (2026-07-18). Deleted. Found by the live-frontend verification.

**Context:** `client/src/components/shared/Sidebar.jsx` was **not imported anywhere** — the app
renders `AppShell.jsx`'s own `<nav>` (28 links, all map to mounted routes). The orphaned component
carried 5 links matching no mounted route and never rendered.

**Resolution:** deleted `Sidebar.jsx` (its only local helper, `SubNavItem`, was unused elsewhere).
Two test files referenced it: the two `Sidebar` describe blocks in `components.test.jsx` were removed,
and `search-nav.test.jsx` (which guarded the previously-orphaned `/search/*` nav links against the
*dead* Sidebar) was **retargeted to the live `AppShell` nav** — a stronger guard testing the surface
users actually see. Frontend build + 136 tests green.

**Reopen trigger:** a decision to revive a sidebar nav (rebuild against current routes, not the stale copy).

---

## SEARCH-RANKING-EMBEDDINGS-1: hybrid semantic (embedding) ranking — RESOLVED

**Status:** RESOLVED (2026-06-28). The hybrid embedding seam scoped here is now implemented:
semantic relevance via the runtime embedding stack, opt-in, with automatic lexical fallback. The
v3 Ranking Unification (PR #16) had intentionally shipped lexical-only with this pluggable seam;
this pass wired the seam.

**Context (original):** Phase v3 of the Search System (`docs/domains/SEARCH_SYSTEM.md`) added a shared
ranking layer: `lexical_relevance()` + `composite_score()` in
`apps/search/services/search_scoring.py`, applied by `rank_items()` in
`apps/search/schemas/search_schema.py` so every surface (leadgen, research, SEO) ranks
`SearchResponse.results` on one composite axis (0.6 relevance / 0.4 surface quality). Lexical
relevance (token-overlap + saturating term-frequency) captures lexical overlap but not **semantic**
similarity (synonyms, paraphrase, query intent).

**Resolution — what shipped (all four scoped items):**
1. `embedding_relevance()` and the caching `EmbeddingRelevanceProvider` in `search_scoring.py`
   compute cosine similarity over the runtime embedding stack the app already reaches
   (`AINDY.memory.embedding_service.generate_query_embedding` / `cosine_similarity`) — the same
   backend behind `search_service.search_memory`. No new external dependency on the app side.
2. `rank_items()` gained a `relevance_fn` parameter and defaults to `default_relevance_provider()`:
   lexical unless the `AINDY_SEARCH_EMBEDDING_RANKING` flag opts into embeddings. The embedding
   provider degrades to lexical on its own when the backend is unavailable, so the default is
   always safe and the surface adapters required no changes.
3. Determinism preserved: the seam is off by default, and even when enabled the runtime embedding
   service returns a zero vector under `settings.is_testing` (no OpenAI client) — detected by
   `_is_zero_vector()` and routed to lexical. SQLite/app-profile/CI runs therefore stay lexical and
   deterministic. The embedding path is covered separately with the service mocked
   (`tests/unit/test_search_ranking.py`).
4. Within a ranking pass, `EmbeddingRelevanceProvider` embeds the query once and caches each
   document embedding, so `rank_items` does not recompute per item.

**Follow-up (not blocking):** cross-request / persistent embedding caching (current cache is
per-pass only), and cosine-score calibration for ada-002's compressed similarity range if semantic
ordering proves too flat in production. Reopen if either is needed.

**Tests:** `tests/unit/test_search_ranking.py` — fallback-on-zero-vector, active cosine path,
per-pass caching, flag-gated provider selection, and embedding-driven reordering through
`rank_items`.

**Cross-ref:** Completes the v3 design seam noted in `SEARCH_SYSTEM.md` Phase v3; supersedes the
"richer provider-backed ranking" clause of APP-DEBT-MIGRATED-1's search row.

---

## DOCS-MIGRATION-1: app-owned docs recovered from pre-split archive — RESOLVED (2026-06-27)

**Status:** RESOLVED (2026-06-27). 18 docs moved + path-fixup sweep complete. Residuals noted below.

**Context:** When `aindy-runtime` and A.I.N.D.Y. were split out of the original combined
repo (`masterplan-infiniteweave-monday-node-2025-0411`), 18 app-owned docs were left behind in the
archive. They were copied into this repo on 2026-06-27, preserving subtree paths, per the ownership
map in `aindy-runtime/docs/runtime/RUNTIME_DOCSET_BOUNDARY.md`:

- `docs/apps/`: `RIPPLETRACE.md`, `AUTONOMOUS_REASONING_MODULE.md`, `SEARCH_SYSTEM.md`,
  `SOCIAL_LAYER.md`, `FREELANCING_SYSTEM.md`, `INFINITY_ALGORITHM{,_CANONICAL,_FORMALIZATION,_SUPPORT_SYSTEM}.md`,
  `ABSTRACTED_ALGORITHM_SPEC.md`, `FORMULA_AND_ALGORITHM_OVERVIEW.md`
- `docs/architecture/`: `PUBLIC_SURFACE_AUDIT.md`, `PUBLIC_SURFACE_CONTRACTS.md`,
  `PUBLIC_SURFACE_MIGRATION_GUIDE.md`, `USER_ID_AUDIT.md`
- `docs/api/API_REFERENCE.md`, `docs/verification/IMPLEMENTATION_DOCS_AUDIT.md`,
  `docs/domains/MASTERPLAN_SAAS.md`

**Fixup performed (2026-06-27):** The pre-split docs referenced a flat monolith layout
(`services/foo.py`, `routes/foo.py`, `db/models/foo.py`, `AINDY/services/foo.py`). Every code-path
token was Glob-verified against the current tree and rewritten:
- app modules → `apps/<domain>/...` (e.g. `services/infinity_service.py` →
  `apps/analytics/services/scoring/infinity_service.py`; the flat `apps/analytics/services/*.py`
  files are compat shims — docs point at the canonical `scoring/`/`orchestration/`/`calculations/`
  implementations).
- runtime modules → confirmed in sibling `aindy-runtime` and written as their real `AINDY/...`
  paths (e.g. `services/agent_runtime.py` → `AINDY/agents/agent_runtime.py`).
- The architecture docs (`PUBLIC_SURFACE_*`, `USER_ID_AUDIT`) and `API_REFERENCE`,
  `IMPLEMENTATION_DOCS_AUDIT`, `MASTERPLAN_SAAS`, `ABSTRACTED_ALGORITHM_SPEC` were already clean
  (no stale flat paths) — left untouched.

**Also fixed in the same pass — AGENTICS.md:** `docs/architecture/AGENTICS.md` was already present before the
migration (one of the original 3 app docs, not part of the 18 moved) but carried the same stale flat
paths. It got the identical Glob-verified rewrite — mostly runtime-owned (`AINDY/agents/...`,
`AINDY/routes/...`), with `db/models/agent_run.py`/`agent_event.py` → `apps/agent/models/...`.

**Residuals (intentionally left, annotated inline in the docs):**
- `db/models/agent_run_event.py` (ARM) resolves to no file in either repo (renamed/merged or
  never standalone) — carries `_(path unverified after split)_`. **Update (2026-07-05):**
  `services/deepseek_arm_service.py` (FORMULA) is RESOLVED — the ARM analysis logic moved to the
  app layer at `apps/arm/services/deepseek/deepseek_code_analyzer.py` (verified against the runtime
  checkout, which no longer has it); `FORMULA_AND_ALGORITHM_OVERVIEW.md` was repointed accordingly.
- "Files to create" / roadmap tokens (e.g. `services/freelance/intake_service.py`,
  `services/reasoning/*`, `db/models/client_account.py`, `services/infinity_state_service.py`) carry
  `_(planned; not yet present)_` or sit under explicit "Potential files to create" headings — they
  describe future work, not moved code.
- Note: `services/flow_engine.py` (the most common stale token, ~13 refs) WAS resolved — the flow
  engine is a package, not a `flow_engine.py` basename; all refs now point at
  `AINDY/runtime/flow_engine/runner.py` (home of `PersistentFlowRunner`).

**Reopen trigger:** Any doc relying on an unverified residual token above, or live-code verification
of the `deepseek_arm_service` / `agent_run_event` references.

---

## DOCS-MIGRATION-2: shared pre-split docs — triaged and app slice extracted

**Status:** App-facing slice DONE (2026-06-27). Runtime-owned + deferred buckets recorded below.

**Context:** Beyond the 18 clearly app-owned docs (DOCS-MIGRATION-1), the archive held 17 docs that
the boundary review treated as "shared." A per-doc content analysis showed most are **runtime-owned**,
not app-owned — the apps-monolith slice was small. Disposition:

- **Bucket A — runtime-owned (NOT this repo; belong in `aindy-runtime`):** `architecture/DATA_MODEL_MAP.md`,
  `architecture/MODEL_OWNERSHIP_POLICY.md`, `platform/governance/AGENT_WORKING_RULES.md`,
  `platform/governance/ERROR_HANDLING_POLICY.md`, `platform/governance/CHANGELOG.md`, and all 4
  `tutorials/*` (they teach runtime primitives — memory bridge, flow WAIT/RESUME, scheduler, Nodus —
  no app-domain workflow). Tracked as a future `aindy-runtime` task; out of scope here.
- **Bucket B — stale/archive-only:** `platform/governance/NEXT_PHASE_PLAN.md` (completed pre-split
  sprint narrative). Not migrated.
- **Bucket C — app-facing slice extracted into this repo (DONE):**
  1. `docs/platform/engineering/TECH_DEBT.md` → the app-domain debt items it carried (a real
     tracking gap) migrated below as **APP-DEBT-MIGRATED-1**.
  2. `docs/architecture/ANALYTICS_BOUNDARY.md` → added as the app-owned half of the analytics boundary.
  3. `docs/api/CHANGELOG.md` → app-route (`/apps/*`, `/masterplans/*`, `/bridge/*`) history extracted
     into this repo's `CHANGELOG.md`; runtime routes (`/platform/*`, `/agent/*`,
     `/observability/*`) left to the runtime changelog.
- **Bucket D — living governance (triaged 2026-06-27; author fresh, not copy-split):**
  - `platform/GOVERNANCE_INDEX.md` → **AUTHORED** fresh as `docs/GOVERNANCE_INDEX.md` (indexes
    only docs this repo owns; runtime contracts referenced as upstream authority).
  - `architecture/SYSTEM_SPEC.md` → **SKIP (redundant)** — app-facing content already covered by
    `ARCHITECTURE_MAP` + `BOOT_PROFILES` + `PLUGIN_REGISTRY_PATTERN` + `APPS_MONOLITH_REPO_SHAPE`;
    runtime content belongs to `aindy-runtime`.
  - `platform/governance/release_notes.md` → **ARCHIVE-ONLY** — completed pre-split sprint history;
    app release tracking starts fresh from the split (git history + `CHANGELOG.md`).
  - `platform/governance/EVOLUTION_PLAN.md` → **BROUGHT OVER** as `docs/architecture/EVOLUTION_PLAN.md`.
    It's an existing, current roadmap (not synthesized): Phases 1–4 are completed runtime hardening
    (kept as historical context, owned upstream by `aindy-runtime`), Phase 5 is the current
    cross-repo phase, and Phases 6–7 + the named phases are app-facing. Brought over with
    cross-repo reference hygiene (runtime-owned governance links flagged; moved app-doc paths fixed)
    and an ownership preamble.

- **`platform/governance/INVARIANTS.md` (late finding — was pre-classified runtime-only, actually
  mixed ~50/50):** the app-domain invariants were extracted to
  `docs/operations/INVARIANTS.md` — masterplan/genesis (single-active, locking,
  synthesis-ready gate, audit-draft gate, atomic creation, non-null columns), analytics canonical-
  metrics uniqueness, rippletrace DropPoint-before-Ping, freelance non-null columns, and the
  JWT/API-key/rate-limit invariants whose protected surfaces are app routers (enforcement mechanism
  stays runtime-owned). Original section numbers preserved for traceability. The runtime invariants
  (PostgreSQL/UTC/session-isolation/memory-graph/embedding/schema-drift) remain runtime-owned —
  **author the runtime half in `aindy-runtime`** (fold into the Bucket A handoff).

**Status:** RESOLVED (2026-07-18). The two open `aindy-runtime` items — the **Bucket A**
relocation and the **runtime half of `INVARIANTS.md`** — shipped upstream with
aindy-runtime 1.8.0 (DOCS-BUCKET-A-1 / FR-4). App-side reciprocal cross-links updated:
`docs/GOVERNANCE_INDEX.md` Level 0 lists the relocated runtime governance docs,
`docs/operations/INVARIANTS.md` points at the now-authored runtime half (via
`RUNTIME_DOCSET_BOUNDARY.md`), and `docs/architecture/EVOLUTION_PLAN.md`'s cross-repo preamble
notes the relocation. Nothing further app-side.

**Reopen trigger:** A re-triage of `EVOLUTION_PLAN` phases as they complete, or a new
shared-doc split.

---

## APP-DEBT-MIGRATED-1: domain debt recovered from the pre-split register (2026-06-27) — AUDITED 2026-08-22, 3 of 11 rows still open

**Status:** Audited 2026-08-22 — **mostly closed; three threads genuinely open.** Migrated from the
pre-split `docs/platform/engineering/TECH_DEBT.md` (triaged 2026-04-25) under DOCS-MIGRATION-2
Bucket C. Runtime/infrastructure items from the same source stay with `aindy-runtime`. The source
triage is now **four months old**, so verify against current code before acting.

### Audit, 2026-08-22

The "Deferred app-domain items" table below is eleven rows of prose that were edited in place over
several months. Most now say *RESOLVED*, *DONE* or *closed* **inside a table titled "Deferred"** —
the status is real, but it is unreadable without reading every cell end to end. Actual state:

| Row | Domain | Real status |
|---|---|---|
| Masterplan dependency cascade | masterplan | **Closed** |
| ARM self-tuning | arm | **Closed** (#80) — `arm_autotune_service.py` verified present |
| Identity inference | identity | **Closed** — `IdentitySignal` + inference service verified present |
| SYLVA reserved agent | agent | **Closed** — removed; zero references remain in `apps/` |
| Search orchestration unified | search | Built; **blocked on a flag flip** → `SOAK-THEN-FLIP-1` |
| Nodus-native reasoning execution | analytics | Built, behaviour-neutral; **blocked on a flag flip** → `SOAK-THEN-FLIP-1` |
| Freelance commercial workflow | freelance | Closed app-side; residual is runtime-gated (native `.nd`) or product-risk-gated (agent-exposing order-lifecycle side effects) |
| Agentics completion | runtime/agent | **Not app debt** — runtime-owned; the registerable app lever (ranking) is done |
| **RippleTrace productization** | rippletrace | **OPEN** — deeper insight generation and broader scenario coverage still do not exist |
| **Infinity loop autonomy** | analytics | **OPEN** — Phase 2 (learned model drives canonical scoring) plus the 3b-full weighting decision |
| **Infinity support-system depth** | analytics | **OPEN** — KPI-formula feedback (deliberately deferred), the DB-backed loop E2E, folding `identity_boot_service` into the snapshot, and observability/agent aggregates (runtime-gated) |

Four closure claims were re-verified in code rather than taken from the prose, and all four held.

**The correction that matters:** four rows below prescribe *"soak, then flip the flag"* as if it
were a routine ops step. `docs/verification/SOAK_AUDIT_2026-08-15.md` — written after those rows —
concluded the opposite, and its title is the finding: **"the gate that could never open."** Read
`SOAK-THEN-FLIP-1` before acting on any "soak, then flip" instruction in this section.

### APP-DEBT-MIGRATED-1a: Genesis session locking enforced only in application logic (production-blocking) — RESOLVED (verified 2026-06-27)

**Status:** RESOLVED — already fixed in this repo before migration; verified 2026-06-27.
**Severity:** High  **Effort:** M  **Files:** `apps/masterplan/services/masterplan_factory.py`,
`apps/masterplan/masterplan.py`

**Original concern (from the pre-split triage, 2026-04-25):**
`create_masterplan_from_genesis()` prevents double-locking by reading `GenesisSessionDB.status` in
application code, but the schema enforces no DB-level uniqueness/lock invariant for the
lock/plan-creation transition. Concurrent lock requests can create duplicate or inconsistent
masterplan state from one genesis session — a correctness bug in a primary planning workflow.

**Resolution:** The fix landed in this repo on 2026-04-26 (the day after the source triage) and was
carried in unverified during the DOCS-MIGRATION-2 migration. Both transaction-boundary layers the
item asked for are present:
- DB backstop: partial unique index `uq_masterplan_genesis_session_id` on
  `master_plans.linked_genesis_session_id` — declared in `apps/masterplan/masterplan.py` and created
  by migration `2d4f6a8b0c1d_add_masterplan_genesis_session_uniqueness.py` (wired into the head chain;
  PostgreSQL partial-index branch, plain unique index on other dialects).
- Row-locking: `create_masterplan_from_genesis()` reads the session under `with_for_update()` and
  catches `IntegrityError` on commit, surfacing a clean `ValueError`.

Concurrent lock requests can no longer create duplicate masterplan state: the row lock serializes the
common path and the unique index is the hard backstop if two transactions both pass the status check.
Regression coverage added 2026-06-27 in `tests/unit/test_masterplan_genesis_locking.py` (asserts the
application guard, the DB unique-index rejection, and that distinct sessions remain unconstrained).

### Deferred app-domain items

| Item | Domain | Effort | When to revisit |
|------|--------|--------|-----------------|
| Search orchestration unified (Steps 1–6 + v3 ranking + semantic seam, 2026-06-28) — shared `search_service`, unified `SearchResponse` contract, agent tool + `unified_search` workflow, shared lexical ranking, and the hybrid embedding-ranking seam (**SEARCH-RANKING-EMBEDDINGS-1**, RESOLVED) all shipped. No remaining search-ranking debt. SEO *improvement* suggestions (§3.1) DONE (2026-07-17): `seo_services.seo_improvement_suggestions` derives deterministic, severity-tagged suggestions (thin content, readability, keyword stuffing / weak focus) surfaced in `seo_analysis`. Phase v4 outcome→query-weighting (§8) — DONE (2026-07-17). Capture (#98): `SearchResultFeedback` + `feedback_service` capture both implicit (click/dwell/convert/dismiss) and explicit (thumbs_up/thumbs_down) signals, deduped per (user, query, result_ref, signal) with explicit latest-vote-wins, aggregated into a blended per-query outcome weight (`get_result_outcome_weights`); exposed via `POST /apps/search/feedback` + `GET /apps/search/feedback/weights` and syscall `sys.v1.search.record_feedback`. Consumption (#99): behind `AINDY_SEARCH_OUTCOME_WEIGHTING` (default off), `sys.v1.search.query` looks up the weights and passes them to `rank_items`, which nudges each result's composite by a small, bounded amount (`outcome_nudge`, tanh-saturated at ±0.15) — relevance+quality stays dominant; applied weight/nudge recorded on item metadata; default off = ranking byte-for-byte unchanged. **Residual:** none functional — soak on live feedback, then flip the flag default (same soak-then-flip posture as the embedding-ranking and learned-recursion seams) | search | — | soak, then flip `AINDY_SEARCH_OUTCOME_WEIGHTING` default |
| Freelance commercial workflow incomplete — payments/refunds/webhooks/idempotency/subscriptions and now lead→client→order lineage (Phase 1, 2026-06-28: `ClientAccount` + intake_service) exist; agent-driven execution (Phase 2 — DONE 2026-07-17: `apps/freelance/agents/tools.py` registers `freelance.optimize_pricing` (gated/revertible pricing, dry-run default) + `freelance.performance` (read)), client workflow automation (Phase 3 — DONE 2026-07-17: two multi-step, state-threaded flows in `apps/freelance/flows/freelance_flows.py` via `register_flow` — `freelance_client_onboarding` (lead→client+order→delivery dispatch, `POST /apps/freelance/clients/onboard`) and `freelance_order_fulfillment` (deliver→refresh metrics, `POST /apps/freelance/orders/{id}/fulfill`); freelance-specific Nodus `.nd` workflows remain gated on the runtime execute-to-completion work — see the "Nodus-native reasoning execution deferred (runtime)" row), and the autonomous optimization loop (Phase 5) is now partially shipped (2026-07-17) — the Revenue Intelligence Loop (feedback + realized revenue → gated, revertible pricing recommendations, #82) and the consumption wires (order price defaults from the `ServicePrice` catalog; intake converts Search-actioned leads, #83) landed; order-lifecycle tools (create/deliver) are deliberately **not** agent-exposed (payment / real-world side effects) pending a risk posture; all app-doable freelance phases (1/2/3, and the shipped slice of 5) are now complete — the only remaining freelance work is runtime-gated (native `.nd` execution) or product-risk-gated (agent-exposing order-lifecycle side effects) | freelance | — | before exposing freelance as a primary autonomous revenue path |
| RippleTrace productization incomplete — execution-causality, graph edges, UI, and now end-to-end causal-graph validation (backend + frontend, Steps 1–2, 2026-06-28) exist; deeper insight generation and broader scenario coverage do not | rippletrace | M | before using RippleTrace as a primary incident/audit surface |
| Masterplan dependency cascade + execution automation — anchor/ETA debt closed; ETA is now plan-scoped + cascade/critical-path aware (MASTERPLAN_SAAS Step 1, 2026-06-30, `apps/masterplan/services/eta_service.py`). task completion now returns the refreshed projection (Step 3, `_recalculate_active_masterplan_eta` → `task_orchestration.masterplan_projection`). the plan's ETA panel now surfaces the cascade metrics directly — basis chip, critical-chain depth, ready/blocked — and adopts the completion-response projection reactively via a `MasterplanProjectionProvider` context so completing a task refreshes the plan panel without a refetch (MASTERPLAN_SAAS Step 2, 2026-06-30, `client/src/components/app/MasterPlanDashboard.jsx`, `client/src/context/MasterplanProjectionContext.jsx`). ETA is now continuous-time: per-task `estimated_hours` drives a remaining-effort + effort-weighted-critical-path projection (`projection_basis="duration"`), reducing to count-based cascade when estimates are absent (2026-06-30, `apps/tasks/services/task_service.py`, `apps/masterplan/services/eta_service.py`). external automation connectors now reach external surfaces — CRM (stub → provider-agnostic outbound POST) and social (additive external delivery on top of the internal feed) join email/webhook/stripe, now registered via `register_connector` and dispatched through the runtime's capability-enforced connector boundary (FR-1 adopted 2026-07-18 on aindy-runtime 1.8.0 — see MASTERPLAN-CONNECTOR-RUNTIME-1, RESOLVED) (`apps/automation/services/automation_execution_service.py`, `tests/unit/test_automation_connectors.py`). No remaining app or runtime connector debt | masterplan | L | closed |
| ARM self-tuning — RESOLVED (2026-07-17, #80). `auto_apply_safe` is now consumed by a guarded auto-apply loop (`apps/arm/services/arm_autotune_service.py`): a pure gate (numeric-knob whitelist / absolute bounds / min-sessions / cooldown) applies the safe subset with an auditable, revertible trail (`ArmAutoTuneLog`), plus syscall `sys.v1.arm.autotune` + `/arm/config/auto-tune` endpoints (dry-run default). ARM's Reflect→Adjust loop is closed | arm | — | closed |
| Infinity loop autonomy still shallow — reasoning extracted into a reusable engine + dedicated `reason()` service (strategy_selector/feedback_analyzer) the loop consumes, plus `reasoning.*` observability events, agent integration (planner consumes the `analytics.reasoning_recommendation` job; completion hook → reasoning-backed orchestrator), reasoning `execution_intent` + a registered `reasoning` flow strategy / `reasoning_apply` flow, and the `reasoning.evaluate` agent tool (`apps/analytics/services/reasoning/`, `apps/analytics/agents/`, ARM/Reasoning Phases 1–5 + tool follow-up, 2026-06-28/29). All app-ownable reasoning phases are complete. Learned threshold/weight calibration is now underway (2026-07-17): the REFLECT expected-score calibrator ships in **shadow** (Phase 0, #85) + **advisory** (Phase 1, #86), default-off (`AINDY_INFINITY_LEARNED_SHADOW` / `_ADVISORY`), scoped in `docs/infinity/INFINITY_LEARNED_RECURSION_SCOPE.md` — Phase 2 (learned model *drives* canonical scoring) + the 3b-full weighting call remain. The bounded autonomous controller is the runtime **FR-3** Next-Action acting — shipped in aindy-runtime 1.8.0 (`next_action.dispatched` outcome contract, gated on `AINDY_NEXT_ACTION_ACTING`, default off). App-side adoption DONE (2026-07-18): the dispatch outcome is read back via `apps/agent/agents/next_action_outcomes.py` + `GET /apps/agent/next-action/outcomes` (disposition + CHOSEN→DISPATCHED chain + per-disposition summary — the soak observability). Remaining is ops-only: soak, then flip `AINDY_NEXT_ACTION_ACTING` on | analytics | M | Phase 2 needs the 3b-full decision + a soak; FR-3 flip is ops |
| Nodus-native reasoning execution — RESOLVED (2026-07-18). `register_nodus_workflow` adopted in 1.7.0 (the `.nd` registers at boot); FR-5 (native workflows reach app callables) shipped in aindy-runtime 1.9.0, and the app now **routes reasoning-apply through the Nodus VM**, flag-gated. `reasoning_apply_v1.nd` calls `sys("sys.v1.analytics.get_reasoning_recommendation", …)` (the `get_` verb makes `_infer_dispatch_capability` grant `analytics.read`, matching the syscall's required capability — the capability-inference gotcha that first denied a `reasoning_recommendation`-named syscall). `apps/analytics/services/reasoning/nodus_apply.py::run_reasoning_apply` executes it via `run_nodus_workflow` behind `AINDY_REASONING_NODUS_NATIVE` (default off) and normalizes `data.nodus_output_state.reasoning_apply_result` to the existing `{data: recommendation}` envelope; `reasoning_apply_node` delegates to it; any Nodus failure falls back to the Python path. Behavior-neutral substrate swap — verified end-to-end on the app-profile VM (`tests/unit/test_reasoning_nodus_apply.py`). **Flipped ON 2026-10-22** (owner: our own workflows are written in Nodus). Checked first on the live data in a throwaway container: VM result identical to Python for the test account, ~21 s on a cold worker | analytics | — | done |
| Infinity support-system depth — explicit `UserFeedback` nudges per-user KPI **weights** (Step 5), support inputs are centralized into one `SupportState` snapshot (Step 1), and the support → decision seam has behavioral coverage (Step 6) (2026-06-29). Remaining: weight feedback into the KPI **score formulas** (deliberately deferred — risks conflating measurement with sentiment; weights are the principled lever); the full DB-backed loop E2E (integration-tier); fold `identity_boot_service` state into the snapshot; and consume observability + agent/async execution aggregates (Steps 3/4) — runtime-gated, need a runtime aggregate syscall/job. ARM's analysis-quality signal is now consumed from the ARM domain (DONE 2026-07-17): `arm_metrics_service.analysis_quality_signals` (exposed via `apps.arm.public.get_analysis_quality_signals`) computes usage + architecture/integrity quality avg + trend, and Infinity's `ai_productivity_boost` / `decision_efficiency` KPIs consume it — analytics no longer re-parses ARM's `result_full` schema (same scoring math, single source of truth) | analytics | M | when deepening Infinity optimization |
| Agentics completion is runtime-owned — the doc that defined the `aindy-runtime` split. App-side decision levers (autonomy trigger policy, agent ranking strategy, completion hook) are now tested (AGENTICS hardening, 2026-06-29). Phases B (Nodus VM/`.nd`) and E (durable workers), and most of D (delegation/registry/conflict), are runtime work in `aindy-runtime`, not app edits; the registerable D lever (ranking) is done | runtime/agent | L | when `aindy-runtime` advances Agentics execution |
| Identity inference — RESOLVED (2026-07-18). Rules-only single-observation flips are replaced by a probabilistic evidence model: `observe()` records each event as a weighted, provenance-tagged vote (`IdentitySignal`, app-owned; the runtime `UserIdentity` model is untouched), and dimensions are re-derived by `identity_inference_service` — a transparent, recency-decayed multinomial over evidence. A value is committed only when the leading share clears a confidence floor (0.6) with enough support (2.0) and beats an already-set value by a margin (0.15 hysteresis), so one off-pattern event can't churn the profile and sustained counter-evidence still moves it. Inspectable via `GET /apps/identity/inference` (per-dimension confidence/support/distribution). `arm_analysis` score now yields both quality *and* speed evidence (counter-evidence, both directions), not a one-way flip | identity | — | closed |
| SYLVA reserved agent — REMOVED (2026-07-17). The inactive `agent-sylva-001` seed row (reserved namespace, never activated, no ORM model / code / test refs) is deleted by migration `f5a6b7c8d9e0`; the lone docstring example dropped | agent | — | closed |

**Reopen trigger:** Per-item "when to revisit" above, or substantial work in the named domain.
