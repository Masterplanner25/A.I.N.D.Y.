---
title: "MasterPlan — Refine vs Revise, and the missing Strategy layer"
last_verified: "2026-12-21"
api_version: "1.0"
status: draft
owner: "app-team"
---

# MasterPlan — Refine vs Revise, and the missing Strategy layer

**Origin:** an owner conversation, recorded here because it names a distinction the domain has no
vocabulary for. The design below is a proposal; §1 is audited fact.

**Status:** scoped for building 2026-12-20 (§7); all nine decisions in §7.5 taken the same day, as recommended. Steps (a) the record (§7.7), the plan map (§7.8) and (b) the review (§7.9) built the same day; (c) revise with carry-forward built 2026-12-21 (§7.10); agent proposals (d) scoped the same day (§7.11), its seven decisions taken as recommended, and built (§7.12). The build order is complete.

The owner's account of how the original MasterPlan formula came to exist:

> Execute against the plan → report what actually happened → compare it with what the plan assumed
> → **refine** → execute the refined version.

The point being that refinement was not a step *inside* the formula. **It was the mechanism that
produced the formula.** The plan was never a static roadmap; it was a continuously refined model of
the work, and the loop that refined it is recognisably the ancestor of the Infinity Algorithm's
own closed loop.

---

## 1. What exists today — audited 2026-08-23, not assumed

| | |
|---|---|
| Model | `MasterPlan` (`apps/masterplan/masterplan.py`) — `start_date`, `duration_years`, `target_date`, `status`, `is_active`, `is_origin`, `structure_json`, `posture`, **`version_label`** |
| Related | `Goal`, `GoalState` (the goal-attainment work), `GenesisSessionDB` |
| Verbs | `POST ""` (create) · `/lock` · `/{id}/activate` · `/{id}/activate-cascade` · `PUT /{id}/anchor` · `/feedback` · `/me/recalculate` · `GET /{id}/projection` · `/me/history` |

Two findings from that audit:

