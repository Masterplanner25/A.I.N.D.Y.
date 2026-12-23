---
title: "Agent domain access: the agent sees, references and helps work on the MasterPlan, SEO and RippleTrace"
last_verified: "2026-12-23"
api_version: "1.0"
status: draft
owner: "app-team"
---

# Agent domain access: the MasterPlan, AI SEO and RippleTrace

**Status:** scoped 2026-12-12. **§8 decided the same day: all six as recommended** (owner). **Phase A built 2026-12-12**
(§10). Phase C for the MasterPlan built 2026-12-21; **for SEO and RippleTrace scoped 2026-12-22 (§11), its seven decisions taken as recommended the same day; SEO built
(§11.4) and RippleTrace built (§11.5), the same day.** Phase C is complete for all three domains. **Phase B complete
2026-12-23** with `seo.analyze` (§10). Left: phase D, the §9 revisit once runs exist.

**Origin.** On 2026-12-12 the owner asked why the agent cannot see, use as reference or help work on the MasterPlan,
then said the same is true of AI SEO and RippleTrace: *"those are the domains I most use."* The question came up
while scoping planner memory injection (soak register row 5a, §9), and it decided the order. **The agent needs a
reason to be used before a soak can collect evidence.** There have been no agent runs since October (24 from August
to October, none since), so any flag that only acts during a run has nothing to measure. This spec builds the reason.
Other domains may be added later; these three are first because they are the owner's.

---

## 1. What the agent has today (read 2026-12-12, on the server)

The planner writes the whole plan before any step runs. It knows what its prompt says, plus one line per tool. Today's
prompt for the owner is about 11,400 characters (~2,900 tokens), before the tool list:

| Block | Chars | What it says |
|---|---|---|
| base rules | 1,154 | how to plan |
| plan | 1,212 | the plan's ID, the current phase's name, the open strategies with task counts, the goals |
| work | 6,828 | the confirmed Works, with one Resolution Check line each |
| market | 1,402 | the confirmed market model |
| kpi, reasoning, date | 848 | scores and the loop's last decision |

### 1.1 The MasterPlan

- **Sees:** `masterplan.planning_context` gives it the plan ID, the current phase's name, the open strategies and the
  goals. Each piece was added after a run failed without it; the IDs came after the planner invented a `strategy_id`
  (run `abf834d4`, 2026-09-26).
- **Does not see:** the vision and the locked V1 text; the 3 objectives and their intent; the 5 phases, their order,
  durations and status; finished strategies and their outcomes; the targets (`revenue_target`, `wcu_target`,
  `books_required`, the target date); the ETA. No tool lists any of it.
- **Can do:** `task.create` attached to a strategy (the one real link); `genesis.message`, high risk, which needs a
  session id the tool cannot look up; `content.draft` can write plan-like prose that nothing reads back.
- **Cannot do:** propose a strategy, an objective change, a phase change or a target. Phase-advance and
  strategy-conclude proposals exist (`STRATEGY_LAYER_SPEC`), but they are raised by rules and answered in the UI, not
  by the agent.
- Memory holds the plan in exactly two nodes: the two "Masterplan locked: V1" decisions of 2026-09-05.

### 1.2 AI SEO (the `search` domain)

- **The owner has** the editing aid built on their own definitions (`SEO_EDITING_AID_SPEC`,
  `ARTICLE_ANSWERS_SPEC`): usability is the questions a text answers in AI search; authority is links to the owner's
  own relevant pieces. Routes under `/apps/search/seo/`: `answers`, `claims`, `structure`, `structure/patterns`,
  `own_links`, `title`, `suggest`, and saved drafts (13 for the owner) with `analyze` and `prune`.
- **The agent has** `search.query` with `search_type=seo_analysis`. That is the old keyword-density and readability
  analysis, and it analyses the `query` argument as if it were the article: an agent calling it gets statistics about
  its own search phrase. None of the owner's SEO tools is an agent tool, and nothing about the drafts reaches the
  planner.

### 1.3 RippleTrace

- **The owner has** 241 stored pieces (`drop_points`): what each answers (`piece_answers`), its links to and from the
  owner's other pieces, series order, hand-recorded citations, share drafts, and the causal, narrative, prediction,
  playbook and strategy reads. About 40 routes.
