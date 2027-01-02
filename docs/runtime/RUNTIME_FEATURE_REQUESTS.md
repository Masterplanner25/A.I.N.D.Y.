---
title: "Runtime Feature Requests — handoff to aindy-runtime"
last_verified: "2026-12-16"
api_version: "1.0"
status: current
owner: "app-team"
---

# Runtime Feature Requests — handoff to `aindy-runtime`

> **Reconciled 2026-09-16.** Every `## FR-N` heading now carries its current state and appears once;
> the retained "original request" sections were demoted to `###` so a heading scan tells the truth
> (the same drift the 2026-08-22 `TECH_DEBT` audit found there: seven headings that said nothing
> while their bodies said RESOLVED). Eight headings still read as open filings while the runtime's
> ledger had shipped them — FR-17/18/20/21 in 2.6.0, FR-1/3/4 in 1.8.0 — and are marked with the
> version and PR. Two honest partials are left as partials: **FR-19** (runtime half shipped; the
> client still unwraps by shape — ours) and **FR-14** (recurrence half open, the runtime's).
>
> **Numbering is the runtime's.** Its `CLAUDE.md` `APP-FR-*` ledger says *next available*; it also
> assigns numbers to findings of its own that never pass through this file (**FR-28**, acknowledge
> authz, is one), which is how our FR-29 was nearly filed as FR-28. Read the ledger before numbering.
>
> **Open as of 2027-01-02:** none of ours. 2.49.2 is a security patch and opened nothing (`RUNTIME_2_49_2_UPGRADE.md`).
>
> **Open as of 2026-12-29:** none of ours. 2.49.1 is a security patch and opened nothing; its question about the `mcp`
> service is answered in `RUNTIME_2_49_1_UPGRADE.md` §2.
>
> **Open as of 2026-12-28:** none of ours. 2.49.0 opened nothing; FR-15, closed by the runtime (DEC-157), is confirmed
> from our Genesis turns (RUNTIME_2_49_0_UPGRADE.md).
>
> **Open as of 2026-12-27:** none of ours. 2.47.0 and 2.48.0 opened nothing; their two asks of us (the import guard,
> API-CONTRACT-UNENFORCED-1, and the derived table list, ALEMBIC-TABLE-LIST-1) are done in the adoption
> (`RUNTIME_2_48_0_UPGRADE.md`).
>
> **Open as of 2026-12-25 (later):** none of ours waiting on the runtime. **FR-72 shipped in 2.46.0** the day it was
> filed (asks 1 and 2; ask 3 declined, DEC-151), and **closed** on the live hour after the deploy: 58 audit rows
> against about 2,950 (`RUNTIME_2_46_0_UPGRADE.md`).
>
> **Open as of 2026-12-25:** **FR-72 (P2: with the OpenAI circuit open, the embedding sweep calls every minute and each
> refused call is two audit events kept forever, ~1M rows over a two-week credit outage)**.
>
> **Open as of 2026-12-22:** none of ours (2.45.1 opened and closed nothing: `RUNTIME_2_45_1_UPGRADE.md`). **FR-71 closed** on 2.45.0, live 2026-12-16: the route answered 200 with 50 rows (`RUNTIME_2_45_0_UPGRADE.md` §4).
>
> **Open as of 2026-12-06:** **FR-71 (P3: `GET /platform/observability/requests` fails every time: its flow returns a
> raw `datetime`, and the `execution.completed` event cannot store it)**.
>
> **Open as of 2026-11-25:** none of ours. **FR-55 is closed** on our report of the ported loop's first real run (`RUNTIME_2_41_0_UPGRADE.md` §2). **FR-6 is closed:** items 2–3 shipped in 2.0.0 and the runtime's 2.40.0 handoff
> said so. The scoped-traces question (`RUNTIME_2_34_0_UPGRADE.md` §6) is answered by DEC-137 and closed on our live re-read (584 nodes,
> 583 edges scoped, as unscoped; `RUNTIME_2_41_0_UPGRADE.md` §5).
>
> **Open as of 2026-11-18 (later):** FR-55 (the runtime logged it in #983; its ask (b) needs a new DEC revisiting
> DEC-012), FR-6 items 2–3. FR-14 closed on runtime #983 (the README's entrypoint recipe).
>
> **Open as of 2026-11-18:** FR-55, FR-14 recurrence half, FR-6 items 2–3. FR-70 closed on runtime 2.37.0: directing
> phase B's hook posts with the owner's watcher-only key (2xx), and the same key is a 403 on `/apps/goals`.
>
> **Open as of 2026-11-17:** **FR-70 (P3: an app route cannot accept a watcher-only key)**; the runtime has it and
> owes a decision between our two options, in its own release. FR-55, FR-14 recurrence half, FR-6 items 2–3. FR-69
> closed on runtime 2.36.1 (`RUNTIME_2_36_1_UPGRADE.md` §1).
>
> **Open as of 2026-11-16:** **FR-70 (P3: an app route cannot accept a watcher-only key)**, **FR-69 (P3: `dnspython==2.9.0`
> exact pin, GHSA-vvf4-9x63-8xvv; fixed in 2.9.2)**, FR-55,
> FR-14 recurrence half, FR-6 items 2–3.
>
> **Open as of 2026-11-13:** FR-55, FR-14 recurrence half, FR-6 items 2–3. FR-67 and FR-68 closed on runtime 2.36.0
> (live reports in `RUNTIME_2_36_0_UPGRADE.md` §1–§2).
>
> **Open as of 2026-11-11:** **FR-68 (P3: behind a proxy the consent page's rate limit is global)**, **FR-67 (P3: a
> memory node's path leaf is not its id, 81 nodes)**, FR-55, FR-14 recurrence
> half, FR-6 items 2–3. FR-66 closed by our D7 (2026-11-11); FR-65 shipped (runtime 2.35.0 + `aindy-sdk` 1.2.1).
>
> **Open as of 2026-11-09:** **FR-66 (P3: the MCP server has no streamable HTTP or OAuth, so ChatGPT and claude.ai
> cannot add it)**, FR-65, FR-55, FR-14 recurrence half, FR-6 items 2–3.
>
> **Open as of 2026-11-08:** **FR-59 (P2: provider keys cannot be per user, so every account spends the operator's)**,
> **FR-60 (P3: a trace graph returns every event once the caller owns one)**, FR-57, FR-58, FR-55, FR-14 recurrence
> half, FR-6 items 2–3. 2.31.4 and 2.31.5 (adopted 11-08) answered neither FR-57 nor FR-58; both stay open.
>
> **Open as of 2026-11-07:** **FR-57 (P2: registration cannot be closed)**, **FR-58 (P3: `/db/verify` is not
> operator-only)**, FR-55, FR-14 recurrence half, FR-6 items 2–3. The third runtime item from the app's 11-07 route
> sweep, the watcher routes acting as any user under the shared key, was already answered by 2.31.4 (DEC-117,
> per-user watcher keys), so it is not filed.
>
> **Open as of 2026-11-02:** FR-55, FR-14 recurrence half, FR-6 items 2–3.
>
> **Open as of 2026-10-22 (night):** **FR-55 (P3: a guest Nodus wait cannot resume on a deadline, a resume loses `set_state`, the 30-minute wait deadline is fixed)**, FR-14 recurrence half, FR-6 items 2–3.
>
> **Open as of 2026-10-22 (evening):** FR-14 recurrence half, FR-6 items 2–3. (FR-54 shipped in 2.28.1, the day it was filed.)
>
> **Open as of 2026-10-22:** **FR-54 (`certifi==2026.7.22` trusts a root whose intermediates' keys are compromised; fix 2026.10.19)**, FR-14 recurrence half, FR-6 items 2–3.
>
> **Open as of 2026-10-15:** FR-14 recurrence half, FR-6 items 2–3. (FR-53 shipped in 2.28.0.)
>
> **Open as of 2026-10-14:** **FR-53 (P2: `mcp-server` loads no app plugins; a payload `user_id` is never checked against the caller)**, FR-14 recurrence half, FR-6 items 2–3.
>
> **Open as of 2026-10-07:** **FR-52 (P1: the 2.25.0 compatibility check runs on every request, ~3 s each)**, FR-51 (pymongo / python-jose advisories under exact pins), FR-14 recurrence half, FR-6 items 2–3.
>
> **Open as of 2026-10-06:** FR-51 (pymongo / python-jose advisories under exact pins), FR-14 recurrence half, FR-6 items 2–3.
>
> **Open as of 2026-10-01:** FR-14 recurrence half, FR-6 items 2–3. **FR-48, FR-49 and FR-50 shipped in 2.25.0** (`RUNTIME_2_25_0_UPGRADE.md`).
>
> **As of 2026-09-26, runtime 2.24.0 / ui-kit 2.1.1 answered FR-43 … FR-47** (`RUNTIME_2_24_0_UPGRADE.md`);
> FR-46 ships default-off with its evidence run owed. Still open: FR-14 recurrence half, FR-6 items 2–3.
>
> **Was open as of 2026-09-26:** FR-47 (ui-kit's 30 s request timeout cannot be raised per call;
> agent planning outruns it and produced duplicate runs) · FR-46 (plan steps cannot use each other's results; found on the
> owner's first real agent goal) · FR-45 (the runtime's envelope adapters never stamp the header;
> with ui-kit 2.1.0's latch that is load-order-dependent unwrapping; found adopting FR-37) · FR-44 (the agent resume route answers `resuming` with no waiter —
> found re-running the FR-38 denial on `nodus_vm`, which otherwise worked end to end) · FR-43 (`bootstrap-schema` cannot see a column widening, so 2.22.0's
> 0020 was stamped over a `varchar(32)` — filed from the 2.22.0 adoption) · FR-14 recurrence half ·
> FR-6 items 2–3. **FR-37 … FR-41 all shipped in 2.22.0** (ui-kit 2.1.0 for FR-37); FR-39 is
> verified live, the rest are in `RUNTIME_2_22_0_UPGRADE.md`.
>
> **Was open as of 2026-09-19:** FR-41 (`system_events.source` is 32 wide; a longer route name is never recorded) · FR-40 (FR-33's `warn` mode has no witness on `nodus_vm`) · FR-39 (the
> two hook contexts FR-36's fix did not reach — filed from the 2.20.0 verification) · FR-38 (the authority gate on `nodus_vm`, with the first observed
> denial) · FR-14 recurrence half · FR-6 items 2–3 · FR-37 (FR-19's client half, the ui-kit's —
> ours is the cleanup after). **FR-32 … FR-36 all shipped in 2.20.0**, the day after four of them
> were filed; FR-33's app half (declaring `args_schema`) is ours and pending.
## FR-72 — with the OpenAI circuit open, the embedding sweep keeps calling every minute, and each refused call is two audit-class events kept forever ✅ SHIPPED in 2.46.0 (#1100, DEC-151: the sweep stops at the first refused call; a refusal is `external.call.rejected`, operational; a `429` `insufficient_quota` is not retried; ask 3 declined); adopted 2026-12-25 (`RUNTIME_2_46_0_UPGRADE.md`); **closed 2026-12-25**: live on the server with the circuit open, one hour wrote 58 audit rows (33 real `429`s, 25 errors) and 79 operational refusals, against about 2,950 audit rows an hour before — filed 2026-12-25, P2

**What we see.** On the server (runtime 2.45.1) the OpenAI account ran out of credits at 2026-12-25 10:38Z
(`429 - You have no credits remaining`); the owner can add credits about 2027-01-07. The circuit opened, and since then
`process_pending_memory_embeddings` (`scheduler_service.py:416`, every minute, `EMBEDDING_SWEEP_LIMIT = 25`) has tried
the same pending nodes every minute. In one hour (19:xx–20:xxZ):

```
external.call.started   1478   (operational: pruned by age)
external.call.failed    1478   (audit: kept forever)
error.external_call     1475   (audit: kept forever)
error: "Circuit 'openai' is open; rejecting call"   1478 of 1478
memory_nodes with embedding_pending: 294
```

Not one of those calls reached OpenAI: the circuit refused them all. Each still writes two rows that
`system_event_retention` classes as audit (`external.call.failed`, `error.*`), so they are never pruned: about 3,000 rows
an hour, **~1 million rows (~800 MB at the table's average) over a two-week outage**, against a whole table of 403k
rows / 333 MB today. Nothing is lost (the nodes stay pending and embed when credits return), and there is no setting to
pause the sweep, so the only remedy on our side is to wait.

**Ask** (the runtime chooses; 1 alone fixes this case):
1. **The sweep backs off while the provider's circuit is open**: skip the run (or one probe a run) instead of 25 calls
   the breaker will refuse. Likewise for a `429` whose body says the account has no credits: that is not a rate limit,
   and retrying each minute does not help.
2. **A circuit-open refusal is not an audit event.** The call never left the process; recording it as
   `external.call.failed` + `error.external_call` forever turns an outage's length into permanent rows. An operational
   class (or one `circuit.rejected` counter event per interval) would keep the signal without the volume.
3. Optionally, an env setting to pause the embedding sweep, for an operator who knows the provider is down.

Our side meanwhile: the worldview reader (ours, `AINDY_WORLDVIEW_READ_PER_TICK`) is paused on the server until credits
return; it added about 10 refused calls an hour.

## FR-71 — `GET /platform/observability/requests` fails on every call: its flow returns a raw `datetime`, and `execution.completed` cannot store it ✅ SHIPPED in 2.45.0 (#1066: both options, ISO dates and a JSON-safe event writer); adopted 2026-12-15 (`RUNTIME_2_45_0_UPGRADE.md`); **closed 2026-12-16**: live on the server, `GET /platform/observability/requests` answered 200 with 50 rows and ISO `created_at` — filed 2026-12-06, P3

**What we see.** On the server (runtime 2.43.0), every call since at least 2026-10-25 has failed: six on 10-25,
two on 12-06 at 02:21Z (traces `a4d44ab7-45c0-4d67-978d-25c19b082709`, `69f1f856-4f4c-4d40-ab93-773956d6fe4a`),
and the second pair raised `feedback.repeated_failure`. The last successes were on 2026-09-07. The node
itself succeeds (`flow.node.completed`, `SUCCESS`, 28–46 ms). Then:

```
[SystemEvent] could not add execution.completed to the handler's session
  ((builtins.TypeError) Object of type datetime is not JSON serializable
   [SQL: INSERT INTO system_events (...) VALUES (..., %(payload)s::JSONB, ...)]
   ... 'created_at': datetime.datetime(2026, 9, 6, 0, 4, 33, 354782)}]}}
[SyscallDispatcher] handler error 'sys.v1.flow.run': This Session's transaction has been rolled back ...
RuntimeError: sys.v1.flow.run failed: ...   (routes/observability_router.py:39, _run_flow_observability)
```

**Where.** `AINDY/runtime/flow_definitions_observability.py:143`: `observability_requests_node`'s `_s(row)` returns
`"created_at": row.created_at`, a `datetime`, in `recent` and `recent_errors`. The flow's output goes into the
`execution.completed` payload (JSONB), whose serializer refuses it, and the failed flush rolls back the session, so
the syscall and the route fail. A caller with no `request_metrics` rows would succeed, which may be why tests pass.

**Who sees it.** Our operator Execution Console calls the route (`client/src/components/platform/ExecutionConsole.jsx:197`)
and swallows the failure (`.catch(() => null)`), so its request panel is just empty.

**Ask** (either is enough; the runtime chooses):
1. **The node returns ISO strings**: `row.created_at.isoformat()` (the other observability nodes may be worth the
   same check).
2. **Or the system-event writer serializes payloads JSON-safely** (a `default=` encoder for `datetime`/`UUID`), so no
   flow's output can fail its own `execution.completed` event. This fixes the class, not only this node.

## FR-70 — an app route cannot accept a watcher-only key, so a laptop-side activity source has no narrow credential ✅ SHIPPED in 2.37.0 (#978, DEC-133: `get_activity_caller`, our option 1); adopted 2026-11-18, the route uses it (`RUNTIME_2_37_0_UPGRADE.md` §1); **closed 2026-11-18**: the hook posted with the owner's watcher-only key (`{watcher.signals}`) and got 2xx (05:51:47Z: 2 duplicates, 1 extended; the backfill then 696 accepted), and the same key on `GET /apps/goals` got 403 — filed 2026-11-16, P3

**apps-monolith ref:** `DIRECTING_TIME_SPEC.md` decision 6 (owner, 2026-11-16). Read on 2.36.0. The number is ours to
propose; renumber if the runtime's ledger has used it.

**What we are building.** A Claude Code `UserPromptSubmit` hook on the person's laptop posts directing events
(timestamps and ids of their prompts to an agent, never text) to our route `POST /apps/directing/events`. It runs
unattended, like the watcher, so its credential sits in a file the way `~/.aindy/watcher_key` does.

**What we see.** The narrow credential that exists, the person's watcher key (`watcher.signals` only, DEC-117), is
refused on every route but the runtime's own `/watcher` ones: `get_current_user` calls
`_resolve_platform_key_as_user(raw_key, db)` with `allow_watcher_only=False`, and the only opt-in is that private
function, used by `watcher_router._watcher_caller`. App code must not import it. The alternative, a dedicated
platform key with some other scope, is not narrow: any non-watcher-only key passes `get_current_user`, and by
`_jwt_scope_enforcement_enabled`'s own count only 7 of 147 routes check a scope, so that key would reach almost every
app route from a file on disk.

**Ask** (either is enough; the runtime chooses):
1. **A public dependency that admits a watcher-only key**, e.g. `AINDY.services.auth_service.get_activity_caller`
   (the `_watcher_caller` logic: a platform key holding `watcher.signals` or `platform.admin`, or a session), for app
   routes that ingest the person's own activity. The watcher key's reach grows by exactly the routes that opt in.
2. **Or an app-registrable exclusive scope**, `register_key_scope("directing.events", exclusive=True)`, treated like
   `watcher.signals`: refused everywhere except on routes that name it, mintable by the person for themselves.

Until then our route takes what `get_current_user` takes (a session or a non-watcher key), with `_directing_caller` as
the one seam to change, and phase B's hook waits on this.

## FR-69 — `dnspython==2.9.0` is an exact pin, and 2.9.0 has GHSA-vvf4-9x63-8xvv (a WKS record in zone-file text exhausts memory); the fix is 2.9.2 ✅ SHIPPED in 2.36.1 (#975: `dnspython==2.9.2`, still exact by the runtime owner's choice); closed 2026-11-17: our audit runs clean with the ignore removed (`RUNTIME_2_36_1_UPGRADE.md` §1) — filed 2026-11-16, P3

**apps-monolith ref:** found 2026-11-16 on Dependabot #611–#613: `Python Dependency Audit` went red on all three,
two of them npm-only, so nothing of ours was involved: the FR-51 / FR-54 shape again. Pinned in runtime 2.36.0's
`pyproject.toml` (`dnspython==2.9.0`) and `AINDY/requirements.txt`.

```
dnspython 2.9.0  GHSA-vvf4-9x63-8xvv (CVE-2026-128089, high)  2.9.2  from_text() does not bound a WKS record's
                                                                     service number, so crafted zone-file text
                                                                     allocates without limit
```

### Why we cannot fix this on our side

`dnspython` arrives through `aindy-runtime`'s exact pin (pymongo also requires it, with a range), so a constraint to
2.9.2 makes pip refuse the install.

### Our exposure, assessed: why we ignore it in the meantime

Not reachable here. The advisory needs attacker-controlled **zone-file text** reaching `dns.rdata.from_text` /
`dns.zone`. Nothing in `apps/`, `scripts/`, `tests/` or the runtime's `AINDY/` imports `dns` at all; the only user is
pymongo, which uses dnspython's resolver for `mongodb+srv://` seed lists (wire format, not text), and our `MONGO_URL`
is `mongodb://mongo:27017/aindy`, so even that path is unused. The ignore's revisit condition: any code of ours that
parses DNS text, or a `mongodb+srv` URL.

### Ask

**Bump `dnspython` to `>=2.9.2`** in the next release, ideally as a range like certifi (DEC-102), so the next patch
needs no runtime release. No hurry beyond clearing our audit ignore.

## FR-68 — behind a proxy, the MCP consent page's rate limit is one bucket for everyone ✅ SHIPPED in 2.36.0 (#958, DEC-132: uvicorn's `FORWARDED_ALLOW_IPS`, no runtime setting); closed 2026-11-13: set on `mcp`, the access log shows the caller's address — filed 2026-11-11, P3

**apps-monolith ref:** the public `/mcp` for claude.ai and ChatGPT (compose profile `public-mcp`, 2026-11-11), on
2.35.0. The number is ours to propose; renumber if the runtime's ledger has used it.

**What we see.** `mcp_oauth.py` limits sign-in attempts on `/oauth/consent` to `CONSENT_ATTEMPTS_PER_MINUTE` (10) per
`request.client.host`. Behind any HTTPS proxy, which the docs require for `--transport http`, that is the proxy's
address: here every public request reaches the server from the ngrok container (`172.19.0.8`). So the limit is
global. Brute force is capped tighter than intended, but anyone sending ten bad sign-ins a minute keeps the owner
from connecting a client.

**Ask.** An opt-in trusted-proxy setting (e.g. `AINDY_MCP_TRUSTED_PROXIES`, CIDRs) under which the consent page keys
its limit on the client address from `X-Forwarded-For` (the right-most untrusted hop), as uvicorn's
`--forwarded-allow-ips` does. Unset, keep today's behaviour.

## FR-67 — a memory node written through `sys.v1.memory.write` has a path whose last segment is not its id ✅ SHIPPED in 2.36.0 (#957, DEC-131: `MemoryNodeDAO.save` takes the id from the path; `memory backfill-paths` rewrites old paths); closed 2026-11-13: backfill rewrote 81, 0 left — filed 2026-11-11, P3

**apps-monolith ref:** found in FR-66's D7, when claude.ai read a node over MCP and noticed the mismatch. Read on 2.35.0.
The number is ours to propose; renumber if the runtime's ledger has used it.

**What we see.** Paths are documented as `/memory/{tenant}/{namespace}/{type}/{node_id}`, and 1,782 of our 1,863 pathed
nodes match. **81 do not** (written 2026-09-13 → 11-08): 27 `syscall`/`outcome`, 17 `syscall`/`decision`, 15
`agent`/`insight`, 13 `agent_findings`/`insight`, 9 `release_handoff`/`outcome`. Example: node `488317bc-…` at
`/memory/<owner>/general/insight/70494ab4-…`.

**Why.** `memory_address_space.py`'s write-path resolver calls `generate_node_path(...)`, which mints a fresh UUID for
the leaf and returns `(full_path, node_id)`. The resolver keeps the path and drops the id (`full_path, _ = …`, both
branches), and the row is then stored under its own id.

**Effect.** Reads by path work, so nothing of ours is broken. But anyone (or any AI) that takes the id from the path gets
an id that does not exist, and the documented shape is not true for these nodes.

**Ask.** Store the node under the id the path names (or build the path from the row's id), and a backfill like
`memory backfill-paths` to rewrite the 81, or a decision that the leaf is an address, not an id, written into the docs.

## FR-66 — the MCP server cannot be added to ChatGPT or claude.ai: no streamable HTTP transport and no OAuth ✅ SHIPPED in 2.35.0 (#951–#953: `--transport http`, OAuth, DEC-125..130); D7 run 2026-11-11: a real claude.ai and a real ChatGPT connector each registered, consented and read a memory node (report below) — filed 2026-11-09, P3

**apps-monolith ref:** the owner asked to read A.I.N.D.Y. from ChatGPT and Claude as well as Claude Code (2026-11-09).
Read on runtime 2.34.0 with nodus-mcp 0.1.5 in the api image. The number is ours to propose; renumber if the runtime's
ledger has used it.

**What we see.**
1. **Transports.** `aindy-runtime mcp-server --transport` takes `stdio` or `sse`. ChatGPT's custom connectors and
   claude.ai's remote connectors take a URL to a **streamable HTTP** endpoint (conventionally `/mcp`); SSE is the older
   transport both are moving off.
2. **Auth.** In multi-tenant SSE (`AINDY_MCP_SERVER_MULTI_TENANT=true`) the user comes from an `Authorization: Bearer` or
   `X-Platform-Key` header, which a connector set up in those UIs cannot send. They offer OAuth (with dynamic client
   registration) or no auth. No auth is not an option for this data.
3. **The other routes do not work either.** OpenAI's Secure MCP Tunnel (a local `tunnel-client` relaying our stdio
   launcher) connected and polled with no failures, but ChatGPT answered "The MCP server denied access … workspace
   access", and no request ever reached the client. The owner had the same result with the Nodus MCP server, which is why
   that one runs behind ngrok with no auth.

So today only local stdio clients can read A.I.N.D.Y.: Claude Code and Claude Desktop, through our launcher
`scripts/mcp_server.py` (read-only allowlist, one configured user).

**Ask.**
- `--transport http`: streamable HTTP at `/mcp`, beside stdio and SSE.
- OAuth 2.1 for it, as the MCP authorization spec describes (protected-resource metadata, dynamic client registration,
  PKCE), mapping the token to a real user exactly as multi-tenant SSE maps a header today, so DEC-103 and DEC-112 hold.
- A way for the app to keep its read-only allowlist on that transport (our launcher's `READ_ONLY_TOOLS`), and to refuse
  writes the way the launcher refuses `AINDY_MCP_SERVER_ALLOW_WRITES`.
- Nothing about exposure: we would put it behind our own HTTPS (the stack binds to `127.0.0.1`; the owner decides when
  and how it is reachable).

**Side note, found on the first Claude Desktop session (stdio, 2026-11-09).** A memory read with path `/` was
refused correctly, since paths must start with `/memory`. But the refusal took 5.6 s and came back labelled transient. A
bad input should fail at once and as not retryable; the label invites a client to retry a call that can never succeed.

**D7, run 2026-11-11 on 2.35.0 (the evidence that closes this).** One `aindy-runtime mcp-server --transport http
--host 0.0.0.0 --port 8080` beside the api (same image, `AINDY_MCP_OAUTH=on`, our seven reads in
`AINDY_MCP_SERVER_TOOLS`, writes off, `AINDY_MCP_OAUTH_MAX_CLIENTS=5`, `…_REGISTRATIONS_PER_HOUR=5`), exposed through a
temporary ngrok HTTPS tunnel from 02:41Z to 03:15Z, then taken down. Only the MCP server was behind it: the api's
`/health` and `/auth/login` were 404 through the tunnel. Evidence from the tunnel's request log and the database.

| | claude.ai | ChatGPT |
|---|---|---|
| Connector UI | "Add custom connector": detected **Sign in now** and **Register automatically (DCR)**; CIMD offered, not used (we don't serve it) | Developer-mode connector, OAuth |
| Discovery from the first `401` | ✅ `POST /mcp` 401 → protected-resource → authorization-server | ✅ the same, plus `/.well-known/openid-configuration` (404) on each pass, then it carries on |
| What it registered | `client_name` `Claude`, redirect `https://claude.ai/api/mcp/auth_callback`, `client_secret_post`, `authorization_code` + `refresh_token`, scope `memory.read work.context work.facts` | `ChatGPT`, redirect `https://chatgpt.com/connector/oauth/…`, otherwise the same |
| Consent page | the owner signed in (after ngrok's free-domain browser warning); three read scopes, all ticked; no write offered | the same |
| Grant and token | grant with the 3 scopes, `mcp_grant.created` written (`redirect_host` `claude.ai`); `/token` 200 | the same (`chatgpt.com`); `/token` 200 (`openai-connectors-oauth/1.0`) |
| Tool calls (all 200) | `work_context`, `memory_list` ×2, **`memory_read`** | `work_context`, `memory_search`, `memory_list` ×2, `memory_tree`, **`memory_read`** |
| The read | `/memory/<owner>/general/insight/70494ab4…`: one node, `isError: false` | the same node, `isError: false` |
| Path `/` (the side note) | `failure_class: invalid` ✅ | `failure_class: invalid` ✅ |

**Edges seen:**
- **An orphan registration.** Claude's first `POST /register` (02:51:59Z) created client `9db4829a…` on the server, but the
  tunnel recorded no response. Claude registered again 90 s later and went on with the second client. The first never got
  a grant; the 30-day prune covers it.
- **ChatGPT probes OpenID discovery** (`/.well-known/openid-configuration`, 404) on every pass. Harmless, since it falls
  back to the OAuth metadata.
- **`/revoke`'s known edge** (`client_secret` required on mcp 1.x) was not reached: neither client disconnected. Both
  grants are still live in the database and end with `DELETE /auth/mcp-grants` or the 30-day refresh expiry; the
  server is down, so nothing can use them meanwhile.
- **Found by Claude reading the node:** its `id` (`488317bc…`) is not the last segment of its path (`70494ab4…`). Filed
  separately as FR-67.

**What we do meanwhile.** Claude Code and Claude Desktop over stdio. ChatGPT and claude.ai wait for this.

## FR-65 — the `aindy-sdk` watcher cannot count for a user: it sends a per-user key in the wrong header, sends no user, and a session ends only on a screen lock ✅ SHIPPED: the header in `aindy-sdk` 1.1.0, idle detection and `session_ended` in 1.2.1, the signal filter in runtime 2.35.0 (#947); ours: `scripts/watcher.py` retired 2026-11-11, the laptop runs `aindy-watcher` 1.2.1 (`RUNTIME_2_35_0_UPGRADE.md` §5) — filed 2026-11-08, P2

**apps-monolith ref:** the owner's audit decision D1 (`AUDIT_2026-11-01.md` §4, 2026-11-08). Read on runtime 2.34.0 and
`aindy-sdk` 1.0.0, installed in our venv. The owner: this hookup is the watcher's first real use; little work has gone
into it since it was created.

**What we see.**
1. **The header.** `signal_emitter.py:167-170` always sends the key as `X-API-Key`. A per-user watcher key (DEC-117,
   minted at `POST /watcher/keys`) is accepted only as `X-Platform-Key`; as `X-API-Key` it fails the shared-secret check
   with 401 (`auth_service.py:885-889`).
2. **No user.** `SessionEvent` has no `user_id` (`session_tracker.py:43-52`). With the shared key the rows land with
   `user_id` NULL, and every per-user reader (our `focus_quality`, scored from `session_ended`, `distraction_detected`
   and `focus_achieved`) skips them. DEC-117 also says the shared key must not live on a user's machine. So as shipped,
   no configuration makes the client's signals count for anyone.
3. **A session ends only on a screen lock.** `session_ended` is emitted only when the activity is classed `idle`
   (`session_tracker.py:181-184`), which on Windows means no foreground window, or LockApp, LogonUI or a screensaver in
   front (`classifier.py:42-50, 213-237`). There is no keyboard or mouse idle detection, and stopping the watcher sends
   no `session_ended` (`watcher.py:109-112`). A working day without a lock never reaches the score.
4. **Smaller:**
   - `_focused_seconds += elapsed` adds the whole time in the current state on every poll (`session_tracker.py:202`),
     so the client's `focus_score` is inflated;
   - the work, distraction and browser app lists are hard-coded (`classifier.py`);
   - there is no console script, and the README's `examples/watcher_demo.py` is not in the package;
   - the runtime's `watcher_service.py:10-17` lists different signal types from `AINDY/watcher/constants.py:4-13`, so
     filtering `GET /watcher/signals` by `focus_achieved` answers 422.

**Ask.**
- Send a per-user key as `X-Platform-Key` (the server takes the user from it).
- Real idle detection (`GetLastInputInfo` on Windows) with a configurable threshold, ending the session after it.
- `session_ended` on a clean stop.
- Fix the focused-seconds sum.
- Configurable app lists, and a console script.

**What we do meanwhile.** A small launcher in this repo runs the SDK's watcher with the emitter's header overridden to
`X-Platform-Key`, and a way to mint a watcher key. Sessions still end only on a lock until the idle detection ships.

## FR-63 — `chat_completion` hands back a refused user key as a plain `LLMCallError`, not `ProviderKeyRejected` ✅ SHIPPED in 2.34.0 (#930): both chat helpers raise the key errors as themselves; our bounded walk stays as a fallback. Filed 2026-11-08, P3

**apps-monolith ref:** FR-59 phase 3 routing (`RUNTIME_2_32_0_UPGRADE.md` §8). Read on 2.32.0.

**What we see.** `UserKeyLLMClient.call_method` raises `ProviderKeyRejected` as designed. Through
`openai_client.chat_completion`, which most callers use, the caller gets `LLMCallError("openai call failed")` instead:
`_chat_completion_with_retry` wraps it and `_legacy_raise` re-raises along the cause chain. The `ProviderKeyRejected` is
only in the chain, and the chain is a cycle (the error and its cause point at each other). It is not retried (one call,
checked).

**Ask.** Let `ProviderKeyRejected` (and `ProviderKeyRequired`) pass through `chat_completion` and
`chat_completion_deepseek` as themselves. Meanwhile we walk the chain, bounded (`apps/_shared/provider_keys.key_problem`).

## FR-64 — a syscall that raises inside a flow node rolls back the flow's own `FlowRun`; the route sees "FlowRun ... disappeared" ✅ ANSWERED in 2.34.0 (#932, #933, DEC-124): live, the runner commits the run first, so it survives; the loss was our shared-transaction test fixture. Fixed: a node out of retries keeps its last error; runtime write handlers roll back to a savepoint. Ours: `_syscall_node` no longer retries a key problem (`RUNTIME_2_34_0_UPGRADE.md` §4). Filed 2026-11-08, P3

**apps-monolith ref:** FR-59 phase 3 routing, the Genesis message route. Read on 2.32.0.

**What we see.** `POST /apps/genesis/message` runs the `genesis_message` flow, whose node dispatches
`sys.v1.genesis.message`. When that handler raises (here a missing key; any exception does it), the dispatcher's
rollback (2.21.0) also discards the flow's uncommitted `FlowRun` in the same session, and `run_flow` returns
`FlowRun <id> disappeared after node execution`. The handler's message, and any status in it, is lost, and the route
answers a generic 500. We now check the key before the flow starts, which covers ours; any other handler error still
reads this way.

**Ask.** Keep the `FlowRun` (commit it before the first node, or use a savepoint around a syscall's work), and carry the
handler's error text to the flow result.

## FR-61 — a scoped trace graph drops the userless `external.call.*` events in the caller's own trace, and every edge through them ✅ SHIPPED in 2.34.0 (#931, DEC-123): outbound-call events record their user; `aindy-runtime events backfill-call-users` fills old ones from a one-user trace. Filed 2026-11-08, P3

**apps-monolith ref:** found verifying the 2.32.0 adoption live (`RUNTIME_2_32_0_UPGRADE.md` §7). Read on 2.32.0.

**What we see.** FR-60's scoping keeps the caller's events and the edges whose ends both remain. But the runtime writes
`external.call.started`, `.completed` and `.failed` with `user_id` NULL: 26,452 such rows here, in 5,279 traces that also
hold the owner's events. The owner's largest trace (`d534a3fd…`, one embedding batch) reads unscoped 584 nodes, 583 edges;
scoped to the owner, 582 nodes, **291 edges, depth 1**. The model call was the hub, so the chain falls apart.
`GET /apps/rippletrace/{trace_id}` now shows that.

**Ask.** Either stamp the caller's `user_id` on `external.call.*` events when the call has one (the planner already
records `key_source`, so it knows whose call it is), or keep an event with no user in a scoped graph when it shares the
trace with the caller's events and no other user's. The first also fixes the 26,452 rows going forward; existing rows
could take the user of their trace's other events.

## FR-62 — `aindy-runtime memory backfill-paths --yes` fails: the CLI never loads the `users` model ✅ SHIPPED in 2.34.0 (#930): every database command loads the models; a writing run keeps `would_fill`. Filed 2026-11-08, P3

**apps-monolith ref:** the 2.31.6 handoff's ask 2, run live on 2.32.0.

**What we see.** The dry run works (`1721 node(s) would get a stored path; left alone: 1903 with no owner`). With `--yes`:
`error: backfilling memory paths failed: Foreign key associated with column 'memory_nodes.user_id' could not find table
'users' with which to generate a foreign key to target column 'id'`, and nothing is written. Calling
`backfill_memory_paths(db, dry_run=False)` in-process after `import AINDY.db.models` worked: `filled 1721, not_filled 0,
batches 4`. Its report also said `would_fill: 0` on that same run, which looks wrong.

**Ask.** Import the models in the CLI branch (as `settle-stale-units` presumably does), and check `would_fill` on a
writing run. A test that runs the command, not the function, would have caught the first.

## FR-59 — provider keys cannot be per user: every account's model, embedding and search calls spend the operator's keys ✅ runtime half SHIPPED in 2.32.0 (#922, #923, DEC-121; off by default, `AINDY_PROVIDER_KEYS=server`) · ✅ app side done 2026-11-08: call sites routed (#566, reviewed by the runtime), Settings card (#567), master key (#569), `AINDY_PROVIDER_KEYS=per_user` in compose (`RUNTIME_2_32_0_UPGRADE.md` §8–§10). Filed 2026-11-08, P2; adopted in `RUNTIME_2_32_0_UPGRADE.md`

**apps-monolith ref:** the app's 11-07 route sweep, and the owner (2026-11-08): *"shouldn't people's API keys be scoped
to their accounts (mine is admin, so I get that may be different)."* Read on runtime 2.31.5.

**What we see.**
- **The secret broker is process-wide.** `AINDY/platform_layer/secret_broker.py` resolves process-wide secrets
  (`EnvSecretBroker`, `FileSecretBroker`, `VaultSecretBroker`), gated by capability. It has no secret that belongs
  to a user.
- **The runtime's own paid calls use the server's keys:** the agent planner, and memory embeddings
  (`memory/embedding_providers.py`, `embedding_jobs.py`).
- **The app's paid calls do too.** About 25 app modules call OpenAI, DeepSeek or Perplexity with the server's
  keys: drafts, Genesis, the Resolution Check, share drafts, SEO, lead search, research, ARM and RippleTrace's
  mention search.
- **So any account spends the operator's money.** Limits are per account (rate limits, the Resolution Check's
  $10 a month), so N throwaway accounts get N allowances. `AINDY_QUOTA_MAX_TENANT_TOKENS` caps tokens, not whose
  key pays.

**Why it matters to us.** A.I.N.D.Y. is one person's system today, and every stranger who can sign up spends the
operator's OpenAI, Perplexity and DeepSeek balance. FR-57 (closed registration) stops strangers arriving. This
stops anyone who is let in from spending someone else's money, which is the right model even with signup open.

**Ask.** Per-user provider credentials (bring your own key), owned by the runtime because both its calls and ours
need them:

1. **A per-user secret store.**
   - It is encrypted at rest and write-only over the API: a user can set, replace and delete their key and see
     that one is set (provider, last four characters, when set), but never read it back.
   - It is keyed by user and provider (`openai`, `anthropic`, `deepseek`, `perplexity`, extensible).
   - Values never enter the trace-logged syscall envelope, as with the secret broker today.
2. **Resolution for the calling user.** For example, `resolve_provider_key(provider, user_id=ctx.user_id)` returns
   the caller's own key. It returns the server's key **only when the caller is an operator**. Otherwise it raises
   a typed `ProviderKeyRequired(provider)`, so an app can answer *"add your OpenAI key in Settings"* rather than
   spend.
3. **Used by the runtime's own paid paths:** the planner and embeddings resolve through it for the run's or the
   write's user.
4. **Default off** (`AINDY_PROVIDER_KEYS=per_user` to turn it on), so no deployment changes behaviour on upgrade.

**What we would do with it.**
- Route our ~25 call sites through it, so one place decides whose key pays.
- Add a Settings card for keys, using the write-only API.
- Turn it on, with the operator still on the server's keys.
- Until then, the api stays loopback-bound (#544).

## FR-60 — `build_trace_graph` returns every event in a trace once the caller owns any one of them ✅ SHIPPED in 2.31.6 (#918, DEC-120): the helpers take `user_id`, and our trace route passes it since the 2.32.0 adoption. Filed 2026-11-08, P3

**apps-monolith ref:** the outside review of the app's 11-07 fixes, second pass. Our `GET /apps/rippletrace/{trace_id}` and
the runtime's `GET /observability/execution_graph/{trace_id}` both check that the caller has at least one event in
the trace, then call `AINDY/platform_layer/event_trace_service.build_trace_graph(db, trace_id)`. That function filters
by trace only.

**What we see.** Trace ids are random and made by the server, and neither the review nor we found code that writes
two users' events into one trace. So nothing leaks today. But the graph's only guard is "nothing ever mixes
tenants in a trace", which nothing enforces. The app fixed the one place it could see, trace insights reading a foreign
drop point (#550), at the app layer.

**Ask.** Give `build_trace_graph` (and `detect_root_event`, `detect_terminal_events`, `calculate_trace_span`) an optional
`user_id` that keeps only that user's system events and memory nodes. Pass it from `/observability/execution_graph`.
We would pass it from our trace route. Low priority; a test that two users' events in one trace stay apart would be
enough to close it.

## FR-57 — registration cannot be closed: `POST /auth/register` is always public, and nothing limits who may sign up ✅ SHIPPED in 2.31.6 (#918, DEC-120): `AINDY_REGISTRATION=closed`, set in our compose since the 2.32.0 adoption (invites not built). Filed 2026-11-07, P2

**apps-monolith ref:** the app's 11-07 route sweep. Read on runtime 2.31.3 (installed) and on runtime `main` at
`a71fe29` (2.31.4 + docs), where it is unchanged.

**What we see.** `AINDY/routes/auth_router.py::register` is a public endpoint with a 10/minute rate limit and no
setting that turns it off or limits it. `AINDY_REQUIRE_VERIFIED_LOGIN` (default off) makes a new account prove its
address before it can log in. It does not stop anyone with a working inbox from getting an account.

**Why it matters to us.** A.I.N.D.Y. is one person's system. Every account a stranger can open is a share of the
owner's paid model and search keys (OpenAI, Perplexity, DeepSeek), whose limits are per account, and a caller on
every route an app has not yet audited. The 11-07 sweep fixed what it found. But "only the owner can sign up" is a
property we cannot state today, so the only control we have is network reach: the api is bound to `127.0.0.1` since
11-07 (#544).

**Ask.** A runtime setting that closes registration, in two steps:

1. **`AINDY_REGISTRATION=closed`:** `/auth/register` refuses. Keep the uniform response the enumeration fix needs
   (FR-6 Phase C): answer the same for every address and send nothing.
2. **Optional, `invite`:** an operator mints a single-use invite token and register requires it.

Existing accounts, login and password reset are unchanged. Default `open`, so no deployment changes behaviour on
upgrade.

**What we would do with it.** Set `closed` in compose, and keep the loopback bind until the remaining sweep items
are done.

## FR-58 — `GET /db/verify` returns the whole database schema to any holder of the shared service key; it is not operator-only ✅ SHIPPED in 2.31.6 (#918, DEC-120): the router needs an admin session or a `platform.admin` key; we keep the mount, nothing of ours calls it. Filed 2026-11-07, P3

**apps-monolith ref:** the app's 11-07 route sweep. `AINDY/routes/db_verify_router.py` on runtime 2.31.3 and on `main`
at `a71fe29`: the router depends on `verify_api_key` alone. Our RippleTrace bootstrap mounts it at the legacy root.

**What we see.** Every table, column, type and nullability comes back to a caller that holds `AINDY_API_KEY`. That
is metadata, not rows, and 2.31.4's handoff already says the shared key is for services only. So this is low
severity. It is still the one route we mount whose only purpose is operator diagnostics, and it has no operator
check.

**Ask.** Gate it with `require_admin_principal`, as DEC-114 did for the agent registry's routes. Or make mounting it
opt-in, since we mount it only because RippleTrace's bootstrap always has. Either is fine. We will drop our mount if
you prefer the second.

## FR-56 — `enqueue_embedding` passes `execute_inline_in_test_mode=False`, and in the queued path that flag returns before the job is submitted, so every embedding job's log row stays `pending` forever and counts as active against the admission caps ✅ SHIPPED in 2.29.1 (#871, DEC-104) — on the scheduler instance `enqueue_embedding` writes no row and the sweep embeds; the sweep closes a node's open row; `aindy-runtime memory settle-embedding-logs` settles any left `pending`. Filed 2026-11-01, shipped 2026-11-02; adopted in `RUNTIME_2_29_1_UPGRADE.md`. **Corrected 2026-11-02: the admission-cap risk below was wrong** (see *Correction*)

**apps-monolith ref:** found by `AUDIT_2026-11-01` (#5). Read on runtime 2.29.0 in the api image and on
runtime `main` at `b595fc1` (2026-11-01); the same code has been there since the extraction
(`0d5d382`).

### Correction (2026-11-02)

**We read the wrong table.** The 2,387 `pending` rows were in `automation_logs`, the app's mirror of
`job_logs` (`apps/automation/services/job_log_sync_service.py`). In `job_logs` itself, which is what the
admission caps count, the runtime's stale cleanup (`scheduler_service._cleanup_stale_logs`) had marked
every one `failed` within about an hour of creation (*"Stale: never started within 1 hour of
creation"*). That cleanup writes `job_logs` without the sync, so the mirror kept saying `pending`.

So:
- **The caps were never at risk** beyond the last hour's rows. *Why it matters* below overstates it;
  the per-user cap of 2 would not have refused the owner's every job.
- **The bug was real:** the jobs were never submitted, and the sweep did the work. 2.29.1 fixes it:
  0 `job_logs` rows written since the recreate (2026-11-02 04:24Z), 0 nodes pending.
- **The settle dry run found nothing** (examined 0, settled 0, node pending 0, node gone 0), because no
  row was `pending` in `job_logs`. `--yes` was not run.
- The 2,387 rows read `failed` in `job_logs` for work the sweep did. **Ask:** should the settle
  command take those too? (`RUNTIME_2_29_1_UPGRADE.md` §4.) **Answered in 2.29.2: no.** "Never
  started" is true of them and they hold no slot, so they stay as they are (`RUNTIME_2_29_2_UPGRADE.md` §2).
- The mirror's drift is ours: `JOB-LOG-MIRROR-STALE-1` in `TECH_DEBT.md`. The 2,387 mirror rows were
  copied from `job_logs` on 2026-11-02 (owner's OK).

### What we see

`automation_logs` on 2026-11-01: **2,387 rows `pending`, every one `memory.generate_embedding`**, none
ever started (`started_at` NULL, `attempt_count` 0). Meanwhile all 3,548 `memory_nodes` are
`embedding_status = complete`, 0 pending. The `success` rows come in bursts (861 on 10-01, 22 on
10-15) and none since 10-15 05:45Z. By user: the owner 1,696, no user 560, three others 131.

### Why

`AINDY/memory/embedding_jobs.py::enqueue_embedding` calls `dispatch_job(..., execute_inline_in_test_mode=False)`.
In `_submit_async_job_inner` (`platform_layer/async_job_service.py`), once the JobLog row is written
`pending`:

```python
if inline_enabled:            # test env, or no running scheduler ("runner disabled")
    ...                       # runs inline, forces the row to success
    return log_id
if not execute_inline_in_test_mode:
    return log_id             # ← queued path: returns before the semaphore and the executor
```

So with the scheduler running (every normal request), the job is recorded and never submitted.
Only submissions that land before the scheduler starts take the inline path and finish, which is
where the bursts come from. The node is embedded anyway, within a minute, by
`process_pending_memory_embeddings` → `process_pending_embeddings`, which calls
`process_embedding_job` directly and never touches the log row. `embedding_jobs.py` is the only
caller passing `False`.

### Why it matters

- **(Wrong; see *Correction*.) The admission caps count it.** `_active_job_statuses()` is `("pending", "running", "deferred")`.
  Both caps are unset here (0), so nothing is refused today. The runtime's own boot warning says
  *"Set AINDY_ASYNC_MAX_CONCURRENT_PER_USER=2 to enforce fairness"*; doing that would refuse every
  async job for the owner (1,696 "active") with a 429, and `AINDY_ASYNC_MAX_CONCURRENT_GLOBAL` would
  trip at any value under 2,387.
- **The log lies.** `/apps/automation/logs` shows thousands of jobs waiting that will never run, and
  each new memory adds one.
- A new node waits up to a minute for its embedding, not the seconds the job was meant to take. Minor.

### Ask

1. Submit the job in the queued path: the `if not execute_inline_in_test_mode: return log_id` guard
   looks meant for the test/inline branch only. Or, if the sweep is meant to own embedding, stop
   writing a JobLog for it at all.
2. Have the sweep close the node's open `memory.generate_embedding` row (`success`, with `completed_at`)
   when it embeds the node, so existing rows settle and none can strand again.
3. A one-time migration or boot step that marks the stranded rows: `pending` with no `started_at`,
   whose node is `complete`, set to `success` (or a distinct `superseded`).

### What we do meanwhile

Nothing in the app depends on these rows. We leave both admission caps unset until this ships, and
we do not edit the rows by hand: they are the evidence.

## FR-55 — a guest Nodus wait can only end on an event or in failure: no timed resume, a resume restarts the script without its state, and the 30-minute deadline cannot be set per workflow ✅ SHIPPED in 2.39.0 (#986 `prior_state`, DEC-135; #987 `await_event_for`, DEC-136; (c) answered by (a)); adopted 2026-11-22; **closed 2026-11-25** on the ported loop's first real run (2026-11-23 07:30Z: 5 parks, 5 timed resumes, every wake inside the window, no fallback; `RUNTIME_2_41_0_UPGRADE.md` §2) — filed 2026-10-22, P3

**apps-monolith ref:** found 2026-10-22 while scoping the next `.nd` port. Owner, the same day:
**A.I.N.D.Y.'s own workflows are written in Nodus** (#486, our `CLAUDE.md`). Two ports have shipped,
`reasoning_apply_v1.nd` and `infinity_recalc_v1.nd` (#487). Both are one-shot. The next candidate,
the Resolution Check, cannot be ported usefully, for the three reasons below. Read on runtime 2.28.1
and on `main` at `1060085`.

The Resolution Check asks the AI search engines about 54 questions, 6 a minute, from a 1-minute
APScheduler tick (`masterplan_resolution_tick`), with its progress in `resolution_answers` rows. As a
workflow it would be "ask 6, sleep a minute, repeat", which a guest script cannot express:

### (a) A wait cannot resume on a deadline

`await_event(event_type, schema)` (`nodus_worker.py`, DEC-017) parks the run on an event, which is
durable and survives a restart (FR-31). But the only way out besides the event is the deadline, and
the deadline **fails** the run: `recovery_jobs.py` sets `status=failed`, `error_message="WAIT_TIMEOUT"`.
nodus-lang's own runner already has the semantics we want, `on_timeout: "resume"` ("the deadline
becomes a schedule", `workflow_state.WAIT_TIMEOUT_POLICIES`), but nothing passes it through to the
guest. **Ask:** a guest wait that resumes at its deadline, e.g. `await_event(type, schema, {"deadline_ms": …,
"on_timeout": "resume"})` or a `sleep_until(ts)` built on it. The run would then resume with a
timeout marker in `nodus_received_events`.

### (b) A resume re-runs the script from the top, without what it saved

`nodus_adapter.py` (WAIT path) seeds only `nodus_received_events` back into the re-run. `set_state`
from before the park rides along on the run as `nodus_output_state`, but it is "NOT seeded back into
the re-run's namespace", and the comment leaves that to WAIT-TYPED-CONTRACT-1. So a looping
workflow must rebuild its progress from the app's own tables on every wake, which is exactly the
state machine a workflow port is meant to remove. **Ask:** let a resumed guest read its prior
`set_state` (`get_state(key)` returning the parked value is enough), or take the decision
WAIT-TYPED-CONTRACT-1 leaves open in that direction.

### (c) The 30-minute deadline is fixed for every guest script

Every guest wait gets `FLOW_WAIT_TIMEOUT_MINUTES` (30) because `run_nodus_workflow` runs under the
runtime-owned `nodus_execute` flow, and `NODUS_SCRIPT_FLOW` declares no `wait_timeout_minutes`
(`_get_flow_wait_timeout`). An app cannot give one workflow a longer wait without raising it for all.
**Ask:** a per-workflow wait timeout, e.g. on `register_nodus_workflow(..., wait_timeout_minutes=…)`,
or a per-wait deadline as in (a), which would make this one moot.

### What we do meanwhile

The Resolution Check stays in Python. New `.nd` workflows are one-shot, triggered by
`register_scheduled_job` (our `CLAUDE.md`, *New workflows are written in Nodus*). With (a) and (b),
a check becomes one workflow that sleeps between batches, and its tick job and state machine go
away. The release-handoff watcher has the same shape.

## FR-54 — `certifi==2026.7.22` is an exact pin, and that bundle trusts `emSign ECC Root CA - G3`, whose intermediates' private keys are compromised; the fix is 2026.10.19 ✅ SHIPPED in 2.28.1 (#846, DEC-102) — `certifi>=2026.10.19`, a range, so the next bundle needs no runtime release; filed and shipped 2026-10-22, our ignore removed at the adoption (`RUNTIME_2_28_1_UPGRADE.md`)

**apps-monolith ref:** found 2026-10-22 on #481 (a resolution-check change): `Python Dependency Audit`
went red on the resolved tree with nothing of ours involved, the FR-51 shape again. Pinned in runtime
2.28.0's `pyproject.toml` and still on runtime `main` (`c2647ed`, 2026-10-19).

```
certifi 2026.7.22  PYSEC-2026-4320  2026.10.19  eight eMudhra intermediates chaining to emSign ECC Root CA - G3
                                                 have compromised keys and are revoked; anyone holding one can issue
                                                 valid-looking certificates for any hostname
```

### Why we cannot fix this on our side

`certifi` is not ours; it arrives through `aindy-runtime`'s exact pin, so a constraint to 2026.10.19
makes pip refuse the install.

### Our exposure, assessed: why we ignore it in the meantime

This one is real, not theoretical: every outbound HTTPS call made through `requests` or `httpx` trusts
that bundle, which includes OpenAI, DeepSeek, Anthropic, Perplexity and GitHub (the release handoff
watcher). Exploiting it needs **both** a compromised eMudhra intermediate key **and** an on-path
position between the api and those hosts. The api runs on the owner's desk, localhost-only, so the
path is the owner's own network. That bounds it; it does not remove it, which is why the ask is
urgent rather than routine.

### Ask

**Bump `certifi` to `>=2026.10.19`** in the next release (or relax the pin to a range: a CA bundle is
the one dependency whose newest release is, by construction, the safest). The advisory also says to
rebuild images that vendor certifi, so the adoption comes with a rebuild.

Our ignore lives in `.github/workflows/security-audit.yml`, with its removal condition: it comes off at
the adoption that brings certifi 2026.10.19 or later.

## FR-53 — `aindy-runtime mcp-server` never loads the app's plugins, and an exposed syscall that reads `user_id` from its payload serves whoever the outside AI names ✅ SHIPPED in 2.28.0 (#831, #832; DEC-099/100/101) — `mcp-server` loads plugins; a payload `user_id` naming another user is refused on MCP, Nodus `sys()` and `/platform/syscall`; in-process mismatches are counted (`aindy_payload_identity_mismatch_total`), not refused. Adopted 2026-10-15 (`RUNTIME_2_28_0_UPGRADE.md`)

**apps-monolith ref:** found 2026-10-14 connecting Claude Code to A.I.N.D.Y. over MCP (owner: other
AIs are access to the Infinity Algorithm's state). Worked around app-side in `scripts/mcp_server.py`.

### (a) The app's syscalls are never registered in the MCP server's process

`_run_mcp_server` (`runtime_only.py`) builds the registry from `SYSCALL_REGISTRY` without calling
`load_plugins()`, so the process holds the runtime's 23 syscalls and none of the app's 79. An app
syscall named in `AINDY_MCP_SERVER_TOOLS` is logged `allowlisted syscall … is not registered;
skipping`. Nothing an app owns can be served. **Ask:** load the selected plugin manifest before
`build_registry` (the worker's `main()` already does), with stdout redirected while plugins load,
since stdio is the MCP channel.

### (b) The dispatcher never checks a payload `user_id` against the caller

`dispatch_syscall` requires the caller to have an identity (Step 2b) but does not compare it with a
`user_id` key in the payload. Handlers written for in-process callers read the payload's (ours:
`sys.v1.masterplan.get_objective_attainment`, `get_active`, others). Over MCP the payload is written by
the outside AI, so allowlisting such a syscall lets it read any user it names. With multi-tenant SSE
that is cross-tenant. **Ask:** in the MCP handler (`_make_handler`), or in the dispatcher for calls
with no trusted caller, overwrite or refuse a payload `user_id` that differs from the resolved
identity. Until then we expose only syscalls that read `ctx.user_id`
(`test_mcp_read_access.py` checks the source).

### (c) Smaller, for the record

- The MCP server grants a syscall exactly the capability its name names (`sys.v1.work.context` →
  `work.context`). A syscall registered under a broader capability (`masterplan.read`) is refused:
  `requires capability 'masterplan.read'; caller has ['work.context']`. That may be intended. If so,
  `register_syscall`'s docstring should say so.
- Tools are exposed as `nodus_<domain>_<action>`, which reads as Nodus's surface rather than A.I.N.D.Y.'s.
  Naming this would help an outside AI choose between servers.

## FR-52 — DEBT-COMPAT-1's consumer check runs on every `load_plugins()` call, and the registry calls that on every request: ~3 s added to each one ✅ SHIPPED in 2.27.0 (#814) — the check runs once per plugin module set; measured live 2026-10-10: `GET /apps/scores/me` p50 715 ms (5,081 on 2.26.0, 820 with the check stubbed)

**apps-monolith ref:** found 2026-10-07 at soak row 2's readout, whose latency check failed.
`RUNTIME_2_25_0_UPGRADE.md` §7 has the full measurement.

### Symptom

Every request roughly 3 s slower since 2.25.0. `GET /apps/scores/me`: p50 866 ms on 09-30 (2.24.0),
p50 4.1–4.9 s every day since the api went live on 2.25.0 (10-02), all routes alike.

### Cause

`load_plugins()` (`platform_layer/registry.py`) ends, unconditionally, in

```python
check_consumer_requirements(entry["module_name"] for entry in plugin_entries)
```

including when every plugin is already in `_loaded_plugins` and `loaded` is empty. The registry's
getters call `load_plugins()` lazily (`get_memory_policy` at `registry.py:916`, hence
`get_memory_significance_rule`; `get_response_adapter`), so a request runs it many times, and each
time `check_consumer_requirements` calls `importlib.metadata.packages_distributions()`, which reads every
installed distribution's file list from disk.

One request, profiled with yappi (wall clock, all threads): `load_plugins` **16** calls,
`check_consumer_requirements` **9.7 s** summed across the request thread and the memory-ingest
workers, **208,026** `pathlib` parses, 832 `make_files`.

| Same host, same data, warm | p50 |
|---|---|
| fresh process, 2.25.0 as shipped | 3,780 ms |
| fresh process, `check_consumer_requirements` replaced by a no-op | **820 ms** |

Still present on `main` at 2.26.0 (`153e383`).

### Ask

1. **Run the check once per process**: when `load_plugins()` actually loads something, or behind a
   module-level "already checked" flag. Its result (`_consumer_checks`) does not change while the
   process lives.
2. Optionally, cache `packages_distributions()`; it is the expensive half.
3. A regression test that counts `packages_distributions` calls across a warm request.

The check itself is worth keeping: it found our stale `egg-info` shadow (2.25.0 adoption, §2).

## FR-51 — `pymongo==4.18.1` and `python-jose==3.5.0` are exact pins carrying four new advisories; pymongo's fix is 4.18.2, python-jose has none ✅ SHIPPED in 2.27.0 (#810, #814) — python-jose replaced by PyJWT 2.15.1 (ecdsa, rsa, pyasn1 leave with it), pymongo 4.18.2; our four ignores and the ecdsa one removed

**apps-monolith ref:** found 2026-10-06 on #446 (a compose-only change): `Python Dependency Audit`
went red on the resolved tree with nothing of ours involved — the FR-24 shape again. Still true
of **2.26.0** (`pyproject.toml` on runtime `main`, `153e383`): both pins unchanged.

```
pymongo     4.18.1  GHSA-qx36-8mw2-4r3x  4.18.2   (CVE-2026-96747, medium) forced Unix-socket connection via a .sock KMS endpoint in CSFLE
pymongo     4.18.1  GHSA-v4x9-3549-crwv  4.18.2   (CVE-2026-96749, high)   heap OOB write via signed size overflow in BSON encoding
pymongo     4.18.1  GHSA-vp6j-j7w5-5xjj  4.18.2   (CVE-2026-96748, high)   host injection in connection-string parsing via percent-encoded delimiters
python-jose 3.5.0   GHSA-3qf3-8w2g-rqmx  (none)   (CVE-2026-85394, critical) algorithm-confusion guard bypassed by DER-encoded public keys
```

### Why we cannot fix this on our side

Neither package is ours; both arrive through `aindy-runtime`'s exact pins (`pymongo==4.18.1`,
`python-jose==3.5.0`), so a constraint to 4.18.2 makes pip refuse the install.

### Our exposure, assessed — why we ignore them in the meantime

- **python-jose (no fix exists).** The bypass needs a verifier that hands an *asymmetric public key*
  to an HMAC algorithm. The runtime never does: every verifying `jwt.decode` in
  `services/auth_service.py` passes `algorithms=["HS256"]` with a symmetric secret (the active
  `SECRET_KEY`, or a key derived from it per domain). The two other decodes
  (`exception_handlers.py`, `platform_layer/rate_limiter.py`) run with `verify_signature: False`
  to read `sub` for rate-limit keying and error context, and authorise nothing. Stops being safe
  if any verifier adopts RS*/ES*/EdDSA.
- **pymongo (fix exists, out of our reach).** No client-side field-level encryption or KMS is
  configured anywhere (runtime or apps), so the first does not apply. The connection string is
  `MONGO_URL`, operator-set, never user input, which bounds the third. The second is in the BSON
  encoder and is the one that actually wants the bump.

### Ask

1. **Bump `pymongo` to 4.18.2** in the next release (or relax to `>=4.18.2,<5`).
2. **Decide python-jose's future.** 3.5.0 is the latest release and the fix is unreleased; the
   runtime's JWT use is HS256-only, which `PyJWT` covers. Either a migration, or a recorded
   exemption on your side with the same condition as ours.

Our ignores live in `.github/workflows/security-audit.yml`, each with its removal condition; the
pymongo three come off at the adoption that brings 4.18.2.

## FR-50 — `POST /memory/recall` fails for a query-only recall: it passes `tags=None` and `node_type=None` into `sys.v1.memory.read`, whose input schema rejects both ✅ SHIPPED in 2.25.0 (#783) — and wider than filed: three calls answered 400 since 2026-08-16 (query-only recall, tags-only recall, a node without node_type)

> **The route's own guard allows a query alone** (`if not body.query and not body.tags: 400`), then
> dispatches `{"query", "tags": body.tags, "limit", "node_type": body.node_type}`
> (`routes/memory_router.py`, `recall_memories`). With either field omitted the dispatcher refuses:
>
> ```
> {"detail": {"error": "memory_syscall_failed", "message": "Input validation failed for
>  'sys.v1.memory.read': Field 'tags': expected type 'list', got 'NoneType'; Field 'node_type':
>  expected type 'string', got 'NoneType'"}}
> ```

Found 2026-09-30 testing Work model phase B: the owner's published writing, now in memory, was
recalled correctly once both fields were sent (`"tags": [], "node_type": "insight"`), so the defect is
the route's, not recall's. The agent's `memory.recall` tool is unaffected: it dispatches the syscall
with only the keys it has. The same handler's sibling already does the safe thing (`"tags": body.tags
or []`, line ~302).

**Ask:** drop `None` values before dispatch (or `tags or []`, and omit `node_type` when absent), and a
route test for a query-only recall.

## FR-49 — a failed memory recall on the request pipeline is dropped at DEBUG and never persisted, so the soak register's row 1 cannot see the recalls it is about ✅ SHIPPED in 2.25.0 (#782, DEC-083) — `aindy_memory_recall_failures_total{site, stage}`; our six recall sites pass `site=`. Correction in our favour: a failure inside the pipeline's recall was always logged at WARNING

> **Every successful authenticated pipeline request recalls memory**
> (`execution_pipeline/pipeline.py` → `_safe_recall_memory_count`, `signals.py:221`), which makes it
> by far the busiest caller of the path `AINDY_MEMORY_RECALL_OWN_SESSION` changes. When that recall
> raises, `_record_side_effect(ctx, "memory.recall", status="failed")` writes into
> `ctx.metadata["side_effects"]` and the exception is logged at **DEBUG**
> (`execution.memory_recall_skipped`). The side effects are not in the persisted event: across
> 1,614 `execution.completed` rows on our stack, **0** carry a `side_effects` key. So a failing
> recall there is invisible to the log at INFO, to `/metrics` and to the event table.

### Why it matters now

Soak register row 1's absence signal is *"no `[MemoryOrchestrator] recall failed` in the api log"*.
That line comes from the orchestrator's own path, not this one. The pipeline's recall, the one that
runs on every request, has no failure witness at all, so *"we saw no failures"* is true and says
little about most of the recalls the flag touched.

### Asks

1. A counter, `aindy_memory_recall_failures_total{site}` (`site="pipeline"` here, and the other
   `get_context` callers as they adopt it), so the absence signal is a number that survives a
   container recreate's lost log.
2. The pipeline's recall failure at **WARNING**, rate-limited if it is noisy.
3. Optionally, the `side_effects` map in the persisted `execution.completed` payload (it is already
   assembled per request).

### Soak register row 1 — evidence from our stack

`AINDY_MEMORY_RECALL_OWN_SESSION=true` from 2026-09-23T20:30Z to the 2026-09-30 readout
(`RUNTIME_2_24_0_UPGRADE.md` §8), runtime 2.22.0 → 2.24.0:

| | |
|---|---|
| Recalls through the flagged path | **1,332** authenticated requests completed (each runs the pipeline recall), plus **7** agent `memory.recall` steps, all successful. Agent planning and Nodus execution recall too; not counted |
| `idle in transaction` | 0, at baseline and at readout |
| `aindy_db_pool_exhaustion_events_total` | 0 |
| `aindy_db_pool_checkedout` | 0–5, returning to 0 (scheduler ticks) |
| `[MemoryOrchestrator] recall failed` | 0 where read; the api was recreated ~6 times, so the log covers the 09-25 read and 09-30 only |
| The behaviour change (uncommitted writes invisible to recall) | audited in our nine recall sites: none depends on it (`tests/unit/test_recall_own_session_safe.py`) |

**What it does not show:** `idle in transaction` was sampled at rest, not during a recall-heavy
run, and the 1,332 pipeline recalls have no failure witness (this FR). Our verdict: **no failure
seen in 7 days and 1,339 recalls, with no dependency on the changed behaviour.** Evidence for the
flip, not proof. The flag stays on here.

## FR-48 — the planner is told each tool's arguments but never its result, so a `$from_step` path is a guess; the first FR-46 evidence run guessed wrong ✅ SHIPPED in 2.25.0 (#769, DEC-077..079) — `result_schema` on every referenceable tool of ours (`apps/_shared/tool_results.py`); run `615b67ea`'s path is now refused at plan time

> **The catalog line is `- name: description (risk=…) args={…}`, from `args_schema` (FR-33).
> Nothing describes what a tool returns.** FR-46's reference form is
> `{"$from_step": N, "path": "a.b"}`, and the path is into step N's RESULT, so the planner has to
> know a result shape it has never been shown. `validate_plan_references` checks that a path is
> well-formed, not that it exists, so a wrong path passes planning and fails at run time, after the
> steps before it have already run.

### What we hit

The FR-46 evidence run (`APP_HANDOFF_v2.24.0` §8 ask 1), run
`615b67ea-fe43-4e8f-a344-97a58ed06cd0`, `AINDY_PLAN_STEP_REFERENCES=1`, the owner's original goal.
The planner **did** use a reference, so the feature reached it:

```
0 research.query  {"query": "2026 SEO, AI search (LLM/GEO) optimization, …"}
1 search.query    {"query": "…", "search_type": "seo_analysis"}
2 memory.write    {"content": {"$from_step": 0, "path": "results"}, …}
```

But `research.query` returns `{"raw_result": …}`; `results` is `search.query`'s key. Step 2 failed
`step reference could not be resolved: args.content: step 0's result has no 'results'`, which is
DEC-075 working as designed: no placeholder was written and the tool was never called with the
literal. The research had already run and been paid for, and three `task.create` steps behind it
never ran.

**Ours, same day (#415):** every tool description now states its return shape (`Returns
{raw_result}: … reference it with path "raw_result"`), and a test checks the stated keys against
what each tool that shapes its own result actually returns. That is prose in the one channel we
have. The runtime can do better.

### Ask

1. **`register_tool(..., result_schema={...})`**, in the same dialect as `args_schema`, rendered in
   the catalog next to `args={…}` (e.g. `returns={raw_result: string}`).
2. **Check reference paths against it at plan time.** `validate_plan_references` already refuses a
   malformed path. With a result schema it can refuse a path to a key the referenced tool does not
   return, before step 0 runs, so a bad plan is re-planned instead of half-executed.
3. Until a tool declares one, keep today's behaviour (no check), so adopting it is incremental.

### Not asking for

Validating the result at run time against the schema. The point is the planner's knowledge and a
plan-time refusal, not a second enforcement layer.

---

## FR-47 — `@aindy/ui-kit` aborts every request at 30 s with no per-call override; agent planning takes longer, so the console reports a failure for a run that is created seconds later ✅ SHIPPED in ui-kit 2.1.1 (per-call `timeoutMs`) — adopted 2026-09-26: run creation asks for 90 s, the #410 poll is gone

> **`request()` in the kit (`dist/index.js`, the `ie` function) starts
> `setTimeout(() => controller.abort(), 3e4)` on every call and maps the `AbortError` to
> `ApiError(408, "Request timed out after 30 seconds.")`.** The options object is spread into
> `fetch`; nothing in it changes the 30 s. A caller's own `signal` can only abort *sooner*.

### What we hit

Creating an agent run is one synchronous request that includes planning (a Claude call). On
2026-09-26 the owner's goals took **36 s** (run `214ac631`: request started 05:03:33, plan created
05:04:07, response 05:04:09). The browser gave up at 30 s and the Agent console showed the 408 as a
failure. The server finished and created the run anyway, and the owner, reasonably, submitted
again. **That happened twice in one morning**: duplicate runs `6d3fbd85` and `7adfdb84`, each
rejected by hand. Multi-step plans routinely take 30–40 s, so this is the normal case, not a tail.

### Ours, until then (#410)

`createAgentRun` treats a 408 as "still planning": it tells the user so, then polls the run list
until a run with that goal appears (newer than the click; `created_at` is written when planning
finishes), for up to 90 s. That recovers the run and prevents the duplicate, but it is a workaround
for a timeout the caller knows is wrong.

### Ask

1. **A per-call timeout**, e.g. `request(path, { timeoutMs: 90000 })`, defaulting to today's
   30 s, with `0` meaning "no kit timeout; the caller's `signal` governs".
2. **Keep the 408 mapping, but only for the kit's own timeout.** Today a caller-supplied `signal`
   that aborts also comes back as "timed out after 30 seconds", which is untrue for that case.

### Not asking for

A longer global default. 30 s is right for almost every call; the one that needs more knows it.

---

## FR-46 — a plan's steps cannot use each other's results: every step's `args` are fixed at planning time, so "research X, then use it to…" runs the second half blind ✅ SHIPPED in 2.24.0 (#764), default OFF — evidence run PASSED 2026-09-26 (run `19dcf508`: `memory.write` stored step 0's `raw_result` byte for byte); the first attempt found FR-48

> **A plan step is `{"tool", "args", "risk_level", "description"}`, and `args` is a literal.**
> On `nodus_vm` the compiler bakes it into the workflow's input payload as written
> (`runtime/agent_plan_compiler.py::compile_agent_segment`, `input_payload[args_key] = args`); on
> `agent_flow` the node reads `step.get("args", {})` (`runtime/nodus_adapter.py:326`). Each step's
> RESULT is kept (`__step_N_result`, `agent_steps.result`), but nothing substitutes it into a
> later step's arguments, the plan format has no syntax that could ask for it, and the planner is
> never told either way. The planner writes every argument before any step has run.

### What we hit

The first real goal the owner gave the agent (2026-09-25, run `02e9e214-0b16-4f5d-967f-e077425a5e06`,
Claude planner, `nodus_vm`, approved, `completed 6/6`):

> *Research SEO, AI Search and Marketing Strategies. Then use the research to create a strategy to
> market aindy-runtime and the A.I.N.D.Y. app*

| step | tool | what happened |
|---|---|---|
| 0 | `research.query` | **real research came back**: Infrasity on AEO for developer tools, Voctos on SEO / GEO / AEO, concrete practices (JSON-LD, answer-first copy, quotable statistics) |
| 1 | `search.query` (`seo_analysis`) | ran |
| 2 | `memory.write` | stored **the sentence the planner wrote before step 0 ran**: *"Marketing research synthesis …: consolidated findings on SEO, AI-search/answer-engine optimization, and B2B SaaS/dev-tool marketing strategies to inform the go-to-market strategy."* No finding in it |
| 3–5 | `task.create` ×3 | *Define positioning & messaging…*, *Build SEO & AI-search (AEO/GEO) content plan…*, *Draft go-to-market channel & campaign strategy…*: the planner's priors, written before the research existed |

Every step succeeded and the run is `completed`, so nothing records a failure. "Then use the
research" is the most natural shape of goal a person gives an agent, and on this runtime its
second half is always planned blind. The success status is what makes it the quiet kind of failure.

### Ask

1. **A reference syntax in `args`** that the executing backend resolves from an earlier step's
   result before dispatch, e.g. `{"$from_step": 0, "path": "raw_result"}` as an argument value.
   Resolve it in the one place both backends pass through before `execute_tool`, so `nodus_vm`
   and `agent_flow` agree. Validate the reference at plan time (the step exists and is earlier,
   the path is well-formed) and resolve it at run time, with a failed resolution failing the step
   and not passing the literal on.
2. **Say so in the planner's contract.** The runtime renders the tool catalog and owns the plan
   format; the planner needs one line saying a step may take an earlier step's output, with the
   syntax. Without it no model will use the feature. (The base system prompt is ours,
   `PLANNER_SYSTEM_PROMPT`; we will add the line on our side once the syntax exists.)
3. **Settle how `args_schema` (FR-33) treats a reference**: validate the resolved value, not
   the placeholder. Otherwise `AINDY_TOOL_ARGS_VALIDATION=enforce` would refuse every step that uses one.
4. **Size.** A research result is 2 KB here and cut mid-word (*"…The goal is no"*). Whether that
   cut is the tool's or the runtime's, a reference that carries a truncated result carries the
   truncation. Please say where the limit is and whether a reference sees the full result.

### Two more runs, 2026-09-26 — the cost compounds

- **`214ac631`** (*"Recall what I've recorded about marketing aindy-runtime, then research what's
  missing"*): the recall's top hit (similarity 0.93) was the **placeholder written by `02e9e214`**,
  and the run wrote a second placeholder over the new research. Memory filled with notes *about*
  research that contained none, and recall ranked them first. Both were deleted at the owner's
  request (`sys.v1.memory.delete`).
- **`abf834d4`** (tasks for the first two weeks, *"attached to the right strategy"*): the planner
  planned a `memory.recall` *"so tasks can be attached to the right strategy_id"*, then gave five
  `task.create` steps `strategy_id: "aindy-runtime-gtm"`, an ID it made up because the recall's
  result could not reach them. It failed on our guard (`strategy_id requires a masterplan_id`), so
  nothing was written. `args_schema` validation passed all three attempts: a made-up ID is a valid
  string.

What we did on our side (#409): the plan's real IDs and today's date go into the planner's prompt,
so this case no longer needs a step reference at all. That covers facts that exist before the
run. It does not cover results a run produces, which is what this FR asks for.

### Until then, ours

The workaround is two runs: research first, then a second goal that quotes the findings, so the
planner has them in hand. We are not working around it in the plan format.

**2026-09-26: the two-run workaround is now the product (#411).** Collaborator shows each step's
result and offers *Continue from this*: the next goal carries a digest of the completed run's
findings, previewable before it is sent and approved as part of that goal. The owner stays the
step between the two halves. That covers "research, then act on it" across runs, with a human in
between. It does not cover a single unattended run, which is still this ask.

**Same day (#412): the planned-placeholder `memory.write` is stopped at both ends.** The planner is told a
step cannot read an earlier result, so it must not plan a "findings" note; and the completion hook
saves each run's ACTUAL findings (the same digest, server-side, one node per run). A third
placeholder had been written by run `95819c6f`; it was deleted and that run's real findings saved
in its place. Recall now ranks them first (0.951).

### Not asking for

The planner re-planning after every step (a different, larger feature), or free-form expressions in
arguments. One reference form, resolved by the runtime, is enough for "use what you just found".

---

## FR-45 — the runtime's own envelope-bodied response adapters never set `X-AINDY-Envelope`, and ui-kit 2.1.0's latch turns that into load-order-dependent unwrapping ✅ SHIPPED in 2.24.0 (#759) — the runtime's envelope adapters stamp themselves; our `stamped()` stays for our own adapter

> **`AINDY/core/response_adapter.py::adapt_response` stamps `X-AINDY-Envelope: v1` on its default
> exit only**, and its comment says why: every other branch "returns something else". But two of
> those branches call the runtime's own `platform_layer/response_adapters.py` functions whose
> body IS an envelope: `raw_canonical_adapter` returns the canonical envelope verbatim,
> `legacy_envelope_adapter` returns `{status, data, events, next_action, trace_id}`, and
> `memory_execute_adapter` / `memory_completion_adapter` wrap the same. None of them stamps.
> **ui-kit 2.1.0** (FR-37) resolves stamped bodies in `request()` and, after seeing one stamped
> response, marks every unstamped body final, so `unwrapEnvelope` stops unwrapping. An
> app that registers any of these adapters therefore gets its envelopes unwrapped before the
> first stamped response and not after it.

### What we hit

Adopting ui-kit 2.1.0 (`RUNTIME_2_22_0_UPGRADE.md` §7.1): 26 of our 78 parameterless `/apps` GETs
returned an envelope without the header (45 route names through `raw_canonical_adapter`, 8
through the legacy one). Tasks, identity and `/apps/dashboard/overview` are stamped, so the bump
as shipped would have blanked analytics, ARM and social on any session that had already opened
one of those pages. We stamp them ourselves now (`apps/_shared/envelope.py`), guarded by a test over
every adapter we register. That fixes our side only: any other app that registers these adapters
has the same bug.

### Ask

1. **Stamp inside the runtime's envelope-bodied adapters** (`raw_canonical_adapter`,
   `legacy_envelope_adapter`, `memory_execute_adapter`, `memory_completion_adapter`'s success
   path). Their bodies meet the header's contract. Or have `adapt_response` stamp any adapter
   response whose body carries `data` at the top level, and say so in the registration docs.
   Leave `raw_json_adapter` unstamped.
2. **ui-kit: export `_resetEnvelopeDetection`.** It is declared in `dist/api/_core.d.ts` but not
   exported from `dist/index.js`, so a consumer's tests cannot reset the latch between cases.
3. **ui-kit: document the latch** next to `unwrapEnvelope`: after the first stamped response it is
   a no-op for everything, which is not what its name says.

### Not asking for

Removing the latch. It is the right behaviour once every envelope is stamped, which is what ask 1 delivers.

---

## FR-44 — the agent resume route records a gate decision and answers `resuming` when no process holds the run's waiter; the run stays `waiting` until the next restart ✅ SHIPPED in 2.24.0 (#760) — verified live 2026-09-26: park in a separate process, resume over HTTP, `waiters_notified: 1`, completed, no restart

> **`agents/runtime_api.py::resume_agent_run_runtime` → `_decide_authority_gate` writes the gated
> step `skipped` and commits, then `publish_event(…, run_id=…)`, and returns
> `authority_gate.run_status: "resuming"` whatever `publish_event` returned.** Agent-run waits
> are registered in memory by the process that parked the run and re-registered only at boot
> (`startup.py` → `core/agent_run_rehydration.rehydrate_waiting_agent_runs`). If the process
> serving the resume is not the one that parked the run and has not booted since, `publish_event`
> reaches 0 waiters: the decision is recorded, the response says `resuming`, and the run stays
> `waiting` until some process restarts.

### What we hit

The FR-38 re-run on `nodus_vm` (`RUNTIME_2_22_0_UPGRADE.md` §4.1, run `bea83301…`): the park
was made in a `docker exec` — the same manufacture that proved `agent_flow`'s cross-process
resume on 09-16 — and the api had booted before it. `POST …/resume {"decision": "skip"}` → 200,
`waiters_notified: 0`, step 0 `skipped`, run `waiting` for 3 minutes. After an api restart,
the same request → `waiters_notified: 1` → `completed` in 11 s. So the gate and the rehydrated
re-drive both work; only the on-demand half is missing.

Where it matters beyond a manufacture: any deployment where the process that executes an agent
run is not the one serving HTTP (a second api instance, a worker process, an operator script), and
any park that happened after the serving process booted in such a topology.

### Ask

1. **Rehydrate on demand before publishing** — `rehydrate_waiting_agent_runs(db, run_ids=[run_id])`
   already takes a scope and already guards on `scheduler.waiting_for(run_id)`; calling it in the
   resume path when there is no live registration is the agent-run analog of what the flow resume
   route has done since FR-31.
2. **Do not report `resuming` for 0 waiters.** If nothing was woken, say so in `run_status`
   (and, for the gate, ideally apply the decision only once a waiter exists, or re-drive directly)
   — a 200 that says `resuming` while the run cannot move is the quiet failure again.

### Not asking for

A change to where waits live. Boot rehydration is right; this is only the gap between boots.

---

## FR-43 — `bootstrap-schema` compares column types with the length stripped, so 2.22.0's widening was invisible: it reported "no table changes", exited 0 and stamped `0020` over a `varchar(32)` ✅ SHIPPED in 2.24.0 (#761) — widenings are compared (exit 3, `--reconcile` widens); our already-widened stack exits 0

> **`AINDY/db/schema_contract.py::_normalize_type_name` compiles the type and keeps
> `compiled.lower().split("(", 1)[0]`** — `VARCHAR(32)` and `VARCHAR(128)` both normalise to
> `varchar`. So the drift check saw FR-41's widening as `compatible`, `ensure_runtime_schema`
> changed nothing, and `_bootstrap_schema` went on to `stamp_runtime_alembic_head` — **the
> revision that should have widened the column is now recorded as applied.** A later
> `alembic upgrade head` on the runtime tree would skip it.

### What we hit

The 2.22.0 handoff §1: *"with it off (your default): `bootstrap-schema` exits **3** and the
entrypoint stops."* On our compose stack, first boot of the 2.22.0 image, `AINDY_BOOTSTRAP_RECONCILE`
off:

```
[entrypoint] runtime schema: aindy-runtime bootstrap-schema
ok: runtime-owned tables already present (no table changes).
ok: stamped alembic_version_runtime to revision 0020.
```

```
SELECT character_maximum_length FROM information_schema.columns
 WHERE table_name='system_events' AND column_name='source';   -- 32
SELECT version_num FROM alembic_version_runtime;              -- 0020
```

The api booted healthy on a schema its own contract says is `2026-09-20`, one column narrower than
the model. The handoff's verification step 2 (`exit 0 and "stamped 0020"`) **passes on the
unwidened stack** — only the `information_schema` query beside it tells the truth, and it is the
line an operator is most likely to skip.

Two layers, both runtime:

1. **The diff is blind to length** (above). Any future `String(n)` → `String(m)` — or a
   `Numeric` precision change — will do the same.
2. **Even detected, it would not have been exit 3.** A `column_type_mismatch` is classed
   `REMEDIATION_OFFLINE_MIGRATION` (exit 4), and `_SAFE_RECONCILE_CODES` is `missing_table` /
   `missing_column` only, so `--reconcile` has no widening in it either. The handoff promised a
   path that does not exist for this change shape.

Remedied on our stack out-of-band with 0020's own DDL
(`ALTER TABLE system_events ALTER COLUMN source TYPE VARCHAR(128)`, metadata-only in PostgreSQL);
`bootstrap-schema` re-run: exit 0, column 128. No row lost — at 32 no longer row could exist.

### Ask

1. **Compare length / precision / scale** for the types that carry them. A pure widening
   (`varchar(n)` → `varchar(m)`, `m > n`) is additive and metadata-only in PostgreSQL — it
   belongs in `_SAFE_RECONCILE_CODES` as its own code (`column_widen`), exit 3, applied by
   `--reconcile`. A narrowing stays exit 4.
2. **Never stamp a head the schema does not match.** `bootstrap-schema` stamping on a
   create_all-built DB is the right baseline move once; stamping *over* a revision whose DDL was
   never run is how a migration gets lost. Either run the pending revisions' DDL before stamping,
   or refuse to stamp past a revision that is not reflected in the report.
3. A test in the release gate that builds the previous head, upgrades the image, and asserts the
   column — the handoff's verification should fail on the stack this happened to, and today it
   passes.

### Not asking for

Automatic narrowing, or `AINDY_BOOTSTRAP_RECONCILE` changing meaning. Ours stays off; a schema
change stays a decision — which is exactly why it has to be *visible* as one.

---

## FR-41 — `system_events.source` is `String(32)`; a route name longer than that fails its *required* `execution.started` on every request, at WARNING, and the request proceeds unrecorded ✅ SHIPPED in 2.22.0 (#730, Alembic 0020) — but 0020 did not apply on a create_all-built stack: FR-43

> **`AINDY/db/models/system_event.py:19` — `source = Column(String(32), …)`. The pipeline writes
> every request's `execution.started` / `completed` / `failed` with `source = metadata["source"]
> or route_name`. A route name of 33+ characters raises `StringDataRightTruncation` inside
> `emit_system_event`, which rolls the request session back, logs `[SystemEvent] Failed to emit …`
> and raises `SystemEventEmissionError`; `_safe_emit_event` catches it, records the side effect as
> `failed`, logs `execution.event_emit_skipped`, and the request continues.** The route answers
> normally. It just never has an execution record — and the only signal is a per-request WARNING.

### What we hit

Eight of our 230 route names were over 32 (longest `masterplan.strategy.conclusion.propose`, 38).
Found on 2.21.0 while the owner used the MasterPlan page — the page polls that route, so the log
filled with the pair above — but the width predates every release we have adopted; those eight
routes had simply never been recorded, some since 2026-09-10. Renamed on our side
(`ROUTE-NAME-EVENT-SOURCE-1`) with a test that reads the width off your model, so this is not
blocking us. Filed because the failure shape is the runtime's, and it is the quiet kind.

### Ask

1. **Widen `source`** — 128 matches `trace_id`; dotted route names are the natural key here and
   the metrics label already carries them at full length.
2. **Fail once, not per request:** a `source` that cannot fit the column is a registration-time
   fact (`route_name` is a literal at every call site). Validate it where routes are registered
   or on the first emit per name — an ERROR naming the route — rather than a WARNING per request
   with the request proceeding unrecorded. `required=True` should mean the event is required.
3. While the width stands, document it at `execute_with_pipeline` (the `route_name` parameter) so
   an app learns it from the docstring, not from the log.

### Not asking for

Truncation. A silently shortened source would collide across routes and hide the problem better
than it is hidden now.

---

## FR-40 — on `nodus_vm`, FR-33's `warn` mode has no witness: the counter is incremented and the WARNING logged in the worker, and neither reaches the api ✅ SHIPPED in 2.22.0 (#731, DEC-067) — verified live 2026-09-23: `outcome="valid"` samples for both steps of a `nodus_vm` run on the api's `/metrics`

> **`tool_registry.execute_tool` counts `aindy_tool_args_validation_total{outcome, mode}` and,
> under `warn`, logs `[AgentTool] … args do not match its declared schema` — in whichever process
> runs `execute_tool`. On `nodus_vm` that is the warm-pool worker: its registry is not the api's
> (`/metrics` never serves the sample — FR-35's shape, one series over), and
> `nodus_worker_pool.py:152` opens it with `stderr=subprocess.DEVNULL` while stdout is the frame
> channel, so the WARNING goes nowhere.** The 2.20.0 handoff's recipe — *leave it at `warn`, watch
> `outcome="invalid"` read zero, then `enforce`* — cannot be followed on the backend this app runs.

### What we hit

Rebuild `9b25956261bf` with `args_schema` declared on all 15 tools (#389). One run,
`memory.recall → memory.write`, args matching both schemas, `completed 2/2`. `/metrics`:
**no `aindy_tool_args_validation_total` sample at all**, not even `outcome="valid"` — the
`elif tool_args_schema(tool_name)` branch ran, in the worker. Nothing in the api log either.
There is no observable difference on this backend between "every step validated clean" and
"validation never ran".

### Ask

Ride the validation outcome back on the worker reply the way #712 rides `llm_usage` — a small
per-tool tally `{tool: {valid: n, invalid: n, errors: [...]}}` — and record it in the api process
(counter + the `warn` WARNING re-emitted there). Then the recipe holds on both backends.

### Not asking for

Worker stderr piped into the api log; the frame channel is the right design and `llm_usage` is
the precedent for what crosses it.

### What we will do meanwhile

The planner now reads each tool's `args={…}` and got every key right on the first plan after the
change, `validate_payload` rejects only missing `required` keys and wrong types on declared ones
(extra keys pass), and the one type it would get wrong (`number` vs an int) is left untyped. So
the downside of `enforce` here is a failed step with `failure_class: invalid` and a readable
reason — which is *more* evidence than `warn` gives on this backend, not less. Flipping is the
owner's call; recorded in `RUNTIME_2_20_0_UPGRADE.md` §7.3.

---

## FR-39 — the planner-context and tools-for-run hook contexts still hand the boundary a `uuid.UUID`; FR-36's fix and its test cover the completion-hook builder only ✅ SHIPPED in 2.22.0 (#729) — verified live 2026-09-23, the planner prompt carries the Infinity context for the first time

Numbered after our FR-38; your ledger's *next available* still reads FR-37 — please reconcile on
intake.

> **`agents/agent_runtime/shared.py:81` (`_get_planner_context`) and `:90` (`_get_tools_for_run`)
> build their hook context with `"user_id": _db_user_id(user_id)` — a `uuid.UUID` — and pass it
> through `registry.get_planner_context` / `get_tools_for_run`, whose `_sanitized_extension_input`
> redacts it to `{"_redacted_type": "UUID"}` and drops `db` at the root.** #708 (FR-36) applied
> `str()` at the completion-hook builder in `execution.py` and added
> `test_every_documented_primitive_survives_the_boundary_with_production_shaped_values` for
> **that builder's** `COMPLETION_HOOK_PRIMITIVE_KEYS`. The other two hook contexts the runtime
> builds were not in scope, and they have the same bug.

### What we hit

Found on 2.20.0, reading a completed run's log at WARNING to confirm FR-36 (it is confirmed —
zero `user_id is required`). Twice under the planner's trace:

```
get_user_kpi_snapshot failed for {'_redacted_type': 'UUID'}: 'NoneType' object has no attribute 'query'
```

Our `register_planner_context_provider("default", build_planner_context)` reads `user_id` and
`db` from the context and builds the planner's Infinity KPI block, reasoning-recommendation block
and memory enrichment. With both keys unusable it has returned the bare base prompt on every
invocation since the boundary landed (2026-05-20). The provider's `system_prompt` is what
`planning.py:173-176` sends, so **every plan the planner has made was made without the context
the provider exists to supply.** Our half — the provider must open its own session, which the
boundary's `db` rule requires of every hook and which our completion hook already does — is
`AGENT-PLANNER-CONTEXT-BOUNDARY-1`, in progress. But at planning time there is no `run_id` to
re-fetch the tenant by, so our fix has nothing to identify the user with until the string arrives.

### Ask

1. `str(...)` at `shared.py:81` and `:90` — the same one-line treatment #708 gave `execution.py`.
2. Widen #708's boundary test from one builder to **every hook context the runtime constructs**
   (planner context, tools-for-run, completion hooks, and any event-handler context that carries a
   tenant): for each, the documented primitive keys survive `sanitize_extension_context` with
   production-shaped values. A redacted documented key is the boundary hiding a bug — FR-36 said
   so, and this is the second time it was.
3. Document, at `register_planner_context_provider` / `register_run_tool_provider`, that the
   handler receives **no `db`** by design and must open its own session. Our provider assumed
   otherwise for four months because nothing said so.

### Not asking for

`db` across the boundary. The rule is right; the handler is what has to change, and ours will.

---

## FR-38 — the authority gate is wired at `agent_execute_step` only; on the `nodus_vm` backend a denied tool fails the step and never negotiates ✅ SHIPPED in 2.22.0 (#732/#734, DEC-068..070) — our resume route passes the decision body since the adoption — with the first observed denial, as asked

> **`negotiate_capability_denial` has exactly one caller: `nodus_adapter.agent_execute_step`
> (`:357`), the AGENT_FLOW node. On `AINDY_AGENT_EXECUTION_BACKEND=nodus_vm` a plan is compiled
> to a native workflow whose tool steps are the worker's `call_tool` host function
> (`nodus_worker.py:157`) → `tool_registry.execute_tool`, whose own `check_tool_capability`
> (`tool_registry.py:816`) emits `capability.denied` and returns `{success: False}`; the
> workflow records the step `failed` and the run fails. `on_denial="wait"` is never consulted
> on that path.** This app defaults every real boot to `nodus_vm`
> (`apps/agent/bootstrap.py:_select_execution_backend`, RTR-1 §5), so the gate we were asked to
> declare a tool for cannot fire here.

**2026-09-23, runtime 2.22.0 — re-run on `nodus_vm`, as the 2.22.0 handoff §6 asked:** the same
manufacture now **parks** (`AUTHORITY_NEGOTIATED` → `WAITING`, `wait_state.authority_gate`,
`no_variant`); our route refuses a bare resume (409) and an unknown decision (422); `skip` →
step `skipped` → run `completed`, `steps_completed 0/1`, `wait_state` cleared. Run `bea83301…`,
full table in `RUNTIME_2_22_0_UPGRADE.md` §4.1. One gap found on the way, filed as FR-44.

**2026-09-18:** the 2.21.0 handoff (§6 ask 1) asks again for "the first observed denial". It is
the section below, recorded 2026-09-16 — both backends, the `skip` resume included. Nothing
further is owed from this side; the flip waits on the `nodus_vm` seam this FR is about.

### The first denial, observed — one run per backend, otherwise identical

`leadgen.act` declares `on_denial="wait"` (#378); `AINDY_AUTHORITY_NEGOTIATION=true` in the
container. A denial was manufactured the way a real one arises — a token minted under a
**capability ceiling** that excludes `external_api_call` (`mint_token(capability_ceiling=…)`,
your RTR-4 delegated-run path), so the run is authorised and the tool is not:
`granted_tools: []`, `allowed_capabilities: ['execute_flow']`. (An *expired* token was tried
first: it fails at the run-level `execute_flow` check before any step, which your design §1
correctly lists as non-negotiable.) Plan: one step, `leadgen.act {apply: false, channel: draft}`.

| backend | denial site | result |
|---|---|---|
| **nodus_vm** (run `3562ae93…`) | `tool_registry.py:816` inside the worker's `call_tool` | `capability.denied` ×3 (the medium-risk retries), `AGENT_STEP_FAILED`, run **`failed`** — `step 0 (leadgen.act) failed: tool 'leadgen.act' not granted by capability token`. No `AUTHORITY_NEGOTIATED`, no park |
| **agent_flow** (run `25d7bf4c…`, same script with `AINDY_AGENT_EXECUTION_BACKEND=agent_flow`) | `nodus_adapter.py:350` | `AUTHORITY_NEGOTIATED {outcome: waiting, negotiation_outcome: no_variant}`, `WAITING`, run **`waiting`** with `wait_state.authority_gate {decisions: [skip, abort], denied_error: …}`, `flow_runs` row `waiting` at `agent_execute_step`, `waiting_flow_runs` row present |

Then the operator's half, on the parked run: `POST /platform/flows/runs/{flow_run_id}/resume
{"event_type": "agent.authority.decision", "payload": {"decision": "skip", "note": …}}` (as
admin) → `resumed: true, woken: true` — **from a park made in a different process** (the
manufacture ran in a `docker exec`; the API's scheduler rehydrated it, FR-31's case) → the step
recorded `skipped` with the note → run `completed`, and the completion hook ran
(`loop_enforced: true`). The whole gate works, exactly as §5a describes, on the backend that has it.

### Ask

Wire the same negotiation into the nodus_vm tool path — at the `call_tool` seam
(`nodus_worker._call_tool`), or inside `execute_tool` itself when the registry entry declares a
`degraded_variant` / `on_denial` — and have the compiled workflow's step park the run the way
`agent_execute_step` does (the durable wait + `wait_state` the nodus_vm chain already has for
approval waits). Until then, for a deployment on `nodus_vm` (this one) the declaration is
inert and phase 3 has evidence only from the other backend.

### Two small things seen on the way

- After the resumed run completed, `agent_runs.wait_state` was **not cleared** (still carries the
  gate); a consumer reading it as "currently parked" would be wrong.
- The skipped step counted as `steps_completed 1 / 1` — FR-34's family (attempted ≠ succeeded,
  and now ≠ skipped).

---

## FR-37 — `@aindy/ui-kit` unwraps by shape and never sees `X-AINDY-Envelope`; the discriminator FR-19 asked for has no consumer ✅ SHIPPED in ui-kit 2.1.0 (runtime #735) — adopted 2026-09-23, which needed our envelopes stamped first (FR-45)

Filed here because the ui-kit is the runtime's UI (owner's ruling, 2026-09-16) and this register
is where passbacks to the runtime side go — not on the kit's repo directly. This is FR-19's
other half; that entry now points here.

> **`aindy-ui-kit` `src/api/_core.js` at HEAD (2.0.0): `request()` parses the body at `:193`
> (`normalizeArrayFields(JSON.parse(text))`) and returns it; `unwrapEnvelope()` at `:65` receives
> only that value and decides by shape — `"data" in response`. The response headers are in scope
> two lines above the parse (`res.headers?.get?.("X-Version-Warning")` at `:170` already reads
> one), and none of that reaches the unwrap.** So the runtime has been stamping
> `X-AINDY-Envelope: v1` on every canonical envelope since 2.6.0 (#521) and no client reads it.

### What we hit

FR-19's whole finding: a bare `{data: …}` row from a non-pipeline route is indistinguishable from
an execution envelope by shape, so the kit unwraps rows it should not — five surfaces, ~40
`safeMap prevented crash` lines inside the kit, eleven per-route workarounds in our
`client/src/api/*.js` (65 `unwrapEnvelope` call sites across 8 files today, each carrying
per-route knowledge of whether that route entered the pipeline). The runtime shipped the
discriminator; the kit is the one place that can consume it, and it cannot be consumed from
outside because the header is dropped before any consumer code runs.

### Ask

In `request()` (`_core.js`), one of:

1. **Carry the header to the unwrap.** Read `res.headers.get("X-AINDY-Envelope")` next to the
   existing `X-Version-Warning` read; when it is `v1`, return the parsed body already
   unwrapped (and surface `error` as `ApiError`, as `unwrapEnvelope` does today); when absent,
   return the body **untouched**. Then `unwrapEnvelope(value)` becomes a no-op for enveloped
   responses and a pass-through for bare ones, and every existing `.then(unwrapEnvelope)` keeps
   working — nothing changes for consumers except that a bare `{data: …}` row stops being mistaken
   for an envelope.
2. Or attach it non-enumerably (`Object.defineProperty(body, "__aindy_envelope", …)`) and have
   `unwrapEnvelope` prefer that mark over the shape test, keeping the shape test only as the
   fallback for a runtime older than 2.6.0.

(1) is smaller and removes the shape test from the decision path entirely for current runtimes.
Either is additive for consumers; a major bump is not needed.

### What is ours when it lands

Bump `@aindy/ui-kit` and delete the per-route unwrap workarounds in `client/src/api/*.js`.
A cleanup with no decision in it; it cannot be done first.

### Not asking for

- Any change to the runtime's header (`RUNTIME_2_6_0_UPGRADE.md`; it is exactly right).
- A change to `unwrapEnvelope`'s public signature — consumers call it with one argument and
  should keep doing so.

---

## FR-36 — the agent-completion hook receives `user_id` as a `uuid.UUID`, which the extension boundary redacts; every first-party completion hook has been failing ✅ SHIPPED in 2.20.0 (next day)

**Closed upstream 2026-09-17, the day after it was filed** — 2.20.0 (#708). The completion-hook
context's `user_id` is a `str`. Our `AGENT-COMPLETION-HOOK-USERID-1` fix (tenant from the
re-fetched run) keeps working and is now redundant rather than load-bearing; left in place — the
run is the right source regardless. What to watch for: `loop_enforced` on newly completed runs
and zero `user_id is required` in the log. Verified live in `RUNTIME_2_20_0_UPGRADE.md` §6.

### Original entry (2026-09-16) — retained

> **`agents/agent_runtime/execution.py:~287` builds the completion-hook context with
> `"user_id": user_db_id` — a `uuid.UUID` — two lines under a comment explaining that `run_id`
> is passed as a *string* so it survives the extension-boundary sanitizer.**
> `platform_layer/extension_boundary.py:_sanitize` turns every non-primitive into
> `{"_redacted_type": "UUID"}`, so the hook gets a dict where it expects a tenant.

### What we hit

Our `handle_agent_run_completed` (the Infinity loop after an agent run,
`INFINITY-COMPLETION-HOOK-BOUNDARY-1`) took `user_id` from the context and passed it to the
Infinity job, whose `require_user_id` raised `user_id is required`. Logged at WARNING and
swallowed, once per completed run. **8 of 8 completed agent runs on the live stack ended this
way; none carries `loop_enforced`.** Found reading the log of the first successful `arm.analyze`
run. Fixed on our side by taking the tenant from the run we re-fetch by `run_id`
(`AGENT-COMPLETION-HOOK-USERID-1`), which is the right source anyway.

### Ask

`"user_id": str(user_db_id) if user_db_id else None` at that site — the same treatment `run_id`
already gets, for the same reason. And a test on your side that the sanitized hook context
contains no `_redacted_type` value for a documented key: the boundary exists to strip `db` and
the ORM `run`, and a redacted *documented primitive* is the boundary hiding a bug.

---

## FR-35 — on the `nodus_vm` backend, LLM usage spent by tool steps is metered in the worker process and never reaches `/metrics`, the tenant window, or the run ✅ SHIPPED in 2.20.0 (next day)

**Closed upstream 2026-09-17, the day after it was filed** — 2.20.0 (#712). Tool-step LLM usage
on `nodus_vm` rides the worker's reply and is recorded in the api process: `aindy_llm_tokens_total`
`{provider="deepseek"}`, `aindy_llm_calls_total{attributed="run"}`, the tenant window
`aindy:rm:tenant:<user>:tokens` and `score.computed.dimensions.llm_tokens` read the spend for the
first time — the table in the filing below. New knob `AINDY_NODUS_LLM_LEDGER_MAX` (256 per-call
records carried; the rest aggregated per provider/model). **The governor's tenant window now moves
on this backend** — `AINDY_QUOTA_MAX_TENANT_TOKENS` is unset here, so nothing new is refused.
Found by the runtime while building it: the worker seam had been dropping `failure_class` from
every tool result, so `RETRY-CLASSIFY-1`'s class never reached a compiled plan — fixed in the
same release. Verified live in `RUNTIME_2_20_0_UPGRADE.md` §6.

### Original entry (2026-09-16) — retained

> **With `AINDY_AGENT_EXECUTION_BACKEND=nodus_vm` — this app's default since RTR-1 §5
> (`apps/agent/bootstrap.py:_select_execution_backend`) — a plan is compiled to a native
> workflow and its `call_tool` steps execute inside the Nodus warm-pool worker
> (`nodus_runtime_adapter.run_script` → `nodus_worker_pool.get_pool().execute`). A tool that
> calls an LLM there is metered by `observe_llm_usage` in the worker's registry. The API
> process's `/metrics` never serves it; `llm_attribution_scope` and `bind_execution_unit`
> are ContextVars set in the API process, so `_attribute_usage` in the worker finds no run and
> no tenant; `_rm.get_usage(run_id)["tokens"]` reads 0 in the API process afterwards.**

### What we hit

The first agent run whose step called an LLM at execution time — `arm.analyze` through the
DeepSeek client, 1201 prompt + 764 completion tokens, `analysis_results` row written — after
which, in the API process:

| where | expected | read |
|---|---|---|
| `/metrics` `aindy_llm_tokens_total{provider="deepseek"}` | 1965 | **no sample** (only the planner's `anthropic` pair) |
| `aindy_llm_calls_total{attributed="run"}` | 1 | **no sample** — the 2.13.0 §3 reading (*"`run` only appears once a step calls an LLM"*) needs *"…on the `agent_flow` backend"* |
| Redis `aindy:rm:tenant:<user>:tokens` | +1965 | **5876**, which is exactly the two planner calls (2951 + 2925) |
| `score.computed.dimensions.llm_tokens` for the run | 1965 | **0** |
| `aindy_nodus_warm_pool_events_total{event="served"}` | — | 1, timestamped at the run's completion |

So on this backend the cost governor's phase 3 (`AINDY_QUOTA_MAX_TENANT_TOKENS`,
`AINDY_QUOTA_MAX_TOKENS`) sees planning and nothing else; a run could spend any number of
tokens in tool steps against a window that never moves.

### Ask

Any one of, in order of preference:

1. **Meter at the seam, in the parent.** The worker already reports each `call_tool` result
   back over its protocol; add the call's token usage (`prompt`, `completion`, `provider`,
   `model`) to that message when the tool's response carried one, and have the parent call
   `observe_llm_usage` under the run's attribution scope. One counter, one process, correct
   attribution, no multiprocess registry.
2. Or forward the attribution identity into the worker's execution context (`run_id`,
   `tenant_id`, `execution_unit_id` are already in `NodusExecutionContext`) and have the
   worker accrue to Redis (`aindy:rm:*`) directly — the resource manager is already shared
   there — leaving only the Prometheus counter per-process (acceptable if documented).
3. Or `prometheus_client` multiprocess mode for `/metrics` — solves the graph, not the governor.

### Not asking for

- A change to the `agent_flow` backend, where the same run meters correctly (steps run
  in-process under the scope).
- Any change to `observe_llm_usage`'s contract.

---

## FR-34 — `AgentRun.steps_completed` counts steps *attempted*, not steps that succeeded, and that number is a scoring dimension ✅ SHIPPED in 2.20.0 (next day)

**Closed upstream 2026-09-17, the day after it was filed** — 2.20.0 (#708). `steps_completed`
counts steps that *succeeded*, on both backends — the filing named the `agent_flow` sites; our
runs were on `nodus_vm`, which had four more. `Assistant.jsx` and `AgentConsole.jsx` ("N/M
done") and `score.computed.dimensions.steps_completed` now read honest numbers; a failed run's N
is **lower** than before, which is the correction, not a regression. No client change needed.

### Original entry (2026-09-16) — retained

Numbered after our FR-33; your ledger's *next available* is still FR-32 because FR-32 has not been
taken into intake yet — please renumber on intake if that is wrong.

> **`AINDY/runtime/nodus_adapter.py:568` (and `:237`, `:436`) sets
> `agent_run.steps_completed = idx + 1` after every step regardless of `step_status`.** A run that
> fails on step 2 of 2 records `steps_completed: 2, steps_total: 2` — and that pair is what
> `execution.py:355` writes into the `score.computed` record's `dimensions`, the accrual Infinity
> reads.

### What we hit

Approving seven agent runs parked since 2026-09-13 (`RUNTIME_2_19_0_UPGRADE.md` §6 follow-up):
four planned `memory.recall → arm.analyze`, and `arm.analyze` failed on a missing argument
(FR-33). Every one of the four finished `status: failed` with `steps_completed 2 / steps_total 2`
and a `score.computed` record of `{steps_total: 2, steps_completed: 2, llm_tokens: 0}` at
`score: 0.0`. The score was right because `status` is a separate input; the dimension was wrong.
`AgentStep.status` per step is correct (`failed`) — only the run-level counter lies.

### Ask

Increment `steps_completed` only when the step's `status` is `success` (or whatever your terminal
success name is at that site); keep `current_step = idx + 1` as the cursor. Three sites in
`nodus_adapter.py`. If "attempted" is the intended meaning, name it so (`steps_attempted`) and add
`steps_succeeded` next to it — the `score.computed` dimension should be the one that means
progress.

### Not asking for

- A change to the score itself; `status` already drives it. This is the dimension record and the
  `steps_completed` column that the presentation layer and our `ExecutionConsole` read as
  "N of M done".

---

## FR-33 — the planner is told a tool's name and one sentence, never its arguments; `register_tool` has nowhere to put them ✅ SHIPPED in 2.20.0 (next day) — and declared on all 15 of ours the same day

**Closed upstream 2026-09-17, the day after it was filed** — 2.20.0 (#709).
`register_tool(..., args_schema={...})` in the dispatcher's dialect (`required` +
`properties[].type`); the planner catalog renders `args={…}` per tool; `execute_tool` checks
args before dispatch under `AINDY_TOOL_ARGS_VALIDATION` (**`warn`** by default — count and log;
`enforce` refuses the step as `failure_class: invalid`, never retried). **Nothing changes until we
declare a schema** — the 2.20.0 handoff's ask 1 is exactly that: one kwarg per `register_tool`,
pass it through as the Claude planner's per-tool `input_schema`, watch
`aindy_tool_args_validation_total{outcome="invalid"}` read zero, then flip to `enforce`, and let
`test_agent_tool_descriptions_declare_args.py` pin the schema instead of the `Args:` prose.

**Taken, 2026-09-17:** all 15 tools declare `args_schema` (seven `apps/*/agents/tools.py`), the
`Args:` prose is gone from every description, the run-tool provider carries the key in its dicts,
and the Claude planner's `submit_plan.args` description points the model at the catalog's
`args={…}`. `test_agent_tool_args_schema.py` (renamed) pins: every tool declares one; `required ⊆
properties` and every type is a spelling the validator honours; no `Args:` prose survives;
`validate_tool_args("arm.analyze", {"topic": …})` names `file_path`; the catalog line renders the
schema. `AINDY_TOOL_ARGS_VALIDATION` stays `warn`. **One note for the dialect:**
`_SCHEMA_TYPE_MAP["number"]` is `float` only, so an `estimated_hours: 2` from a planner would read
`invalid` under `enforce` — `task.create` leaves that property untyped. `(int, float)` minus `bool`
would let it be typed; small, not a new FR.

### Original entry (2026-09-16) — retained

Numbered after your ledger's *next available* FR-32, which is our FR-32 below (awaiting intake).

> **`AINDY/agents/agent_runtime/planning.py:182` renders the catalog the planner sees as
> `- {name}: {description} (risk={risk})`. `AINDY/agents/tool_registry.py:142 register_tool(...)`
> has no parameter for an argument schema, and the Claude planner's `submit_plan` schema
> (ours, `apps/agent/agents/planner_anthropic.py`) can therefore only declare
> `args: {type: object}` free-form.** A tool's argument contract has exactly one channel: prose in
> its description, which nothing checks.

### What we hit

Seven runs parked in `pending_approval` since the 2.13.0 governor checks were approved on
2026-09-16. All four that planned `arm.analyze` failed with `sys.v1.arm.analyze requires
'file_path'`: the planner had sent `{"topic": "..."}`, because the description read *"Analyze code
or a topic"* and the syscall takes a file path. The plan looked fine at approval time; the failure
was only discoverable by running it. Four of our sixteen tools had already written `Args: {...}`
into their descriptions as a private convention; the other ten had not.

**Our half, shipped:** every app tool's description now carries `Args: {...}` and a test makes
the convention mandatory (`tests/unit/test_agent_tool_descriptions_declare_args.py`). That is a
workaround: the planner still reads prose, `execute_tool` still validates nothing, and a
mismatch still surfaces as a failed step after approval.

### Ask

1. `register_tool(..., args_schema: dict | None = None)` — a JSON-Schema object, stored on the
   registry entry, surfaced in `get_tools_for_run()`'s tool dicts.
2. `planning.py` renders it into the catalog line when present (`- name: description
   args={...}`), so every backend — `runtime_local` included — sees the contract.
3. `execute_tool` validates `args` against it **before** dispatch and fails the step with the
   schema error, so a bad plan fails at plan-validation (or at latest before the syscall) rather
   than inside a domain handler with a domain message.

(1)+(2) are additive and nothing changes for tools that do not declare one. (3) can be gated.
The Claude planner would pass `args_schema` through as the per-tool `input_schema`, which is
what the forced tool call was built to carry.

### Not asking for

- A tool-argument schema for your own `runtime.selftest` / default `memory.*` — though they
  would benefit.
- Any change to `PlannerRequest`'s shape beyond the extra key in each tool dict.

---

## FR-32 — `memory_execute_loop` is a runtime-owned graph built entirely from app-owned nodes, and it dictates that a memory execution scores ✅ SHIPPED in 2.20.0, option 2 — and taken by us the same day

**Closed upstream 2026-09-17** — 2.20.0 (#708), **option 2**: the runtime's `memory_execute_loop`
is a *default*, registered by `register_default_flows()` **after** plugin flows on both the api and
the worker boot paths (`startup._register_flow_engine`, `worker/__main__`), so a plugin's
registration wins. Until 2026-09-16 the block ran inside `flow_definitions_memory.register()` —
before plugins on the api and after them on the worker — which is why the guard meant different
things in the two processes. **Taken on adoption:** `apps/automation/flows/flow_definitions.py`
registers `memory_execute_loop` ending at `memory_execution_run`; `memory_execution_orchestrate` is
deleted; `test_memory_execute_no_recalc.py` now pins that the runtime's default stands down to ours
(`register_default_memory_execute_loop()` → `False`). `RUNTIME_2_20_0_UPGRADE.md` §2.

### Original entry (2026-09-16) — retained

Numbered from your ledger (*next available: FR-32*).

> **`AINDY/runtime/flow_definitions_memory.py:467–478` registers `memory_execute_loop` as
> `memory_execution_validate → memory_execution_run → memory_execution_orchestrate`. All three
> nodes live in `apps/automation/flows/flow_definitions.py`. The runtime owns the route
> (`POST /memory/execute`) and the graph's name; the app owns every node — and the graph is
> registered before plugins load, so the app cannot change its shape without overwriting a
> runtime-owned registry entry (`register_flow` overwrites silently).**

### What we hit

Closing `MEMORY-EXECUTE-LATENCY-1` (our register): the terminal node ran the full Infinity loop
synchronously on the request path — the same defect as `GENESIS-TURN-LATENCY-1`. The Genesis
precedent was resolved by *removing* the recalculation (#294: a turn is not a scoring event, and
14 of 16 recalcs produced a delta of exactly 0). A memory-loop execution is the same shape — it
runs a `leadgen` search or a `genesis_message` and changes nothing the score reads — so the
same removal is right. Our own `memory_execution` graph and plan now end at `memory_execution_run`.
But `memory_execution_orchestrate` must keep existing as a registered node with a do-nothing
body, because your graph names it as its terminal and nothing of ours may remove it from there.
A node whose only job is to exist is the dead-surface shape both repos keep finding.

### Ask

Either of:

1. Drop `memory_execution_orchestrate` from `memory_execute_loop` — end at `memory_execution_run`,
   which already produces `memory_execution_response`. Then we delete the node.
2. Or let the app own the graph: register `memory_execute_loop` only if no plugin has, i.e. move
   the guard so a plugin's registration wins — an app-node-only graph is app-shaped whichever
   module declares it.

Either is a one-line change on your side; (1) is smaller. Until one lands, the node stays with a
docstring saying why (`test_memory_execute_no_recalc.py` pins that your graph still resolves it).

### Not asking for

- Any change to `POST /memory/execute` itself, its scope, or its response shape (the
  `orchestration` key still comes back — `None`, with `orchestration_skipped:
  "not_a_scoring_event"` — for any consumer outside this repo that reads it; none inside does).

---

## FR-31 — a Nodus run parked across a restart cannot be resumed until some script has run in the new process, and the first attempt orphans it ✅ SHIPPED in 2.18.0 (same day)

**Closed upstream 2026-09-16, the day it was filed** — 2.18.0 (#686–#689). All three asks built:
`nodus_execute` registered at boot (API and FR-15 worker), a skipped resume re-arms the wait
instead of consuming it, and the resume route's `resumed` now means *woken* with `woken: bool`
per result. Reading the filing also found `agent_execution` had never been in `FLOW_REGISTRY` —
an authority-gate-parked agent run could not have survived a restart either; it now resolves for
resume only. Verified live in `RUNTIME_2_18_0_UPGRADE.md` §5 in the handoff's original order.

### Original entry (2026-09-16) — retained

Numbered from your ledger (*next available: FR-31*).

> **`nodus_execute` is registered into `FLOW_REGISTRY` lazily — the first time a script runs in a
> process. A run parked on it, rehydrated after a restart, is resumed through a callback that
> looks the flow up at call time, finds nothing, logs a WARNING and returns — after the wake has
> already consumed the run's registration. The route said `resumed: true`. The run is `waiting`
> with nobody listening until the next restart.**

Found running the 2.17.0 handoff's §4 step 4 — the step that exists to prove a run parked before
the upgrade resumes after it. It did not, and not for the reason that step guards against.

### What we hit

Tutorial 2 Steps 1–3 on 2.16.0 → run `8c63136f…` parked, signature `77c1d6de…`. Stack down,
image rebuilt on 2.17.0, stack up. After boot: still `waiting`, same signature, `dead_letter` 0,
`waiting_flow_runs` row present (rehydrated). Then `POST /platform/flows/runs/8c63136f…/resume`
with `{"event_type": "review.approved", "payload": {…, "correlation_id": "my-ref-1"}}`:

```
HTTP 200   resumed: true   results: 1   payload_injected: true
```

60 s later: `status=waiting`, `waiting_for=review.approved`, history `[WAIT]`, `state.event` set,
`nodus_received_events` present on the row (the #654 bridge worked), **`waiting_flow_runs` row for
the run: gone.** The api log, once:

```
[flow_rehydrate] resume callback: flow='nodus_execute' not in FLOW_REGISTRY for run=8c63136f-… — skipping resume
```

A second resume: 200, no log line at all, still `waiting` — the registration the first wake
consumed is not re-created, so there is nothing to wake. Then, deliberately: **restart the api,
run any script first, resume again → `success`**, payload delivered (`note: "…after restart"`,
`correlation_id: "my-ref-3"`), history `WAIT, SUCCESS` + `nodus_record_outcome`. Same run, same
signature, same route, same payload shape. The only difference was whether a script had run in
the process before the resume.

### The mechanism, from your code (installed 2.17.0)

- `runtime/nodus_execution_service.py:96–104` `_ensure_nodus_flow_registered`: `if "nodus_execute"
  not in FLOW_REGISTRY: register_flow("nodus_execute", NODUS_SCRIPT_FLOW)` — called from the
  script-run path, so the flow exists only after the first script of the process.
- `core/flow_run_rehydration.py:139–150`: the rehydrated resume callback does
  `FLOW_REGISTRY.get(flow_name)` **inside `_callback`**, at wake time; `None` → WARNING → `return`.
  By then the scheduler has dequeued the wait (the `waiting_flow_runs` row is deleted on wake),
  so the skip is terminal for that registration.
- The resume route reports `resumed: true` / `payload_injected: true` because injection and the
  wake both happened; nothing reports that the wake found no flow. It is #678's exact wire
  signature, from a different cause, on a release where #678 is fixed.

Every earlier live run of Tutorial 2 (ours on 2.14.0 / 2.15.0 / 2.16.0, yours on 2.13.0) parked
and resumed inside one process lifetime, so the flow was always already registered. Rehydration
of a Nodus wait had never been exercised. Pre-existing.

### Ask

1. Register `nodus_execute` at boot (import-time or startup), not on first use — `NODUS_SCRIPT_FLOW`
   is static. Or have the rehydration callback call `_ensure_nodus_flow_registered()` before the
   lookup; either makes a rehydrated Nodus wait resumable.
2. A skipped resume must not consume the registration — re-register (or do not dequeue until the
   callback has a flow), so a second resume can succeed and the run is not orphaned.
3. The route's `results` entry should be able to say the wake did not run — `payload_injected:
   true, woken: false` or a 409 — rather than `resumed: true` for a run nothing will resume.

### Not asking for

- A change to `FLOW_REGISTRY` being process-local — that is the design; the ask is that the one
  runtime-owned dynamic flow is present before anything can need it.

### What we do meanwhile

Nothing of ours runs a guest script that waits, so no production run of ours can hit this today.
Operators resuming a parked Nodus run after a restart: **run any script first** (or resume
twice across a restart). Handoff §4 step 4 as written cannot pass on a fresh boot without that;
recorded in `RUNTIME_2_17_0_UPGRADE.md` §5 with the order that works.

---

## FR-30 — a request's execution unit never reaches `completed`: the finalize is flushed after the last commit ✅ SHIPPED in 2.16.0 (same day)

**Closed upstream 2026-09-15, the day it was filed** — `EU-FINALIZE-UNCOMMITTED-1` (#673), in
2.16.0, together with the FR-29 addendum. Built as asked: `_safe_finalize_eu` commits after a
successful `update_status`, at the write site, inside its existing try/except; `get_db` and
`update_status` untouched. The mechanism here was verified line for line upstream. What neither
side could see: the runtime's own route tests asserted `completed` and passed on the broken code
because the shared fixture reads through the request's own transaction, where a flush looks like
a commit — their new suite reads through a separate connection. The runtime also corrected its
2.15.0 attribution of the 105 `executing` units (FR-30, not FR-29). Adopted and verified live in
`RUNTIME_2_16_0_UPGRADE.md` §5.

### Original entry (2026-09-15) — retained

Numbered from your ledger (*next available: FR-30* after you took FR-29).

> **Every route-sourced `execution_units` row on our stack is `executing` forever. The
> 2.15.0 handoff §1 says "a request's execution unit describes the request: when the handler
> returns, it completes." The table says it has never once done so for `flow`, `agent`, `job`
> or `task` units, and not for `default` since 2026-09-12.**

Read on 2026-09-15 while verifying that sentence after the FR-29 run.

### What we hit

```
select type, status, count(*), min(created_at)::date, max(created_at)::date
  from execution_units where source_type='route' group by 1,2;
 agent   | executing | 196 | 2026-07-23 | 2026-09-13
 default | completed |  13 | 2026-07-23 | 2026-09-12
 default | executing | 255 | 2026-07-23 | 2026-09-13
 flow    | executing | 373 | 2026-07-23 | 2026-09-15
 job     | executing |  39 | 2026-07-23 | 2026-09-15
 task    | executing |  52 | 2026-07-23 | 2026-09-13
```

One Tutorial 2 pass leaves 19 route units `executing` (13 `flow`, 6 `job`, the `nodus/run`
request among them) after every request returned 200 with `execution.completed` on its trace.
Nothing is logged: no `[EU] invalid transition`, no `execution_unit.finalize.completed` failure.

### The mechanism, from your code (installed 2.15.0)

`core/execution_pipeline/pipeline.py`, success path, in order:

1. `_safe_emit_event(… "execution.started")` — `core/system_event_service.py:125` **commits** the
   request session; this is what lands the unit as `executing`.
2. handler runs.
3. `_safe_emit_event(… "execution.completed")` — **commits** again.
4. `pipeline.py:202` `_safe_finalize_eu(ctx, "completed")` → `core/execution_pipeline/resources.py:139`
   `ExecutionUnitService(db).update_status(eu_id, "completed")` → `core/execution_unit_service.py`
   **`self.db.flush()`** — no commit. Records the side effect as `ok`.
5. `db/database.py::get_db` `finally: db.close()` — no commit; the flushed UPDATE is rolled back.

The finalize is the last write on the session and the only one nothing commits. The 13
`default|completed` rows are the exception that shows the shape: a route whose handler commits
*after* the pipeline's finalize (or a queued emit that commits later) carries the status through
by accident.

This is also why FR-29's parked units were the visible half of the same lifecycle: `waiting` got
committed (the scheduler's registration commits) while `completed` never does.

### Ask

Commit the finalize — `_safe_finalize_eu` commits after `update_status`, or `update_status`
takes a `commit=True` for terminal statuses, or the finalize moves before the
`execution.completed` emit whose commit would carry it. Whichever, `ExecutionConsole`'s
`executing` count should then mean *in flight*. A one-off retire for the ~900 rows here is our
side (same shape as the FR-29 step 3).

### Not asking for

- A change to `get_db` — a route session that never commits on its own is the right default.
- Backfilling `completed_at` for history.

### What we do meanwhile

Nothing of ours reads route units by status except the operator console's filter, which is
therefore showing ~900 phantom in-flight executions; treat `executing` as *started* until this
lands. No retire yet — data edit, owner's call, and the rows are the evidence.

---

## FR-29 — reading a waiting run parks the *reader's* ExecutionUnit, forever ✅ SHIPPED in 2.15.0 (same day)

> **`GET /platform/flows/runs/{id}` on a run whose status is `waiting` leaves the GET's own
> ExecutionUnit in `waiting` permanently, and the scheduler then tries to persist a
> `waiting_flow_runs` row keyed on that EU id and hits a foreign-key violation, once per read.**

**Closed upstream 2026-09-14, the day it was filed** — `WAIT-DETECT-SHAPE-1` (#670), in 2.15.0.
Asks 1 and 3 built as asked: `_detect_wait` honours `ExecutionWaitSignal` only (the dict branch is
gone) and `_persist_wait_backup` checks the id names a `flow_runs` row. Ask 2 was answered by
construction: the "legitimately parked" `nodus/run` half never was — the dict branch parked that
request on the literal event `"unknown"` and nothing has ever resumed a returned request, on any
release. Our `flow_run_get` result key **stays**, by the owner's decision: with it, the app-profile
container is the one deployment where the bare-row shape reaches the pipeline, so it is the direct
live test of the fix (`RUNTIME_2_15_0_UPGRADE.md` §5). Adopted in 2.15.0.

**Verified live 2026-09-15 on the rebuilt 2.15.0 container** (`RUNTIME_2_15_0_UPGRADE.md` §5):
eight reads of a parked run + full resume → `waiting` still holds exactly the ten 2.14.0 rows,
no new `route` row, 0 read-path warnings, 0 FK errors. **Residual, for the same entry:** the ten
leaked rows re-fire the FK violation **every boot** through `flow_run_rehydration` —
`[rehydrate] waiting_flow_runs seed failed for run=<leaked eu id>` × 10 at startup — a path
that does not have the `flow_runs`-exists check `_persist_wait_backup` now has. Ask: the same
check there. **Shipped in 2.16.0 (#673), worse than reported:** the seed used `run_id=eu_id` for
*every* waiting unit, so the FK fired for every waiting unit on every boot since it was written, not
only the ten leaked rows; SQLite does not enforce the FK, which is why no test saw it. Guard now in
`ensure_waiting_flow_run_row`, covering both callers. Our side: the ten rows are kept as evidence by
the owner's decision; they no longer make noise.

### Original entry (2026-09-14) — retained

Numbered FR-29, not FR-28: the runtime's `APP-FR-*` ledger already holds an FR-28 (`acknowledge_message`, #628) that never passed through this register, and says *next available: FR-29*. Check that ledger before numbering the next one.

Found on 2026-09-14 running Tutorial 2 (`docs/tutorials/02-event-driven-automation.md`) end to
end against our 2.14.0 container — the first live run of that page anywhere. The tutorial itself
passed (see below); this was in the log and the `execution_units` table afterwards.

### What we hit

Eight reads of a parked run (Step 3, four handoff-§4-step-5 GETs, three inspection GETs) →
eight WARNINGs:

```
[Scheduler] waiting backup write failed for run=7c88cd31-… (non-fatal): (psycopg2.errors.ForeignKeyViolation)
  insert or update on table "waiting_flow_runs" violates foreign key constraint "waiting_flow_runs_run_id_fkey"
DETAIL:  Key (run_id)=(7c88cd31-…) is not present in table "flow_runs".
```

`7c88cd31…` is not a flow run. It is the **`execution_unit_id` of the GET request** — trace
`c1c0acf5…` in `system_events` reads `execution.started {route_name: flow.runs.get}` →
`syscall.executed sys.v1.flow.run {execution_unit_id: 7c88cd31…}` →
`execution.waiting {route_name: flow.runs.get, wait_for: review.approved}`. Afterwards:

```
select type, status, source_type, wait_condition->>'event_name' from execution_units where status='waiting';
 flow | waiting | route | review.approved      × 8   ← one per GET of the parked run
 job  | waiting | route | unknown              × 2   ← the two POST /platform/nodus/run requests whose script suspended
```

All ten are still `waiting` after both runs finished (`success`). A GET of a *finished* run
leaks nothing. The four GETs still answered 200 past `AINDY_QUOTA_MAX_CONCURRENT`, so these
units do not hold a tenant slot (#656 holds) — they leak a row and a WARNING, not capacity.

### The mechanism, from your code

`core/execution_pipeline/waits.py::_detect_wait` classifies the handler's return value:

```python
if isinstance(result, dict) and str(result.get("status") or "").upper() == "WAITING":
    wait_for = str(result.get("wait_for") or result.get("waiting_for") or "unknown")
```

`routes/flow_router.py::get_flow_run` returns `run_flow("flow_run_get", …)["data"]` — which is
the **run row itself** (`id`, `flow_name`, `status`, `waiting_for`, `state`, …). When that row
says `status: "waiting", waiting_for: "review.approved"`, the pipeline reads it as *the
request* waiting on `review.approved`: `_safe_transition_eu_waiting` parks the request's EU,
`execution.waiting` is emitted, and the wait registration's backup write
(`kernel/scheduler/persistence.py`) tries to insert `waiting_flow_runs(run_id=<eu id>)`. Nothing
ever completes that EU because nothing is actually waiting. The `POST /platform/nodus/run` case
is the same detector reading the execution record's `status: "WAITING"` — there the request
arguably *is* waiting, but its EU is never moved on when the run later resumes and finishes.

None of `_detect_wait`, `get_flow_run`, or `persistence.py` changed between v2.13.0 and
v2.14.0, so this is **not a 2.14.0 regression** — it is what 2.13.0 did too, unobserved. What
2.14.0 added (`_park_execution_unit`, the run's *own* EU going `waiting`) is correct and
separate; the leaked units here are the readers', not the run's.

**★ Correction, same day, after tracing why your own live run never saw this: the trigger is
OURS.** On a platform-only server `run_flow("flow_run_get")` has no result key registered, so
`data` is the whole flow state — `{"run_id", "flow_run_get_result": {…row…}}` — with no
top-level `status`, and `_detect_wait` never fires. That is why Tutorial 2 documents
`data.flow_run_get_result` and why you did not see this. Our `apps/rippletrace/bootstrap.py:148`
registers `register_flow_result("flow_run_get", result_key="flow_run_get_result")`, which makes
`data` the **bare row**, and `:51` registers `raw_json_adapter` for the `flow` prefix, which
makes the body the bare row too. The row's own `status: "waiting"` / `waiting_for` then lands
exactly where the detector reads. A consumer registration the ABI invites — a result key — is
enough to turn a read into a parked execution. The `POST /platform/nodus/run` half needs no
registration of ours: that handler returns the execution record, whose top-level
`status: "WAITING"` trips the same branch on any server.

### Ask

1. `_detect_wait` should recognise a wait **signal**, not a wait-shaped payload. An
   `ExecutionWaitSignal` (already the first branch) or an explicit marker the handler sets —
   not any dict that happens to carry `status: WAITING`. A route that *reads* a waiting run
   must complete normally.
2. A request EU that legitimately parks (`platform.nodus.run` when the script suspends) needs
   a path out: complete it when the run it fronted resumes, or expire it — today it is
   `waiting` on `"unknown"` for good.
3. Until 1 lands: `persistence.py` should not attempt a `waiting_flow_runs` write for an id
   that is not a `FlowRun` (one `exists()` check), so a read does not produce a WARNING that
   reads like data loss.

### Not asking for

- A change to the response shape. (Note for the tutorial, separately: on 2.14.0 this route
  answers the **bare run row**, not `data.flow_run_get_result` as Steps 3 and 6 document; the
  same is true of `…/history` (`{"run_id", "history": […]}`) and `…/resume`
  (`{"run_id", "resumed", "results", "execution_envelope"}`). Our copy of the script accepts
  both.)

### What we do meanwhile

Nothing of ours *calls* the route (`flows/runs` → 0 hits under `apps/` and `client/src`), so the
only producer on our stack is an operator reading a parked run by hand — but our result-key
registration is what arms it. The cheap sidestep is ours to take: drop `"flow_run_get"` from the
`result_keys` map in `apps/rippletrace/bootstrap.py` so `data` carries the row nested (no
top-level `status`), which is the shape your tutorial documents anyway; nothing of ours reads
the current shape. Not done yet — it changes a response shape and is the owner's call. Until
one side moves, dashboards counting `execution_units` by status should expect `waiting` to be
inflated by one row per such read. The ten leaked rows from 2026-09-14 are left in place as
evidence.

---

## FR-27 — the idempotency gate degrades every concurrent duplicate; measured N−1 of N ✅ SHIPPED in 2.12.0 (opt-in, off here)

**Closed upstream 2026-09-12, one day after filing.** 2.12.0 ships the advisory lock this asked
for — `AINDY_SYSCALL_IDEMPOTENCY_STRICT`, **default off, PostgreSQL only**: a concurrent
duplicate blocks on `pg_advisory_xact_lock` until the winner completes, then takes `replayed`.
`degraded` now means "lock not attempted" (non-PG or flag off); a new label
`degraded_lock_timeout` means the handler outran the wait. Stated limit, as asked: not
exactly-once across a winner-process crash.

**Adopted with the flag off** (`RUNTIME_2_12_0_UPGRADE.md` §3): a blocked duplicate holds a
pooled connection for the wait (300 s default), and on this host's pool and memory floor that
is a cost paid on every duplicate the app-side guards already prevent. `IDEMPOTENCY-CONTENTION-
UNVERIFIED-1` therefore stays open on our side as a flip decision, not a runtime defect; the
09-11 probe is the acceptance test when it flips.

### Original entry (2026-09-11) — retained


> **The docstring says "strict at-most-once needs advisory locking, which has not landed."
> Measured: without it, at-most-once does not hold under contention at all.**

### What we hit

Runtime 2.11.0, PostgreSQL, `sys.v1.event.emit` (`execution_guarantee="EXACTLY_ONCE"`), one run
scope, one payload, N callers released on a barrier from separate sessions:

| callers | reserved | degraded | effect ran |
|---|---|---|---|
| 2 | 1 | 1 | 2× |
| 4 | 1 | 3 | 4× |
| 8 | 1 | 7 | 8× |
| 16 | 1 | 15 | 16× |

Sequentially the same call four times: `reserved 1, replayed 3`, effect ran once — the replay
cache works. The gate is a replay cache for sequential duplicates and gives no protection for
concurrent ones: every loser of the insert race takes the `degraded` path and executes.

Your 2.5.0 note measured 8 callers → handler ran twice. On our stack it ran eight times. The
difference is probably timing (our callers are barrier-released, so all of them lose the race
while the winner's row is still pending); the shape is the same and the bound is N.

### The mechanism, from your code

`syscall_dispatcher.py` step 2f: `_resolve_effect_record` inserts the pending row; on a
unique-violation against a *live pending* row the caller is downgraded to `AT_LEAST_ONCE`,
counted as `degraded`, and proceeds to run the handler. There is no wait-and-reread and no
lock, so a pending row protects nothing until it becomes completed.

### Ask

The thing your docstring already names: a `pg_advisory_xact_lock(hash(action_id))` around
the reserve-or-replay decision, so a loser blocks until the winner's row is completed and then
takes the `replayed` path instead of `degraded`. On non-PostgreSQL engines, keep today's
behaviour and say so. `degraded` should then mean what its label says — the gate machinery
lost, not "someone else was faster".

### Not asking for

- Exactly-once across process crashes (the winner dying mid-effect). `reclaimed` covers the
  stale-slot case already.
- A change to `AT_LEAST_ONCE` handlers.

Tracked on our side as `IDEMPOTENCY-CONTENTION-UNVERIFIED-1` (now measured). The probe is
five lines of threading and we will re-run it against the release that ships this.

---

## FR-26 — the execution pipeline mints a second trace id instead of adopting the request's ✅ SHIPPED in 2.12.0

**Closed 2026-09-12, one day after filing.** `ExecutionContext.from_request` now prefers the id
the middleware already assigned; an enveloped `/apps/*` body's `trace_id` **equals** its
`X-Trace-ID` header. The runtime deliberately did *not* start honouring a client-sent
`X-Trace-ID` — the trust-boundary decision this entry left to them. Re-measured here with the
same request (`POST /apps/tasks/create`), now permanent as
`tests/unit/test_trace_id_envelope_contract.py`: fails on 2.11.0 with two ids, passes on
2.12.0. `TRACE-ID-DUAL-1` closed.

### Original entry (2026-09-11) — retained


> **One line, verified against 2.9.0 and still present at v2.11.0.** Every `/apps/*` response
> carries two different trace ids, and they resolve to two different event graphs.

### What we hit

Authenticated `POST /apps/tasks/create` on 2.9.0, 2026-09-11:

```
X-Trace-ID header       ae6fcc10-…   ← log_requests middleware
data.trace_id           ae6fcc10-…   ← the flow run, syscalls, memory writes: 16 events
response.trace_id       0c44f951-…   ← the pipeline's ExecutionContext: 4 events
```

`system_events` for `ae6fcc10` holds the request metric, the `task_create` flow run, its nodes,
the syscalls, the memory write and `task.created`. `0c44f951` holds only the route's
`execution.started/completed` and one embedding. Anyone debugging from the body's top-level
`trace_id` — the one most likely to be copied out of a client — sees a route that ran and
produced nothing.

### The mechanism, from your code

`AINDY/middleware.py:106` — `log_requests` mints `trace_id`, sets `request.state.trace_id` and
the `_trace_id_ctx` contextvar, and writes it to the response's `X-Trace-ID`. It does not honour
an incoming `X-Trace-ID`.

`AINDY/core/execution_pipeline/context.py:38` — `ExecutionContext.from_request` reads only the
**incoming request headers**:

```python
request_id = (
    request.headers.get("X-Trace-ID")
    or request.headers.get("X-Request-ID")
    or str(uuid.uuid4())
)
```

A browser never sends one, so this always mints a second uuid. The pipeline then logs
`execution.entry=PIPELINE` and emits `execution.*` events under it, while everything the handler
does inside — which reads the contextvar — lands under the middleware's id.

### Ask

Prefer the id the middleware already assigned:

```python
request_id = (
    getattr(getattr(request, "state", None), "trace_id", None)
    or request.headers.get("X-Trace-ID")
    or request.headers.get("X-Request-ID")
    or str(uuid.uuid4())
)
```

(or read `get_current_trace_id()` from `platform_layer.trace_context`, which is the same value).
`execute_with_pipeline` already accepts `metadata["trace_id"]` as an override, so the plumbing
below this line is fine; only the default is wrong.

### Not asking for

- Honouring incoming `X-Trace-ID` in the middleware — a separate decision (trust boundary).
- An app-side workaround. We could pass `metadata={"trace_id": get_current_trace_id()}` at every
  `execute_with_pipeline` call, but that is ~40 sites of scaffolding for a one-line default, and
  the next router someone writes would forget it.

Tracked on our side as `TRACE-ID-DUAL-1` (found 2026-07-22, root-caused 2026-09-11).

---

## FR-25 — three places a runtime failure is less legible than it needs to be ✅ SHIPPED in 2.12.0 (all three)

**Closed 2026-09-12.** (a) a dispatcher error now logs once at WARNING with the message it was
already returning; (c) a plugin-load failure in the Nodus worker is a WARNING naming the
manifest, not a swallowed DEBUG (`tool_registry.last_plugin_load_failure()` also exposes it);
(b) the runtime-owned routes with unvalidated `str` ids (`coordination`, `keys`,
`admin/users/…/promote`) answer 422 through a typed `routes/path_params.py` — measured upstream
by probing every served route on SQLite and Postgres; those were the only 500s.

What this changes for us: **new WARNING lines appear only where something was already failing
silently.** `SYSCALL-SILENT-ERRORS-1`'s three syscalls, if still failing, will now say why in
the api log — that item's next step is to read them, not to instrument.

### Original entry (2026-09-05/06) — retained


> **Three independent asks, filed together because they are the same shape and none is large.**
> **(a)** is the original: a syscall failure that leaves no trace anywhere. **(b)** was found
> separately on 2026-09-05 and is a one-line type annotation. **(c)** was found 2026-09-06 and
> is a log level. Take them in any order; (a) and (c) are the two that each cost us a session.
>
> **(a)** — 11 of 13 syscall error paths emit no log line and no durable event. Below.
> **(b)** — an unvalidated `str` path param turns a malformed id into a 500. Further down.
> **(c)** — `_ensure_tools_loaded` swallows plugin-load failure at DEBUG. At the end.

### (a) 11 of 13 syscall error paths emit no log line and no durable event

**apps-monolith ref:** found 2026-09-05, and found *only* because 2.9.0 shipped
`aindy_syscall_outcome_total`. Before that metric this was unobservable, so thank you — the
request is to finish the job the metric started.

### What we hit

Three syscalls were failing on our live stack — `sys.v1.agent.count_runs`,
`sys.v1.agent.list_recent_durations`, `sys.v1.automation.update_loop_adjustment`. We only know
because the new counter said so. `docker logs` contains no ERROR line for any of them, and
`system_events` contains no `syscall.executed` row for them either.

We spent a session narrowing it and could not identify the cause, because **there is no error
message anywhere to read.** We excluded registration, capability mismatch, tenant violation and
data-dependence by direct test, and could not reproduce it through the route
(`GET /apps/identity/boot` returns 200 without moving the counter).

### The mechanism, from your code

Every dispatcher error funnels through `_error_envelope`
(`AINDY/kernel/syscall_dispatcher.py:859`). It increments the outcome metric and returns the
envelope. It does not log, and it does not call `_emit_syscall_event`.

Thirteen call sites reach it. **Only two — line 375 (generic handler exception) and line 526 —
log anything.** The other eleven are silent:

> unknown syscall version · unknown syscall · permission denied · tenant violation ·
> quota backend unavailable · input validation failed · handler contract violation ·
> outcome contract violation · stable output validation failed

Several of those are *operator-actionable configuration errors*. "Permission denied: requires
capability X" is precisely the message someone needs, and today it exists only inside a returned
dict that a defensive caller discards.

Confirmed against our data: `system_events` holds `syscall.executed` rows with `status="error"`
from August but none from 2026-09-05, because `_error_envelope` never emits one.

### Why the swallow is not the caller's bug

Our `identity_boot_service` does `if result.get("status") != "success": return 0`. That is
correct defensive code — and exactly the shape 2.9.0's own §1 asked everyone to adopt. Combined
with a silent dispatcher it produces a **confident wrong number**: a surface reporting "0 agent
runs" rather than "unavailable", with nothing anywhere to contradict it.

### Ask

Log at `WARNING` inside `_error_envelope`, once, with the syscall name and the message it is
already constructing. One line at the funnel covers all thirteen paths and cannot double-count —
the same single-funnel property the comment there already relies on for the metric.

Emitting `SYSCALL_EXECUTED` with `status="error"` from that funnel would additionally make
failures reconcilable after the fact, which is the half that matters once a response is gone.
We would take the log line alone.

### Not asking for

Any change to the envelope contract, or to the metric. Both are right. This is purely that the
message already computed on line 862 should be visible to an operator.

---

### (b) An unvalidated `str` path param turns a malformed id into a 500

**apps-monolith ref:** found 2026-09-05 while closing our walk-log item 3. We fixed the two
routes we own; this is the one we do not.

```
GET /coordination/runs/not-a-uuid/children  ->  500
{"detail":"badly formed hexadecimal UUID string"}
```

`AINDY/routes/coordination_router.py:273` declares `parent_run_id: str`, so FastAPI does not
validate it. The handler then calls `normalize_uuid(parent_run_id)`, which raises `ValueError`
for anything unparseable (`memory_scoring_service.py:17`), and that surfaces as a 500 carrying
the raw parser message.

**The route's own error handling is already correct** — it raises a clean 404 for a
parent that does not exist and a 403 for one owned by someone else. Only the *type* is missing.

### The fix, and why we are not sending a PR for it

```diff
-    parent_run_id: str,
+    parent_run_id: UUID,
```

FastAPI then answers **422** with a structured validation error, and the OpenAPI schema stops
advertising the parameter as a free-form string. We made exactly this change on our side
(`apps/rippletrace/routes/rippletrace_router.py`, both `/event/{event_id}/upstream` and
`/downstream`) and verified it live: **422 for a malformed id, 200 for a valid one** — the second
half mattering because a stricter type could have started rejecting good input.

### How systemic it might be — stated as a bound, not a claim

`grep '_id: str,' AINDY/routes/*.py` returns **36** across 8 router files. We have **confirmed
exactly one** of those produces a 500, and we have not audited the rest: many will never
uuid-parse their id and are perfectly fine as strings. The number is offered as the population
worth a look, not as a defect count.

The empirical check is cheap and is the only reliable one — a request per route with a
deliberately malformed id, looking for 500 rather than 422. Static analysis will not find these:
in our own codebase every affected file also contained correct pipeline usage, so the violation is
per-route.

### (c) `_ensure_tools_loaded` swallows plugin-load failure at DEBUG, and the symptom lands three layers away

**apps-monolith ref:** cost a full investigation on 2026-09-06. **This one is a log level.**

`AINDY/agents/tool_registry.py::_ensure_tools_loaded` is the only plugin-load entry point in the
Nodus worker subprocess (your own FR-5b comment in `nodus_worker.py` says so). It ends:

```python
    except Exception as exc:
        logger.debug("agent tool plugin load skipped: %s", exc)
```

**When that load fails, nothing above DEBUG says so, and the run continues on a registry holding
only the runtime's own syscalls** — 24 of 91 in our stack. What the caller then sees is:

```
"error": "Unknown syscall: 'sys.v1.analytics.get_reasoning_recommendation'"
```

…for a syscall that is correctly registered and present in the parent process. The reasoning
workflow then took its designed fallback to Python, so the *only* remaining evidence was a
missing `_via` key on the result.

### The actual cause, for illustration

`ModuleNotFoundError: No module named 'apps'` — the worker is spawned as
`subprocess.run([sys.executable, worker_path])`, so `sys.path[0]` is the worker's own directory
and the inherited cwd is **not** on `sys.path`. Our app package was not pip-installed in that
venv, so `load_plugins()` could not import it.

**That part is ours, and it is fixed on our side** (`pip install -e .[test]`). We are not asking
you to change the spawn. The ask is only that the failure be legible when it happens.

### What we would like

1. **Raise the level to `warning`** — a plugin-load failure in the one process that needs plugins
   is not a debug detail. Everything needed is already in `exc`.
2. **Include what was being loaded** (manifest path or profile), so the message names the gap.
3. **Optionally**, make the resulting degradation visible at the point of use: an "Unknown
   syscall" error when the app plugin stack failed to load could say so. `dispatch_worker_syscall`
   already knows both facts.

None of this changes behaviour — the fallback is correct and should stay. It is one log line at a
level someone will actually see.

### Why this sits with (a) and (b)

All three are the same shape: a failure the runtime already knows about, arriving somewhere it
cannot be read. In (a) an operator cannot see the message at all; in (b) a caller gets a 500 and a
parser's internal string instead of a 422; in (c) the message exists, is accurate, and is emitted
one level below anywhere anyone looks. None needs new behaviour — just the information already in
hand, surfaced where it is useful.

---

## FR-24 — `nltk==3.10.0` is an exact pin, and it is now a published CVE ✅ SHIPPED in 2.7.0

**Closed 2026-09-02, one day after filing.** `aindy-runtime` 2.7.0 pins `nltk==3.10.3`
(runtime commit `4a9fea9`, "deps: bump nltk 3.10.0 -> 3.10.3"), which clears
`PYSEC-2026-3726` / `CVE-2026-62383`. Adopted here in
`docs/runtime/RUNTIME_2_7_0_UPGRADE.md`. The ask below — relax the exact pin to admit the
patched line — is exactly what landed.

Upstream also closed the reporting gap that let this sit unseen: `pip-audit` now runs on
pushes to `main`, not only on pull requests. It previously gated every PR into `main` and
never gated `main` itself, so a newly published advisory could redden an unchanged branch
with nothing surfacing it for up to a week. That is precisely what happened on
2026-08-31.

**One thing did not go away, and it is not this FR.** 3.10.3 carries a *different*
advisory — `PYSEC-2026-3740` / `CVE-2026-81726` — which has **no fix released**. So our
`Security Audit` is still red-by-default until exempted, but for a new and unfixable
finding rather than this one. We now carry that as a documented ignore, assessed against
our own call sites rather than copied from the runtime's exemption: the runtime's first
ground is that it never imports nltk, and **we do**
(`apps/search/services/seo_services.py:7`). Reasoning in
`RUNTIME_2_7_0_UPGRADE.md` §3 and in the workflow comment.

Do not resolve that by pinning nltk back to 3.10.0 — that reintroduces the fixed
vulnerability this FR was about.

### Original entry (2026-09-01) — retained

**apps-monolith ref:** found 2026-09-01 while triaging a Dependabot backlog. This is the
first runtime dependency pin to turn our `main` branch red on its own.

### Symptom

`Security Audit` on `main` went from green (2026-08-24) to red (2026-08-31) with no app
change in between — the advisory was published into the window:

```
Name Version ID              Fix Versions Description
---- ------- --------------- ------------ -----------
nltk 3.10.0  PYSEC-2026-3726 3.10.2       nltk versions before 3.10.2 contain a symlink-based
                                          arbitrary file read vulnerability in IPIPANCorpusReader
                                          methods that bypass nltk.pathsec validation entirely.
```

It is now also the only red check on every unrelated PR, which is the expensive part —
`pip-audit` runs on the resolved tree, so a CI-config bump (#252) and an npm-only
bump (#251) both showed a failing "Python Dependency Audit" that neither one caused.

### Why we cannot fix this on our side

`nltk` is not ours. It is not in `pyproject.toml` — our direct dependencies are
`aindy-runtime`, `aindy-sdk`, and `anthropic`. It arrives entirely through the runtime,
and the pin is **exact**:

```
$ python -c "import importlib.metadata as md; print(md.distribution('aindy-runtime').requires)"
... 'nltk==3.10.0', 'textstat==0.7.13' ...
```

Confirmed against the published metadata for the version we pin (`aindy-runtime>=2.6.0,<3.0`):

```
$ curl -s https://pypi.org/pypi/aindy-runtime/2.6.0/json | jq '.info.requires_dist[] | select(test("nltk"))'
"nltk==3.10.0"
```

`==` leaves no room. Adding `nltk>=3.10.2` to our `pyproject.toml` produces a resolver
conflict rather than an upgrade, so there is no app-side remedy that is not a lie to the
resolver or a suppression of the finding.

### Ask

Relax the pin to admit the patched line. `3.10.2` is the advisory's stated fix; `3.10.3`
is current:

```diff
- nltk==3.10.0
+ nltk>=3.10.2,<3.11
```

`textstat==0.7.13` is worth the same look while the file is open — it depends on `nltk`
too, and an exact pin there will constrain the same resolution.

### What we are doing in the meantime

Nothing that hides it. We are **not** adding `--ignore-vuln PYSEC-2026-3726` to
`.github/workflows/security-audit.yml`; the finding is real and reachable
(`apps/search/services/seo_services.py` imports `nltk` directly), and an ignore entry
outlives the memory of why it was added. We are merging around the red check by hand and
treating this FR as the fix. If the runtime bump is going to take more than a release
cycle, tell us and we will add a **dated, FR-referencing** ignore rather than keep
merging past a red gate.

### Note for us, not the runtime

`apps/search/services/seo_services.py` imports `nltk` without declaring it — we get it
transitively from the runtime. That is our bug regardless of how this FR lands, and it is
why the CVE is reachable from app code at all. Tracked separately.

## FR-23 — `/observability/system` reports 0 syscalls and 0 tools while 90 and 16 are live ✅ SHIPPED in 2.12.0

**Closed 2026-09-12.** The route now counts `SYSCALL_REGISTRY` and `TOOL_REGISTRY` — the
registries the dispatcher and the run actually read — and adds `run_tool_provider_run_types`
(new `registry.list_run_tool_provider_run_types()`). The two seams that caused it,
`platform_layer.register_syscall` and `register_agent_tool`, now emit `DeprecationWarning`
naming the live replacement; nothing in `apps/` calls either (0 warnings at boot). Expect the
operator dashboard to jump from 0 to the live totals (~98 / 16) after the rebuild — verify in
the container, the route is admin-gated and not served by the unit fixture
(`RUNTIME_2_12_0_UPGRADE.md` §5).

### Original entry (2026-08-22) — retained


**apps-monolith ref:** found 2026-08-22 while measuring the syscall vocabulary for a CLI-ownership
question. Two separate causes, one visible symptom, and the symptom is a confident wrong number on
an operator surface.

### Measured on a full 16-app boot

| `GET /observability/system` → `registry` | reports | actual |
|---|---|---|
| `syscall_count` | **0** | **90** (`AINDY.kernel.syscall_registry.SYSCALL_REGISTRY`) |
| `tool_count` | **0** | **16** (`get_tools_for_run('agent')`) |

`observability_router.py:491` computes both from `platform_layer.registry`:
`sum(1 for _ in iter_syscalls())` and `sum(1 for _ in iter_agent_tools())`.

### Cause 1 — two functions named `register_syscall`, and the dispatcher reads only one

`platform_layer/registry.py:482` validates the handler and stores it in `_syscalls`. **The
`SyscallDispatcher` never reads that dict** — `syscall_dispatcher.py:365,386` resolve against the
kernel `SYSCALL_REGISTRY`. Every app registers through
`AINDY.kernel.syscall_registry.register_syscall`; `_syscalls` is empty after a full boot.

So `platform_layer.register_syscall` is a seam that accepts registrations, validates them, and
routes them nowhere a call can reach. Its only consumer is the metric above, which is why the
symptom is a zero rather than silence. Worth noting our own `CLAUDE.md` documented the
platform_layer path as the one to use — corrected on our side the same day.

### Cause 2 — the tool metric counts the extension model nobody uses

Two models coexist in the same file: static `register_agent_tool` → `_agent_tools` (walked by
`iter_agent_tools`), and `register_run_tool_provider` → `_agent_run_tools[run_type]`, a callable
resolved by `get_tools_for_run`. **No app in this repo uses the static form**; both that do register
tools use the provider. So `iter_agent_tools() == 0` is accurate about that dict and wrong as
"tool_count".

### The ask

1. **Point the metric at the live sources** — `len(SYSCALL_REGISTRY)` and the resolved provider
   count. Smallest possible fix, and it stops an operator surface asserting zero.
2. **Decide what `platform_layer.register_syscall` is for.** If it is a legacy seam, deprecate or
   delete it; a validating function that routes nowhere is worse than an absent one, because it
   accepts work silently. If it is intended, wire it into dispatch.
3. **Same question for `register_agent_tool`.** Two extension models where one is unused is a choice
   worth stating, not an accident to preserve.

### Why we are not fixing it ourselves

`AINDY/` is yours, and the surface that displays these numbers is the operator dashboard in FR-21 —
a repo boundary this reporting already sits across. We render what the endpoint returns.

### What we are NOT claiming

- **Not that syscalls are broken.** Dispatch works; 90 are registered and reachable. This is a
  reporting defect plus an unwired seam, not a functional one.
- **Not that the provider model is wrong.** It is the one in use and it works. Only that a metric
  counting the other one reads as "no tools are registered".

---

## FR-22 — 51 runtime routes are documented in our reference and guarded by nobody ✅ CLOSED in 2.6.0 — and our premise was wrong

> **Amendment, 2026-08-23.** Shipped: `AINDY/route_inventory.json` now ships inside the wheel and
> is contract-tested upstream in both directions. The runtime gave us something better than the
> guard we asked for — a machine-readable inventory we can *subtract* from our booted surface to
> derive the app-owned set, instead of curating one by hand.
>
> **The request also rested on a premise that is false, and it was ours.** We assumed `/apps/*`
> marked the ownership boundary. Read from the installed wheel: the inventory has **126 entries, of
> which exactly 35 are under `/apps/*`** — `/apps/memory/` (22) and `/apps/coordination/` (13). So
> `scripts/check_api_reference.py`, scoped to `APP_PREFIX = "/apps/"`, has been enforcing over 35
> runtime-owned routes all along, and of the 265 `/apps/*` entries in our reference **230 are
> genuinely ours**.
>
> One small correction back: the 2.6.0 handoff describes the 35 as "coordination, memory, agent".
> There are no `agent` routes in the file.
>
> Follow-up on our side is rewiring the guard onto the inventory, tracked in
> `RUNTIME_2_6_0_UPGRADE.md` §6 — not here.

### FR-22 — original request, as filed 2026-08-22 (🟡 drift at the time)

**apps-monolith ref:** found 2026-08-22 while restructuring `docs/`. Small, and the cheapest of
the requests filed this week.

### What exists

`docs/api/API_REFERENCE.md` is titled *"App HTTP REST API Reference"* and is guarded by
`scripts/check_api_reference.py`, which boots the app profile and diffs the live route tree against
the document. That guard enforces **`/apps/*` only** — `APP_PREFIX = "/apps/"`.

The document also carries **~51 runtime-owned entries**: 43 `/platform/*`, 5 `/health`, 2 `/auth`,
1 `/ready`. The guard's own docstring calls them "a curated inventory". They are useful — app
developers call these routes and want one place to look them up — but **nothing checks them.**

So the file has two halves with very different guarantees: the app half cannot drift without CI
failing, and the runtime half can drift silently for months and nobody finds out until a developer
follows a stale entry.

### The ask

**Guard your own surface.** Whatever shape suits you — publish a machine-readable route inventory
we can diff against, or run the equivalent of `check_api_reference.py` upstream and let us pin to
its output.

We are deliberately **not** proposing to extend our guard to cover your routes. That is the mistake
FR-20 documents: when this repo notices a runtime-owned problem, building an app-side enforcement
mechanism around it makes the app responsible for policing a surface it does not own, and the real
issue stops being visible to the people who could fix it.

### What we are NOT claiming

- **Not that the entries are wrong today.** They were verified accurate on 2026-07-05. The point is
  that nothing would tell us if they stopped being accurate.
- **Not asking you to take the document.** The app half belongs here. Only the guarantee is missing.

---

## FR-21 — the operator surface has been rebuilt app-side, next to yours; we would like to retire ours ✅ SHIPPED in 2.6.0 (#522)

**Closed upstream in 2.6.0 (2026-08-22, #522)** — Webhooks and Dead-Letter Queue panels landed in the runtime's own operator console, which is what this asked for. Recorded here 2026-09-16 (reconciliation); the entry below is the filing as sent.

**apps-monolith ref:** found 2026-08-22 while auditing why a runtime-verification phase produced
almost entirely app-side fixes. This is the largest single instance, and it is offered as a
handover, not a complaint.

### What exists

The runtime ships and serves an operator SPA: `GET /platform/` returns 200 from
`AINDY/platform/dist`, titled *"A.I.N.D.Y. Platform"*.

This repo independently grew a second one — `client/platform.html` → `client/src/PlatformApp.tsx`,
titled *"AINDY Platform"*: **5,949 lines across 13 components and 12 routes.**

| Panel | Lines | Shipped |
|---|---|---|
| `FlowEngineConsole` | 1678 | flows/runs |
| `AgentConsole` | 862 | #164 (envelope fixes) |
| `RippleTraceViewer` | 767 | |
| `AgentRegistry` | 659 | #159 |
| `ObservabilityDashboard` | 454 | |
| `AgentApprovalInbox` | 286 | |
| `ExecutionConsole` | 269 | #168 — execution-graph traces |
| `DeadLetterQueuePanel` | 202 | #169 — Replay / Delete / Drain |
| `WebhooksPanel` | 180 | #170 — full CRUD |
| `AdminUsers` | 129 | #169 — admin promotion |
| `PlatformNav` | 83 | #163 — 7 of 8 panels had no navigation before this |

Every write action is confirm-gated, and the frontend suite covers the DLQ and webhook panels.

### Why we are raising it rather than continuing

Checked against your served bundle (332 KB) on 2026-08-22: **zero occurrences of `webhook`,
`dlq`, `dead-letter`, or `drain`.** So these are not duplicated implementations of panels you
already have — they are operator capabilities the runtime's own surface does not currently expose,
built in the wrong repo because that is where the walk happened to be standing.

The surfaces they drive are **runtime-owned**: the dead-letter queue, the flow engine, webhooks,
the agent registry, admin promotion. An app repo should not be the place an operator goes to drain
a runtime DLQ.

### The ask

**Adopt whichever of these belong to you, and we will retire ours.** We are explicitly volunteering
to delete `client/src/components/platform/` and the `/platform/*` routes from this repo once the
equivalent lands in the runtime's SPA — that is the outcome we want, not dual maintenance.

Take them panel by panel; there is no need for a single cutover. We can supply the components, the
API shapes each was built against (every one was verified against live `curl` output, not fixtures
— see FR-17's neighbour note), and the test suites.

### What we are NOT claiming

- **Not that your SPA is wrong.** We never established which surface is canonical, and that
  ambiguity is the actual defect. This request is to settle it.
- **Not that all 13 belong to you.** `RippleTraceViewer` reads an app domain and probably stays
  here. The DLQ, flow engine, webhooks, registry and admin panels are the clear runtime ones.
- **Not urgent for correctness.** Both surfaces work. The cost is duplication, drift, and an
  operator who has to know which URL is the real one.

---

## FR-20 — `route_execution_guard` replaces a deliberately raised 4xx with an opaque 500 ✅ SHIPPED in 2.6.0 (#520)

**Closed upstream in 2.6.0 (2026-08-22, #520)** — a route's deliberate 4xx is no longer replaced by a 500. Our CI guard against the pre-pipeline-raise shape (`pre-pipeline-raise-500s`) stays as belt-and-braces. Recorded 2026-09-16; the filing follows.

**apps-monolith ref:** observed 2026-07-22 (frontend walk item 3), filed 2026-08-22 after noticing
we had built a CI guard against it instead of asking.

A route that raises `fastapi.HTTPException` **before** entering the execution pipeline has its
status replaced: the guard catches every exception — including `HTTPException`, which is legitimate
control flow — and converts it to a `RouteExecutionViolation` (500). Your own log names the
condition exactly: `endpoint raised HTTPException before pipeline entry`.

**The violation is ours and we accept that.** `masterplan_router.py` disagreed with itself —
`lock_from_genesis` entered the pipeline, `get_masterplan` did not. We now enforce it in CI
(`scripts/check_route_pipeline_contract.py`).

**The ask is narrow: preserve the raised status while still recording the violation.** A stale
masterplan link should 404. Today it 500s, so the user-visible symptom of an app contract slip is
an *incorrect status code* rather than a logged violation — and the empirical sweep is the only
reliable detector, because file-level static analysis cannot find it (every file that raises also
uses the pipeline; the violation is per route).

**What we are NOT claiming:** not that the contract is wrong, and not that the guard should stop
firing. Only that a caught `HTTPException` already carries an intended status, and discarding it
loses information nobody gains from losing.

---

## FR-19 — an enveloped and a bare response share one URL space, with nothing to tell them apart ✅ runtime half SHIPPED in 2.6.0 (#521) · 🟡 client half is `@aindy/ui-kit`'s (not this repo's)

**Runtime half closed in 2.6.0 (2026-08-22, #521)** — every response whose body *is* the canonical execution envelope now carries `X-AINDY-Envelope: v1`, exactly the discriminator this asked for.

**Client half — corrected 2026-09-16: it is `@aindy/ui-kit`'s, not this repo's.** This entry said
*"a ui-kit change, ours to make"*; the owner's ruling is that the ui-kit is the runtime's UI
(`Masterplanner25/aindy-ui-kit`, consumed here as a published package, `^2.0.0`). Read at HEAD of
that repo (2.0.0): `src/api/_core.js:65 unwrapEnvelope(response)` decides by shape —
`"data" in response` — and **never sees a header at all**: `authRequest` hands it the parsed body.
So adopting the discriminator is a change inside the kit's request core (read
`X-AINDY-Envelope` off the response, carry it to the unwrap), which no consumer can make from
outside. **The ask is filed as FR-37** — passbacks to the runtime side go through this register,
not the kit's repo.

**What stays ours, when that lands:** bump `@aindy/ui-kit` and delete the per-route unwrap
workarounds in `client/src/api/*.js` — a cleanup with no decision in it. Until then the
workarounds are how the client copes, and they are correct. The original filing follows.

**apps-monolith ref:** filed 2026-08-22. This was **the dominant defect class of the entire live
verification phase** and — the reason it is worth your time — it was never raised with you. Five
separate defects on five surfaces, ~40 `safeMap prevented crash` lines inside `@aindy/ui-kit`, and
56 references across our walk log. We fixed it eleven times in client code and asked you zero
times.

### The contract as it stands

Only routes that go through the execution pipeline return the `{status, data, ...}` envelope.
Everything else returns a bare body. Both live under the same `/apps/*` URL space, and **nothing
in the response distinguishes them**.

So every consumer must carry per-route knowledge of whether that route happened to enter a
pipeline. Our client did not: 3 of 11 API modules unwrapped, 8 did not. The failure signature is
brutal to debug — an object has no `.length`, so the empty-state branch does not fire either, and
the surface renders blank with no error at all.

A blanket unwrap is not available as a workaround: applying it indiscriminately corrupts any plain
response that legitimately carries a `data` key.

### The ask, in preference order

1. **Envelope everything under `/apps/*`** — one shape, no per-route knowledge required.
2. **Failing that, make it detectable** — a header or a stable envelope marker a generic client
   helper can branch on, so the knowledge lives in one function instead of in every module.

Either removes an entire defect class rather than another instance of it.

### What we are NOT claiming

**The inconsistency is substantially ours.** Whether a route enters the pipeline is an *app*
decision, and ours were inconsistent — the same root as FR-20. Making every `/apps/*` route enter
the pipeline is work we can do, and should.

But the *consequence* is a contract question only you can settle: two response shapes sharing a URL
space with no discriminator. Even with our side perfectly consistent, a client still has to know
which routes are enveloped, and there is no way to find out except by trying.

---

## FR-18 — every liveness probe persists a full health snapshot, and it is now 99.6% of the database ✅ SHIPPED in 2.6.0 (#517) · retention half = runtime `SYSEVENT-RETENTION-1`

**Closed upstream in 2.6.0 (2026-08-22, #517)** — a liveness probe no longer persists a full health snapshot; the growth stopped at the source. The retention half (what to do with the rows that exist) is the runtime's `SYSEVENT-RETENTION-1`, tracked on our side as `HEALTH-EVENT-VOLUME-1`. Recorded 2026-09-16; the filing follows.

**apps-monolith ref:** found 2026-08-22 while taking a routine `pg_dump` before a runtime upgrade.
The dump would not finish; the reason turned out to be worth a report on its own.

### What we measured

On a **local dev stack with four user accounts and no real traffic**, `system_events` is
**3653 MB across 183,604 rows** — against a total database size of 3795 MB. One event type
accounts for nearly all of it:

| type | rows | payload total | first | last |
|---|---|---|---|---|
| `health.liveness.completed` | **120,444** | **3317 MB** | 2026-07-19 | 2026-08-22 (still writing) |
| `autonomy.decision` | 25,377 | 6320 kB | | |
| `watchdog.scan.completed` | 16,648 | 2471 kB | | |

3528 MB of the table is TOAST, and `n_dead_tup` is **0** — this is not bloat and not a missing
autovacuum. It is live, intended data.

### The mechanism

`AINDY/routes/health_router.py:157`:

```python
def _emit_health_event(payload: dict) -> None:
    event_db = SessionLocal()
    try:
        emit_system_event(db=event_db, event_type="health.liveness.completed",
                          payload=payload, required=False)
    finally:
        event_db.close()
```

The `payload` persisted is the **entire health response** — 26 top-level keys including
`trusted_python_execution`, `deployment_contract`, `plugin_sandbox_attestation`,
`extension_execution_posture`, and the full plugin inventory. A row stores ~28 kB compressed;
`trusted_python_execution` alone is ~52 kB uncompressed.

The driver is the **container healthcheck**, which is simply `curl --fail --silent
http://localhost:8000/health` on a **15s interval** — the interval the runtime's own recommended
compose shape uses. That is 5,760 writes/day, each opening its own `SessionLocal`. Measured growth
over the 34 days above is **~98 MB/day, ~3 GB/month**, unbounded, with no retention policy.

### Why this is filed as a defect rather than a preference

The content is near-constant. Sandbox posture, deployment contract and plugin inventory do not
change between two probes 15 seconds apart, so effectively the same 28 kB is rewritten 5,760 times
a day. Three concrete costs:

1. **It swamps the signal.** `system_events` is where FR-15 and FR-17 are investigated. 65% of its
   rows are liveness snapshots.
2. **It makes backup and restore impractical.** A plain `pg_dump` passed 4.3 GB and was still
   running; `--exclude-table-data=system_events` produces **17 MB**. The real data is 0.4% of it.
3. **It is a continuous write load on the one thing that must stay up.** A 28 kB insert every 15s
   is WAL, checkpoint work, and page cache on every deployment, including small hosts.

### The ask

Stop persisting a full snapshot per probe. Any of these would resolve it, in our order of
preference:

1. **Emit on change only** — persist when health state or posture actually changes, not per probe.
2. **Make persistence opt-in** (env flag, default off), so a liveness probe is a read by default.
3. **Persist a digest** — status, degraded domains, and a hash of the posture blob, with the full
   snapshot available from the endpoint on demand.

A retention/prune policy for `system_events` would be welcome regardless, but it is a mitigation,
not a fix: the write rate is the problem.

### What we are NOT claiming

- **Not proven to have caused anything.** This stack has a separate, undiagnosed postgres
  crash-restart pattern — 11 cluster reinitialisations on 2026-08-22 alone, every one reported as
  `exited with exit code 2` and never `signal 9`, so the kernel OOM-killer is not the visible
  cause. The liveness writes are a plausible contributor to IO and checkpoint pressure —
  checkpoints on this host have measured 21s — but we have **not** established a causal link and
  are not asserting one.
- **Not a regression.** Present since at least 2026-07-19, across several runtime minors.
- **Not necessarily wrong to emit the event at all** — only to persist the whole snapshot every
  15 seconds.

### What we are doing app-side meanwhile

Raising the api healthcheck interval in our compose, and pruning historical
`health.liveness.completed` rows. Both are mitigations of write *rate* and accumulated volume; the
per-probe snapshot itself is runtime-owned.

---


## FR-17 — `async_job_service` emits `execution.started` outside a pipeline, so the gate eats it ✅ SHIPPED in 2.6.0 (#518)

**Closed upstream in 2.6.0 (2026-08-22, #518)** — async jobs now record that they started and finished. Recorded 2026-09-16; the filing follows.

**apps-monolith ref:** found 2026-08-16 while verifying the 2.3.0 upgrade on a live stack. Small,
non-fatal, and adjacent to something you just fixed for the same reason.

### What we see

```
WARNING [AsyncJob] Emitting execution.started trace=af07e912-… encountered unexpected error:
        ExecutionContract violation: execution event 'execution.started' emitted outside …
```

Source: `AINDY/platform_layer/async_job_service.py:421`. Caught and logged, never raised — so
nothing breaks. But the event **is not recorded**, which means an async job execution has no
`execution.started` row in `system_events`.

### Why it is worth a line

This is the *same* constraint you described in `APP_HANDOFF_v2.2.0.md` §2 when explaining why the
new event is `scheduler.queued` and not the `execution.queued` we asked for:

> *"The execution-contract gate raises for any `execution.*` event emitted outside a pipeline, and
> the two hottest enqueue callers … have no pipeline active."*

You named the event-bus subscriber thread and wait expiry. **`async_job_service` looks like a
third caller in the same position**, still emitting an `execution.*` name from outside a pipeline
— so the gate discards it exactly as designed.

The cost is observability, and it is the specific kind that cost us three hours on FR-15: a trace
timeline with a silent gap where the work actually started. `apps/*/bootstrap.py` registers async
jobs in four domains (`agent`, `arm`, `masterplan`, and others via `register_async_job`), so this
path is live here.

### The ask

Either give the async-job path a pipeline context before it emits, or rename to a
non-`execution.*` event the way `scheduler.queued` was named — whichever matches the intent. If
the event is genuinely not a pipeline execution, the second is presumably right.

### What we are NOT claiming

**We cannot date it.** Observed on a fresh 2.3.0 container with only 2 occurrences; the 2.1.0
container it would be compared against is gone. **This is not offered as a 2.3.0 regression** —
only as something visible now, on a path your §2 explanation predicts.

---

## FR-16 — `nodus-lang==4.1.0` is an exact pin, so we cannot take 4.2.0 ✅ CLOSED in 2.3.0

**Shipped the same day it was filed.** `aindy-runtime==2.3.0` declares
`Requires-Dist: nodus-lang==4.2.0`. Verified locally: upgrading the runtime pulled
`nodus-lang-4.2.0` in the same transaction.

The pin stays **exact** — defensible for a language runtime, and the runtime team's position is
that this makes prompt bumping their obligation rather than our problem. They reproduced our block
first (an editable install *downgraded* 4.2.0 back to 4.1.0) rather than taking the report on
faith.

They also ran a check we did not think to ask for: `GUEST-CONFINE-1` makes guest confinement
depend on **VM constructor arguments**, so a silently renamed argument during a language bump
would leave the guest unconfined while every VM-mocking test still passed. Verified against the
real VM — all three flags present, all 31 gated builtins still refused.

**Our `#376` question stands open, and they explicitly declined to answer it** rather than guess.
The resume-path fixes present as *"`ok: true` with the result keys missing"*, matching
`run_reasoning_apply` returning `{'data': {}}` — which `CLAUDE.md` attributes to the Nodus 45s
hard limit. **Now re-testable, and worth doing before treating that note as the whole story.**

---

### Original filing (2026-08-16) — retained for context

### FR-16 — original request, as filed (🟡 dependency at the time)

**apps-monolith ref:** found 2026-08-16, the day `nodus-lang==4.2.0` was published.

### The block

`aindy-runtime==2.2.0` declares:

```
Requires-Dist: nodus-lang==4.1.0
```

An **exact** pin, not a range. We do not depend on `nodus-lang` directly — it reaches us only
through the runtime — so there is no app-side change that can adopt 4.2.0. `pip install
nodus-lang==4.2.0` succeeds and leaves the environment inconsistent with the runtime's own
declared requirement, which is worse than a clean refusal.

### Why we want it — this release fixes things on a path we run

We execute `apps/analytics/nodus/reasoning_apply_v1.nd` through `run_nodus_workflow`
(`AINDY_REASONING_NODUS_NATIVE`, still soak-gated). 4.2.0's **#376** is four causes behind one
intermittent failure on exactly that path:

- a `RuntimeService` sweeper **adopted every non-terminal run in the store** every 500ms,
  including runs it never created, rebinding the graph to its own throwaway VM
- `LocalWorkflowStore.list_runs()` scanned **without the store lock**, and on Windows
  `os.replace` onto an open path fails with `[WinError 5]` and the record is lost — POSIX
  permits it, which is why it never showed in CI
- **resume ran under a 200ms wall-clock budget** sized for running a script, while a resume first
  reads state, reads checkpoint and recompiles the stored source. New `RESUME_TIMEOUT_MS` (30s)

> **The signature is one we have seen.** #376 presents as *"a resume returning `ok: true` with the
> result keys missing."* `CLAUDE.md` documents `run_reasoning_apply` returning `{'data': {}}` with
> no `_via`, which we attributed to the Nodus 45s hard limit under load. That attribution may be
> right and may be incomplete — **we are not claiming #376 explains it**, only that the signatures
> match and both are load-dependent. Worth re-running the nodus tests once 4.2.0 is reachable,
> before assuming the 45s note is the whole story.

### The ask

Bump the pin to `nodus-lang==4.2.0`, or relax it to a compatible range (`>=4.2,<5`) if the
language's own compatibility policy allows. Either unblocks us; the range is preferable only if
upstream is confident about it, since an exact pin is a defensible choice for a language runtime.

### What is NOT a problem

4.2.0's breaking change — *"every error now reports the resolved absolute path"* — **does not
affect this repo.** Nothing here parses Nodus stderr or matches on error-location strings
(grepped 2026-08-16). The two known issues shipped with 4.2.0 (`try/finally` without `catch`, and
closures capturing a top-level loop body) are compile-time failures, and our one `.nd` uses
neither construct.

---

## FR-15 — a request can wait ~3 minutes to enter the execution pipeline ✅ CLOSED by the runtime in 2.49.0 (DEC-157); **confirmed by us 2026-12-28**: no gap in any Genesis turn since thread mode became the default (§ "Our confirmation", below). (b) and (c) shipped in 2.2.0

**Mechanism found and confirmed — it is not a hypothesis any more.** From
`APP_HANDOFF_v2.2.0.md` §2:

`_scheduler_heartbeat_tick` is the only thing that drains the scheduler queue. It runs on a
**1-second APScheduler job with `max_instances=1`** and dispatched each item **synchronously**,
because `_decide_mode()` returns `INLINE` for everything: Rule 2 short-circuits Rules 4 and 5
when `AINDY_ASYNC_HEAVY_EXECUTION` is false, which is the default. **The entire async path —
including "high-priority work should never block a request thread" — was unreachable by
default.** Demonstrated across all eight type × priority combinations.

Our `maximum number of running instances reached (1)` log was not a side-symptom; it was the
queue being blocked, printing once per starved second. **And it predates 2.1.0** — the caution
about not attributing this to the upgrade was correct.

| Ask | Status |
|---|---|
| **(a)** confirm a single-slot serialisation | ✅ Confirmed, and it is default-on |
| **(b)** emit something while queued | ✅ **Shipped** — `scheduler.queued` SystemEvent with `queue_depth`, plus `aindy_scheduler_queue_wait_seconds` bucketed to 300s |
| **(c)** bound the wait | 🟡 **Partial** — not bounded, but wait firing moved to its own job and thread |

**Why it is `scheduler.queued` and not the `execution.queued` we asked for:** the execution-contract
gate raises for any `execution.*` event emitted outside a pipeline, and the two hottest enqueue
callers have no pipeline active. Our requested name would have raised in exactly the paths that
matter. Good catch on their side.

**(c) also fixed a correctness bug we had not noticed.** `tick_time_waits()` lived inside
`schedule()`, so a slow execution skipped the next tick and **no time-based wait fired** — a flow
parked on a timer stayed parked because an *unrelated* flow was busy. That shared tick is also why
`/health` died at 2.7 cores for 13 minutes.

### What remains is ours: `AINDY_ASYNC_HEAVY_EXECUTION`

Dispatch still runs INLINE by default, so work still queues behind a single 1s tick. 2.2.0 makes
that wait **visible** and stops it starving timers and health; it does not remove it. The
remaining step is flipping `AINDY_ASYNC_HEAVY_EXECUTION=1`, which routes
`flow`/`agent`/`nodus`/`job` to threads. Per the standing split, **soak happens here, not
upstream** — a deliberate handoff, not an omission.

### Our confirmation, 2026-12-28 (runtime 2.49.0 asked for it)

The runtime closed FR-15 in DEC-157 because its thread-mode fix has been the default since 2026-09-01. We read every
Genesis turn in `system_events` on the server, read-only:
- **10 turns since 2026-09-01.** From `genesis.message.started` to `execution.started`: 0.0 to 10.4 s. To completion:
  3.9 to 10.7 s. The defect's gap was 177 s.
- The longest of those turns, about 10 s, are the five on 09-05, when the recalculation was still queued on the turn.
  The five on 09-16, after #294 removed it, are 3.9 to 4.6 s.
- **There have been no Genesis turns since 2026-09-16**, so nothing newer exists to measure. A fresh turn can't be run
  while the OpenAI credits are out (from 2026-12-25).

`AINDY_ASYNC_HEAVY_EXECUTION`, the step this entry called ours, was never taken; the server runs it `false`
(`EXECUTION_MODE=thread`). It wasn't needed to remove this gap: the scoring work it would have moved off the slot was
removed from the turn instead (`DEFECT_GENESIS_MESSAGE_LATENCY.md` §9). It stays off. Nothing has shown a need for it.
### Their correction to our write-up — verified, they are right

We cited `apps/automation/flows/flow_definitions.py:254` for the synchronous
`sys.v1.analytics.execute_infinity` amplifier. **254 is the decorator line; the syscall appears at
258, 375 and 554 — three call sites, not one.** Confirmed by grep 2026-08-16. Removing one by
line number would have left two.

---

### Original filing (2026-08-16) — retained for context

### FR-15 — original request, as filed (🔴 defect at the time)

**apps-monolith ref:** found 2026-08-16 driving a Genesis session to lock. Full writeup and
reproduction: [`DEFECT_GENESIS_MESSAGE_LATENCY.md`](../verification/DEFECT_GENESIS_MESSAGE_LATENCY.md).

### What we measured

On `aindy-runtime==2.1.0`, single user, no other traffic. Event timeline from `system_events` for
one Genesis message request (total wall time 184s):

```
external.call.completed   06:00:43.180   ← 4 LLM calls, 3.7s total
execution.started         06:03:40.561   ← 177.4s gap, ZERO events recorded
flow.node.* … execution.completed        ← the entire flow: ~0.9s
embedding.started         06:04:09.472   ← a further 26.3s gap
```

**The work is fast. The waiting is the whole cost.** 177 seconds elapse between the app handing
off and `execution.started`, and nothing is emitted in that window — so from the outside the
process looks hung rather than queued.

Across five identically-shaped calls latency was 5.4s / 18.2s / 48.8s / 22.3s / **184.1s** —
unbounded and non-monotonic. In a first episode the API pegged ~2.7 cores for **13 minutes** with
`/health` itself timing out, and needed a manual restart.

Throughout, APScheduler logged continuously:

```
Execution of job "Scheduler heartbeat tick (trigger: interval[0:00:01], …)"
  skipped: maximum number of running instances reached (1)
```

### The ask

1. **Is there a single-slot serialisation on the path into the execution pipeline?** We infer one
   from the queueing behaviour and the starved 1s heartbeat, but we cannot see inside the executor
   and are explicitly not claiming the mechanism.
2. **Emit something while a request is queued.** A `execution.queued` event, or a periodic
   "waiting on executor" log, would have turned a three-hour investigation into a one-line answer.
   Right now a queued request and a hung process are indistinguishable from the outside — which is
   the same observability shape as FR-14, where a crash loop could only be diagnosed from the
   container log.
3. **Consider a bound.** An unbounded wait with no timeout means one slow path can exhaust the
   API's ability to serve anything, including health checks.

### Our half, already identified

The app amplifies this by calling `sys.v1.analytics.execute_infinity` **synchronously on every
Genesis chat message** (`apps/automation/flows/flow_definitions.py:254`). That is ours to fix and
we will, but it only removes an amplifier — a 177s queue for one user's second chat message is not
explained by one extra syscall.

### Not attributable to 2.1.0 without further evidence

The heartbeat warnings begin during an unrelated image build on a loaded machine, ~1.5h before any
Genesis traffic. We have a documented history of misattributing load-dependent failures and are
not repeating it here.

---

## Response to v2.1.0 §6 — which scopes the UI actually needs

**Not a feature request — an answer to a question the runtime team asked**, in
`APP_HANDOFF_v2.1.0.md` §6: *"If you have a view on which scopes your UI actually needs, now is
the useful time to say so."* Answered 2026-08-15, from the client's real call surface rather than
from preference.

### Context, restated so the ask is unambiguous

Today `enforce_api_key_scope` gates API-key callers only — *"JWT users carry full trust and are
never gated by this check"* — so **an interactive browser session is more privileged than any API
key**. Scope enforcement currently reaches 8 call sites across 2 routers
(`flow.read` ×4, `memory.read` ×3, `flow.execute` ×1), which is the `HTTP-SCOPE-GAP-1` the runtime
team already tracks. This is close to greenfield, which is the good time to have an opinion.

### The finding that shapes the answer: our UI is not one caller

It is **two privilege classes sharing one JWT**, and the client already draws that line itself:
`useAuth()` exposes `isAdmin`, and `AdminUsers.jsx`, `AgentConsole.jsx` and
`AgentApprovalInbox.jsx` each bail to `<AdminAccessRequired />`. **That gate is frontend-only
today** — the token behind it carries full trust either way.

So deriving authority from the user row does not impose a new model on us. **It makes the server
enforce the boundary the UI already draws.** That is the strongest argument for the approach the
runtime team was already leaning toward.

| Class | Representative calls | Scopes |
|---|---|---|
| **Ordinary session** — Tasks, MasterPlan, Genesis, memory, search, social, identity | recall, node create/update, feedback, share, run flows | `memory.read`, `memory.write`, `flow.read`, `flow.execute`, `agent.run`, `execution.read` |
| **Admin session** — the operator console (`client/src/api/operator.js`) | `runFlow`, `resumeFlowRun`, `getFlowRegistry`, webhook CRUD, `promoteUser`, DLQ drain, execution graph | the above **+** `webhook.manage`, `platform.admin` |

**Not needed by the UI at all:** `memory.delete` (no DELETE against memory anywhere in the
client — the only client DELETEs are operator webhooks/DLQ, rippletrace sources and search
history) and `event.emit` (nothing in the client emits directly).

### Two caveats worth designing around

1. **`execution.read` conflates two questions.** "May I read executions" is a scope; "may I read
   *someone else's*" is data ownership. A scope alone will not answer the second. This is the
   same distinction that `memory_agents_list`'s owner-scoping just ran into — see
   `RUNTIME_2_1_0_UPGRADE.md` §2a.
2. **Please tie the admin scopes to the existing user-row admin flag**, not a new concept. Two
   sources of truth for "is this person an operator" is worse than none.

### On the rollout posture

Starting permissive and narrowing is right for us. The one thing that would hurt is a narrowing
step that lands without a release note — the UI would fail as scattered 403s across unrelated
screens, which reads as a frontend bug. **Name the scopes being enforced in the handoff for the
release that enforces them.**

---

## FR-14 — the recommended deploy entrypoint crash-loops on any additive runtime schema release ✅ CLOSED 2026-11-18 (exit codes and recurrence guard in 2.3.0; the README's entrypoint recipe branches on the code since runtime #983)

**Both things we asked for shipped**, and one arrived better than requested.

**Branchable exit codes.** `bootstrap-schema` now exits `0` success, `1` config error, `2` db-layer
import failure, **`3` additive reconcile required (safe to automate)**, `4` offline migration
required, `5` manual repair required. When a report indicates both, **`4` wins over `3`**, so an
entrypoint never auto-reconciles a database that needs a person. `--help` now states plainly that
a bare call under `set -e` in a container is a crash loop.

**`docker/entrypoint.sh` now branches on the code.** `AINDY_BOOTSTRAP_RECONCILE` still gates
whether exit 3 is applied automatically; the refusal path is now precise rather than opaque, and
4/5 no longer masquerade as something a flag could fix.

**The recurrence guard shipped too — the half we said was missing.** A CI job installs the
*previous* released wheel, builds its schema, installs the new build over that database, and
requires success or exit 3. That is exactly the state our own `deploy-bootstrap-guard.yml`
structurally cannot reach, for the reason recorded in this entry.

> **And they avoided the trap we fell into.** That guard passes trivially on a release with no
> schema change — where a broken guard and a clean release are indistinguishable — so it ships
> with a **negative-control job** that injects synthetic drift and requires detection, verified
> from logs rather than a green tick. That is precisely the discipline `SOAK_AUDIT_2026-08-15.md`
> concluded we lacked: a passing check on degenerate input proves nothing.

**Still open: the entrypoint-pattern half.** The runtime's own `init` scaffold still recommends
the bare form, which is what led us here originally.

**Closed 2026-11-18 (runtime #983, docs only, no release).** By then the `init` scaffold no longer called
`bootstrap-schema` at all (its Dockerfile runs `serve` only); the last place recommending the bare form was the
README's deploy section, which gave the bare command as the recipe with `--reconcile` as a footnote. It now says
never to run it bare under `set -e`, gives the exit-code table, states that **4 wins over 3**, and shows an
entrypoint that branches on the code, the same shape as our `docker/entrypoint.sh`. The recurrence half was already
evidenced by four live runtime schema steps on this stack (`0019`–`0022`) with no crash loop.

---

### Original filing (2026-08-15) — retained for context

### FR-14 — original request, as filed (🔴 upgrade-path at the time)

> **The 2.2.0 upgrade will not crash-loop, and that is not a fix.** Flagged explicitly by the
> runtime team in `APP_HANDOFF_v2.2.0.md` §6, and worth repeating here because *"the upgrade
> worked"* is the observation most likely to be mistaken for *"the defect is gone."*
>
> 2.2.0 contains **no schema change** — nothing under `AINDY/db/models/`, no migration, schema
> contract stays `2026-08-15.1`, Alembic head stays `0016`. So `bootstrap-schema` has no additive
> drift to refuse and the bare entrypoint succeeds. **The next release that adds a runtime column
> reproduces exactly what we hit on 2.1.0.** Both gates still default off upstream and the README
> still recommends the bare form.
>
> Our own mitigation is in place and unaffected: `AINDY_BOOTSTRAP_RECONCILE` (`entrypoint.sh`,
> default off) turns the crash loop into an opt-in unattended reconcile, and a refusal now prints
> the remedy. That is a local guard, not a resolution of the upstream gap.

---

### FR-14 — original request, earlier draft (🔴 upgrade-path at the time)

**apps-monolith ref:** found 2026-08-15 adopting 2.1.0, by the api container failing to start.
**Severity: this takes a deployment down**, and it will recur on every runtime release that adds
a column.

### What happened

`docker/entrypoint.sh` runs the runtime's own documented deploy command, bare, under `set -e`:

```sh
aindy-runtime bootstrap-schema        # entrypoint.sh:32
python scripts/deploy_bootstrap.py
exec "$@"                             # aindy-runtime serve
```

On 2.1.0 against an existing database it exits non-zero:

```
error: runtime-owned schema is not ready: Runtime-owned schema requires an explicit additive reconcile:
  Runtime table 'agents' is missing required column 'metadata'.
  Runtime table 'agents' is missing required column 'updated_at'.
Re-run with --reconcile for an additive column/index fix, or perform the required offline
migration before retrying.
```

`set -e` → exit; `restart: unless-stopped` → **crash loop**; `serve` is never reached. The stack
stayed down until we ran `bootstrap-schema --reconcile` by hand.

### Why this is a real gap rather than us holding it wrong

**The refusal itself is right.** A command that may run against production should not silently
`ALTER TABLE`. We are not asking for that default to change.

The gap is the combination:

1. `bootstrap-schema` is what the runtime **recommends as the deploy entrypoint command** (its
   own `--help`: *"Intended for a deploy entrypoint that splits schema ownership"*), and our
   entrypoint follows that recommendation, shaped against the runtime's `init` scaffold.
2. `APP_HANDOFF_v2.1.0.md` §1 said *"nothing to backfill and no data to prepare"* and FR-13 said
   *"purely additive, no backfill"*. Both are true **about data** and both read, to a deployer,
   as "nothing to do". The required step was not mentioned in the handoff at all.
3. So the documented upgrade path for an existing deployment is: rebuild, restart, watch it crash
   loop, read the container log to discover the missing step.

**This is the FR-8 shape again.** In 2.0.0 the verified-flag backfill did not run on a wheel
install and every user silently became unverified; here an additive DDL does not run and the
container will not boot. Different symptom, same root: *the upgrade path is not exercised on an
existing database before release.*

### The ask (runtime) — any one of these is sufficient

- **Say it in the handoff.** Cheapest fix: when a release changes runtime-owned schema, the
  handoff states "existing deployments must run `bootstrap-schema --reconcile`". A one-line
  addition to a doc we already read carefully.
- **Make it discoverable from the release, not the crash.** Have `bootstrap-schema` exit with a
  distinct, greppable code for "additive reconcile required" so an entrypoint can branch on it
  instead of dying.
- **Ship the recommended entrypoint pattern.** If the intended deploy shape is
  `bootstrap-schema --reconcile` in a container and bare `bootstrap-schema` interactively, say so
  in the scaffold — our entrypoint was modelled on `aindy-runtime init` and inherited the bare form.

### What we are NOT asking for

Auto-applying DDL by default. Whether *our* entrypoint passes `--reconcile` is our call
(`RUNTIME_2_1_0_UPGRADE.md` §7) and does not need a runtime change either way.

### Our own CI has the identical blind spot — app-side follow-up

Worth stating plainly rather than only pointing upstream. `.github/workflows/deploy-bootstrap-guard.yml`
exercises `bootstrap-schema -> deploy_bootstrap -> serve` **on a fresh database**, and it passed
on this very PR while the live stack was crash-looping.

It passes *because* the database is fresh: `create_all` builds `agents` from the new packaged
metadata, so the columns are present and there is nothing to reconcile. The guard can never see
this class of failure, because the failure only exists when a database predates the schema change
— which is the case for every real deployment and no CI run.

**The missing guard is an upgrade-path one:** boot the *previous* runtime against a fresh DB,
then bring up the *new* one against that now-existing DB. That is the shape that would have
caught FR-8 and FR-14 before either reached a running stack. Not built here; the adoption PR is
not the place for it.

### Verified

Reconcile succeeded (`ok: reconciled runtime-owned tables to packaged metadata.` /
`ok: stamped alembic_version_runtime to revision 0016.`), `agents.metadata` (jsonb, nullable) and
`agents.updated_at` (timestamptz, nullable) created, all 7 rows intact, api healthy in ~25s on
`aindy-runtime==2.1.0`.

---

## ✅ CLOSED in aindy-runtime 1.10.2 — RT-MEMTXN-LEAK-1 (verified app-side on the real wheel)

**Filed 2026-07-19; closed 2026-07-19 on `aindy-runtime==1.10.2`.** Verified against the
published wheel (api image rebuilt `--no-cache`, not a hot-patch), native-Linux stack.

| Measure | 1.10.1 | **1.10.2** |
|---|---|---|
| `POST /auth/login` | 41.9s | **0.45s** |
| `POST /auth/register` | 45.4s | **0.56s** |
| Peak idle-in-transaction on `memory_nodes` | 60 | **1** |
| `MemoryNodeDAO.recall()` reads the table | — | **yes — 18 scans, 1 held conn** |

**Sign-in is now ~93× faster and far under the 30s browser timeout. The dynamic frontend
walkthrough is UNBLOCKED.**

**How "fixed" was distinguished from "recall silently stopped running":** a fast login alone is
NOT evidence — "too fast to sample" and "never ran" look identical to a sampler. Resolved with a
sampling-independent counter: `pg_stat_user_tables` cumulative scans on `memory_nodes`, measured
before/after, plus a direct `MemoryNodeDAO.recall()` invocation. recall() executed the real path
(observable OpenAI embedding round-trip), scanned the table, and held **1** connection instead of
60. Read path is functional; it simply no longer holds transactions open.

**Observation for the runtime team (FYI, not a defect):** on 1.10.2 a login now performs
**~0 `memory_nodes` scans**, down from 60. Consistent with the fix having eliminated an N+1
per-node re-read rather than merely batching it. Flagging only so the change in read volume is
intentional and not a surprise.

### Historical record — why this took three releases

Each fix removed one "slow external call inside an open transaction" site and unmasked the next:

- **1.10.0** — memory recall's embedding. Fixed post-request *lingering* (connections drain at
  request end). Partial; within-request fan-out remained.
- **1.10.1** — the embedding job's post-commit refresh. Verified app-side as **still broken**:
  login 41.9s, 60/60 connections `idle in transaction` on `memory_nodes`, every one with
  `xact_age_s == idle_s`.
- **1.10.2** — the third site, in the recall read path itself. **Closed.**

**Verification lesson worth keeping:** sample `pg_stat_activity` **mid-request**. From 1.10.0
onward a post-request sample looks clean even while the leak is present — that is exactly what
made 1.10.0 look fully fixed. Repro/verify scripts: `scratchpad/memtxn_*.sh`.

<details>
<summary>Prior diagnosis retained (1.10.1, third site confirmed)</summary>

**Verdict at the time: a third leak site exists.** Measured on `aindy-runtime==1.10.1`
(native-Linux stack, native `docker.io` in WSL2, pgvector/pg16): **`POST /auth/login` = 41.9s**,
`/auth/register` = 45.4s. Both over the 30s browser timeout, so a real user could not sign in.

### Fresh mid-request snapshot (t+18s into `/auth/login`, on 1.10.1)

```
 count |        state        | wait_event_type | xact_age_s | idle_s | query
-------+---------------------+-----------------+------------+--------+---------------------------------
     1 | idle in transaction | Client          |       17.9 |   17.9 | SELECT memory_nodes.id, memory_nodes.content, …
     1 | idle in transaction | Client          |       17.8 |   17.8 | SELECT memory_nodes.id, memory_nodes.content, …
     1 | idle in transaction | Client          |       17.6 |   17.6 | SELECT memory_nodes.id, memory_nodes.content, …
     …  (60 rows, ages fanned 10.8s → 18.1s, none closing)
```

**Rollup — the fingerprint is 100% present:**
```
        state        | conns | xact_age_eq_idle | min_xact_s | max_xact_s
---------------------+-------+------------------+------------+------------
 idle in transaction |    60 |               60 |       10.8 |       18.1
```
**60 of 60** connections have `xact_age_s == idle_s`, all `wait_event_type=Client`, and all 60
are running the **same single query**:
```
SELECT memory_nodes.id, memory_nodes.content, memory_nodes.tags, memory_nodes.node_type,
       memory_nodes.source, memory_nodes.source_agent, memory_nodes.is_shared,
       memory_nodes.visibility, memory_nodes.u…
```

### Concurrency profile over the request
`idle in transaction` climbs 0 → 60 in ~7s, **plateaus at exactly 60 for ~33s** (t+7s→t+39s —
that flat ceiling is pool exhaustion), then drains 60 → 0 in ~6s once the request ends. The
drain is 1.10.0's fix working correctly; the plateau is the unfixed part.

### What this rules in / out
- **Not the post-request lingering** — that drains correctly (1.10.0 holds).
- **Not the embedding-job post-commit refresh** — 1.10.1 is installed and the shape is unchanged.
- **It is the recall read path itself.** Each connection opens a transaction, runs exactly one
  `memory_nodes` SELECT, then sits idle-in-transaction for that transaction's whole life. 60
  concurrent such transactions are held open across the request instead of being committed and
  returned per read.

**Corpus note (may matter for repro):** this DB has 1246 `memory_nodes`, of which **1239 have
`user_id IS NULL`** (global) and 7 are user-owned. The fan-out reproduces on a brand-new account
with **zero owned nodes**, so the recall is reading the global corpus — a fresh-account repro is
sufficient, no seeded user memory required.

**Repro (self-contained, in this repo):** `scratchpad/memtxn_probe.sh` (registers a throwaway
account, fires login, samples every 1s) and `scratchpad/memtxn_snapshot.sh` (captures the
mid-request fingerprint table above). Note the sampling must happen **mid-request** — a
post-request sample looks clean even while the leak is present, which is the trap that made
1.10.0 look fully fixed.

**What 1.10.0 fixed (confirmed app-side):** the post-request *lingering*. Leaked
idle-in-transaction connections now **drain when the request completes** — after a login,
`idle in transaction` drops back to ~2 (was lingering until the 120s idle-timeout reaped them).

**What 1.10.1 targets:** the **within-request fan-out** measured on 1.10.0 — a single
`POST /auth/login` opened **30+ concurrent** `SELECT memory_nodes …` transactions each sitting
`idle in transaction` (`wait_event_type=Client`) until the request ended → pool exhaustion →
login ~45s, over the 30s client timeout.

**Snapshot that drove the 1.10.1 fix (mid-login, on 1.10.0):**
```
count | wait_event_type | xact_age_s | idle_s | query
------+-----------------+------------+--------+--------------------------------
    2 | Client          |    6.2     |   6.2  | SELECT memory_nodes.id, memory_nodes.content, …
    2 | Client          |    5.3     |   5.3  | SELECT memory_nodes.id, memory_nodes.content, …
    2 | Client          |    4.9     |   4.9  | …   (30+ total, climbing through the login)
```
**Decisive signal: `xact_age_s == idle_s` on every row** — each connection opened a transaction,
ran exactly one `memory_nodes` SELECT, then went idle-in-transaction for the *whole* transaction.
The recall fans out per-node (or per-batch) reads onto separate connections and holds each
transaction open across the whole recall/request instead of committing/closing per read. Fix
direction: commit/close (or use a single connection / read-only autocommit) per memory read so a
recall doesn't hold N concurrent open transactions. Original diagnosis retained below.

### Impact (user-facing)
A single `POST /auth/login` (also `/auth/register`, and any memory-touching request) takes
**~40 seconds** on an otherwise-healthy native-Linux stack (native `docker.io`, real
OPENAI/ANTHROPIC keys, Claude planner default). The web client's request timeout is **30s**,
so **a real user cannot sign in** — the browser aborts before the backend responds. (The
account/session *does* get created server-side ~40s in, after the client gave up.) Every
dynamic surface is unusable through the UI. **Backend testing masked this** because curl just
waits the 40s; a browser can't.

### Root cause (diagnosed via `pg_stat_activity`, not speculated)
Snapshot taken mid-login on an otherwise-idle stack:

```
count | state                | wait_event_type | query
------+----------------------+-----------------+------------------------------------------
   61 | idle in transaction  | Client          | SELECT memory_nodes.id, memory_nodes.content, memory_nodes.tags, …
    1 | idle in transaction  | Client          | SELECT system_events.id …
```

A single login opens **~60–85 connections** that each run a `SELECT memory_nodes …` and then
sit **`idle in transaction`** with **`wait_event_type=Client`** — i.e. the runtime opened a
transaction, ran the read, and **never committed / rolled-back / closed the session**, so
Postgres holds the connection open waiting for a client command that never arrives. These
leaked connections exhaust the SQLAlchemy pool; the rest of the request then waits the full
30s `pool_timeout`, and embedding-enqueue writes fail with `QueuePool limit … reached`. Net:
~40s per request. **At rest the pool is fine** (~20 idle, 0 active) — so it is the memory
*read* path leaking **per request**, not steady-state saturation.

### Suspected code path
The memory recall/read layer — `AINDY/memory/bridge.py::recall_memories`,
`AINDY/memory/memory_scoring_service.py::get_relevant_memories`,
`AINDY/memory/nodus_memory_bridge.py::recall*` — reads `memory_nodes` on a session that isn't
committed/returned to the pool. The exact trigger on the auth path (memory recall on login /
`bootIdentity` / a post-auth event) is for the runtime team to trace; the leaked query is
unambiguously the `memory_nodes` SELECT, and the `wait_event_type=Client` state is the
abandoned-open-transaction signature.

### Not app-fixable via config (attempts, for the record)
- **Pool bump** 60 → 85 (`DB_POOL_SIZE=40`/`DB_MAX_OVERFLOW=45`, under Postgres
  `max_connections=100`): still fully exhausts — the fan-out just grows to the new ceiling.
- **Idle-in-transaction reap** `DB_IDLE_IN_TRANSACTION_TIMEOUT_MS` → 5000: *worse* — reaping
  mid-flight causes rollback/retry churn. (The app had raised this to 120000 for the nodus
  cold-start work, which *lengthens* how long these leaked connections linger — but a real fix
  must stop the leak, not tune the reaper.)

### Proposed fix direction (runtime)
Ensure every memory-node read runs inside a scoped session that is committed/closed (or a
read-only/autocommit connection returned to the pool immediately) — nothing left
`idle in transaction`. E.g. a `with session_scope(): …` wrapper (or an explicit
`db.rollback()` after read-only work), and/or routing recall through a single connection
instead of a per-node fan-out.

### Relation to existing items
Sibling of **NODUS-WARMPOOL-1** (apps-monolith `TECH_DEBT.md`): that is the embedding-*write*
fan-out exhausting the pool during agent execution; this is the memory-*read* transaction leak
exhausting it on auth. Same memory/DB-session-management surface — likely worth fixing together.

### Repro
1. Boot app-profile on a native-Linux stack (Postgres, real model keys).
2. `POST /auth/login` with valid creds; time it (~40s).
3. Mid-request: `SELECT count(*), state, wait_event_type FROM pg_stat_activity WHERE
   datname='aindy' AND state='idle in transaction' GROUP BY 2,3;` → ~60–85 rows on the
   `memory_nodes` SELECT with `wait_event_type=Client`.

</details>

---

## Shipped in aindy-runtime v1.8.0 (2026-07-18) — now an adoption tracker

**All four items are now delivered upstream** (FR-2 was already present; v1.8.0 shipped
FR-1, FR-3, FR-4). This doc flips from a *request* handoff to an *adoption* tracker. What
v1.8.0 shipped (additive/opt-in, no schema change):

- **FR-1** — `register_connector` hook + capability-enforced outbound boundary.
- **FR-3** — `NEXT_ACTION_DISPATCHED` dispatch-outcome contract.
- **FR-4 / DOCS-BUCKET-A-1** — `ERROR_HANDLING_POLICY` runtime/app split (closed).
- Plus: `setuptools>=83.0.0` (CVE-2026-59890), `nodus-lang 4.1.0`, `nltk 3.10.0`.

App floor raised to `aindy-runtime>=1.8.0,<2.0` (boot smoke green: `default-apps`,
`app_plugins_loaded=True`, `app_plugin_count=17`).

> **FR-5 shipped in aindy-runtime 1.9.0 (2026-07-18) and is ADOPTED.** `run_nodus_workflow` now takes a
> `capability_token` (so `call_tool` steps can be granted capabilities) **and** the VM's `sys()`
> resolves app-registered syscalls. Floor raised to `>=1.9.0`. App adoption done: reasoning-apply
> routes through the Nodus VM via `sys("sys.v1.analytics.get_reasoning_recommendation", …)`,
> flag-gated `AINDY_REASONING_NODUS_NATIVE` (default off) — `apps/analytics/services/reasoning/nodus_apply.py`;
> `APP-DEBT-MIGRATED-1` Nodus-native reasoning row RESOLVED. Detail below.

**App-side adoption status (FR-1…4):**

| ID | Upstream | App adoption |
|---|---|---|
| FR-1 | ✅ 1.8.0 (`register_connector`) | ✅ adopted (2026-07-18) — `if/elif` ladder replaced by `register_automation_connectors` + `dispatch_connector`; `ctx.call` for egress (`MASTERPLAN-CONNECTOR-RUNTIME-1` RESOLVED) |
| FR-3 | ✅ 1.8.0 (`NEXT_ACTION_DISPATCHED`) | ✅ read adopted (2026-07-18) — `apps/agent/agents/next_action_outcomes.py` + `GET /apps/agent/next-action/outcomes`; remaining is ops-only: soak + flip `AINDY_NEXT_ACTION_ACTING` |
| FR-2 | ✅ 1.7.0 | ✅ adopted — `reasoning_apply_v1.nd` registered at boot (see TECH_DEBT) |
| FR-4 | ✅ 1.8.0 | ✅ adopted (2026-07-18) — reciprocal cross-links updated (GOVERNANCE_INDEX L0, INVARIANTS runtime-half pointer, EVOLUTION_PLAN preamble); `DOCS-MIGRATION-2` RESOLVED |

The per-item detail below is retained as the adoption contract for each.

---

## FR-5 — `run_nodus_workflow` reaches app callables — ✅ SHIPPED 1.9.0

**apps-monolith ref:** `APP-DEBT-MIGRATED-1` (Nodus-native reasoning row) · **Status:** ✅ shipped in
aindy-runtime **1.9.0** (2026-07-18). Diagnosed by probe on 1.8.0 (below); the runtime shipped **both**
asks — `run_nodus_workflow` gained a `capability_token` param (the `call_tool` path) **and** the VM's
`sys()` now resolves app-registered syscalls (the syscall path). App adoption (flag-gated Nodus reasoning
routing) is the follow-on. Original diagnosis retained below as the adoption contract.

### The goal (app side)
Route the analytics reasoning `execution_intent` to execute on the **Nodus VM** via
`run_nodus_workflow("reasoning_apply_v1", …)` instead of the Python flow engine — the last
open item on the reasoning roadmap. FR-2 already registers the `.nd`; this is about
*executing* it.

### What works (verified 1.8.0)
`run_nodus_workflow(name, *, db, user_id, input_payload, error_policy, trace_id, initial_state)`
runs a registered flow-graph `.nd` **to a terminal state** in-process (`nodus_status:
success`); `set_state` values surface at `return["data"]["nodus_output_state"]`. The old
execute-to-completion caveat (nodus_vm §5 gates / RTR-1) is genuinely resolved. So the
executor is fine.

### The gap — neither VM call surface can reach an app callable from this entry point
A `.nd` that needs app logic must call it via one of the VM's two surfaces; **both fail**
when the workflow is launched through the public `run_nodus_workflow`:

1. **`call_tool("<app tool>", args)`** → returns
   `{"success": false, "error": "tool execution requires a capability token"}`. The tool path
   is fail-closed on a **scoped capability token** (`nodus_worker.run_agent_tool`), but the
   public `run_nodus_workflow` signature exposes **no** `capability_token` /
   `granted_capabilities` parameter. (The lower-level `nodus_execution_service` *does* take a
   `capability_token` — `nodus_execution_service.py:281,991` — it is simply not threaded through
   the public entry point.)
2. **`sys("sys.v1.<app syscall>", payload)`** → the workflow completes but the kernel
   `dispatch_syscall` the VM routes to returns `"Unknown syscall"` for **app-registered**
   syscalls (`register_syscall`). The app syscall surface is not resolved in the VM's syscall
   dispatch context.

Net: there is **no app-side way** to make a native `.nd` invoke app reasoning (or any app
tool/syscall) through `run_nodus_workflow` as shipped.

### The ask (runtime) — either is sufficient
- **(a)** Thread a `granted_capabilities` / `capability_token` argument through the public
  `run_nodus_workflow` (it already exists one layer down) so an app-initiated native workflow
  can be granted the capabilities its `call_tool` steps require; **or**
- **(b)** Make the VM's `sys()` dispatch resolve app-registered syscalls (route through the same
  registry `register_syscall` populates), so a `.nd` can reach app logic via a syscall.

### App-side adoption (once shipped)
Rewrite `reasoning_apply_v1.nd` to invoke the reasoning callable (tool `reasoning.evaluate`
under (a), or a new `sys.v1.analytics.reasoning_recommendation` syscall under (b)), add a
flag-gated (`AINDY_REASONING_NODUS_NATIVE`, default off) branch in the reasoning-apply path
that calls `run_nodus_workflow` and normalizes `nodus_output_state.reasoning_apply_result` to
the existing `{data: recommendation}` envelope, then integration-test end-to-end completion
(postgres tier, like `test_nodus_vm.py`). Behavior-neutral substrate change; soak-then-flip.

### References
- Runtime: `AINDY/runtime/nodus_workflow_registry.py` (`run_nodus_workflow`),
  `AINDY/runtime/nodus_execution_service.py:281,991` (`capability_token` exists here),
  `AINDY/runtime/nodus_worker.py:92` (`run_agent_tool` fail-closed; `sys()` → `dispatch_syscall`
  at ~258).
- App: `apps/analytics/nodus/reasoning_apply_v1.nd`, `apps/analytics/agents/tools.py`
  (`reasoning.evaluate`), `apps/analytics/services/reasoning/`, the `APP-DEBT-MIGRATED-1`
  Nodus-native reasoning row in `TECH_DEBT.md`.

---

## FR-12 — No way to register an agent; the roster is hardcoded in the runtime ✅ CLOSED in 2.1.0 (+ FR-12b)

**Shipped in `aindy-runtime==2.1.0` (2026-08-15)**, in two halves:

- **FR-12 — `registry.register_agent`.** Declarative: records a spec, touches no database
  (plugin load happens long before a session exists). `startup._apply_registered_agents()` upserts
  by `memory_namespace` at boot and *updates* an existing row, so renaming an agent between boots
  needs no manual edit.
- **FR-12b — user-owned agents**, which we did not ask for and is the more useful half:
  `GET|POST /platform/agents`, `PATCH|DELETE /platform/agents/{slug}`,
  `POST /platform/agents/{slug}/restore`.

**Contract details that will bite if assumed otherwise:**

| | |
|---|---|
| `memory_namespace` | **derived, not accepted** — `u:<user_id>:<slug>`. You supply `slug` matching `^[a-z0-9][a-z0-9._-]{0,63}$` |
| `agent_type` | forced to `custom`, not caller-settable |
| `POST` | **not idempotent** (unlike the admin route) — repeated slug is `409`; use `PATCH` |
| Another user's agent | `404`, never `403` |
| `slug` | **immutable on `PATCH`** — it is the tag already written onto that agent's memory nodes |

**Our filed premise was partly wrong.** We wrote that "the only ways to add a row are a runtime
code change or a raw INSERT" — but `POST /platform/admin/agents/register` already existed and was
mounted. The real gaps were narrower: no hook, no path ever wrote `owner_user_id`, and reads were
unscoped.

**The security finding this surfaced is the part worth reading.** The seven platform system
namespaces were **unreserved**: registering with `memory_namespace: "runtime"` took the route's
idempotent-update branch and silently rewrote the platform's own Runtime agent row — for anyone
with admin on the deployment — and the next boot did not repair it, because the seed only
inserted when the row was absent. 2.1.0 reserves all seven in both the hook and the route, repairs
a drifted system row at boot, and adds
`POST /platform/admin/agents/{namespace}/restore`.

**Checked on this deployment 2026-08-15: no drift.** All 7 rows present, `agent_type='system'`,
`is_active=true`, `owner_user_id` NULL, names matching the platform spec (ARM, Genesis, Memory,
Nodus, Platform, Runtime, SYLVA).

**App-side adoption: not done, deliberately.** This unblocks
`docs/specs/TERMINAL_AGENT_SCOPE.md` §4a and the registry half of the Collaborator face, but
building that surface is its own piece of work, not part of a version adoption.

---

### Original filing (2026-08-06) — retained for context

**apps-monolith ref:** found 2026-08-06 while designing the terminal-agent surface
(`docs/specs/TERMINAL_AGENT_SCOPE.md` §4a).

### Today

The `agents` table is well shaped for a general agent registry:

```
id (varchar) · name · agent_type · description
owner_user_id (uuid) · is_active · memory_namespace · created_at
```

`owner_user_id` implies per-user agents; `memory_namespace` gives each agent its own memory
space; `agent_capability_mappings` scopes capabilities by `agent_type`. All of that works — seven
agents are live, each with a namespace, and the mapping table has rows.

**But there is no way to add one.** The roster comes from `_bootstrap_system_agents()` — a
hardcoded list of seven specs inside the runtime's `startup.py`, upserted by
`memory_namespace`:

```python
_SYSTEM_AGENTS = [
    {"name": "ARM", "namespace": "arm", "agent_type": "system", ...},
    {"name": "Genesis", ...}, {"name": "Nodus", ...}, {"name": "SYLVA", ...},
    {"name": "Platform", ...}, {"name": "Runtime", ...}, {"name": "Memory", ...},
]
```

`register_agent_tool()` exists on the platform registry, but that registers **tools**, not agent
identities. There is no `register_agent`, no route, and no syscall. Every live row is
`agent_type='system'` with `owner_user_id` NULL — the per-user half of the schema has never been
exercised.

### Why we need it

We want to register a **terminal agent** — an identity a local MCP client (Claude Code, Codex,
whatever comes next) authenticates as, so that:

- capability scoping is per-agent-type rather than "an MCP client connected, here are 77
  syscalls";
- repo/session context lands in the agent's own memory namespace instead of the user's
  Collaborator memory;
- commits, task completions, watcher sessions and syscall calls attribute to a real platform
  actor, which is what effort attribution needs.

The durable identity should be the **role** (`development.main-runtime`), with the vendor client
as swappable metadata — see FR-13.

Today the only ways to create that row are a runtime code change or a raw `INSERT`. Neither is
something an app should do.

### The ask (runtime) — sliceable

1. **A registration surface for non-system agents.** Either a platform-layer
   `register_agent(...)` an app can call at bootstrap (consistent with the other
   `register_*` hooks), or an authenticated route/syscall for user-owned agents. App bootstrap
   is enough for our case; a route is what a product eventually needs.
2. **Honour `owner_user_id`.** Registration should be able to scope an agent to a user, and
   reads should filter by owner so one user cannot enumerate another's agents.
3. **Keep the idempotent-upsert semantics** `_bootstrap_system_agents` already uses — re-running
   registration must not duplicate.
4. **Reserve the system namespaces.** An app-registered agent should not be able to claim `arm`,
   `genesis`, `nodus`, `sylva`, `platform`, `runtime` or `memory`.

### Related observation, not a request

`AGENT_USER = "user"` exists in `AINDY/db/models/agent.py` and is deliberately excluded from
`SYSTEM_AGENTS`, but no `agents` row is ever created for it. So the user's own agent — the thing
the product surface represents — has no identity or memory namespace today. If FR-12 lands,
registering it becomes possible and the model stops special-casing the terminal.

### References

- Runtime: `AINDY/startup.py` (`_bootstrap_system_agents`), `AINDY/db/models/agent.py`,
  `AINDY/platform_layer/registry.py` (`register_agent_tool` — the near-miss).
- App: `docs/specs/TERMINAL_AGENT_SCOPE.md` §4a, `docs/specs/SURFACE_IDENTITY_BRIEF.md` §1.

---

## FR-13 — `agents` has no metadata field, so identity cannot outlive the vendor ✅ CLOSED in 2.1.0

**Shipped in `aindy-runtime==2.1.0` (2026-08-15).** `agents.metadata` (JSONB) and
`agents.updated_at`, both nullable, purely additive, no backfill.

> **★ The ORM attribute is `Agent.agent_metadata`; the COLUMN is `metadata`.** `metadata` is
> reserved on a SQLAlchemy declarative class (`Base.metadata`), so the attribute had to differ.
> Raw SQL and JSONB queries see the real column name — `WHERE metadata->>'workspace' = 'w1'`
> works as written. Anything going through the ORM must say `agent_metadata`.

Schema arrives via runtime Alembic head **`0016`** (`alembic_version_runtime`). Nothing for the
app-owned `alembic_version` tree.

> **It does not self-migrate, despite "purely additive".** On an existing database the deploy
> entrypoint's bare `aindy-runtime bootstrap-schema` **refuses and exits non-zero**, demanding
> `--reconcile`, which under `set -e` + `restart: unless-stopped` is a crash loop. Verified on
> this stack 2026-08-15. See `RUNTIME_2_1_0_UPGRADE.md` §1a and **FR-14**.

---

### Original filing (2026-08-06) — retained for context

**apps-monolith ref:** found 2026-08-06 alongside FR-12.

### Today

`agents` carries `id`, `name`, `agent_type`, `description`, `owner_user_id`, `is_active`,
`memory_namespace`, `created_at`. There is no JSONB, and no `updated_at`.

### Why that blocks the useful shape

The point of registering a terminal agent is that **the identity is the role, and the client is
an implementation detail**:

```
agent:      development.main-runtime      (durable — id, namespace, history)
provider:   codex  ->  claude_code        (swappable)
workspace:  aindy-runtime
branch:     feature/foo
```

If the provider switches next month, the platform should not think a brand-new agent with no
history appeared. The durable half already works — `id` and `memory_namespace` are
provider-independent. The swappable half has nowhere structured to live: `description` is free
text, and encoding `provider=codex;workspace=...` into it is the kind of thing that looks fine
until something needs to query it.

### The ask (runtime)

1. **Add `metadata JSONB` to `agents`** (nullable, additive). Provider, workspace, branch,
   client version, last-seen — whatever the registrant wants, without further schema changes.
2. **Add `updated_at`**, so "last seen / last re-registered" is answerable. Every other table in
   this schema has one.
3. Optionally expose it on whatever FR-12's registration surface becomes, so re-registering with
   a new provider updates metadata rather than creating a second identity.

Additive and nullable, so nothing existing changes.

### References

- Runtime: `AINDY/db/models/agent.py`.
- App: `docs/specs/TERMINAL_AGENT_SCOPE.md` §4a.

---
## FR-8 — 2.0.0 upgrade: the verified-backfill does not ship in the wheel ✅ CLOSED in 2.0.1

**Closed in `aindy-runtime==2.0.1` (2026-08-05).** `bootstrap-schema --reconcile` now
grandfathers rows that predate a newly added column, so a fresh wheel deployment no longer
strands pre-existing accounts. It does not retroactively repair a database already reconciled
under 2.0.0 — ours was, and needed no repair: **0** accounts created before the upgrade are
unverified (the 12 grandfathered by hand in PR #190 are all `true`). Verified on the live
database 2026-08-05, not assumed.


**apps-monolith ref:** found 2026-08-03 upgrading the live deployment to `aindy-runtime==2.0.0`.

### The symptom

On an existing database, the container crash-looped before serving:

```
error: runtime-owned schema is not ready: Runtime-owned schema requires an explicit
additive reconcile: Runtime table 'users' is missing required column 'is_verified'.;
Runtime table 'users' is missing required column 'verified_at'.
Re-run with --reconcile for an additive column/index fix, or perform the required
offline migration before retrying.
```

`aindy-runtime bootstrap-schema --reconcile` resolved it and stamped `0014`. But afterwards:

```sql
SELECT is_verified, count(*) FROM users GROUP BY 1;
 is_verified | count
-------------+-------
 f           |    12
```

**Every pre-existing account came back unverified** — the exact outcome the model comment
says the migration exists to prevent:

```python
# AINDY/db/models/user.py
# migration, which backfills EXISTING rows to true: those accounts predate verification
# and were never given a chance to confirm, so grandfathering them is the only option
# that does not retroactively lock out every current user.
is_verified = Column(Boolean, default=False, nullable=False, server_default="false")
```

### Why it happens

The backfill lives in Alembic `0014`, and **`0014` is not distributed in the wheel.** Only the
app's own Alembic tree is present in an app-profile image:

```
$ find / -path '*alembic*/versions' -type d
/app/alembic/alembic/versions        # app-owned only — no runtime tree
```

So a wheel-based deployment never runs `0014`. It reconciles from packaged metadata instead,
which applies `server_default="false"` and nothing else. The grandfathering step simply has no
code path on this install shape.

### Why this matters more than it looks

It is not an immediate outage, because `AINDY_REQUIRE_VERIFIED_LOGIN` defaults off. It is a
**latent lockout**: the v2.0.0 handoff invites operators to *"Turn on once your users are
verified"*, and the docs state existing accounts were backfilled. An operator who believes
both statements and flips that flag locks out every pre-existing account at once — including
their own admin.

The handoff's "Run migrations — Alembic 0014, existing accounts are backfilled to verified"
is accurate for a source checkout and silently untrue for a wheel install. Nothing in the
upgrade surfaces the difference.

### The ask (runtime) — sliceable, cheapest first

1. **Make `--reconcile` perform the same backfill `0014` does.** When it adds `is_verified` to
   a table that already has rows, those rows predate verification by definition — set them
   `true` with `verified_at` from `created_at`. This is the one change that makes the
   documented guarantee true on every install shape.
2. Or ship the runtime Alembic tree in the wheel so the documented migration path exists.
3. Failing either, **state the difference in the upgrade notes**: wheel deployments must
   backfill manually, with the SQL to do it, before enabling `AINDY_REQUIRE_VERIFIED_LOGIN`.
4. Consider having `bootstrap-schema` refuse to add a `NOT NULL` column with a security-
   relevant default to a populated table without an explicit acknowledgement — the current
   guard correctly stops *schema* drift but is silent about the *data* consequence.

### What we did app-side

Snapshotted the 12 pre-existing user ids before touching the schema, ran the reconcile, then
applied the grandfathering `0014` would have done, scoped to exactly those ids. Recorded as an
operator note in PR #190.

### References

- Runtime: `AINDY/db/models/user.py` (`is_verified`), `AINDY/runtime_only.py`
  (`_bootstrap_schema`), Alembic `0014`.
- App: PR #190 operator note; `docs/runtime/RUNTIME_DEPENDENCY.md`.

---

## FR-9 — Transactional mail is silently swallowed by any app-registered `email` connector ✅ CLOSED in 2.0.1

**Closed in `aindy-runtime==2.0.1` (2026-08-05)** — resolved as ask (1), the cleanest option:
transactional mail moved to a reserved `transactional_email` type an app connector cannot
intercept. A registered-connector failure on that path now logs at ERROR naming the type,
instead of the single WARNING that made this so hard to find. The no-fallback rule is
unchanged, which is correct.

App-side: we chose to let runtime SMTP carry it (nothing registered under the new type), so
the shape-multiplexing workaround was removed and `_email_connector` is automation-only
again. Verified end to end on the live stack — signup mail and reset mail both deliver.


**apps-monolith ref:** found 2026-08-03 running the 2.0.0 email flows end to end for the
first time.

### The symptom

`POST /auth/register` returned a healthy `202`. No verification mail ever arrived. The only
evidence anywhere:

```
WARNING [connector:email] handler failed: 'payload'
WARNING [email] registered connector failed (no SMTP fallback by design): 'payload'
```

**No verification mail means no new account can complete signup.** Registration reports
success, the user waits for an email that will never arrive, and the deployment looks
healthy. We would not have found this without walking the flow on a live stack — no test,
guard, or boot check surfaces it.

### Why it happens

Two unrelated senders share one connector type.

`apps/automation` registers an outbound `email` connector for user-authored automations
(FR-1). Its actions look like:

```python
{"payload": {...}, "config": {"recipient": ..., "smtp_host": ...}}
```

2.0.0 began routing runtime-owned transactional mail through that same registered type,
with a different shape:

```python
# AINDY/platform_layer/email_channel.py
action = {"type": "send", "to": to, "subject": subject, "body": body}
result = dispatch_connector(CONNECTOR_TYPE, action, user_id=user_id, db=db)
```

Our handler opened with `action["payload"]` → `KeyError`. Combined with the deliberate
no-fallback-on-failure rule, an app-side shape mismatch became *"signup is impossible"*.

### The design tension

The no-fallback rule is **right** and we are not asking for it to change — silently
rerouting mail to a channel the operator did not choose, precisely when the chosen one is
broken, is worse. The problem is that it is paired with a *shared, undocumented* action
contract:

- Registering an `email` connector for automations silently opts you into handling the
  runtime's transactional mail too. Nothing at registration time says so.
- The transactional action shape is not documented anywhere we could code against; we
  learned it by reading `email_channel.py` in site-packages.
- The consequence of getting it wrong is maximal (no signups) and the signal is minimal
  (one WARNING line, no health-check degradation, no startup warning).

### The ask (runtime) — any one of these closes it

1. **Separate the type.** Route runtime transactional mail through its own connector type
   (`transactional_email`), so an app connector for `email` cannot intercept it. Cleanest —
   the two senders have nothing in common but the word "email".
2. **Document and version the action contract.** If the type stays shared, publish the
   transactional action shape as a stable contract, and ideally pass a discriminator app
   handlers can branch on (`action["type"] == "send"` exists but is not documented as the
   discriminator).
3. **Make the failure loud.** A registered-connector failure on an *auth-critical* send
   should degrade the health check or emit a startup/first-failure error, not a lone
   WARNING. "Registration returns 202 but no mail can be sent" should not be a
   log-grepping exercise.
4. **Validate at registration.** Optionally, dispatch a dry-run/probe action at registration
   so a shape-incompatible handler fails fast at boot rather than at the first real signup.

### What we did app-side

`_email_connector` now multiplexes on the action shape: the transactional shape is delivered
over `AINDY_SMTP_*`, the automation path keeps its per-action config behaviour. Three
regression tests cover both shapes and the not-configured error. PR #190.

### References

- Runtime: `AINDY/platform_layer/email_channel.py` (`send_email`, `_send_via_smtp`),
  `AINDY/platform_layer/connector_service.py` (`dispatch_connector`).
- App: `apps/automation/services/automation_execution_service.py`,
  `tests/unit/test_automation_connectors.py`.

---

## FR-10 — Empty string on a typed bool setting crash-loops the container ✅ CLOSED in 2.0.1

**Closed in `aindy-runtime==2.0.1` (2026-08-05)** — resolved as ask (1): an empty value is
treated as unset and falls back to the field default, across **28** typed bool settings
rather than just the two that bit us. Our explicit `:-false` defaults stay as documentation
of intent; reverting them would gain nothing. Verified: `restarts=0`, zero validation errors
on the 2.0.1 container.


**apps-monolith ref:** found 2026-08-03 deploying 2.0.0.

### The symptom

```
pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
AINDY_REQUIRE_VERIFIED_LOGIN
  Input should be a valid boolean, unable to interpret input
  [type=bool_parsing, input_value='', input_type=str]
```

The container restart-looped at `aindy-runtime bootstrap-schema`, before serving, before
health checks — 27 restarts in our case.

### Why it happens

`AINDY_REQUIRE_VERIFIED_LOGIN` is a typed `bool` on `Settings`, and the idiomatic Compose
default for an optional variable produces an **empty string**, not an absent one:

```yaml
AINDY_REQUIRE_VERIFIED_LOGIN: "${AINDY_REQUIRE_VERIFIED_LOGIN:-}"   # -> ""
```

To an operator, `""` reads as "not set" / "leave it off" — which is also what the
documentation recommends for this flag. To pydantic it is an unparseable bool, and the
process dies.

**This is our bug and we fixed it** (`:-false`). We are filing it because the failure mode
is disproportionate and generic, not because the validation is wrong. It is the second time
this exact shape has bitten this deployment — `AINDY_NEXT_ACTION_ACTING` did the same thing
earlier, and our compose file carries a warning comment about it three lines above where we
reintroduced it.

### The ask (runtime) — small, and it prevents a class of outage

1. **Coerce empty string to "unset" for optional typed settings**, so `""` falls back to the
   field default instead of killing the process. This is the fix — empty-means-default is
   what every operator already assumes, and it is what `${VAR:-}` produces.
2. If validation must stay strict, **fail with an actionable message**: name the variable,
   the expected values, and that empty is not accepted — and ideally validate all settings
   at once so an operator sees every bad variable in one restart rather than discovering
   them one crash at a time.
3. Note in the deployment docs which settings are typed `Settings` fields versus plain
   `os.environ` reads. From outside the runtime these are indistinguishable, and only the
   former are lethal. We maintain this distinction by hand in comments today.

### References

- Runtime: `AINDY/config.py` (`Settings`), the `AINDY_REQUIRE_VERIFIED_LOGIN` and
  `AINDY_NEXT_ACTION_ACTING` fields.
- App: `docker-compose.prod.yml`, `.env.example`; PR #190.

---
## FR-11 — `invoke_runtime_callback`: a 10s non-configurable budget around a cold subprocess import ✅ CLOSED in 2.1.0

**Shipped in `aindy-runtime==2.1.0` (2026-08-15).** `AINDY_RUNTIME_CALLBACK_TIMEOUT_SECS`,
default **30s**, resolved at call time — so it can be changed without a restart. We take the
default; nothing app-side to wire.

Two things from the runtime team's response worth keeping:

- **Our filed mechanism was wrong**, as already recorded below in strikethrough:
  `bootstrap_register` fires only for `runtime_agent_defaults`, not a 16-app bootstrap. The real
  cost is a fresh subprocess `import_module` pulling an app's transitive graph.
- **It was also the cause of `FLAKY-1`**, a ~50% runtime-side test failure that had been blocking
  their merges at random. The fragile-shape argument turned out to be understated — it *was*
  failing, just not visibly to us.

---

### Original filing (2026-08-05) — retained for context

**Filed 2026-08-05 while verifying the 2.0.1 upgrade. Read the framing before triaging: nothing
is broken, and this cost us nothing. It is filed because the shape is fragile, not because it
failed.**

### What we saw

Immediately after recreating the api container on 2.0.1, it went `unhealthy` and stopped
answering, with this repeating roughly once a minute:

```
subprocess.TimeoutExpired: Command '['/usr/local/bin/python', '-m',
  'AINDY.platform_layer.runtime_callback_worker']' timed out after 10.0 seconds
RuntimeError: runtime callback command timed out
```

### Why it is not a defect

It self-resolved and does not reproduce once the container is warm:

- **0** callback timeouts in the following 6 minutes.
- `scheduler.reminders` has recorded **19,370** autonomy decisions, latest during the same
  window — the evaluator completes normally.
- `/api/version` steady at 25–740ms across a 3-minute sample; health `healthy`.

**Diagnosis: a cold-start artifact.** The container took ~285s to become responsive on this
host. Scheduler ticks firing into that window each spawned a worker that had to cold-start the
app stack, could not finish inside 10s, and was killed — adding load to precisely the
contention that made them slow. Once warm, every call completes well inside the budget.

We nearly shipped circuit breakers across three apps' scheduler jobs for this before checking
whether it reproduced. It does not. Flagging that explicitly so nobody else spends the
afternoon.

### The shape that is worth changing anyway

```python
# AINDY/platform_layer/runtime_callback_host.py
def invoke_runtime_callback(spec, *, argument=None, timeout_seconds: float = 10.0):
```

Three properties compound:

1. **The budget is hardcoded** — `10.0` as a parameter default, and the caller in
   `registry.py` does not pass one, so there is no env or settings override. A deployment on a
   slower host has no lever.
2. **The work inside it is not small.** ~~The payload carries `bootstrap_register`, so the
   subprocess re-runs app bootstrap — 16 apps here.~~ **Corrected 2026-08-06 by the runtime team,
   and re-verified app-side.** `registry.py:410` sets that flag only for
   `AINDY.platform_layer.runtime_agent_defaults`, and the worker uses it to call that one
   module's `register()` — it is not a 16-app bootstrap. The real per-call cost is a fresh
   subprocess running `importlib.import_module` on an app module and pulling its transitive
   import graph. Expensive for the same reason by a different route, so the ask is unchanged —
   but anyone building the fix should work from the right cause.
3. **It is invoked from scheduled jobs**, so the failure repeats on an interval, and it repeats
   *hardest* exactly when the host is slowest. The failure mode is self-amplifying: the load it
   adds is the load that causes it.

On a genuinely slow host — or a larger app profile, or a smaller container — the cold-start
window widens and this stops being transient.

### The ask (runtime) — small, none urgent

1. **Make the timeout configurable** (`AINDY_RUNTIME_CALLBACK_TIMEOUT_MS` or similar), the way
   `AINDY_NODUS_MAX_EXECUTION_MS` / `AINDY_NODUS_BOOT_ALLOWANCE_MS` already are for the same
   class of problem — that precedent exists precisely because an app-profile cold start does
   not fit a runtime default.
2. **Avoid re-bootstrapping per call** if the callback does not need the full app graph — a
   warm worker, or a narrower registration, removes the cost rather than budgeting for it.
3. **Back off on repeated failure.** A callback that has timed out N times in a row could stop
   being retried on the next tick, so a cold start cannot be amplified by the scheduler.
4. Optionally, log the first occurrence at WARNING with the elapsed time and the fact that a
   cold start is the likely cause. The current traceback per tick reads like a live incident;
   ours was not one.

### App-side

**No change made, deliberately.** The four scheduled call sites
(`apps/tasks/bootstrap.py` ×2, `apps/analytics/bootstrap.py`, `apps/masterplan/bootstrap.py`)
call `evaluate_live_trigger` unguarded, which is fine while the callback completes when warm.
If item 3 lands upstream we need nothing; if this ever reproduces on a warm container we will
add a breaker at those sites and reopen this.

### References

- Runtime: `AINDY/platform_layer/runtime_callback_host.py` (`invoke_runtime_callback`),
  `AINDY/platform_layer/registry.py` (the wrapped-evaluator call site, no timeout passed),
  `AINDY/agents/autonomous_controller.py` (`evaluate_live_trigger`).
- App: `apps/tasks/bootstrap.py` (`_scheduler_check_reminders`,
  `_scheduler_check_task_recurrence`); `docker-compose.prod.yml` (the
  `AINDY_NODUS_*_MS` precedent and its comment).
- Context: `docs/runtime/RUNTIME_2_0_1_UPGRADE.md`.

---
## FR-7 — Memory: four defects that make recall return the wrong things ✅ CLOSED in 2.0.0

**Closed in `aindy-runtime==2.0.0`; flagged by the runtime team 2026-08-06 as stale here, and
verified app-side the same day.** All four fixes are present in the installed 2.0.1 wheel, in
`AINDY/memory/memory_capture_engine.py`:

| Defect | Fix in source |
|---|---|
| MEM-POLICY-KEY-1 | `_policy_base_significance` (line 100) — reads `significance` → `base_score` → `default_significance` |
| MEM-DEDUP-TRACEID-1 | `normalize_for_dedup` (line 130) |
| MEM-FORCE-UNGATED-1 | `_forced_capture_suppressed` (line 150) — an explicit `min_significance` is honoured even for forced captures |
| MEM-IMPACT-IGNORES-SIGNIFICANCE-1 | `blend_impact_with_significance` (line 203) — declared significance floors the read-side score |

**Adoption already happened, ahead of this doc.** PR #192 removed the duplicate
`default_significance` key from all five policy modules once 2.0.0 read `significance` first,
and `apps/automation/memory_policy.py` records why suppressing `flow_completion` previously did
nothing — `force=True` skipped the gate until `_forced_capture_suppressed` landed. So the code
was current and only the status line was behind.

**Consequence worth acting on:** per-domain memory policy work was parked "until FR-7's
impact_score fix ships". It has shipped, and is running in this deployment. That work is
unblocked.

---

### Original filing (2026-08-02) — retained for context

**apps-monolith ref:** found 2026-08-02 while auditing what the system actually remembers.
Measured on a live corpus of 1,799 memory nodes.

### The symptom

Recall (`get_relevant_memories`, which feeds the Infinity loop) returns eight memories for
our only real user. All eight:

```
4.00  Completion finalization failed: Required system event 'execution.completed'...
3.25  Completion finalization failed: Required system event 'execution.completed'...
1.50  Completion finalization failed: Required system event 'execution.completed'...
1.50  Completion finalization failed: Required system event 'execution.completed'...
      Latency spike detected at 5417.09ms
      Repeated failures detected (2 recent failures)
      execution.started from analytics.linkedin.manual
      execution.started from research
```

Four copies of one bug (fixed the same day), two feedback-detector counts, and two
content-free labels. No domain outcome, no decision, nothing a strategy could act on.

### MEM-POLICY-KEY-1 — the validator and the engine disagree on a key name

`validate_memory_policy` **requires** `significance` or `base_score`:

```python
if policy.get("significance") is None and policy.get("base_score") is None:
    _fail(...)
```

`MemoryCaptureEngine._score_significance` **reads** `default_significance`:

```python
base = float(capture_rule.get("default_significance", 0.4))
```

So a policy that satisfies the validator has **no effect on the score** — base always
falls back to 0.4. All five of our domain policies were in this state; every declared
significance was inert. (`register_memory_significance_rule` is not exported either, so
the `get_memory_significance_rule` path is unreachable from an app.)

**Ask:** have the engine read `significance`/`base_score` — the keys the validator
demands — or have the validator demand the key the engine reads. Either is fine; the
present pair cannot both be satisfied. We have worked around it by declaring both keys.

### MEM-DEDUP-TRACEID-1 — dedup is exact-match, and content embeds a trace id

`_is_duplicate` compares content exactly. The four rows above are 4 rows / **4 distinct
contents** — identical except for the trace id inside the message. The same recurring
failure therefore never deduplicates and consumes half the recall budget.

**Ask:** dedup on a normalized form (strip trace/run/correlation ids), or on
`(event_type, source, node_type)` within a window, rather than raw content equality.

### MEM-FORCE-UNGATED-1 — `force=True` system capture bypasses every policy

`capture_system_event_as_memory` captures 8 event types with `context={"significance": 1.0}`
and `force=True`, which skips the `min_significance` gate entirely. Three of those types
(`execution.started/completed/failed`) fire on every pipeline run. Result: **1,076 nodes
with the identical content `"execution.started from async"`** — 60% of the whole corpus —
and the owned subset of them reaches recall as content-free labels.

**Ask:** either exclude `execution.started` from `AUTO_MEMORY_EVENT_TYPES` (a "something
began" record has no recall value), or let a policy gate forced captures too. We cannot
suppress these app-side: `force=True` is checked before the policy is consulted.

### MEM-IMPACT-IGNORES-SIGNIFICANCE-1 — the write lever and the read lever are disconnected 🔴 **the important one**

This is the root cause of the symptom at the top, and it makes the other three secondary.

Recall ranks by `impact_score`. `impact_score` is computed **only** from the causal event
graph:

```python
return round(len(downstream) + (trace_depth * 0.75) + failure_bonus, 4)
```

`significance` — the thing a domain policy declares, the only quality signal an app
controls — **is not a term in it.** And `impact_score` defaults to `0.0` when there is no
`source_event_id`, which is the case for every direct `queue_memory_capture` call.

Measured consequence:

```
impact  node_type  source_agent  content
 4.00   outcome    system        Completion finalization failed: ...
 3.25   outcome    system        Completion finalization failed: ...
 1.50   outcome    system        Nodus worker exceeded 45000ms hard limit
 0.00   decision   genesis       Masterplan locked: V1 (posture: Accelerated)
```

`Masterplan locked` is declared `significance: 1.0`, `node_type: decision`,
`memory_type: decision`, shared to the `genesis` namespace — the single most deliberate
memory the system writes. **It scores 0.00 and is never recalled.** Both `decision` nodes
in the corpus score 0. Every node with non-zero impact has `source_agent = system`.

So an app cannot make a memory recallable. It can decide what to store and how to label
it; it cannot influence what comes back. Everything that surfaces is a runtime-captured
system event, and `failure_bonus` (1.5 vs 0.5) means failures win — which is exactly the
recall we observe.

**Ask:** make `significance` a term in `impact_score` — or rank recall on a blend of the
two. Any weighting is fine; the requirement is only that a domain declaring a memory
important can cause it to be recalled. Without this, domain memory policies are
decorative and the federated model (per-agent memory, `recall_from_agent`,
`shared_namespaces`) has no path into the Infinity loop, which is its main consumer.

**Partial app-side workaround, not a fix:** a domain can pass `trace_id`/`source_event_id`
in `extra` so impact is computed rather than defaulted. That lifts a domain decision from
0.0 to roughly `depth*0.75 + 0.5` — still below any failure at 1.5+. It reorders nothing
that matters.

### Not asked for, noted

There is no decay or invalidation: the top-ranked memory is a defect fixed hours earlier
and still outranks everything. That is a design conversation, not a defect.

---

## FR-6 — Self-service password management (change + reset) ✅ SHIPPED: item 1 in 1.11.0, items 2–3 in 2.0.0 (#337, #338, our option (a)); the runtime's notice came in its 2.40.0 handoff, closed 2026-11-22

**Closed 2026-11-22** on the runtime's notice (APP_HANDOFF_v2.40.0.md §3; the runtime closed it 2026-11-04). Items 2–3
shipped in 2.0.0 as we chose them: `POST /auth/password/forgot` (always 200, `3/minute` per IP and per address,
mails a reset link) and `POST /auth/password/reset` (stateless, single-use, 30 minutes,
`AINDY_PASSWORD_RESET_TTL_MINUTES`). `AINDY_PASSWORD_RESET_URL_TEMPLATE` points the mail at our UI; empty, the mail
carries the bare token. Our register listed items 2–3 as open for eleven weeks after they shipped. A client
"Forgot password" screen is ours to build if wanted; nothing is asked of the runtime.

**apps-monolith ref:** surfaced in the KPI-dashboard walk (2026-07-31) · **Status:** item 1
shipped in `aindy-runtime==1.11.0` (2026-08-01); items 2–3 blocked on a delivery decision the
runtime asked us to make.

### ✅ Item 1 closed — `POST /auth/password/change` (runtime 1.11.0)

Shipped as specified: Bearer-only, `5/minute`, min length 8, bumps `token_version`, returns a
freshly-versioned token in the canonical envelope so `unwrapEnvelope` and the existing token-store
path apply unchanged. **The returned token must be stored** — the version bump invalidates every
session including the caller's, so keeping the old token 401s the next request.

App-side wiring (the in-app "Change password" control) is now unblocked and is ours to build.

### 📮 Our answer on items 2–3: **(a) — the runtime sends it**

The runtime handoff asked us to choose between **(a)** the runtime delivering the reset mail via
an `email` connector, and **(b)** the runtime returning the token for us to deliver.

**We choose (a).** The reasoning, so it does not have to be re-derived:

- **(b) does not actually deliver FR-6.** The runtime is right that a response body carrying a
  live credential-reset token is only safe behind an admin/service-authenticated caller. But the
  gap FR-6 exists to close is *a user who forgot their password has zero recovery path* — an
  endpoint a locked-out user cannot call does not close it. We would build (b), still not have
  the feature, and be left permanently guarding a token-minting route.
- **The connector is not throwaway work.** An `email` channel is wanted regardless — freelance
  order and payment notifications have the same dependency. Under (a) that cost is paid once, by
  the layer that owns egress policy, rather than duplicated per consumer.
- **(b) also moves the security boundary to the weaker side.** Under (a) the token never leaves
  the runtime; under (b) it crosses a process boundary into an app that does not own auth, and
  every future caller of that route becomes an auth-surface reviewer.

**Positions on the open sub-questions** (all ours to be overruled on — they are runtime calls, we
are only removing ambiguity):

| Question | Our position | Why |
|---|---|---|
| Token storage | **Stateless signed token** carrying `user_id` + `token_version` | Self-invalidating: the reset itself bumps `token_version`, so the token is single-use *by construction* rather than by bookkeeping. No table, no migration, no cleanup job. |
| Single-use | Falls out of the above | A consumed token's `token_version` no longer matches. Replay fails without a revocation list. |
| TTL | **30–60 minutes** | Long enough to survive a slow mail hop, short enough that a leaked inbox is not an indefinite backdoor. |
| Unknown email on `/forgot` | **Always 200** | Otherwise the endpoint is an account-enumeration oracle. Agreed with the runtime's own read. |
| Rate limit | Stricter than `/change`'s `5/minute` — suggest **3/minute per IP + per email** | `/forgot` is unauthenticated, so it is the cheapest endpoint to abuse for mail-bombing. |

**Dependency we accept:** this now sits behind FR-1 connector + capability-enforced egress. We are
not asking for it ahead of that work; we are answering so it is not blocked on us.

### Related: no password policy on `register_user`

The runtime flagged that `MIN_PASSWORD_LENGTH` guards `/auth/password/change` only, and that
adding it to `register_user` would reject existing callers. **We want it on register too**, but
agree it is a separate, breaking-ish decision — flagging it here rather than bundling it. This
repo has no production user base whose passwords would be invalidated, so from our side the
migration cost is zero.

### Original filing (for context)

### Today (the limitation)
The entire auth surface is four routes:

```
POST /auth/register   POST /auth/login   POST /auth/logout
POST /auth/admin/invalidate-sessions/{user_id}
```

There is **no forgot-password, no reset-token, and no change-password endpoint** — verified by
enumerating the live `/openapi.json` on 1.10.2. Consequences:

- A user who forgets their password has **zero recovery path** through the product.
- Even a **logged-in** user cannot change their own password — there is no route for it.
- The only way to set a password is a direct `UPDATE users SET hashed_password = …` against
  Postgres, hashing with the runtime's own `hash_password()`. That is exactly what had to be done
  this session to restore admin access (`admin@local.test`), and it is the same class of gap as
  the **first-admin bootstrap** finding (walk-log item 29: `admin/users/{id}/promote` is
  admin-gated with no UI, so the first admin was made via a direct DB `UPDATE`). Auth
  self-service — recovery, rotation, and bootstrap — is thin across the board and currently
  requires DB surgery.

### Why this is a runtime request (not app-fixable here)
Auth is unambiguously runtime-owned: `/auth/*` is in `RUNTIME_OWNED_PREFIXES`
(`client/src/api/_routes.js`), the routes are mounted by the runtime, password hashing/verifying
lives in `AINDY.services.auth_service` (`hash_password`, `verify_password`, `pwd_context`), and
this repo does not own `AINDY/`. Even the client auth calls (`loginUser`, `registerUser`) are
re-exported from `@aindy/ui-kit`. There is no `register_*` hook that lets an app add an auth
route, so this is a build against `aindy-runtime`.

### The ask (runtime) — sliceable, cheapest first
1. **`POST /auth/password/change`** (authenticated) — verify current password, set new. Needs no
   delivery channel, so it is the smallest useful slice and closes the "logged-in user can't
   rotate" gap on its own. Should invalidate existing sessions on success (the
   `invalidate-sessions` machinery already exists).
2. **`POST /auth/password/forgot`** — issue a time-boxed, single-use reset token for an email.
3. **`POST /auth/password/reset`** — consume the token, set the new password, invalidate sessions.

All three reuse `hash_password` / `verify_password`. **Delivery dependency:** the forgot/reset
pair needs a way to get the token to the user (email). That ties to **FR-1** (connector +
capability-enforced egress) — the runtime could either send via its own channel or return the
token for the app to deliver through the future email connector. Because of that coupling, **item
1 (change-password) is independently shippable now**; items 2–3 can follow the FR-1 egress work.

### App-side adoption (the contract)
Once the endpoints exist, this repo wires the UI — no runtime dependency beyond the routes:
- a **"Forgot password?"** link on `client/src/components/shared/LoginPage.jsx` → a reset form
  that calls `/auth/password/forgot` then `/auth/password/reset`;
- an in-app **"Change password"** control calling `/auth/password/change`.

Nothing to wire until the routes ship. Same pattern as the rest of the frontend walk: the UI is
app-owned and cheap; the capability underneath must exist first.

### References
- Runtime: `AINDY/services/auth_service.py` (`hash_password`, `verify_password`, `pwd_context`;
  the four `/auth/*` routes), `users.hashed_password` column.
- App: `client/src/components/shared/LoginPage.jsx`, `client/src/api/auth.js` (ui-kit re-exports),
  `RUNTIME_OWNED_PREFIXES` in `client/src/api/_routes.js`.
- Relation: sibling of **walk-log item 29** (first-admin bootstrap has no UI path) in
  `docs/verification/FRONTEND_WALK_LOG.md`; forgot/reset delivery depends on **FR-1**.

---

## What this is

Four items surfaced during the apps-monolith build that touch `AINDY/` (the runtime),
which this repo does not own. Per the split, apps extend the runtime only through
`register_*` hooks; a need the runtime doesn't expose is a request against
`aindy-runtime`, built + published there, then adopted here.

## Triage update — checked against `aindy-runtime` (2026-07-17)

**Two of the four were already shipped upstream; the original priority was inverted.**
Corrected status and the *real* remaining work per item:

| ID | Item | Status | Actual remaining work |
|---|---|---|---|
| **FR-1** | `register_connector` + capability-enforced outbound I/O | 🔴 **net-new** | The real build — but mostly *wiring*: enforcement primitives already exist unwired (`CapabilityPolicy`, `SecretBroker`, G4a egress seam). |
| **FR-3** | Next-Action autonomous dispatch | 🟡 **~70% shipped** | Acting half exists (`maybe_act_on_next_action`, v1.6.2, flag-gated). Delta: broaden verbs, add a dispatch-outcome record, soak+flip. |
| **FR-2** | `register_nodus_workflow` | ✅ **shipped** | None upstream. **App can adopt today** — see contract doc. |
| **FR-4** | Docs relocation (Bucket A + INVARIANTS runtime half) | 🟢 **hygiene** | Relocate per the existing ownership map. |

**Real priority order (runtime-side effort): FR-1 > FR-3 > FR-2 (adopt) > FR-4.**
The original doc said `FR-3 > FR-1 > FR-2 > FR-4` — wrong, because FR-2 is done and FR-3
is mostly done, leaving **FR-1 as the actual net-new work.**

Cross-referenced from this repo's `TECH_DEBT.md` (IDs match). Details below.

---

## FR-1 — Connector registration hook + capability-enforced outbound I/O ✅ SHIPPED in 1.8.0 · adopted (`MASTERPLAN-CONNECTOR-RUNTIME-1`)

**Closed upstream in 1.8.0 (2026-07-17)** — `register_connector(connector_type, handler, *, capability=…)` plus the capability/policy/rate stack around `dispatch_connector`. Adopted app-side (`TECH_DEBT` `MASTERPLAN-CONNECTOR-RUNTIME-1`); the runtime's own transactional mail routes through the same seam (`email_channel`, FR-9), and so does the Search Execution Layer's real send since 2026-09-16. Recorded 2026-09-16; the filing follows.

**apps-monolith ref:** `MASTERPLAN-CONNECTOR-RUNTIME-1` · **Status:** confirmed real gap; the actual work.

### Today (the limitation)
External automation connectors (`social`, `crm`, `email`, `webhook`, `stripe`,
`subscription`) are dispatched by a **hardcoded `if/elif` ladder** in a single app
service, `apps/automation/services/automation_execution_service.py::execute_automation_action`.
Each builds its own outbound HTTP/SMTP with stdlib and wraps it in
`perform_external_call` (`AINDY.platform_layer.external_call_service`) — which is
**observability-only** (emits `external.call.started|completed|failed`, times the call;
no auth, allow-list, rate-limit, sandbox, or credential vaulting). No `register_connector`
hook exists in `AINDY.platform_layer.registry`.

### The ask (runtime) — mostly wiring, not greenfield
Per the upstream triage, the enforcement primitives **already exist but are unwired**:
- `CapabilityPolicy` (AGENT-HARDEN-8) — recipient/domain allow-lists + rate-limiting.
- `SecretBroker` (AGENT-HARDEN-9) — credential vaulting.
- the G4a egress seam.

So FR-1 is: **(1)** a `register_connector(connector_type, handler)` hook symmetric to
`register_router`/`register_syscall`/`register_job` (suggested handler shape
`handler(action, ctx) -> dict`); **(2)** route connector outbound I/O through
`CapabilityPolicy` + `SecretBroker` + the egress seam so calls are authorized /
allow-listed / rate-limited / vaulted rather than observe-only; **(3)** a shared outbound
HTTP client with retry + circuit-breaking to replace app-side raw `urllib`.

### App-side adoption (the contract)
The app deletes its `if/elif` ladder and registers each connector via the hook; outbound
calls become authorized/allow-listed/rate-limited by the runtime and pull credentials from
the broker rather than app config. No change to *delivery* — this is enforcement + pluggability.

### References
- App: `apps/automation/services/automation_execution_service.py`, `tests/unit/test_automation_connectors.py`.
- Runtime: `AINDY/platform_layer/external_call_service.py`, `AINDY/platform_layer/registry.py`,
  `CapabilityPolicy` (AGENT-HARDEN-8), `SecretBroker` (AGENT-HARDEN-9), the G4a egress seam.

---

## FR-3 — Next-Action autonomous dispatch ✅ SHIPPED — acting half 1.6.2, dispatch-outcome contract 1.8.0 · app wiring done

**Closed both sides.** The bounded acting half shipped in 1.6.2 (`maybe_act_on_next_action`, behind `AINDY_NEXT_ACTION_ACTING`, default off — one of the five flags `SOAK-THEN-FLIP-1` holds); the `NEXT_ACTION_DISPATCHED` dispatch-outcome contract in 1.8.0; the app reads it through `apps/agent/agents/next_action_outcomes.py` and `GET /apps/agent/…/dispatch-outcomes`. Recorded 2026-09-16; the entry below is the state as last written.

**apps-monolith ref:** `INFINITY-RUNTIME-1` Gap 4 · **Status:** acting half shipped in aindy-runtime **1.6.2**.

### Already shipped upstream (correction to the original doc)
The original request was written as if the runtime were still **record-first only** — it
isn't. `AINDY/core/next_action_dispatch.py::maybe_act_on_next_action` (PR #213, v1.6.2)
already does the bounded, opt-in **autonomous-acting** half this asked for:
- flag `AINDY_NEXT_ACTION_ACTING` (**default off**),
- chain-depth cap,
- approval gate + admission reuse,
- app-sourced `trigger_execution` only.

### Genuine remaining delta
1. **Broaden verbs** beyond `trigger_execution` (e.g. `retry`, `schedule_follow_up`).
2. **Explicit dispatch-outcome contract** — part 2 of the original ask. Dispatch currently
   reuses events; there is **no dedicated outcome record** the app can read back.
3. **Soak + flip** — turn `AINDY_NEXT_ACTION_ACTING` on after a real-deployment soak (ops).

### App-side adoption (the contract)
The app already returns a runtime-coercible NextAction from its completion hook
(`apps/agent/agents/runtime_extensions.py::handle_agent_run_completed`, boundary-preserving
contract, `INFINITY-COMPLETION-HOOK-BOUNDARY-1` RESOLVED in 1.6.1). Once #2 lands, the app
reads the dispatch outcome from the new record; #3 is the operational flip that activates the
app's autonomous-acting phase.

> **Disambiguation:** distinct from the learned-recursion **Phase 2** (which makes a learned
> model *drive canonical scoring* and is gated on the app-side **3b-full** values decision —
> `docs/infinity/INFINITY_LEARNED_RECURSION_SCOPE.md`). FR-3 is the *autonomous-acting*
> frontier, not learned scoring.

### References
- Runtime: `AINDY/core/next_action_dispatch.py` (`maybe_act_on_next_action`, PR #213, v1.6.2),
  `AINDY/core/next_action.py`, `docs/runtime/INFINITY_LOOP_AUDIT.md` (Gap 4), `INFINITY-RUNTIME-1`.
- App: `apps/agent/agents/runtime_extensions.py`, `INFINITY-COMPLETION-HOOK-BOUNDARY-1` (this repo's `TECH_DEBT.md`).

---

## FR-2 — `register_nodus_workflow` ✅ SHIPPED (adopt-today)

**apps-monolith ref:** `APP-DEBT-MIGRATED-1` (Nodus-native reasoning row) · **Status:** the exact hook exists upstream.

### Already shipped upstream (no runtime work needed)
The requested hook is present and symmetric to `register_flow`, reachable from the
manifest/extension path:
- `AINDY/platform_layer/registry.py:1711` — `register_nodus_workflow(name, source, kind=, version=, capabilities=, …)`
- impl `AINDY/runtime/nodus_workflow_registry.py`; DB model `nodus_workflow.py`; migration `0006`;
  router `nodus_flow_router.py`; **contract doc `docs/runtime/NODUS_WORKFLOW_CONTRACT.md`**;
  tests `test_nodus_workflow_registry.py`.

This is a "**reply to app team: it exists, here's the contract doc**" item, not a build.

### App-side adoption (this repo's follow-on)
The analytics reasoning layer can register a native `.nd` workflow via
`register_nodus_workflow(...)` per `NODUS_WORKFLOW_CONTRACT.md` and route a reasoning
`execution_intent` to it (behind the existing `register_flow_strategy("reasoning", …)` seam)
for Nodus-native, VM-executed execution instead of the Python flow engine. **Adoptable now.**

### References
- Runtime: `AINDY/platform_layer/registry.py:1711`, `AINDY/runtime/nodus_workflow_registry.py`,
  `docs/runtime/NODUS_WORKFLOW_CONTRACT.md`.
- App: `apps/analytics/services/reasoning/`, `apps/analytics/bootstrap.py::_register_flow_strategies`.

---

## FR-4 — Docs relocation: Bucket A + the runtime half of `INVARIANTS.md` ✅ SHIPPED in 1.8.0 (`DOCS-BUCKET-A-1`)

**Closed upstream in 1.8.0 (2026-07-17)** — the Bucket A relocation and the `ERROR_HANDLING_POLICY.md` split. Our side of the same work is `DOCS-MIGRATION-2`. Recorded 2026-09-16; the filing follows.

**apps-monolith ref:** `DOCS-MIGRATION-2` · **Status:** hygiene; the ownership map already exists.

### The ask (runtime)
Relocate/author into `aindy-runtime` per the existing ownership map
`aindy-runtime/docs/runtime/RUNTIME_DOCSET_BOUNDARY.md`:
- **Bucket A (relocate as-is):** `architecture/DATA_MODEL_MAP.md`,
  `architecture/MODEL_OWNERSHIP_POLICY.md`, `platform/governance/{AGENT_WORKING_RULES,
  ERROR_HANDLING_POLICY, CHANGELOG}.md`, and all four `tutorials/*` (they teach runtime
  primitives — memory bridge, flow WAIT/RESUME, scheduler, Nodus).
- **Runtime invariants (author):** the runtime half of `INVARIANTS.md`
  (PostgreSQL/UTC/session-isolation/memory-graph/embedding/schema-drift). The app-domain half
  already lives here at `docs/operations/INVARIANTS.md` (section numbers preserved).

### App-side adoption
None functional — update the reciprocal cross-links once relocated.

### References
- App: `DOCS-MIGRATION-2` in this repo's `TECH_DEBT.md`.
- Runtime: `docs/runtime/RUNTIME_DOCSET_BOUNDARY.md`, the pre-split archive.

---

## Coming back to apps-monolith — adoption follow-ons

- **FR-2 (adopt now):** register the reasoning `.nd` workflow(s) per `NODUS_WORKFLOW_CONTRACT.md`,
  behind the existing flow-strategy seam. No upstream dependency.
- **FR-3:** the acting flag exists (`AINDY_NEXT_ACTION_ACTING`, default off); adopt once the
  dispatch-outcome record lands, then it's an ops soak+flip. App-side autonomous-acting phase
  still to be scoped on top.
- **FR-1:** adopt after the runtime ships the hook — replace the connector `if/elif` ladder with
  `register_connector` calls; credentials/allow-lists move to the runtime.
- **FR-4:** update reciprocal doc cross-links after relocation.