- **There is no Strategy layer.** (Still true 2026-09-05. `STRATEGY_LAYER_SPEC.md` now carries
  the live-schema evidence, the **Phase** axis this spec does not model, and the migration —
  including the finding that the plan's five phases already exist as ordinary task rows.)
  Across `apps/masterplan/**` and all three MasterPlan specs
  (`MASTERPLAN_DOMAIN_ENGINE_SPEC`, `MASTERPLAN_REDESIGN_BRIEF`, `MASTERPLAN_GOAL_ATTAINMENT_SPEC`):
  `strategy` appears **0 times**, `revise` **0 times**, `objective` **once**. This is missing from
  the design corpus, not merely unimplemented.
- **`version_label` exists and nothing governs it.** There is a column for a plan's version and no
  operation that changes it, and no rule for when it should. A plan is created, locked, activated —
  and after that the surface offers no way to say "this is the same plan, pursued differently".

So the current model can express *that a plan changed* only by creating another plan.

---

## 2. The distinction

Three operations, not one, and they differ by **what they are allowed to change**:

| Operation | Changes | Version |
|---|---|---|
| **Update progress** | Records what happened. Task status, evidence, measurements | unchanged |
| **Refine** | *How* an objective is pursued — clarify objectives, replace an ineffective strategy, reorder or rescope tasks, absorb operational learning | **unchanged** — the plan keeps its identity |
| **Revise** | *What* the plan is trying to accomplish — add or remove a major objective, move the destination, redefine success | **new version** |

The rule, in the owner's words:

> If the change affects **how** an objective is pursued, refine. If it changes **what** the plan is
> trying to accomplish, revise and version.

**A refinement changes the current working expression of the plan without declaring that a new plan
now exists.** That sentence is the whole specification; everything below is mechanism.

---

## 3. The layer that makes the distinction possible

```
Plan          what must ultimately become true
└── Objective the major outcomes that collectively realise the plan
    └── Strategy   the chosen approach for achieving an objective   <- MISSING TODAY
        └── Task   the concrete actions that execute a strategy
```

**Amended 2026-09-05.** There is a second axis this hierarchy does not show. The owner decided
phases sit *above* strategies, and Genesis already emits both: `phases` (5 × 12 months — *when*)
and `core_domains` (3, name + intent — *what*, i.e. the Objectives above, already generated and
currently only displayed). A strategy is **owned by an objective** and **scheduled into a phase**:

```
Objective ──owns──> Strategy <──schedules── Phase
```

Changing the owner changes what the strategy is for. Changing the phase is ordinary replanning —
**a refine**. Full model and evidence: `STRATEGY_LAYER_SPEC.md` §5.

**Strategy is the layer refinement operates on**, which is why its absence and the absence of a
refine verb are the same gap seen twice.

The owner's worked example: *publishing* is not part of the plan. It is a **strategy** for
achieving an objective — visibility, validation, audience, documenting the ecosystem. Publishing
could be replaced by live demonstrations, partnerships or documentation **without producing
MasterPlan v2**. The route changed; the destination did not.

### Why this cost something historically

> "Early on I used to confuse strategy with the overall plan… I was completing a lot of strategy,
> not necessarily completing the plan."

That is a measurement failure with a familiar shape: **effort registered against strategy while the
plan's objectives did not move**, and nothing in the model could tell the difference. It is the same
class of problem `MASTERPLAN_GOAL_ATTAINMENT_SPEC` addresses for *activity vs achievement* —
one layer up. Goal attainment asked "did completing tasks move the goal?"; this asks "did this
strategy move the objective, or should the strategy be replaced?"

---

## 4. Design sketch — deliberately thin

Not a build order. The decisions in §5 come first.

- **`Strategy`** — belongs to an `Objective`, has a status and a lifecycle including *replaced*. A
  replaced strategy is **retained**, not deleted: "we tried publishing, it did not move the
  objective" is the evidence refinement runs on.
- **`POST /apps/masterplans/{id}/refine`** — records a refinement against the current version:
  what changed, why, and which evidence prompted it. Leaves `version_label` alone.
- **`POST /apps/masterplans/{id}/revise`** — creates the next version, carrying forward objectives
  and their strategy history. This is the operation `version_label` has always implied.
- **A refinement is an event, not a mutation.** The value is the *series* — what was tried, what it
  produced, what replaced it. Recording only the latest state discards exactly the information the
  loop needs, and `score_history` already sets the precedent for append-only in this repo.

---

## 5. Open decisions — none of these are settled

1. ~~**Does a refinement need a proposer?**~~ **RESOLVED 2026-09-05 (owner):
   user-confirmed agent proposal** — *"a bit of both really."*

   The owner also supplied the **first concrete trigger**, which this spec did not have: a phase
   completing. *"A phase being completed should trigger something like a review/refine of the
   plan — especially if you finish some things quicker than you thought. Maybe some things move
   phases, maybe some things get done at the same time."*

   So: the system detects that a phase's work is done — including, pointedly, **done early** —
   proposes a review, and the human confirms. **The confirmation opens a refine rather than
   flipping a status.** Phase completion is an event that starts a conversation.

   Two things follow for this spec:

   - **Moving work between phases is a refine, not a revise.** It changes *when* and *how*, not
     *what* — the destination is unchanged. This is the cleanest worked example of the §2 rule
     the spec has, and a better one than the publishing example because it is mechanical.
   - **Early completion is the highest-value trigger, and it is already measured.** The
     Trajectory axis computes estimate-vs-actual pace, and on 2026-09-06 it produced its first
     real datum: 7.6% ahead of estimate. The signal that should prompt a review is already being
     computed for the score. See `STRATEGY_LAYER_SPEC.md` §3.

   Still open underneath this: what threshold counts as "seem to be done early" (§5.2's evidence
   question), and whether an unconfirmed proposal expires.
2. **What counts as evidence?** Task completion, goal attainment deltas, Infinity sub-scores, and
   `score_history.trigger_event` are all candidates. Attainment is the obvious first input since it
   already measures achievement rather than activity.
3. **Does refinement feed the algorithm, or only the plan?** Under this repo's own sorting rule —
   *does it feed the score, the loop, or neither?* — a strategy replacement is a strong signal about
   decision quality, and `decision_efficiency` is a live KPI. Wiring that is a separate decision and
   should not be assumed by building it.
4. **Migration.** Existing plans have `structure_json` and no objectives or strategies. Whether
   those are derived, declared, or left alone for legacy plans is unresolved.

---

## 6. Why this is worth building at all

The app currently tracks execution. This is the difference between tracking execution and **helping
the user's model of the work evolve through execution** — which is what the original MasterPlan
process did by hand, and what produced the formula in the first place.

Stated as the loop:

```
Plan → Execute → Observe → Refine → Plan'
```

That is the same shape as the Infinity Algorithm's closed loop, applied to the plan rather than to
the score. The owner's observation is that the first one produced the second. Building `refine` is
putting the mechanism that generated the system back into the system.

---

## 7. Scoped for building — 2026-12-20

**Why now.** The owner, 2026-12-20: *"I think it actually may be time to refine the plan."* The
first real case arrived the same day: three books, which are things to write, not finished work.
They went in as tasks under the strategy *Build Intellectual Property* (tasks 97–99) without a
refinement record, because there is nowhere to put one.

### 7.1 What exists, audited 2026-12-20

The strategy layer (`STRATEGY_LAYER_SPEC`) gave the plan the parts refinement works on, and some
single moves on them. None of them records why.

| Move | Route (`/apps/masterplans/{plan_id}/…`) | Under §2 |
|---|---|---|
| add a strategy (planned or emergent) | `POST strategies` | refine |
| start, conclude, abandon, displace a strategy | `POST strategies/{id}/start\|conclude\|abandon\|displace` | refine |
| move a strategy to another objective or phase | `POST strategies/{id}/objective`, `…/move` | refine |
| attach tasks to a strategy | `POST strategies/{id}/tasks` | refine |
| promote a task to a strategy | `POST strategies/promote` | refine |
| close a phase (proposed, confirmed) | `POST phase-advance/confirm\|dismiss`, `phases/{id}/reopen` | refine |
| move the target date to the projection | `POST pace/confirm` (`retarget`) | refine (owner, 2026-09-16) |

What is missing:

- **No refinement record.** §4's "a refinement is an event, not a mutation" is not built. The
  moves above change rows; what changed, why, and what prompted it are kept nowhere.
- **No review.** Each move is made alone, from wherever its button is. There is no moment where
  the plan is looked at as a whole, changed, and the change stated once.
- **No edit for an objective, or for a strategy's name or description.** (Under decision 3 of
  `AGENT_DOMAIN_ACCESS_SPEC`, an objective change is a revise anyway: §7.3.)