- **The agent has** no RippleTrace tool. Two things reach it indirectly:
  - `memory.recall` returns the published text (`published_work` chunks, 1,201 nodes), but not what RippleTrace
    knows about the pieces: answers, links, series, citations, which pieces nothing links to;
  - the Resolution Check line in the Work block names, per Work, the questions AI search missed and which of the
    owner's pieces answer them (`ARTICLE_ANSWERS_SPEC` phase C). It is the only SEO or RippleTrace signal the agent
    gets.

**The shape across all three:** a working engine with a page in front of it, and the agent beside it with generic
tools and a short prompt block. Nobody decided the agent should not have more; it was never built. This is the
repo's dead-twin pattern in another form (`docs/verification/RECURRING_DEFECT_PATTERNS.md`): built for the page,
one wire short for the agent.

---

## 2. The rule: decide from the prompt, work from tools, change by proposal

Since runtime 2.26.0 a step can pass an earlier step's result into a later one (`{"$from_step": N}`, FR-46), which is
how `content.draft` takes research. A run still cannot **plan** from a result: the plan exists before any step runs.
So access comes in three kinds:

1. **To decide with, it goes in the prompt**, compactly. *Which strategy is stalled, which question nothing answers,
   which piece nothing links to.* If it is behind a tool, the planner cannot choose on it.
2. **To work with, it is a read tool** whose result feeds a later step: a piece's full text and answers handed to
   `content.draft`, a draft's structure analysis handed to a rewrite.
3. **To change the owner's systems, it proposes and the owner confirms**, as `market.propose` already does (and as
   Work proposals do). The agent never edits the plan, a draft or a piece directly.

Every new tool declares `args_schema` and, if a later step may reference it, a closed `result_schema` in
`apps/_shared/tool_results.py` (`CLAUDE.md`; enforce mode refuses a mismatch). A domain's prompt block is read
through a registered job or syscall, never a cross-app import, as `masterplan.planning_context` is.

---

## 3. The MasterPlan

### 3.1 See: the plan in the prompt

Replace the plan block with the whole plan, compact (estimate ~1,000 more characters for the owner's plan):
- the vision, one paragraph, from the locked version;
- the targets and the target date, with the ETA if one is computed;
- each objective with its intent, one line;
- each phase in order: status, duration, dependencies; the current one marked;
- every strategy under its phase and objective: open ones with task counts (as today), finished ones with their
  outcome and note, so the agent does not re-propose what was tried;
- the goals, as today.

Read through `masterplan.planning_context`, extended. The IDs stay, so `task.create` still attaches correctly.

### 3.2 Reference

With §3.1 in the prompt the agent can answer "what should I do this week toward Foundation Building?" from the plan,
and its tasks and drafts can name the real objective. No new tool is needed for this.

### 3.3 Help work on it: `masterplan.propose`

One propose-only tool. Kinds (decision 2 settles which ship first):
- **a new strategy** under a phase and objective;
- **a strategy concluded**, with an outcome and a note (the judged path that has never been used, §1.1);
- **an objective's intent revised**;
- **a phase change**: advance, reorder, change a duration;
- **a target change**.

Each lands as a proposal the owner confirms or dismisses. A confirmed proposal applies through the existing verbs.
Whether a change edits the locked plan or makes a new version is decision 3 (taken: strategies and phases in place,
objectives and targets as a new version), and it belongs with
`MASTERPLAN_REFINE_VS_REVISE_SPEC` (refine = change inside the plan; revise = a new version).

---

## 4. AI SEO

### 4.1 See

A short block: the saved drafts (13 for the owner), each with its title, when it was last analysed, and the one
finding that most needs work (an unanswered question, a missing own-link), capped at the most recent N (decision 1).

### 4.2 Work with: read tools

- **`seo.read_draft`**: a saved draft's text and latest analysis, for a later step to work on;
- **`seo.analyze`**: the owner's own analysis of a text: what it answers and claims, its structure, its own-link
  suggestions. It wraps the existing `answers`, `claims`, `structure` and `own_links` services.

### 4.3 Change: `seo.propose`

An edit to a saved draft (a new title, a section, own links to add), shown beside the draft for the owner to accept
or dismiss. The agent never overwrites a draft.

### 4.4 Retire the broken path

`search.query`'s `seo_analysis` mode analyses the query string. Remove that mode from the tool's description and
schema, or point it at `seo.analyze` (decision 5).

---

## 5. RippleTrace

### 5.1 See

A summary block, not the 241 pieces:
- pieces per Work and per series, with the latest date;
- **gaps:** pieces nothing links to; series with a missing neighbour link; questions the Resolution Check missed that
  no piece answers;
- what has a pending share draft.

### 5.2 Work with: read tools

- **`rippletrace.read_piece`**: one piece's text, answers, links to and from it, series neighbours and citations
  (the existing `/drop_points/{id}/answers` and `/links` reads);
- **`rippletrace.find_pieces`**: pieces by Work, series, theme or an unanswered question, so a plan can pick its
  sources.

### 5.3 Change: proposals

- a link to add between two pieces (the owner edits the piece on its platform; A.I.N.D.Y. records the intent);
- a share draft for a piece;
- a citation to verify.

---

## 6. The Collaborator

The Collaborator (the chat face) and agent runs read the same planner context (`render_work_block` is shared for
this reason). This spec assumes the Collaborator gets the same access (decision 4).

---

## 7. What it does not do

- The agent never changes the plan, a draft or a piece without the owner's confirmation.
- It does not publish anything or edit a piece on its platform.
- It does not add paid calls of its own. The read tools read stored data; `seo.analyze` uses the services the
  owner's page already uses, paid through `provider_keys` like every other call (FR-59).
- It does not cover the other 13 domains. They may be added later on the same rule (§2).

---

## 8. Decisions: the owner's, **all six taken 2026-12-12, as recommended**

1. **Prompt budget.** The prompt is ~2,900 tokens today. Recommended: **cap each domain's block** (plan ~1,500
   characters, SEO ~800, RippleTrace ~1,200), so the prompt grows by about a quarter, and say in the block when
   something was cut. Alternative: let the Work block shrink to make room. **Taken: capped per domain.**
