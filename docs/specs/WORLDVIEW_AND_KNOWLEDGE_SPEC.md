---
title: "Worldview and Knowledge — what the partner knows, and how it knows it"
last_verified: "2027-01-01"
api_version: "1.0"
status: draft
owner: "app-team"
---

# Worldview and Knowledge

**Status:** written 2026-08-23; **re-scoped 2026-12-23** against what has been built since (§2). Of the five layers,
three now exist in other specs; **positions** (layers 2–3) are the one still with nothing. **All seven decisions taken
by the owner 2026-12-23, as recommended** (§6). **Phase A built the same day** (§5); **phases B and C built 2026-12-24**, **phase D built
2027-01-01** (§5). The backfill finished 2026-12-31, after OpenAI's credits returned. *(Until 2026-12-23 the status was only the 09-27 note that the Work model answered
decision 4.)*

**What the re-scope found, in one paragraph.** August assumed positions would come from conversation through a model
deciding what the person believes, and asked whether to generalise the identity evidence model. Since then two things
changed the answer. The owner's **published writing is in memory** (1,207 passages from about 200 pieces, #435): that
is where the owner states positions, in their own words, with dates. And the **propose-then-confirm** pattern the
August text asked for already runs at scale on the owner's facts: 319 claims about their Works decided (140 confirmed,
43 denied, 136 skipped), and a denied one is never said again (the drafter's NEVER SAY list). So positions are proposed
from the owner's writing, each citing the passages, and the owner confirms, denies or skips them — the claims model,
not the identity vote model. Conversations stay out: the directing-time decision keeps prompt text off the server.

**Framing constraint (August, unchanged).** A.I.N.D.Y. is a persistent execution partner, not an assistant. Nothing
here imports assistant vocabulary.

- **Memory** answers *"what do I know about you?"*
- **Worldview** answers *"how have you come to understand the world?"*
- **Key positions** answer *"what have you figured out recently?"*

---

## 1. Five layers, deliberately not merged — and where each lives now

| Layer | Holds | Where it lives (12-23) |
|---|---|---|
| **Personal context** | facts and preferences | the identity profile (`apps/identity`); thinly fed (4 signals, 1 dimension) |
| **Worldview** | durable positions, principles, heuristics, distinctions | **nothing** — this spec |
| **Key positions** | recent conclusions, some of which become worldview | **nothing** — this spec (a position's state, §4.2) |
| **Knowledge / work** | what has been researched, built, written | the **Work model** (10 Works, presence, confirmed claims; `WORK_MODEL_SPEC`) and the published writing in memory (`content_archive`, #435) |
| **Active state** | priorities, unresolved decisions, open questions | the plan, its proposals, the Goals layer, runway |

Collapsing these is what produces "Shawn likes X, Shawn is working on Z" — true, and almost useless to a partner
that has to act.

---

## 2. What exists today — audited 2026-12-23

### 2.1 The owner's positions are already written down, in memory

`content_archive` (WORK_MODEL_SPEC §5, phase B, 09-30) stores the owner's articles as memory nodes, source
`published_work`, tagged with the piece, its series and its Works: **1,207 passages** on 2026-12-23, from DEV,
Substack and Medium, cross-posts collapsed. Recall returns them (`memory.recall` with `tags=["published_work"]`).

That is the source August lacked. A published piece argues positions, in the owner's words, with a date: *capability
≠ product* is a sentence the owner wrote, not something a model has to guess from a chat.

### 2.2 Propose-then-confirm runs at scale on facts

`resolution_claims` holds the owner's decisions on claims about their Works: **140 confirmed, 43 denied, 136
skipped**. The drafter writes only confirmed claims and lists denied ones under **NEVER SAY** (`draft_service`). That
is August's three requirements met for facts:

1. **provenance** — each claim comes from an engine answer or a source, kept;
2. **confidence** — the person's decision replaces the model's guess;
3. **correction outweighs inference** — a denied claim is never asserted again.

### 2.3 The identity evidence model is fed, barely

`identity_signals`: 4 rows, 1 dimension (0 in August). The recency-decayed vote (`identity_inference_service`) is the
right model for traits observed from behaviour. It is the wrong one for positions, which the person states and can
confirm; §4.1.

### 2.4 "Insight" is still telemetry, and now also the owner's writing

`memory_nodes` holds 4,159 rows: 4,054 typed `insight`, of which 1,207 are the published passages and 2,847 runtime
telemetry (`execution.started …`). The August naming rule stands: positions get their own table and the word
**position**, never `insight`.

### 2.5 Documents and knowledge

August's worked example (MasterPlan V4 imported as one 23,124-character turn, nothing extracted) is overtaken: the
strategy layer seeds objectives, phases and strategies from the Genesis draft, and refine/revise keep the plan's
history. What is still missing is the same thing for the person: the positions behind the plan.

### 2.6 What is deliberately not a source

**Conversations.** `DIRECTING_TIME_SPEC` decision 3: a prompt's text is never stored or sent; only times and ids
leave the laptop. Extracting positions from Claude Code transcripts would reverse that, and is out of scope unless
the owner decides otherwise.

---

## 3. The re-scoped claim

A position is something the owner holds, **stated in their writing and confirmed by them**, with the passages that
state it. The system proposes; the owner decides; a denied position is never proposed or used again. Positions feed
the **loop** — what the agent plans with and what the drafter writes from — and **never the score**.

---

## 4. Design

### 4.1 The model

New app-owned table, `positions`, owned by `memory` or `masterplan` (decision 3):

| Column | Notes |
|---|---|
| `id`, `user_id` | |
| `statement` | one sentence, in the owner's terms (*"Capability is not a product"*) |
| `position_key` | normalised statement, so a re-proposal of a denied position is recognised (the `claim_key` precedent) |
| `status` | `proposed` → `held` (confirmed) \| `denied` \| `skipped`; a held one can later be `abandoned` (§4.2) |
| `first_stated` | the date of the earliest passage that states it |
| `last_developed` | the latest passage that states or develops it |
| `source` | `writing` (proposed from published work) \| `stated` (entered by the owner) |
| `decided_at`, `created_at` | |

And `position_evidence`: (`position_id`, `memory_node_id` or piece id, `quote` ≤ 300 characters, `published_on`). The
evidence is the provenance: *first emerged February 2026, developed in 17 pieces, last August 2026*, each openable.

Not a generalised `IdentitySignal`: traits are inferred from behaviour by a decaying vote; positions are stated and
decided. Copying the claims pattern, not the vote, is the August decision 1 answered.

### 4.2 States

`proposed → held → abandoned`, plus `denied` and `skipped` for a proposal.

- **Held** is the owner's confirmation.
- **Abandoned** is the owner saying *I used to hold this and stopped*. Kept, never deleted: how someone changed their
  mind is information (August §3).
- **Evolving / challenged** (August's lifecycle) come later, from new writing (§4.4, phase D): a new piece that
  restates a held position extends `last_developed`; one that contradicts it is proposed as a challenge for the owner
  to decide.

### 4.3 Where positions come from

1. **The owner's published writing** (decision 1). A job reads the archived passages piece by piece and proposes
   positions, each with the quotes that state it. A backfill once over the catalogue, then each newly archived piece.
   A paid model call, on the owner's key (`llm_client`, FR-59), behind `@outward_job` so the laptop's dev stack never
   runs it.
2. **Stated by the owner** at any time, with no evidence required.
3. **Never** from conversations (§2.6), and never silently: nothing is used until it is held.

### 4.4 What consumes held positions

- **The planner** (decision 4): a short block, *"The user holds: …"*, the held positions most related to the
  objective, capped like the other context blocks.
- **The drafter** (`content.draft`): held positions as a *the person holds* list beside the confirmed facts, and
  denied ones beside NEVER SAY, so a draft argues the owner's positions and never one they rejected.
- **Not the Infinity score**, no KPI, no goal (decision 5).
- **Not MCP** until decided (decision 6).

### 4.5 Where the owner sees them

A **Worldview** panel (decision 7): proposals to confirm, deny or skip, each with its quotes and dates; the held
positions with *first stated / last developed / N pieces*; abandoned ones kept and collapsed.

---

## 5. Rollout

1. **Phase A — model, stated positions, panel.** Tables, migration, routes, the panel; the owner can state and abandon
   positions. Nothing reads them yet. **Built 2026-12-23**: `apps/masterplan/worldview.py` (`positions`,
   `position_evidence`), migration `wv1positions0001`, `services/worldview.py`, `/apps/positions` (read, state,
   decide, abandon, hold again), `WorldviewPanel.jsx` on the Memory page (renders nothing where the route is absent,
   as in the runtime-only profile). A stated position is held at once and outranks an earlier denial; a denied one
   is recognised reworded by the claims' similarity (`is_refused`, phase B's guard). The never-the-score test is
   `tests/unit/test_worldview_positions.py::test_nothing_that_scores_reads_positions`.
2. **Phase B — proposals from writing.** The extraction job: a sample of ten pieces first, read by the owner before the
   backfill runs on the rest, so the extraction prompt is judged on real output before it spends. **Built 2026-12-24**:
   `services/worldview_reader.py` reads each archived piece once (`worldview_reads`, migration `wv2reads0001`, with the
   tokens each read spent) and proposes up to five positions a piece, on `gpt-5.5` (`AINDY_WORLDVIEW_MODEL`). A
   position is kept only with a quote found word for word in the piece; one the person denied is never proposed
   again; a restatement adds evidence to the position already there and moves `first_stated` / `last_developed`.
   The job `masterplan_worldview_read` (outward, every 30 minutes) reads `AINDY_WORLDVIEW_READ_PER_TICK` pieces per
   person, **0 by default**: the sample of ten is run by hand (`read_unread(db, user, 10)`), and the backfill starts
   only when the owner has judged it and the variable is raised. Phase D's "each newly archived piece" is the same
   job once it is on.
   **First sample, 2026-12-24** (the ten oldest pieces, the 2025 ChatGPT case studies): 35 proposals at five a piece,
   about 2,000 input and 360 output tokens a piece. Quotes and merging worked; the volume (~600 across the catalogue)
   and near-repeats in other words ("AI isn't replacing … it's multiplying …" five ways) did not. Changed the same
   day: at most **two** a piece, the piece's central positions and not its slogans, and the model numbers the known
   positions (`K3`) so it can say one is the same in other words. The 35 are cleared and the ten reread after this deploys.
3. **Phase C — consumers.** The planner block and the drafter's lists. **Built 2026-12-24**: the job
   `masterplan.worldview_context` (`worldview.planner_context`) gives the planner *POSITIONS THE USER HOLDS*, held
   only, most recently developed first, at most 15 and 1,400 characters, between the Work block and the domain
   blocks. The planner-context hook is not given the run's objective, so "the ones most related to the objective"
   (§4.4) is all of them while they are few and the cap meanwhile. `content.draft` gets *POSITIONS THE PERSON HOLDS*
   and *POSITIONS THE PERSON REJECTED* (`worldview.drafter_lists`, 40 each), and its prompt says a draft may argue
   the first and never the second. Proposed, skipped and abandoned positions reach neither.
4. **Phase D — evolution.** New writing extends `last_developed` or proposes a challenge. **Built 2027-01-01**:
   `services/worldview_challenges.py`, `position_challenges` and `positions.challenges_checked_at` (migration
   `wv3challenges0001`), `POST /apps/positions/challenges/{id}/decide`, *Have you changed your mind?* in the panel.
   - **Extending** was already phase B's. One fault fixed: the reader showed the model the newest 150 known positions,
     and at 183 the oldest held ones had dropped out and could gain nothing. Held ones now come first, 300 at most.
   - **Challenging compares positions, not pieces**, in the same job after the reads: each position never compared, or
     with evidence since, against every one last argued before it, 40 a tick in one model call. All 186 pieces had been
     read before this existed, so a check while reading would have missed every change already in the catalogue.
   - **Only a question.** `changed` abandons the earlier one (kept, with what replaced it) and holds the later; `both`
     holds both; `earlier` keeps the earlier and skips the later. A pair is asked about once, and only while the earlier
     one is held. Consumers read held positions, so an answer reaches the planner and the drafter with no change there.
   - **The prompt was judged on the owner's 155 live positions first.** Asked for contradictions it returned none; asked
     which earlier sentence the author would no longer write unchanged, four to eight in the whole catalogue.
   - **Whole positions, in the person's words (2027-01-02).** The first question the owner answered showed a claim cut from its
     point: *"An agent can create enormous progress without your continuous involvement"*, where the piece's next line is
     the limit (*"if you do not have the methods to evaluate that progress, capability can outrun understanding"*). The
     reader had proposed the two halves separately. Now the prompt asks for the whole position, and a quote may run over
     both sides; a proposal, a held position or a question's later side can be put **in the person's own words**
     (`/reword`, or `statement` with an answer), keeping its evidence; and each quote can be opened in its surrounding text.
     Pieces already read are not read again, so proposals from before this keep their wording until the person rewords them.
   - **Checked in context before it is asked (2027-01-02).** The second question set *"this era is about training the AI to
     recognize you, not training it to get facts right"* (being found in AI search) against a claim that AI can filter
     misinformation: two subjects, one vocabulary. Each pair the comparison finds is now read again with the text around
     its quotes, and asked only if both answer the same question and cannot both stand; otherwise it is kept as
     `unrelated`. Tried three times each: 0 of 39 on the 13 pairs found so far, 11 of 12 on four invented reversals. So the
     "four to eight" above were false ones, and **the catalogue holds no change of mind found yet**. The reader is also told
     to name a position's subject when only its piece makes it clear.

---

## 6. Decisions — **all seven taken by the owner, 2026-12-23, as recommended**

1. **Sources:** *Recommended: the owner's published writing, plus positions the owner states.* Conversations stay out
   (§2.6).
2. **Proposed then confirmed, never silent; a denied position is never proposed or used again.** *Recommended: yes*,
   the claims pattern.
3. **Owning domain:** *Recommended: `masterplan`*, beside Works and claims, where the drafter and the planner context
   already read; `memory` holds the passages, and positions cite them by id.
4. **The planner sees held positions:** *Recommended: yes*, a capped block of the related ones.
5. **Never the score:** *Recommended: yes*, stated and guarded by a test, as runway is.
6. **MCP (claude.ai, ChatGPT):** *Recommended: not at first.* Decide after the first held set exists; they come from
   public writing, but the selection is the owner's.
7. **Where the panel lives:** *Recommended: the Memory page*, as a Worldview section: positions are about how the owner
   thinks, not the plan. Alternative: beside Works on the MasterPlan page.

Phase B's cost, for decision-making: about 200 pieces, about 1,207 passages; one model pass per piece at a few
thousand tokens is roughly a dollar or two on a small model, more on `gpt-5.5`. The sample of ten in phase B gives the
real number before the backfill.

---

## 7. Relationship to the refine spec (August, unchanged)

`MASTERPLAN_REFINE_VS_REVISE_SPEC` and this one are siblings: **refine**, the plan's model evolves through execution;
**worldview**, the person's model evolves through work. Both keep history rather than overwriting state, and both
distinguish "this changed" from "this was replaced".