- **No revise.** The only way to a new version is to lock a new Genesis session
  (`masterplan_factory.create_masterplan_from_genesis`). That makes `V{n+1}` with `parent_id` set,
  seeds **new** objectives and phases from the new draft, and activation sets the old plan
  inactive. Nothing is carried forward. On the owner's plan today (V1, id 10, the only one),
  a re-lock would leave behind:
  - 4 goal → objective links, so *Financial Freedom*, *Formation of strategic partnerships* and
    *Successful deployment of enabling platforms* would lose what measures and aligns them
    (`GOALS_LAYER_SPEC` §11);
  - 8 work → objective links (`WORK_MODEL_SPEC` §3.3);
  - 4 strategies and 16 open tasks, still pointing at the old plan;
  - the 5 phases and their advance history.

  `pace.py` already names a revise-class option it cannot offer ("/revise does not exist yet").

### 7.2 Refine: one record, one review

**The record.** `plan_refinements`, append-only:

| column | |
|---|---|
| `id`, `masterplan_id`, `user_id`, `created_at` | |
| `trigger` | `owner` · `phase_advance` · `pace` · `divergence` · `agent` |
| `reason` | the owner's words: why |
| `evidence` | JSON: what prompted it (the phase that closed, the pace drift, the strategy outcome) |
| `changes` | JSON list, one per change: `{kind, target_id, from, to}` |