2. **Which proposal kinds ship first.** Recommended: **a new strategy, and a strategy concluded**: the two the owner
   meets most often, and the second opens the judged-outcome path. The rest later. **Taken.**
3. **A confirmed MasterPlan change: edit the locked plan, or a new version?** Recommended: **strategies and phases
   change in place** (they are the strategy layer, built to change), **objectives and targets make a new version**,
   following refine vs revise. Settle together with `MASTERPLAN_REFINE_VS_REVISE_SPEC` §5. **Taken: strategies and
   phases in place, objectives and targets as a new version.** *Read as objectives only since 2026-12-20: moving the target date stays a refine, as the pace panel does (`MASTERPLAN_REFINE_VS_REVISE_SPEC` §7.5, decision 6).*
4. **The Collaborator gets the same access.** Recommended: **yes**, since they share one context. **Taken.**
5. **`search.query`'s `seo_analysis` mode.** Recommended: **remove it** from the agent's tool and leave the route for
   the page. **Taken.**
6. **Where proposals are answered.** Recommended: **on each domain's own page**, beside what they change (a strategy
   proposal on the plan, a draft edit beside the draft), with a count on the Collaborator. Alternative: one review
   queue for all. **Taken: on each domain's page, with a count on the Collaborator.**

---

## 9. Parked: planner memory injection (soak register row 5a), scoped 2026-12-12

**Revisit after phase A here has given the agent a reason to be used.** Recorded so it is not re-derived.

- **The flag:** `AINDY_PLANNER_MEMORY_INJECTION` (runtime, `AINDY/agents/agent_runtime/planning.py`
  `_recall_planner_memory`). On, the planner recalls up to 6 of the user's nodes of type `outcome`, `insight` or
  `decision` most relevant to the objective (~700 tokens), adds them to the prompt under "Relevant prior memory", and
  emits `recall.used` with `operation_type = agent_planning`. Recall is scoped to the user's own nodes. Never on
  anywhere; first of the chain 5a → 5b (`AINDY_ASYNC_JOB_LOOP_CLOSURE`) → 5c (`AINDY_NEXT_ACTION_ACTING`) in the
  runtime's `docs/upgrades/SOAK_REGISTER.md`.
- **What it would recall for the owner (2026-12-12):** 1,745 nodes of those types. 1,201 published-writing chunks;
  **366 "Latency spike detected at N ms" insights** (source `system_event:feedback`, still written, newest 12-07),
  which are system noise; 21 agent findings; about 40 task and release outcomes; 2 MasterPlan lock decisions.
  Recall matches on meaning, so the noise should surface only for objectives about latency, but it is a defect of
  its own.
- **Our own planner memory block is dead:** `apps/agent/agents/runtime_extensions.py` (`enrich_context` with tags
  `agent_planning` and the run type) matches nodes tagged that way, and the owner has **0**. It has never added
  anything. Remove it when the flag goes on, so the prompt does not carry two memory blocks, one always empty.