One refinement can hold several changes under one reason. That is the difference between "I
displaced Publishing, added Partnerships and moved two tasks *because the articles are not reaching
partners*" and three unrelated button presses.

**The single moves write one too.** Each move in §7.1 records a one-change refinement, with
an optional reason, so the series is complete whichever way a change was made (decision 2).

**The review.** "Refine the plan" on the MasterPlan page: the plan as it stands, from objectives
to strategies to open tasks, with the evidence beside it (pace, phases, strategy outcomes, goal
check-ins). The owner stages changes using the moves above, plus two new ones (rename or
redescribe a strategy; add, rename or remove a task in a strategy), writes one reason, and
confirms. Nothing applies until then. A phase-advance or pace proposal opens the review with its
evidence filled in, which is what §5 item 1 decided: *"the confirmation opens a refine rather than
flipping a status."*

**Not in a refine:** adding, removing or redefining an objective; the vision; what success means;
the horizon or posture. Those are what the plan is aiming at (§2), so they are a revise.

### 7.3 Revise: a new version that keeps what still holds

**Where.** In Genesis (decision 5). A revise is a conversation about *what*, which is what Genesis
is for. "Revise this plan" opens a Genesis session seeded from the current plan (the free-text plan
import already seeds sessions). Locking it makes `V{n+1}`.

**The carry-forward.** A lock that revises a plan does not seed from scratch:

- each objective the new version keeps is copied with `carried_from_id` (its lineage); objectives
  that are new are seeded as today; an objective the new version drops is *retired*, not deleted;
- **live links follow the copy:** goal → objective links, work → objective links, and the active
  and proposed strategies with their open tasks move to the new version;
- **history stays where it happened:** concluded, abandoned and displaced strategies, completed
  tasks and closed phases remain on the old version, which is the record of what was tried;
- a strategy whose objective was retired is not moved silently. The lock asks the owner to re-home
  it under a kept objective, or displace it (decision 4).

**One revise record:** a `plan_refinements` row with `kind = revise` on the old version, naming the
new version and what was kept, added and retired.

**Two conflicts with earlier decisions, settled by decisions 6 and 7 (§7.5):**

- `AGENT_DOMAIN_ACCESS_SPEC` decision 3 (2026-12-12) put **"objectives and targets"** in a new
  version. The pace `retarget` (2026-09-16) moves the target date in place, as a refine. Decision 6
  asks which holds.
- `WORTH_DECLARATION_IN_GENESIS_SPEC` §5 question 5: do worth declarations carry into a new version?
  Decision 7.

### 7.4 What this does not do

- It does not let the agent apply a change. The agent may *propose* a refinement, which arrives
  as a staged review for the owner (`AGENT_DOMAIN_ACCESS_SPEC`, its phase B); that is a later step
  (decision 8).
- It does not feed the score. §5 item 3 stays open: refinements are recorded, and whether the series
  becomes evidence for `decision_efficiency` is decided once there is a series to look at.
- It does not derive refinements from old changes. The series starts on the day it is built.

### 7.5 Decisions — taken 2026-12-20

1. **Where a refine happens.** Recommended: **a review on the MasterPlan page** (structured: you
   see the plan and change it), opened by you or by a phase or pace proposal. Alternative: in Genesis
   as a conversation. Genesis keeps revise. **Taken.**
2. **Do the single moves count as refinements?** Recommended: **yes**, each records a one-change
   refinement, so the series is complete. **Taken.**
3. **Is a reason required?** Recommended: **required in the review, optional on a single move.** **Taken.**
4. **A strategy under an objective a revise retires.** Recommended: **the lock asks: re-home it,
   or displace it.** Alternative: displace automatically. **Taken.**
5. **Where a revise happens.** Recommended: **Genesis, seeded from the current plan.** **Taken.**
6. **The target date.** Recommended: **a refine**, as the pace panel has done since 09-16: moving
   *when* is not moving *what*. Decision 3 of `AGENT_DOMAIN_ACCESS_SPEC` is then read as objectives
   only. Alternative: a revise, and the pace panel's retarget changes to open one. **Taken.**
7. **Worth declarations on a revise.** Recommended: **carried forward and shown in the Genesis
   session**, so the conversation confirms or changes them rather than assuming them. **Taken.**
8. **Build order.** Recommended: **(a) the record and the single moves writing it; (b) the review;
   (c) revise with carry-forward; (d) agent proposals.** (a) is small and starts the series at once.
   **Taken**, with the plan map (§7.6) placed by decision 9.
9. **The plan map (§7.6).** The owner, 2026-12-20: *"the user needs to know how the objectives,
   strategies, tasks and goals fit together with your masterplan."* Recommended: **a read-only map at
   the top of the MasterPlan page, built between (a) and (b)**, and the review (b) is that map with
   its edit mode on. **Taken.**

### 7.6 The plan map: how the parts fit together

Today each layer is shown by itself and in a different place. The goals are in their own panel,
and each one links to objectives by a checkbox. The objectives are a row of names with hours.
Strategies appear inside their phases, with a "serves:" dropdown. Tasks are on the task screen.
Each is right, and none of them shows the whole. A user, the owner included, has to put the
plan together in their head.

**The map** is one read-only view at the top of the MasterPlan page, read from left to right:

```
Goal  ←  Objective  ←  Strategy  ←  Tasks
why      what           how          the actions
```

- **A legend line per layer**, in plain words: a goal is what you want; an objective is one of the
  plan's major outcomes; a strategy is the approach you are taking to an objective; a task is an
  action. Phases are *when*, so they are shown as a tag on each strategy, not as a column.
- **Each item carries its state:** for a goal, its progress or "Check-in due"; for an objective, its
  hours; for a strategy, its status and phase; for its tasks, the open and completed counts. Tasks
  expand to their names.
- **The gaps, named where they are:** a goal that no objective serves, or that no open task serves
  (the same flag the loop raises, `GOALS_LAYER_SPEC` §11.1); an objective with no active strategy;
  an active strategy with no open tasks; a strategy that serves no objective; tasks that belong to
  no strategy. These are the things a refine acts on, which is why the review (b) starts from this
  view.
- A goal served by several objectives, or an objective serving several goals, is drawn once
  with a line to each. Nothing is repeated.

**Data.** Nothing new: the plan layer route (`GET /apps/masterplans/{plan_id}/strategy-layer`: objectives,
strategies, task counts per strategy, the rollup) and the goals route (each goal's
`objective_ids`, its measurement and check-in). The task names come from the task list when a
strategy is expanded.

### 7.7 Step (a) as built, 2026-12-20

- `plan_refinements` (`apps/masterplan/plan_refinements.py`, migration `pr1refine0001`) and
  `services/plan_refinements.py` (`record`, `list_refinements`, `change`).
- The twelve routes that change a plan in place record after the move succeeds: strategy create, promote, start,
  conclude, abandon, displace, objective, move, tasks; phase-advance confirm (`trigger = phase_advance`, the review as
  evidence); phase reopen; pace confirm (`trigger = pace`). Each takes an optional `reason`; a verdict's note is its
  reason when none is given. A move that changes nothing (same objective, same phase, same status) records nothing;
  a refused move records nothing; dismissals, lock and activate are not refinements.
- The move's service commits first, so a record that fails to write is logged
  (`plan_refinement_record_failed`) and the move still returns: the change happened.
- Read: `GET /apps/masterplans/{plan_id}/refinements`, newest first.
- `test_plan_refinements.py` fails when a new plan POST route is neither recording nor listed as not a change.
- The series starts empty. The books (tasks 97–99) were added the same day by hand, before the record existed.

### 7.8 The plan map as built, 2026-12-20

`client/src/components/app/PlanMap.jsx`, at the top of the active plan on the MasterPlan page, titled "How your plan
fits together". It reads the plan's strategy layer, the goals overview and the task list; no new route.