- **The steps, when revisited:**
  1. preview: run the recall in the server's api for 3–4 objectives the owner would give, and show what it injects;
  2. one PR: `AINDY_PLANNER_MEMORY_INJECTION` on the api service in `docker-compose.prod.yml` (off unless `.env`
     sets it), our dead block removed, a test that the prompt carries one memory block;
  3. set it in the server's `.env`; deploy;
  4. optional, separate: stop the latency-spike feedback from being stored as insights;
  5. the read after real runs: presence `recall.used` / `agent_planning`; failure, a plan citing memory not the
     user's (report at once); quality by the owner's judgement. Record it in a `docs/runtime/` note for the runtime.
- **Cost:** one embedding per plan, on the server's key for the owner. **Risk:** low; the flag only changes the prompt.
- **Why it waits:** with §3.1 in the prompt, the plan no longer depends on memory to reach the agent, and the
  remaining value of injection is prior findings and outcomes. It needs runs either way, and runs need §3–§5.

---

## 10. Phases

| Phase | What | Schema |
|---|---|---|
| **A** ✅ **built 2026-12-12** | **See.** The three prompt blocks (§3.1, §4.1, §5.1) within decision 1's budget; `seo_analysis` handled (decision 5). Tests: each block's content and cap; the prompt total. Then the owner uses the agent on real work, which is the point. As built:
  - **MasterPlan:** `masterplan.planning_context` now also returns `plan` (version, target date, vision, mechanism and success criteria from `structure_json`, the goal value, ETA and pace), `objectives`, `phases` (in order, the current one marked) and `finished_strategies` (with outcome and note). `_render_plan_block` in `apps/agent/agents/runtime_extensions.py` always keeps the IDs, the current phase, the open strategies and the goals, then adds vision, target, phases, objectives and ended strategies in that priority while they fit, and names what it cut. **Cap 3,200 characters for the whole block** (decision 1's "~1,500" read as what the plan adds to the ~1,200 the block already was; first set at 2,800, which on the owner's live plan (2,532 used) cut the 3 objectives, so raised by the owner the same day);
  - **RippleTrace:** job `rippletrace.planning_context` (`apps/rippletrace/services/agent_context.py`, cap 1,200): pieces and date range, orphans (no inbound link from the owner's other pieces, most recent named), series whose pieces do not link to the next, each series with its Work (through `masterplan.works_by_container`: pieces map to Works by series, not directly), pieces with unread links, share drafts made. The missed Resolution Check questions are **not repeated** here: the Work block already carries them with the pieces that answer them;
  - **SEO:** job `search.seo_planning_context` (`apps/search/services/agent_context.py`, cap 800): the 6 most recent drafts, each published or not, words, last analysed and whether edited since, and the first `warn` suggestion of its latest analysis. Stored analyses only: no new analysis, no paid call;
  - both read through `_build_domain_block` (a 1,600-character backstop), placed after the market block; `apps/_shared/context_block.py` fits lines under a cap;
  - `search.query` refuses `seo_analysis` for the agent and no longer lists it; the page's route keeps it;
  - the Collaborator starts agent runs, so it gets all of this with no change of its own (decision 4);
  - `tests/unit/test_agent_domain_access.py` | none |
| **B** ✅ **complete 2026-12-23** | **Work with.** `seo.read_draft`, `seo.analyze`, `rippletrace.read_piece`, `rippletrace.find_pieces`, each with `args_schema` and a closed `result_schema`. The three read tools came with phase C (§11). **`seo.analyze` built 2026-12-23** (`apps/search/services/seo_analyze.py`, syscall `sys.v1.seo.analyze`): a saved draft by name or id, or any text the run has; `parts` **structure** (free) and **own_links** (one embedding) by default; **answers** or **claims** (a gpt-5.5 call of 25 to 50 s each) only when asked and **at most one per call**, since a tool step has about 120 s; a paid part asks `can_pay` first and a user without a key gets a sentence in `refused`, not a failed step; **nothing is stored**, so the draft's analysis history stays the owner's. Risk medium, `external_api_call`, like `arm.analyze`. `test_seo_analyze.py` | none |
| **C** | **Change.** `masterplan.propose` with decision 2's kinds; `seo.propose`; RippleTrace proposals; where they are answered (decision 6). **MasterPlan built 2026-12-21** (`MASTERPLAN_REFINE_VS_REVISE_SPEC` §7.11–§7.12: a table per domain, `plan_proposals`, answered on the plan map with a count on the Collaborator); **SEO built 2026-12-22** (§11.4, with `seo.read_draft` from phase B); **RippleTrace built the same day** (§11.5, with `rippletrace.read_piece` and `find_pieces` from phase B) | a proposals table per domain |
| **D** | Revisit §9 (memory injection) once runs exist | none |

Each phase is one PR per domain where that keeps it reviewable. A changes only what the planner reads.

---

## 11. Phase C for AI SEO and RippleTrace: scoped 2026-12-22

The owner, 2026-12-22, after the MasterPlan's proposals shipped: SEO and RippleTrace next, one PR each, on the same
pattern (`MASTERPLAN_REFINE_VS_REVISE_SPEC` §7.11–§7.12): the agent proposes with a reason, nothing changes until the
owner accepts, a dismissed proposal is not made again, an open one goes stale when its subject changes, a few wait at
most, and the agent's prompt lists what it proposed. Each domain answers on its own page, with the Collaborator's
count covering all three (decision 6).

**Found while scoping:** the agent cannot read what it would propose on. It sees one line per draft and a summary of
the pieces (phase A), never a draft's text or a piece's links. Phase B's read tools are not built. An own link needs
the draft's text and the pieces it could link to, so each PR brings the read tools its proposals need.

### 11.1 AI SEO: `seo.propose` and `seo.read_draft`

- **`seo.read_draft`** (phase B): a saved draft's title, text and target keywords, and its latest stored analysis,
  including the own-link suggestions. Stored readings only: no new analysis and no paid call.
- **`seo.propose`**, kinds:
  - **a title:** a new title for a draft;
  - **an own link:** a phrase in the draft to link to one of the owner's published pieces (authority is links to the
    owner's own relevant pieces: the owner's definition, `owner-seo-definitions`). The target must be a stored piece.