- **Grouped by objective, not drawn as four columns.** The objective is where goals and strategies meet, so the goals
  sit in a row above, each naming the objectives that serve it, and each objective is a card naming the goals it
  serves and holding its strategies. A goal served by two objectives is shown once and names both, which is §7.6's
  "drawn once, with a line to each" in text.
- Each strategy shows its status, its phase and "n open · m done", which expands to the task names. Finished
  strategies are hidden behind "Show n finished strategies", since the map is about what is being pursued.
- The gaps, in amber where they are: a goal no objective serves, a goal whose objectives have no open task, an
  objective with no active strategy, an active strategy with no open tasks, strategies that serve no objective, and
  this plan's open tasks that belong to no strategy.
- If the goals or the tasks cannot be read, the map still shows the plan's objectives and strategies.

### 7.9 The review as built, 2026-12-20

- **Server:** `POST /apps/masterplans/{plan_id}/refine` (`services/plan_refine.py`). One reason, required; up to 50
  changes. The changes it takes:
  - a strategy: add, start, conclude, abandon, set aside (displace), rehome to an objective, move to a phase, rename
    or redescribe;
  - a task: add one to a strategy (with an estimate), remove an open one, attach existing ones to a strategy.

  Every change is checked against the plan before any applies, so a strategy, objective, phase or task that is not on
  this plan refuses the whole review with nothing moved. A completed task cannot be removed: it is the record of work
  done. A finished strategy takes no new tasks. The changes then apply in order and are recorded as one refinement.
  A change that fails while applying stops the review there; what applied stays and is recorded with `stopped_at` in
  its evidence. `trigger` may be `phase_advance`, `pace` or `divergence` with their evidence; never `agent`, which is
  step (d) and proposes only.
- **Page:** "Refine the plan" on the plan map turns on editing. Each strategy gets its actions, an objective and a
  phase picker, Rename and "+ task"; each open task a remove; each objective "new strategy"; each loose task "join a
  strategy". Changes are staged in a bar at the bottom: each can be unstaged, a later objective, phase or name choice
  replaces the earlier one, and Confirm stays off until there is a reason. Below the map, **What changed, and why**
  lists the refinements newest first.
- **Not built:**
  - renaming a task: no task syscall renames one;
  - a phase-advance or pace proposal opening the review with its evidence filled in. Decision 1 asks for that. Today
    confirming either still applies on its own card and is recorded with its trigger (§7.7).

### 7.10 Revise as built, 2026-12-21

- **Opening it:** "Revise this plan" on the active plan (`POST /apps/masterplans/{plan_id}/revise`,
  `services/plan_revise.py`) opens a Genesis session with `revises_plan_id` set. It is seeded without a model call:
  the plan's vision, horizon, mechanism, objectives and phases become the session's state, and its opening turn says
  what the plan is now and which strategies pursue each objective. Worth declarations come from the session the plan
  was locked from, only those already verified, and keep their `verified` flag, so the lock records them for the new
  version (decision 7). Genesis keeps one open conversation: one that already revises this plan is returned, an empty
  one becomes the revise, and one with a conversation in it is refused (`genesis_session_open`) rather than turned
  into something it was not.
- **Before the lock:** when the draft exists, Genesis shows *What carries into the new version*
  (`GET /apps/genesis/revise/{session_id}`): each objective with its goal and work links and a choice, *keep as* one of
  the draft's objectives (by name by default, so a renamed one can be kept) or *drop*; the draft's new objectives; and
  each live strategy, which follows its kept objective, or is moved under another, or set aside. A strategy whose
  objective is dropped must be answered (decision 4): Lock stays off until it is, and the server refuses such a lock
  with `revise_needs_decisions` before anything is locked. Two objectives cannot be kept as one: `carried_from_id`
  names one ancestor.
- **The lock** (`create_masterplan_from_genesis`, so every lock path does it) seeds the new version as before, then
  carries:
  - a kept objective is the seeded one with `carried_from_id` set; goal → objective and work → objective links move
    to it; a dropped objective keeps its links on the old version;
  - proposed and active strategies move to the new version under their objective, with their phase where the new
    version has a phase of the same name, otherwise unscheduled; a set-aside one is displaced on the old version, and
    its open tasks are released, as a displace always does;
  - open tasks under a moved strategy, and open tasks under no strategy, move (`sys.v1.task.move_to_plan`, new); a
    completed task, and an open task under a finished strategy, stay;
  - the new version becomes the active plan in the same commit. Activating it separately would leave the old version
    active with its live work already moved.

  The lock itself has happened before the carry; a carry that fails is rolled back, logged
  (`masterplan_revise_carry_failed`) and said in the lock's response, and the old version is unchanged except for any
  set-aside.
- **The record:** one refinement of kind `revise` on each version, with the reason the owner gave (or "Revised in
  Genesis into V2."), the changes (`objective_kept`, `objective_added`, `objective_retired`, `strategy_carried`,
  `strategy_displaced`) and what moved as evidence; the old version's names the new one.
- **Not built:** a revise started from anything but the active plan's button (any owned plan can be revised by the
  route, but the page offers only the active one); carrying the phase-advance history, which stays on the old version
  by design.

### 7.11 Step (d), agent proposals: scoped 2026-12-21, decisions taken the same day (owner: "go with your recs")

This is `AGENT_DOMAIN_ACCESS_SPEC` phase C for the MasterPlan: the `masterplan.propose` tool (its §3.3), with the kinds
its decision 2 chose (**a new strategy**, and **a strategy concluded**), answered on the MasterPlan page with a count
on the Collaborator (its decision 6). §7.4 says how it arrives: **as a staged review**, never applied by the agent.

**What exists to build on:**
- the review (§7.9) already takes both kinds as changes (`add_strategy`, `conclude`), checks them against the plan,
  and records one refinement with a reason. `refine()` refuses `trigger = "agent"` today, held for this step;
- the agent sees the whole plan in its prompt, with finished strategies and their outcomes, so it can propose from it
  (`AGENT_DOMAIN_ACCESS_SPEC` phase A);
- `market.propose` is the pattern for an agent tool that stores a proposal for the owner to answer
  (`market_proposals`, `status = open`);
- a rule already proposes concluding a strategy whose tasks are all done (`services/strategy_conclude.py`), answered on
  its own card. The agent's conclude covers what the rule cannot judge: work that is not working.