- **Accepting** applies it to the saved draft, which is the owner's working copy: the title is set, or the phrase
  becomes a link. The draft keeps no history of its text, so the accepted change is shown in the answer and the
  proposal keeps the text it replaced.
- **Stale** when the draft's text changes after the proposal (it is read against a fingerprint of the text), or when
  the draft is published or deleted.
- **Answered** beside the draft in the AI SEO tool.
- Table `seo_proposals` (search domain).

### 11.2 RippleTrace: proposals, `rippletrace.read_piece` and `rippletrace.find_pieces`

- **`rippletrace.read_piece`** and **`rippletrace.find_pieces`** (phase B, §5.2): a piece's text, answers, links to
  and from it, series neighbours and citations; pieces by Work, series, theme or unanswered question.
- **`rippletrace.propose`**, kinds:
  - **a link to add:** piece A should link to piece B (an orphan, or a missing series neighbour). The owner edits the
    piece on its platform, so accepting adds a task, "Link A to B", with both addresses. The task is the record that
    it is done: a stored piece is not re-fetched on a schedule, so A.I.N.D.Y. cannot see the link appear;
  - **share drafts for a piece:** an older piece the agent finds worth sharing. Accepting queues it
    (`share_drafts.queue_piece`, the owner's own "ask for drafts" path), which writes the four drafts;
  - **a citation to check** (decision 4): a page the agent came across that seems to cite a piece. Accepting runs
    the existing verifier (`citation_record`), so the page, not the agent, decides whether it counts.
- **Stale** when the subject changes: the piece already has drafts, the citation is recorded, either piece is
  deleted.
- **Answered** on the RippleTrace page, beside the piece.
- Table `ripple_proposals` (rippletrace domain).

### 11.3 Decisions, all seven taken 2026-12-22 as recommended (owner: "go with your recs")

1. **Order.** Recommended: **SEO first**, the smaller PR; then RippleTrace.
2. **Read tools in the same PR.** Recommended: **yes**, only those the proposals need (`seo.read_draft`;
   `rippletrace.read_piece` and `find_pieces`). `seo.analyze` (a fresh analysis, which can make model calls) stays
   for later. Alternative: phase B as its own PR first.
3. **SEO kinds.** Recommended: **a title and an own link only.** The spec's third, **a section**, is the agent writing
   prose into a draft, and the owner put the writing before publication with the author (2026-10-25, share drafts).
   Alternative: sections too, shown as a suggestion to paste rather than applied.
4. **A citation to check.** The owner retired paid citation discovery on 2026-09-16 (about $65 a month for about
   three citations in 18 months). Recommended: **keep the kind, for pages the agent meets in a run it was already
   doing**, never a search for citations. The tool says so, and no run is started to look. Alternative: drop the kind.
5. **Accepting an SEO proposal edits the saved draft.** Recommended: **yes**, keeping the replaced text on the
   proposal. Alternative: accepting copies the change for the owner to paste.
6. **How many wait.** Recommended: **3 per draft for SEO, 5 for RippleTrace** (it spans 241 pieces), the same
   no-clock staleness and "dismissed stays dismissed" as the plan's.
7. **A link to add becomes a task.** Recommended: **yes**, in the task list with both addresses; completing the task is
   how it is marked done. Alternative: a list on the RippleTrace page only.

### 11.4 AI SEO as built, 2026-12-22

- **`seo.read_draft`** (`sys.v1.seo.read_draft`, `apps/search/services/seo_proposals.py`): a draft named by its name or
  id, with its title, text (up to 20,000 characters), target keywords, the findings of its latest stored analysis
  (up to 8) and the owner's pieces it already links to. No paid call: the own-link reading it uses
  (`rippletrace.public.own_pieces_linked`, new) does not embed. The "relevant pieces not linked yet" list does embed,
  so the agent finds candidates with `memory.recall`, which it already has, and names the piece.
- **`seo.propose`** (`sys.v1.seo.propose`): `title` (title), or `own_link` (phrase, piece by title or address,
  resolved by `rippletrace.public.resolve_own_piece`, new; by title the earliest copy's address is used). Refused,
  with a reason the run reads: a published draft, a phrase that does not appear exactly once as written, a piece that
  is not the owner's, the draft itself, a piece already linked, a dismissed proposal, three already waiting.
- **The table** `seo_proposals` (migration `sp1seoprop0001`), deleted with its draft.
- **Stale** is checked against the draft as it is, not a fingerprint: a title proposal when the title moved; a link
  when its phrase is no longer there exactly once or the piece is now linked. So accepting one link does not close the
  others, as a whole-text fingerprint would have.
- **The AI SEO tool** shows the open draft's proposals under the draft picker, each with its why. **Accept** waits
  while the editor holds unsaved changes (it changes the saved draft), then reloads the draft; **Dismiss** takes an
  optional note.
- **The agent sees** its open SEO proposals and those dismissed in the last 90 days in the SEO block of its prompt
  (within the block's 800 characters). **The Collaborator** counts them beside the plan's
  (`GET /apps/seo/proposals/waiting`).

### 11.5 RippleTrace as built, 2026-12-22

- **New agent tools module** `apps/rippletrace/agents/` (RippleTrace had none), registered at boot. Its syscalls are
  module-level functions: the registry refuses a second registration with a different handler, and a handler built
  per call by a factory is a different handler each time the domain registers (it took the domain down at boot in the
  first test run).
- **`rippletrace.read_piece`**: a piece named by id, title or address (its earliest copy), with its text (up to
  15,000 characters), the questions it answers, its links to and from the owner's other pieces, its series place and
  whether the neighbours link, up to 10 recorded citations and its share-draft status. Stored data only.
- **`rippletrace.find_pieces`**: by `series`, `work` (a Work's name, through the series it is tied to), `text` (words
  in the title or themes) and `orphans` (linked from no other piece of theirs), newest first, at most 20. Pieces by
  an unanswered question are not built: the Resolution Check's missed questions already reach the agent in the Work
  block (§5.1).
- **`rippletrace.propose`**: `link` (piece and `to`), `share_drafts` (a piece whose drafts were `skipped` or
  `failed`, with stored text), `citation` (piece and `url`; the tool says only pages met in this run, never a search).
  Refused with a reason: a piece that is not the owner's, a link to itself or one already there, drafts already
  written or queued, an address that is one of the owner's own pieces, a page already recorded, a dismissed
  proposal, five waiting.
- **Accepting:** a link adds a task, `Link "A" to "B": <B's address>`, through `sys.v1.task.create` (RippleTrace
  imports nothing of tasks); share drafts are queued with `share_drafts.queue_piece`; a citation goes to
  `citation_record.record_citation`, and the proposal is `accepted` whatever the verifier says, with its verdict in
  `result` (verified, unverified, or not a citation).
- **The table** `ripple_proposals` (migration `rp1rippleprop0001`), deleted with its piece.
- **The RippleTrace page** shows each proposal under its piece, and a line above the list naming the pieces that have
  one. **The agent sees** its open and recently dismissed proposals at the end of the RippleTrace block (within 1,200
  characters). **The Collaborator** counts them beside the plan's and the SEO drafts'.