**The design:**
- **A proposal** is a row in a new table `plan_proposals`: `masterplan_id`, `user_id`, `kind`, `change` (one change in
  the review's own format, so the review checks and applies it unchanged), `why` (the agent's reason, one or two
  sentences), `evidence` (what it read: the strategy's task counts, its age, the goal it serves), `status`
  (`open` · `accepted` · `dismissed` · `stale`), `created_at`, `decided_at`, `refinement_id` once accepted.
- **The tool** `masterplan.propose` (args `kind`, plus `name`, `objective`, `phase`, `description`, `tasks` for a new
  strategy; `strategy_id`, `outcome`, `note` for a conclude; `why` for both), declared with `args_schema` and a closed
  `result_schema` (`{proposed, proposal_id, reason}`). It checks the change against the plan before storing it, as the
  review would, and refuses what the review would refuse.
- **Answering it** on the plan map: each open proposal shows beside what it changes (a new strategy under its
  objective, a conclude on its strategy), with the agent's why.
  - **Accept** opens the review with the change staged and the why as the reason, which the owner can edit, and
    other changes can be staged with it. Confirming records one refinement with `trigger = "agent"`, the proposal
    ids in its evidence, and marks them accepted.
  - **Dismiss** closes it, with an optional note the agent sees.
- **The agent sees what it proposed:** the plan block in its prompt lists open proposals and recently dismissed ones
  (with the note), so it does not repeat itself.

**Decisions, all seven taken 2026-12-21 as recommended:**
1. **How a proposal is confirmed.** Recommended: **Accept opens the review with it staged** (above), so a change the
   agent proposed is confirmed the way the owner's own are, with the whole plan in view and a reason in the owner's
   words. Alternative: Accept applies it at once, with the agent's why as the reason.
2. **A dismissed proposal.** Recommended: **not proposed again** for the same strategy (conclude) or the same name
   under the same objective (new strategy), unless the strategy's tasks have changed since, as the rule's conclude
   already does. Alternative: it may come back after 30 days.
3. **Expiry.** Recommended: **no clock; an open proposal goes `stale` when what it is about changes** (the strategy
   finishes, a strategy of that name is added, the plan is revised). Alternative: expire after 14 days.
4. **How many at once.** Recommended: **at most 3 open proposals per plan**; the tool refuses a fourth and says so, so
   a run cannot fill the page. Alternative: no cap.
5. **The rule's conclude and the agent's on the same strategy.** Recommended: **one card**, the rule's, with the
   agent's why added to it. Alternative: both shown.
6. **The review's other unbuilt opener (§7.9):** a phase-advance or pace proposal opening the review with its
   evidence filled in. Recommended: **in the same PR**, since it is the same "a proposal opens the review" path.
   Alternative: leave the two cards applying on their own as today.
7. **Kinds after these two** (`AGENT_DOMAIN_ACCESS_SPEC` §3.3: an objective's intent, a phase change). Recommended:
   **not now.** An objective change is a revise (§7.3), so the agent's form of it would be *"consider revising"*, which
   is a different card; decide it once the two kinds have been used.

**Schema:** one table, `plan_proposals`. **Not in this step:** the agent proposing a revise; proposals for
the other domains (`seo.propose`, RippleTrace), which are their own PRs under `AGENT_DOMAIN_ACCESS_SPEC` phase C.

### 7.12 Agent proposals as built, 2026-12-21

- **The tool:** `masterplan.propose` (`apps/masterplan/agents/tools.py`, syscall `sys.v1.masterplan.propose`, service
  `services/plan_proposals.py`), with `args_schema` and a closed `result_schema` `{proposed, proposal_id, reason}`.
  It proposes on the active plan only. A new strategy names its objective and phase by id or by name and may carry up
  to 10 first tasks; a conclude names an active strategy and an outcome. Every proposal needs `why`. It is checked as
  the review would check it, and a refusal is a reason the run reads, never an error: a live strategy of that name, an
  ended one (with its outcome), an unknown objective or phase, a dismissed proposal (decision 2), three already
  waiting (decision 4). The same open proposal asked again returns the one waiting.
- **The table:** `plan_proposals` (migration `pr3proposals0001`): the change in the review's own format, the why, the
  evidence (a conclude's task counts, which decide whether its dismissal stands), `open` · `accepted` · `dismissed` ·
  `stale`, the owner's note, and the refinement that accepted it. Staleness is checked whenever proposals are read or
  made (decision 3).
- **The plan map:** each open proposal shows beside what it changes, a new strategy under its objective and a conclude
  on its strategy, with its tasks and why. **Accept into the review** stages it and offers the why as the reason
  (decision 1); **Dismiss** takes an optional note. Confirming sends `proposal_ids` with the review, so the refinement's
  trigger is `agent` and its evidence names the proposals. A conclude the rule also asks for is shown on the rule's
  card in the phase panel ("The agent agrees"), and "not done" there dismisses both (decision 5).
- **The phase and pace cards** (decision 6): with the plan map on the page, confirming a phase close or a retarget
  stages it in the review (new changes `close_phase` and `retarget`) with the proposal's evidence and a suggested
  reason, so it is confirmed with whatever else changes with it. Elsewhere (a plan's detail view) they apply on their
  own as before.
- **The agent sees its proposals:** the plan block in its prompt lists the open ones (always) and those dismissed in
  the last 90 days with the note (within the cap).
- **The Collaborator** says how many proposals wait, with a link to the MasterPlan page
  (`GET /apps/masterplans/proposals/waiting`).
- **Not built:** the other kinds (decision 7); the agent proposing a revise; proposals for the other domains.
