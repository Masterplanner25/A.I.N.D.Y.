---
title: "Strategy Layer Spec"
last_verified: "2026-12-23"
api_version: "1.0"
status: draft
owner: "app-team"
---

# The Strategy layer — a failable unit between a goal and a task

**Status:** BUILT through §8 step 3b(v), 2026-09-07 → 2026-09-16 (steps 1, 2, 3a, 3b(i)–(ii), strategies made real,
§5b, and the strategy-conclude proposal, #382; see §8). The one piece not taken is the attainment flip, which is
`MASTERPLAN_GOAL_ATTAINMENT_SPEC` phase 3: the owner's call on 2026-09-16 was not to flip yet. Since 2026-12-20 the
layer is edited through refine and revise (`MASTERPLAN_REFINE_VS_REVISE_SPEC` §7). Written 2026-09-05 from the
owner's design question during the first real use of a locked MasterPlan. *(This line read "Nothing built" until
2026-12-23.)*

**Problem:** the plan has no layer that can fail. Goals succeed or don't, tasks succeed or don't,
and neither is a useful unit to learn from.

**Proposal:** `MasterPlan → Phase → Strategy → Task`, where a phase is the plan's own long arc,
a strategy is temporary/executable/failable, and strategy outcomes feed **back up** into which
phase you are in and what that phase requires.

**Decided 2026-09-05 (owner):** phases sit a tier *above* strategies —
*"execution of a strategy may change what phase you're in or what's required of a phase, but
overall it should be above a strategy."* §5 models both of those edges.

Context: `MASTERPLAN_GOAL_ATTAINMENT_SPEC.md` (goals resolved against real signals),
`MASTERPLAN_REDESIGN_BRIEF.md` (diagnosis), `TECH_DEBT.md` →
`MASTERPLAN-GOALS-UNLINKED-1`.

---

## 0. ★ This layer was already specced — read that first

`MASTERPLAN_REFINE_VS_REVISE_SPEC.md` (2026-08-23) **already names the missing Strategy layer**,
proposes `Plan → Objective → Strategy → Task`, and defines the verbs that operate on it:

> **Refine** — changes *how* an objective is pursued. Version **unchanged**.
> **Revise** — changes *what* the plan is trying to accomplish. **New version**.
>
> *"Strategy is the layer refinement operates on, which is why its absence and the absence of a
> refine verb are the same gap seen twice."*

This spec did not know that when it was written, which is an instance of the repo's own dominant
defect shape applied to its docs — a second surface built beside a working one. **The two are
now reconciled here rather than left to diverge**, and the model in §5 has changed as a result.

Division of labour going forward:

| | |
|---|---|
| `MASTERPLAN_REFINE_VS_REVISE_SPEC` | the **verbs** — refine, revise, the append-only refinement series |
| this spec | the **nouns and the evidence** — what exists in the live schema, phases, and the migration |

The owner's answers of 2026-09-05 (§6, questions 7–8) resolve **open decision 1** of the
refine/revise spec. That resolution is recorded in both documents.

---

## 1. What prompted it

The owner locked the first real MasterPlan on 2026-09-05, activated it, created a task against it
and started the task. Their observation:

> *"that means we basically just have a task timer … expecting them to start and stop it might be
> a bit much. Maybe tasks from the human's end should be more like things within the MasterPlan
> that need doing — the overall masterplan and its goals, but then you have strategies that you
> may try (temporary, executable, failable but able to be learned from and refined), and then
> tasks you need to do to execute the strategies."*

Two claims worth separating. The first — that the timer is a poor thing to ask a human for — is
about the *interaction*, and stands. It is often paired with the assumption that the timer is
therefore useless, which §2 shows is false: the value it produces is the only actual-time data
the system has. The second is a model proposal, and is what the rest of this spec is about.

---

## 2. ★ The timer feeds exactly one thing — and it is load-bearing

**The owner's read that this is "just a task timer" is right about the interaction and wrong
about the plumbing, so the obvious remedy — delete it — is the wrong one.**

`Task.time_spent` (elapsed **seconds**, written on stop at
`apps/tasks/services/task_service.py:551` and on the re-accrual path at `:595`) is the **sole
source of actual-time data in the system**. It is exposed through
`sys.v1.task.get_user_tasks` (`apps/tasks/syscalls/syscall_handlers.py:311`) and consumed by the
**Trajectory axis** of the three-axis Infinity score:

```python
# apps/analytics/services/scoring/three_axis_service.py:119
est_hours    = float(t.get("duration") or 0.0)              # estimated hours
actual_hours = float(t.get("time_spent") or 0.0) / 3600.0   # time_spent is SECONDS
ratio = min(TRAJECTORY_RATIO_CAP, est_hours / actual_hours) # >1 faster than estimate
```

Trajectory is estimate-vs-actual pace. Nothing else in the repo produces "actual". Remove
start/stop and `compute_trajectory` returns `{"score": None, "reason":
"no_estimated_completed_tasks"}` permanently — one of the three axes goes dark and never
comes back.

Three separate `time_spent`-shaped things exist; conflating them is what makes this look
vestigial:

| | what it is | who reads it |
|---|---|---|
| `Task.duration` | estimate, hours, set at creation | **Volume** axis (`three_axis_service.py:98`) |
| `Task.time_spent` | actual, **seconds**, from the timer | **Trajectory** axis (`:119`) |
| `TaskInput.time_spent` | caller-supplied hours on an API payload | the manual TWR/LHI calculators (`calculation_services.py:88`) — the dead KPI formulas, unrelated to the model field (`analytics_inputs.py:8` says so explicitly) |

### Why it still *feels* like it feeds nothing

Both three-axis flags are default-off **in code** — but not on this stack. Verified 2026-09-06:
`AINDY_INFINITY_THREE_AXIS_SHADOW=1` is set (`.env:117`), so the shadow ledger **is** recording;
`AINDY_INFINITY_THREE_AXIS_ADVISORY` is unset, so the axes still never touch `master_score`.
Phase A is observation-only by design. Phase D — letting the axes drive scoring — is gated on a
real-deployment soak (`SOAK-THEN-FLIP-1`, P1) that has not happened.

So the timer's value is being *recorded* and is not yet *used*. That is the intended stage of
"ship shadow → ship advisory → soak → flip", not a bug.

That is a **sequencing** problem, not a dead-code problem. The consumer is built and correct;
it is switched off. The honest statement is: *the timer costs an interaction today and pays out
only after the soak.*

---

## 3. ★ The layer already exists — flattened into `tasks`

The live database (plan id 10, locked, active, `version_label = "V1"`) settles the design
question better than any argument. **Every task attached to the plan:**

```
 id |           name            | depends_on                        | status
----+---------------------------+-----------------------------------+-------------
 12 | Foundation Building       | []                                | pending
 13 | Platform Development      | [{"task_id": 12, "type":"hard"}]  | blocked
 14 | Expansion and Scaling     | [{"task_id": 13, "type":"hard"}]  | blocked
 15 | Optimization and Feedback | [{"task_id": 14, "type":"hard"}]  | blocked
 16 | Sustainability and Growth | [{"task_id": 15, "type":"hard"}]  | blocked
 17 | Fix Nodus Issues          | []                                | in_progress
```

Rows 12–16 are **not tasks**. They are the plan's five phases — `duration_months: 12` each,
straight out of `structure_json` — materialized into the task table at lock time because that
was the only table available to put them in. Row 17 is the owner's actual work, and it sits as
a **sibling of a twelve-month phase**, with nothing in the schema distinguishing "a thing I do
this afternoon" from "a year of strategic posture".

That is the whole complaint, in one query. It also explains why the plan looks like a task
timer: the only row you can act on is 17, and the only affordance a task has is start/stop.

`parent_task_id` exists on the model and is **NULL on all six rows** — the hierarchy mechanism
is present and unused.

### What Genesis produced and the schema threw away

`structure_json` (2551 bytes) is richer than the one field that got materialized:

| key | content | materialized? |
|---|---|---|
| `phases` | 5 × 12-month, name + description | **yes** → tasks 12–16 |
| `success_criteria` | 5 ("Establishment of a widely adopted ethical AI framework", …) | **no** |
| `core_domains` | 3 × name + intent | **no** |
| `risk_factors` | 5 | **no** |
| `key_assets` | 5 | **no** |
| `ambition_score` / `confidence_at_synthesis` | 0.8 / 0.9 | **no** |

**There are 0 rows in `goals` while 5 success criteria sit unqueryable in a JSON blob.** That is
`MASTERPLAN-GOALS-UNLINKED-1` seen from the other end: goals are not unlinked because nobody
wrote the link, they are empty because nothing promotes what Genesis already produced into rows.

### ★ "Phase" already exists three times, and they disagree

The owner's tiering decision collides with machinery that is already there. Three separate
representations of *phase* live on this one plan, none of them linked to each other:

| # | where | form | who advances it |
|---|---|---|---|
| 1 | `structure_json["phases"]` | 5 named phases, description + `duration_months: 12` | nothing — inert JSON |
| 2 | tasks 12–16 | those same 5, as task rows in a hard-dependency chain | task status transitions |
| 3 | `master_plans.phase` | an **Integer**, currently `1` | `evaluate_phase()` via `wcu_service` |

Representation 3 is the only one that *moves*, and it is the one to look at:

```python
# apps/masterplan/services/projection_service.py — evaluate_phase()
thresholds_met = (
    _requirement_met(plan.total_wcu,        plan.wcu_target)          # 0 vs 3000
    and _requirement_met(plan.gross_revenue, plan.revenue_target)     # 0 vs 100000
    and _requirement_met(plan.books_published, plan.books_required)   # 0 vs 3
    and _flag_met(plan.platform_required,   plan.platform_live)       # required, not live
    and _flag_met(plan.studio_required,     plan.studio_ready)        # required, not ready
    and _requirement_met(plan.active_playbooks, plan.playbooks_required)  # 0 vs 2
)
if thresholds_met: return 2
if now >= phase_end: return 2      # phase_end = start + duration_years × 365  → 5 years
return 1
```

Two things about this:

**It returns only 1 or 2.** The plan Genesis authored has five phases. The advancing mechanism
cannot represent them.

**Every threshold is a column default.** `wcu_target=3000`, `revenue_target=100000`,
`books_required=3`, `platform_required=True`, `studio_required=True`, `playbooks_required=2` are
all `Column(..., default=...)` in `masterplan.py:57-63` — nobody chose them for this plan. They
are milestones from an earlier product shape (books, a studio, playbooks). The live plan is about
ethical AI frameworks and partnerships and mentions none of them.

So the live plan advances from phase 1 to phase 2 when it has **published three books and opened
a studio** — or, failing that, in **five years**. That is the only phase progression the system
currently performs.

Five of the six progress columns also have no writer anywhere in the repo; `_requirement_met`
already documents this and treats an unset requirement as satisfied to keep the gate reachable.
Only `total_wcu` is genuinely fed.

### And "goal" exists three times too, with zero rows in the goals table

| where | value |
|---|---|
| `goals` table | **0 rows** |
| `master_plans.goal_value` / `goal_unit` / `goal_description` / `anchor_date` | `1000000` / `USD` / `"Financial Freedom"` / `2030-12-31` — deliberately set via the anchor route, these columns are nullable with no default |
| `structure_json["success_criteria"]` | 5 criteria, unmaterialized |

The one the user actually declared is the scalar set on the plan. The table built to hold goals
is empty, and the five criteria Genesis synthesized are unqueryable.

This is the repo's dominant defect shape — a working mechanism beside a dead twin — sitting on
the plan's spine, in triplicate.

### Table state

| layer | table | scoped to | rows |
|---|---|---|---|
| Plan | `master_plans` | `user_id`, versioned via `parent_id` | 1 |
| Goal | `goals` | **`user_id` only — no plan link** (verified in `apps/masterplan/goals.py`) | **0** |
| Goal progress | `goal_states` | `goal_id` | **0** |
| Task | `tasks` | `masterplan_id`, `parent_task_id` | 9 (6 on the plan, 3 test artifacts) |

### ★ Trajectory measured something for the first time — 2026-09-06

The owner completed task 17 an hour after starting it, which produced the **first row in the
system's history with both an estimate and an actual**. Running the axis live against the plan
owner:

```json
compute_trajectory → {"score": 53.82, "raw_score": 53.82, "padding_penalty": 0.0,
                      "tasks_measured": 1, "mean_pace_ratio": 1.076,
                      "ahead": 1, "on_time": 0, "behind": 0}
compute_volume     → {"score": 2.47, "completed_count": 1, "effort_hours": 1.0}
```

Estimated 1.0 h, actual 0.929 h — 7.6% ahead, scoring just above the 50-point neutral. §2 is no
longer an argument from code reading: **the timer's value flowed end-to-end into a real axis
score.** Deleting start/stop would have taken this with it.

(Volume sees only one task because tasks 3, 4 and 8 belong to a different user.)

### …and the same measurement undercuts the timer

`time_spent` is **3344.462676 s**. `end_time − start_time` is **3344.462676 s**. The delta is
`0.000000`.

For an uninterrupted task these are identical *by construction* — the timer accrues
`now − start_time` on stop (`task_service.py:551`, `:595`), which is the same subtraction the
database could do for free. They diverge only when a task is **paused and resumed**: then
`time_spent` sums the worked intervals while wall-clock includes the gaps.

So the honest position on the single real datum the system has: the interaction the owner
objects to produced a number that required no interaction at all. The timer earns its keep only
on interrupted work — which is a real case, but is not the one being paid for here.

### The name `strategies` is already taken

`apps/rippletrace/strategy.py` defines `StrategyDB` on `__tablename__ = "strategies"` — RippleTrace
content-publication patterns matched against drop points via `strategy_engine`. **0 rows**, but the
table exists and the name is claimed.

Its columns are, awkwardly, almost exactly what this layer wants: `name`, `pattern_description`,
`conditions`, `usage_count`, `success_count`, `failure_count`, `success_rate`, `score`. Someone has
already modelled "a failable thing that learns from its outcomes" — for a different domain.

**Do not reuse that table.** Different owner, different lifecycle, and `extend_existing=True` on it
suggests it has already been a source of collision. This layer needs its own name —
`plan_strategies` is the obvious candidate and is unclaimed.

---

## 4. Why "failable" is the load-bearing word

Everything the plan currently has is either too slow or too small to learn from:

| layer | horizon | what its failure tells you |
|---|---|---|
| Goal | years ("Financial Freedom", 2030) | almost nothing, and far too late |
| Phase | **12 months** on this plan | that a year went badly, confounded by everything |
| Task | hours | that you had a bad week — not that the approach was wrong |

Adding phases as a tier (§5) does not fix this on its own; **a 12-month phase is the second-worst
unit to learn from in the table.** That is the argument for a strategy sitting beneath it.

A strategy is the grain where a **hypothesis** lives. "Publish twice a week to build inbound" is a
claim that can be tried, abandoned, and — crucially — *repeated enough times that a success rate
means something*. It is the only proposed layer whose failure is both cheap and informative, and
it is the one the Infinity algorithm could actually learn from.

This also resolves the goal-scoping question in `MASTERPLAN-GOALS-UNLINKED-1`. Goals being
user-scoped and long-lived is **correct** if strategies are the plan-scoped layer: the goal
("reach $10k MRR") outlives plan versions, while the strategies against it churn per version.
That reading makes the current `goals.user_id`-only model right rather than wrong.

---

## 5. Proposed model — two axes, not one chain

The first draft of this section made `Phase` the parent of `Strategy`. **The owner's 2026-09-05
answer breaks that:**

> *"Maybe some things move phases — maybe some things get done at the same time."*

A strategy that can move between phases without changing what the plan is trying to achieve is
not *owned* by a phase. And Genesis already emits both axes separately:

| Genesis output | axis | count on the live plan |
|---|---|---|
| `phases` | **when** — time-boxed segments of the arc | 5 × 12 months |
| `core_domains` (name + intent) | **what** — the outcomes | 3 |
| `success_criteria` | how you know the outcomes happened | 5 |

`core_domains` are objectives in everything but name — *"Ethical AI Framework — to establish
guidelines and standards for ethical AI development and deployment."* That is exactly the
`Objective` layer `MASTERPLAN_REFINE_VS_REVISE_SPEC` proposes, already being generated and
currently rendered only as read-only text in `GenesisDraftPreview.jsx:24`.

So the model is two axes crossing at the strategy:

```
MasterPlan
  ├── Objective   "what must become true"   ← Genesis core_domains (3)
  │     └── Strategy   "how we're trying"   ← temporary, failable
  │           └── Task
  └── Phase       "when"                    ← Genesis phases (5 × 12mo)
          ↑
          └─ a Strategy is SCHEDULED INTO a phase; it is OWNED by an objective
```

A strategy therefore carries **two references with different meanings**:

- `objective_id` — **ownership**. Changing it changes what the strategy is for. Rare.
- `phase_id` — **scheduling**. Changing it is the ordinary act of replanning, and is precisely a
  **refine** under the existing spec: the route changed, the destination did not.

That single distinction is what makes "some things move phases" a cheap, expected operation
rather than a plan rewrite.

### ★ "Some things get done at the same time" is about execution, not scheduling

An earlier draft read this as *concurrency* — two strategies sharing a phase — and concluded the
dependency chain on tasks 12–16 had to go. **Corrected by the owner 2026-09-05; that was wrong on
both counts.** The chain stays (§8), and the real point is divergence between what was planned
and what actually happened:

> *"A human can plan to write a book and plan to write articles — but might only write the
> articles. Or vice versa: they may plan to write only the articles and end up writing both.
> Something like that would affect the phases of the plan, and is what would lead to a refine
> and/or a revise."*

Two failure modes, and **the model can express neither**:

| what happened | today | what it actually means |
|---|---|---|
| Planned the book, wrote only the articles | the book task sits `pending` forever | the book was **displaced**, not failed — you chose differently |
| Planned only articles, wrote a book too | **no record exists at all** | the plan under-described reality |

The second is the more damaging. A strategy nobody planned has nowhere to be recorded, so the
single most informative thing that can happen — *you did something the plan never anticipated,
and it worked* — leaves no trace. That is the same class of blindness as
`MASTERPLAN_GOAL_ATTAINMENT_SPEC`'s activity-vs-achievement gap, one layer up.

Two fields carry it:

```python
# on PlanStrategy
origin = Column(String(16), default="planned")   # planned | emergent
#   planned  — declared up front, in the plan
#   emergent — it just happened; recorded after the fact

status = Column(String(32), default="proposed")
#   ... | abandoned  — tried it, it did not work        (a result)
#       | displaced  — never tried; something else was done instead   (a CHOICE)
```

`abandoned` and `displaced` must not be collapsed. "We tried publishing and it did not move the
objective" and "we never published because we did the partnership instead" are different pieces
of evidence, and a success-rate computed over a set that mixes them is meaningless.

### Divergence is what decides refine vs revise

This gives the system a **derivable** proposal rule, which is what makes Q8's "the system
detects and proposes" mechanical rather than aspirational:

| divergence | serves an existing objective? | verb |
|---|---|---|
| a planned strategy was displaced | — | **refine** — the route changed |
| an emergent strategy succeeded | yes | **refine** — a route nobody wrote down |
| an emergent strategy succeeded | **no** | **revise** — the plan is now aiming somewhere it does not say |

That last row is the one worth building for. An emergent strategy with no home objective is the
system noticing that *what you are actually doing has outgrown what your plan says you are doing*
— and under `MASTERPLAN_REFINE_VS_REVISE_SPEC`'s rule ("changes **what** the plan is trying to
accomplish → revise and version") that is precisely a revise trigger.

### The advance/amend edges, restated

- **advance** — a phase's work is complete, so the phase can close.
- **amend** — an outcome changes what remains to be done, without closing the phase.

Both are now *proposals*, not state changes. See the resolved questions 7 and 8 in §6: phase
completion opens a **refine**, and the refine is what actually moves anything.

### `plan_phases`

```python
class PlanPhase(Base):
    __tablename__ = "plan_phases"

    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id       = Column(UUID, ForeignKey("users.id"), nullable=False, index=True)
    masterplan_id = Column(Integer, ForeignKey("master_plans.id"), nullable=False, index=True)

    ordinal     = Column(Integer, nullable=False)      # 1..N — the arc order
    name        = Column(String(255), nullable=False)  # "Foundation Building"
    description = Column(Text, nullable=True)
    duration_months = Column(Integer, nullable=True)   # Genesis supplies 12

    status     = Column(String(32), default="pending")  # pending|active|complete
    entered_at = Column(DateTime, nullable=True)
    exited_at  = Column(DateTime, nullable=True)

    # ★ NOT an exit_criteria column. See §6 Q7 — the owner's definition of an exit
    # criterion is "are the things that are supposed to be done in that phase complete",
    # which is a QUERY over the strategies scheduled into the phase, not a stored predicate.
    # Storing a declared criterion beside the work it duplicates is how master_plans ended
    # up with six threshold columns nobody set.
    #
    # An optional free-text `exit_note` may earn its place later for conditions the work
    # cannot express ("wait for the grant decision"). It should be added when such a case
    # actually appears, not in anticipation of one.
```

**There is deliberately no `exit_criteria` column.** The current design asks one global question
("has this plan published 3 books?") of a plan with five distinct phases; the fix is not to ask
five stored questions instead, but to stop storing the question at all — a phase is complete when
its scheduled strategies are.

### `plan_strategies`

```python
class PlanStrategy(Base):
    __tablename__ = "plan_strategies"

    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id       = Column(UUID, ForeignKey("users.id"), nullable=False, index=True)
    masterplan_id = Column(Integer, ForeignKey("master_plans.id"), nullable=False, index=True)
    # ★ Two references, different meanings (§5). objective_id is OWNERSHIP — changing it
    # changes what the strategy is for, and is rare. phase_id is SCHEDULING — changing it is
    # ordinary replanning, and is exactly a `refine` under MASTERPLAN_REFINE_VS_REVISE_SPEC.
    objective_id  = Column(UUID, ForeignKey("plan_objectives.id"), nullable=True, index=True)
    phase_id      = Column(UUID, ForeignKey("plan_phases.id"), nullable=True, index=True)
    # NOTE: no `goal_id`. It was dropped 2026-09-07 (Q1) — an objective and a goal turned out to
    # be the same statement at different grain, and carrying both invited a join table for a
    # relationship that does not exist. `goals` stays user-scoped and above plans.

    name       = Column(String(255), nullable=False)
    hypothesis = Column(Text, nullable=True)   # what we believe this will do, in the user's words
    status     = Column(String(32), default="proposed")  # proposed|active|paused|abandoned|succeeded
    started_at = Column(DateTime, nullable=True)
    ended_at   = Column(DateTime, nullable=True)

    outcome      = Column(String(32), nullable=True)  # worked|did_not_work|inconclusive
    outcome_note = Column(Text, nullable=True)

    # NOTE: the draft carried a `phase_effect` JSONB here to record advance/amend. Dropped —
    # MASTERPLAN_REFINE_VS_REVISE_SPEC already establishes that "a refinement is an event, not
    # a mutation", append-only, with `score_history` as the in-repo precedent. The effect of a
    # strategy on a phase belongs in that refinement series, not denormalised onto the cause.
```

A `plan_objectives` table is implied by `objective_id` and is **specced in
`MASTERPLAN_REFINE_VS_REVISE_SPEC`**, not here. It seeds from Genesis's three `core_domains`
(name + intent), which are already generated and currently only displayed.

`masterplan_id` is kept alongside `phase_id` so strategies churn with plan versions even if a
phase is later reshuffled; `goal_id` stays nullable so a strategy need not claim a goal.

### `tasks`

```python
strategy_id = Column(UUID, ForeignKey("plan_strategies.id"), nullable=True, index=True)
phase_id    = Column(UUID, ForeignKey("plan_phases.id"),     nullable=True, index=True)
```

Both nullable. A task with neither is a plain to-do and stays legal — that is what "Fix Nodus
Issues" is today, and it should not become invalid.

### What this deprecates

`master_plans.phase` and the six threshold columns (`wcu_target`, `revenue_target`,
`books_required`, `platform_required`, `studio_required`, `playbooks_required`) become dead once
phases own their exit criteria. **Do not drop them** — `MIGRATION_POLICY.md` is additive-only.
Mark them deprecated, stop reading them, and leave the columns.

`evaluate_phase()` and its `wcu_service` caller would need rewriting against `plan_phases`, not
deleting; the WCU computation itself is fine, it is the gate that is wrong.

### The cheaper alternative, and why it is not enough


`parent_task_id` already exists and is NULL everywhere. Phases 12–16 could become parent tasks
and real work could hang beneath them — no new table, no migration.

**It does not carry the owner's requirement.** A task's status is `pending | in_progress |
blocked | completed`: it expresses *done or not done*. A strategy needs *worked or didn't work*,
which is a different axis — a strategy can be fully executed and still have failed, and that is
exactly the case worth learning from. Encoding "we tried this and it didn't move the needle" as
a task status means overloading `completed` or inventing a task status that only applies to some
tasks.

`parent_task_id` should still be used — for tasks under a strategy that genuinely decompose. It
is the wrong home for the layer itself.

### What is deliberately NOT on the model

**No `success_rate` / `usage_count` / `score` columns.** RippleTrace's `strategies` carries those,
and copying them is tempting and wrong here. A strategy in this layer is *one attempt*, not a
reusable pattern — its rate is computed across strategies that share a shape, not stored on the
row. Storing a denormalised rate before anything computes one is how `strategies` ended up with
0 rows and 9 columns.

**No effort or duration fields.** The timer question is separable — see §7.

---

## 5b. ★ What the layer unlocks that nothing else can: attribution

Added 2026-09-07. The case for this layer above is about *learning* — a failable unit. There is a
second case, and it is more concrete.

The owner, on the qualitative half of a plan:

> *"You can explain things, but you still need something to actually measure/work against."*

This repo already built the unit. `MasterPlan.total_wcu` — Work Complexity Units — accumulates
the complexity of completed tasks and is live: `total_wcu = 2` on 2026-09-07, from two completed
tasks. It is the closest thing here to a universal measure of work done.

**It cannot be pointed at a goal, because work has no purpose attached to it.** `total_wcu` is a
column on `master_plans`; a task carries `masterplan_id` and nothing else. So WCU can report that
you worked. It can never report that you worked *on this*.

That is the same gap §3 describes from the other side — a twelve-month phase and an afternoon's
task are the same row type — expressed as a measurement failure rather than a modelling one:

| with today's model | with `task -> strategy -> objective` |
|---|---|
| "the plan is 40% worked" | "the ethical-AI-framework objective is 40% worked" |
| every goal reports the same number | each objective reports its own |
| a qualitative criterion is unmeasurable | it is measurable *as the work done against it* |

That last row is the useful one. "Establish a widely adopted ethical AI framework" has no natural
number — but the work toward it does, and attributing work to purpose is the only thing standing
between the two.

**Consequence for sequencing.** Two items that look independent are downstream of this one:

- Seeding `goals` from `structure_json["success_criteria"]` produces five permanently-unresolved
  goals until attribution exists (`MASTERPLAN_GOAL_ATTAINMENT_SPEC` §4b).
- Adding `wcu` to the goal-attainment unit registry is safe *only* while there is one goal per
  plan; with several it reports the same plan-wide figure for each, which reads as five goals
  progressing identically.

Neither is blocked on a decision about *them*. Both are blocked on this layer.

---

## 6. Open questions — ALL RESOLVED as of 2026-09-07

**Every question in this section is now answered.** The layer is specified; what remains is
building it, and the migration in §8 is the shape of that work.

Two answers came from measurement rather than opinion and are worth carrying forward: Q1 was
resolved by noticing that an objective and a goal are the same statement at different grain, and
Q6 was blocked by facts found after it was written (qualitative criteria cannot resolve, and the
goals table has no reader) rather than by the reconciliation it asks about.

1. ~~**Does a strategy hang off the goal, the plan, or both?**~~ **RESOLVED 2026-09-07 (owner):
   objective and phase. `goal_id` is dropped.**

   The reconciliation in §5 created a collision that was easier to see than to notice: a strategy
   carried `objective_id`, `phase_id` AND `goal_id`, and two of those are the same statement at
   different grain.

   | | source | example |
   |---|---|---|
   | Objective | `structure_json["core_domains"]` (3) | "Ethical AI Framework" |
   | Goal | `structure_json["success_criteria"]` (5) -> `goals` | "Establishment of a widely adopted ethical AI framework" |

   A strategy is **owned by one objective** and **scheduled into one phase**. Objectives are
   Genesis-authored, plan-scoped, and are what attribution needs (§5b). `goals` stays the
   user-scoped layer that outlives plan versions, and is not referenced by strategies at all.

2. ~~**Can a strategy serve more than one goal?**~~ **DISSOLVED by Q1.** With `goal_id` gone the
   question becomes "can a strategy serve more than one objective", and the answer is no —
   ownership is what `objective_id` means, and a strategy serving two objectives is two
   strategies. No join table, which was the outcome this question existed to avoid.

3. ~~**Are phases strategies, or a tier above?**~~ **RESOLVED 2026-09-05 (owner): a tier above.**
   *"Execution of a strategy may change what phase you're in or what's required of a phase, but
   overall it should be above a strategy."* Modelled in §5 as `plan_phases` plus the
   advance/amend edges. This was the decision that would have cost a double migration.

4. ~~**What does abandoning a strategy do to its tasks?**~~ **RESOLVED 2026-09-07 (owner):
   completed tasks stay untouched; incomplete tasks return to the plan unattached.**

   Cascading to cancelled would destroy the record of work actually done — and it would
   contradict an existing invariant: `masterplan_execution_service` already refuses to replace a
   plan's tasks when any are completed (`masterplan_tasks_completed_cannot_replace`). Abandonment
   has to be cheap, and destroying history is not cheap.

   It also matters for measurement. WCU accrues from *completed* tasks (§5b); cancelling them on
   abandonment would retroactively reduce the work you did, which is false — you did the work,
   the approach is what failed.

5. ~~**Does a strategy have a target?**~~ **RESOLVED 2026-09-07 (owner): no.**

   A strategy's outcome is **judged** — `worked` | `did_not_work` | `inconclusive` — not measured.
   Its measurable side is inherited rather than declared: WCU rolls up through the strategy to the
   objective (§5b), so "how much work went into this approach" is answerable without the strategy
   owning a number.

   A declared target would be a second measurement surface competing with `goal_states`, and it is
   the surface most likely to be filled in mechanically — the same failure the worth-declaration
   spec is built around.

6. ~~**Should lock time seed `goals` from `success_criteria`?**~~ **ANSWERED 2026-09-07: not yet,
   and not for the reason this question assumed.**

   The owner settled the reconciliation — the plan's scalar goal ("Financial Freedom", $1M,
   2030-12-31) becomes one of the seeded goals rather than competing with them. But seeding is
   still blocked on two things found afterwards (`MASTERPLAN_GOAL_ATTAINMENT_SPEC` §4b):

   * the five criteria are qualitative and would seed as **permanently unresolved** until
     attribution exists, and
   * **nothing in `client/src` calls the goals API** — verified 2026-09-07 — so the rows would be
     invisible.

   Both are downstream of this layer, not of any decision about goals.

7. ~~**What shape is `exit_criteria`?**~~ **RESOLVED 2026-09-05 (owner):** *"Are the things that
   are supposed to be done in that phase complete — but the system should say 'you seem to be
   done early with this phase'."*

   So an exit criterion is **not a stored predicate at all**. It is a query over the strategies
   scheduled into the phase. The `exit_criteria` JSONB column proposed in the first draft is
   dropped (§5) — storing a declared criterion beside the work that already expresses it is how
   `master_plans` acquired six threshold columns nobody set (§3).

   The second half is the harder half: **"you seem to be done early"** is a detection, and it
   fires *before* anyone has said the phase is over. That makes phase completion a **proposal**,
   which is what Q8 answers.

8. ~~**Who decides a phase advanced — the system or the human?**~~ **RESOLVED 2026-09-05
   (owner):** *"A bit of both really. A phase being completed should trigger something like a
   review/refine of the plan — especially if you finish some things quicker than you thought.
   Maybe some things move phases, maybe some things get done at the same time."*

   **The system detects and proposes; the human confirms; and the confirmation opens a refine
   rather than flipping a status.** Phase completion is an *event that starts a conversation*,
   not a state transition.

   This resolves **open decision 1 of `MASTERPLAN_REFINE_VS_REVISE_SPEC`** ("Does a refinement
   need a proposer? … whether refine is a user verb, an agent verb, or a user-confirmed agent
   proposal is a product decision"). The answer is **user-confirmed agent proposal**, and phase
   completion — especially *early* completion — is the first concrete trigger for it.

   Three consequences worth stating:

   - The plan already has the conversational surface for this. Genesis is where a plan is
     authored; a phase-completion review is the same kind of session against an existing plan.
   - "Some things move phases" is a `phase_id` change on a strategy — a **refine**, version
     unchanged. "Some things get done at the same time" is *not* about concurrent scheduling; it
     is about execution diverging from the plan, and it is what feeds the refine/revise decision.
     See §5.
   - Finishing early is the **signal**, not a nuisance. Trajectory already measures
     estimate-vs-actual pace (§3) and the live plan's first datum was 7.6% ahead — the same
     number that would trigger a review is the one already feeding the score.

9. ~~**Do the 12-month phase durations mean anything?**~~ **RESOLVED 2026-09-07 (owner): no —
   ordinal only.** Phases carry order and an explicit dependency edge; dates come from actual
   `entered_at` / `exited_at`, not from a declared duration. Original reasoning: Genesis emitted `duration_months: 12` five
   times, which reads as an even split of the 5-year horizon rather than a considered estimate.
   If phases carry dates, they inherit that arbitrariness; if they carry only order, they don't.

---

## 7. The timer question — reframed by §2

My first draft of this section said the timer fed nothing and should be removed. **That was
wrong**; §2 has the evidence. Removing start/stop would delete the only actual-time source in
the system and permanently blank the Trajectory axis. The real options:

| | what it costs the user | what happens to Trajectory |
|---|---|---|
| **A. Remove start/stop** | nothing | **dies permanently** — no actual-time source remains |
| **B. Keep manual start/stop** | an interaction per task | works, if the flags are ever turned on |
| **C. Infer actual time without the timer** | nothing | works, at lower fidelity |

**C is the option worth designing, and 2026-09-06 supplies the evidence.** On the only real
measurement in the system, `time_spent` and `end_time − start_time` agreed to six decimal places
(§3). The owner's objection is to *being asked to run a stopwatch*, not to the system knowing how
long things took — and for uninterrupted work those are the same number.

A task already has `start_time` and `end_time`. `_apply_padding_guard` already exists in
`three_axis_service.py` precisely because self-reported pace data is untrustworthy, so the
fidelity loss from inference is smaller than it looks.

The one case inference genuinely loses is **paused work**: `time_spent` sums worked intervals,
wall-clock includes the gaps. Whether that matters is an empirical question nobody can answer
from one task.

If the strategy layer lands, C gets better still: a strategy has a span, tasks under it inherit a
window, and pace becomes measurable per-strategy without asking the human for anything.

**Recommendation: do not remove the timer as part of this work** — it is now demonstrably load-
bearing, not speculatively so. But do not defend it on those grounds either: the same datum shows
the number was free. Decide it separately, against two questions in order — will the three-axis
flags ever be turned on, and does paused work happen often enough to pay an interaction for.

---

## 8. Migration shape

### ★ Step 1 built 2026-09-07 — the shape, additive and unread

`plan_objectives`, `plan_phases`, `plan_strategies`, and `tasks.strategy_id` / `tasks.phase_id`
exist. **Nothing reads them**, which this section requires: until the six live rows move, a plan
that read `plan_phases` would have five phases in one table and five phases-as-tasks in another
— the condition §3 complains about, added to rather than removed.

Three invariants are enforced in `strategy_layer_service`, not described:

1. **A displaced strategy has no outcome, ever**, and displacing one clears any verdict already
   recorded. It was never tried; inventing a judgement for it is what would make a success rate
   over the set meaningless.
2. **Abandoning releases INCOMPLETE tasks and leaves completed ones attached.** WCU accrues
   from completed tasks, so cancelling or unlinking them would retroactively reduce the work
   you did — and it would contradict `masterplan_execution_service`, which already refuses to
   replace a plan's tasks when any are completed.
3. **`phase_id` moves freely; `objective_id` does not.** Scheduling versus ownership, which is
   what makes *"some things move phases"* a refine rather than a rewrite.

`tasks.strategy_id` / `phase_id` are plain indexed strings rather than foreign keys, and the
release runs through a new `sys.v1.task.release_from_strategy` rather than an import —
masterplan reaches tasks by syscall
(`test_masterplan_bootstrap_keeps_only_identity_as_direct_app_dependency`). An FK would also
make abandonment a delete-ordering problem, which is the opposite of what §6 Q4 requires.

`unhoused_emergent_strategies()` is the query §5's divergence table turns into a *revise*
proposal: an emergent strategy with no home objective means the plan is aiming somewhere it does
not say.

### ★ Step 2 built 2026-09-07 — seed, and a correction to this section's ordering

`seed_strategy_layer` derives objectives from `core_domains` and phases from `phases`, chaining
`depends_on_phase_id` as it goes. It is idempotent by name, so the same call seeds a new plan at
lock — wired into `create_masterplan_from_genesis` — and backfills one locked before the layer
existed. A partial seed completes the existing chain rather than starting a second one.

**★ It does not delete the five phase-as-task rows, and this section's step list is wrong to put
that here.** The converse of the warning below is also true, and is the more dangerous half:

> Nothing should read `plan_phases` until the six rows have moved — **and nothing should stop
> reading the tasks until something reads `plan_phases`.**

Those five tasks carry the chain `eta_service._scope_plan_from_graph` turns into
`critical_depth`. Delete them while `plan_phases` is still unread and `critical_depth` collapses
to 1, the sequential floor vanishes, and the plan projects as though all five phases could run
at once — which is the same failure this section already warns about for the *other* reason,
arriving through the gap between the steps rather than within one.

So the delete moves to step 3, with the rewire that makes something read the new table. Between
now and then the plan holds both, which §8 anticipated and which is harmless precisely because
nothing reads `plan_phases`.

`attach_tasks_to_phases` gives real tasks a phase and **skips any task whose name matches a
phase** — attaching one would make the row that has to be deleted look like legitimate work
scheduled into the layer replacing it. Everything lands on phase 1, because nothing in the data
says otherwise: a task can be moved afterwards, whereas a wrong guess recorded silently cannot
be noticed.

### One more row than this section knew about

Measured on the live plan 2026-09-07: tasks 12–16 are the five phases, 17 is *Fix Nodus Issues*
— and **18 is *Close A.I.N.D.Y. PR***, also completed, created after this section was written.
Both real tasks survive the migration; the count in the heading below is six only if you were
counting on the day.

### ★ Step 3a built 2026-09-08 — the floor moves, then the rows go

The two halves that had to be one change:

**`eta_service` reads the phase chain.** `_phase_chain_depth` walks `depends_on_phase_id` among
incomplete phases and `_apply_phase_chain_depth` raises the scope's `critical_depth` to it.
`max`, not replacement — tasks can still form chains inside a phase, so the larger constraint
wins. A plan with no `plan_phases` rows is untouched, so nothing changes for an unseeded plan.

**`retire_phase_as_task_rows` removes the duplicates**, and refuses more than it deletes. Dry-run
by default: `apply=False` is this section's *"read it before running it"* made mechanical. Two
refusals, both reported rather than filtered, because either means an assumption behind the
migration is wrong for that plan:

* **a phase-named task that is completed** — real work someone did, whatever it is named, and
  WCU accrues from completed tasks
* **a dependent outside the retiring set** — deleting a row a real task is blocked behind would
  silently unblock it

Dependencies *among* the candidates are the chain being removed wholesale and do not block.
`sys.v1.task.delete_many` re-checks `status != completed` at the write: the caller's refusal is
the real guard, but a delete is irreversible and that is the last place that can say no.

### ★ Step 3b(i) built 2026-09-10 — phase advance is a proposal

`services/phase_advance.py`. Q8 made mechanical: **the system detects and proposes; the human
confirms; the confirmation hands back what the review should look at.**

The evidence is the plan's own phases, not `evaluate_phase`'s threshold columns:

| reason | when | what the proposal carries |
|---|---|---|
| `work_complete` | every task attached to the frontier phase is done, and there is at least one | `early_by_days` when it landed before the phase's window ended — the owner's own trigger, *"especially if you finish some things quicker than you thought"* |
| `window_elapsed` | the phase's scheduled window (`start_date` + earlier durations) has passed | `open_task_ids` — the work that did not happen when the plan said it would |

Zero of zero is not "all done": an empty phase inside its window proposes nothing.

`propose_phase_advance` writes nothing. `confirm_phase_advance` refuses anything but the
frontier phase (closing out of order would punch a hole in the chain the ETA floor walks) and
refuses without evidence (confirming is agreeing with a proposal; there has to be one). On
confirmation: the phase closes, its successor opens, **open work moves to the successor** — the
mechanical half of *"maybe some things move phases"*; a closed phase cannot hold open work and a
task can be moved again — and the moved ids come back in `review` so the conversation starts
with them.

`master_plans.phase`, the integer that predates the layer, is now **derived from the layer** for
any plan that has one (`derive_legacy_phase`; `wcu_service` reads it there instead of calling
`evaluate_phase`). The threshold gate survives only for plans with no `plan_phases` rows, where
it is the only reading there is.

Routes: `GET /{plan_id}/phase-advance`, `POST /{plan_id}/phase-advance/confirm`, and
`GET /{plan_id}/strategy-layer` — the first thing that reads the layer out to a client.

**On the live plan** this proposes closing *Foundation Building* now: its two attached tasks
(17, 18) are both complete and the phase's twelve-month window runs to 2027-09-05 — roughly 360 days early, which is exactly the number the review should open with. That is the first time
the system has had anything to say about where the plan is.

Not done: what "opens a refine" writes. There is no refinement record yet
(`MASTERPLAN_REFINE_VS_REVISE_SPEC` §4 sketches `POST /refine`), so the review is returned to
the caller rather than recorded. That is the right order — the record's shape should follow
from what a real review turned out to contain.

### ★ Step 3b(ii) built 2026-09-10 — the layer is visible, and the proposal has a button

`client/src/components/app/PhasePanel.jsx`, on every locked or active plan card. It lists the
phases with their status, marks the current one, and when `GET /phase-advance` proposes, shows
the card: *"Foundation Building looks done. All 2 of its tasks are complete, 360 days inside
its window. Confirming opens Platform Development."* One button, and it only agrees with
something the system already said — there is no "close phase" without a proposal, in the UI
or the API. A refusal shows the API's own sentence. After confirming, the review is shown
inline: what closed, what opened, how early, and what moved.

### ★ The first live proposal, and what it drew (2026-09-10)

Deployed, the card said what §8 predicted: *Foundation Building looks done. All 2 of its tasks
are complete, 360 days inside its window.* The owner's response, verbatim: **"what if the phase
isn't complete?"** — and there was no way to say so. A proposal that can only be accepted is
not a proposal. Two things followed the same day:

* **Dismissal** — `dismiss_phase_advance`, `POST /phase-advance/dismiss`, the **NOT DONE**
  button. It records the evidence the proposal was built on (`advance_dismissed_task_count`),
  not just when. The proposal stays quiet while the phase's attached work is unchanged and
  returns the moment a task is added or removed — the only thing that could change the
  answer. What "the work changes" means in practice is attaching the tasks that were
  missing, which is the review Q8 asked for, arrived at from the other direction. Dismissal
  silences; it does not lock — the human can still confirm the same evidence on purpose.
* **Reopen** — `reopen_phase`, `POST /phases/{id}/reopen`, drawn only on the most recently
  closed phase because the API refuses any other (a hole in the chain is not a state the plan
  can be in). Tasks stay where the confirmation moved them; the ids were returned then and a
  task can be moved again.

The second thing the owner said — **"what is the actual plan? the plan itself doesn't show in
the UI"** — was true and older than this layer. `structure_json` (vision, mechanism, domains,
success criteria, key assets, risks, synthesis notes) had been rendered exactly once, by the
Genesis draft preview *before* locking, and never again. `PlanStructure` is now shared by the
preview and a **VIEW PLAN** toggle on every plan card, so the draft and the locked plan cannot
drift apart in what they show.

The honest reading of the proposal itself stands: *two tasks* is not the workload of
"establish the ethical AI framework and initial partnerships". The phase is under-described,
not finished, and the dismissal path exists so that can be said and acted on.

### ★ How work reaches a phase (2026-09-10, after the first NOT DONE)

The owner pressed NOT DONE on *Foundation Building* (recorded: 03:15:58, task count 2). The
next question was mechanical: **how does a task get attached to a phase at all?** Answer,
measured: it did not. Every task created from the task screen landed with `phase_id = NULL` —
on the plan, invisible to the layer, neither counting toward a phase nor able to bring the
dismissed proposal back. Ten new Foundation Building tasks would have changed nothing.

* **`sys.v1.masterplan.resolve_phase`** — masterplan decides which phase a new plan task
  belongs to: the requested one if it is on the plan, else the plan's current phase (the
  frontier; the last phase once everything is complete). Tasks calls it from `create_task`
  and writes the answer. Tasks owns the write; masterplan owns the decision — the same split
  as `set_phase`. A plan with no layer resolves to nothing, which is not an error.
* **`phase_id`** on `POST /apps/tasks/create` and on the task screen: a *Phase* picker that
  appears once a plan is chosen, defaulting to *current phase*.
* **`task_counts`** on `GET /strategy-layer`, rendered as `completed/total` beside each phase,
  with a line for **unphased** work — visible on purpose, because a task the layer cannot see
  is exactly the thing that stops a dismissal ever lapsing.

So the loop the owner was in now closes: NOT DONE → attach the tasks that constitute the
phase → the count changes → the dismissal lapses → the proposal returns when *that* work is
done. Which is Q8's review, arrived at from the other direction.

### ★ Strategies, made real (2026-09-10, the same evening)

The owner added three tasks to Foundation Building — *Establish Authority*, *Build
Intellectual Property*, *Build a working technical prototype* — at ~200 hours each, and then:
**"each one I just added could be days, weeks or months long, hell someone else's could be
years."** Those are not tasks. They are how the phase gets done: strategies, wearing task
rows — §3's flattening, one tier down. The layer had the table and the vocabulary since step
1; nothing created a row from the UI, nothing attached a task to one, and phase evidence
never read them. Now:

* **A phase's work has two grains.** Its **strategies** (weeks/months, finish with a verdict)
  and its **direct tasks** (hours, no strategy over them). Tasks under a strategy count toward
  the strategy; the strategy's verdict is what the phase sees. *Work complete* = every
  strategy finished (`concluded | abandoned | displaced`) and every direct task done, with at
  least one of either. A dismissal is measured against the count of both.
* **A task under a strategy is scheduled where the strategy is.** `sys.v1.masterplan.
  resolve_phase` takes `strategy_id`; `create_task` takes it; `sys.v1.task.set_strategy`
  attaches existing tasks. When a phase closes with a strategy unfinished, the strategy moves
  to the successor and its tasks follow — rescheduling is a refine (§5).
* **Promotion.** `POST /strategies/promote {task_id}`: the task becomes a strategy on its
  phase (started, if the task was); the row is deleted — it was a placeholder for the
  approach, not work, and keeping it would count the same thing twice. The estimate is not
  carried as a number (§6 Q5: a strategy's measurable side is inherited, never declared) but
  it is kept in the description so the human sees what they thought it would take when they
  break it into tasks. A completed task is refused: it was work.
* **Verbs as routes:** create, start, conclude (with outcome), abandon, displace, move,
  attach tasks. The UI draws them on the current phase: a strategy list with status and
  attribution, START, FINISH… → WORKED / INCONCLUSIVE / DID NOT WORK / DISPLACED, and *Add a
  strategy*. On the task screen: a Strategy picker (open strategies only) and **↑ Strategy**
  on any plan task that is not complete.
* **§5b's first number.** `strategy_task_counts` on `/strategy-layer`: tasks and hours,
  total and completed, per strategy. Rendered as *1/3 tasks · 6h of 2 d*. It is the first
  thing in the system that can say *worked on this* rather than *worked*. The per-objective
  rollup is one join away (`strategy.objective_id`) and is not built yet.

The effort unit picker (#332) landed alongside: estimates are typed in hours / days / weeks /
months on a working calendar (8h day, 5-day week, ~21.7 working days a month) and stored in
hours, which is the unit every consumer wants. The form now says the other half out loud:
*something that takes months is usually a strategy, not a task.*

### ★ §5b closed (2026-09-10, late): worked toward THIS

`objective_rollup` on `GET /strategy-layer`: per objective, its strategies (by status), tasks,
and hours total / completed, through `task → strategy → objective`. *"Establish a widely
adopted ethical AI framework"* has no natural number; the work toward it now does. An
objective nothing serves reports nothing rather than zero, and **unhoused** work — strategies
with no objective — is reported rather than dropped, for the same reason unphased tasks are.

Housing is one act: `POST /strategies/{id}/objective` and a *serves:* picker on every strategy
and on the add-strategy form. Every strategy on the live plan was created with no objective,
because nothing asked. Invariant 3 (`objective_id` does not move freely) is about how often,
not whether.

The plan card now shows OBJECTIVES above PHASES: *Ethical AI Framework · 1 strategy · 6h of
2 d*, *Partnership Development · nothing serves this yet*, and the unhoused line.

### Step 3b(v) — both halves decided 2026-09-16

* **Strategy-level proposals — ★ built (#382), `services/strategy_conclude.py`.** "All of this
  strategy's tasks are done — conclude it?" is the third instance of the proposal shape after
  phase advance and pace. `GET /strategy-conclusions` lists active strategies whose every
  attached task is `completed` (at least one; a strategy with no tasks is never proposed — nothing
  was measured, so nothing is done). Confirming is the *existing* verdict (§6 Q5: judged, never
  measured), so there is no confirm route of its own; declining records the task count on
  `plan_strategies.conclude_dismissed_*` (migration `sc1concl0001`, the `advance_dismissed_*` pair
  one tier down) and returns when the attached work changes. Unlike pace, the rule is binary and
  needs no calibration. On the live plan nothing proposes yet — three strategies, two with one
  open task each — which is the correct state; the first strategy to finish will be asked.

  **First real use, 2026-09-23 (owner): both proposals answered NOT DONE.** *Build Intellectual
  Property* (Platform Enablement) and *Build a working technical prototype* (Partnership
  Development) were proposed on `work_complete` after their one attached task each finished on
  09-20: *Write a chapter for the Masterplan Project* (4 h) and *Code the Single File Engine*
  (5 h). As tasks they had been estimated at 205 h and 194 h, so the rule fired at about 2 % of
  the effort the owner expected. That is what NOT DONE is for (*"it was under-tasked. Asks again
  when its tasks change"*). Recorded: `conclude_dismissed_task_count 1` on both, status `active`,
  no outcome, and both `masterplan.conclusion.dismiss` runs in the ledger. No verdict was
  given, so the judged-outcome path has still never been used.

  What it showed about the rule, not changed: "every attached task done" cannot tell a finished
  approach from one that was only ever given one task. The promoted estimate would tell them
  apart, but §6 Q5 keeps it as description text on purpose (a strategy owns no number). The
  dismissal is the designed answer, and it held. If this recurs, the fix belongs at promotion time
  (prompting the owner to break the estimate into tasks), not in the rule.
* **Feeding the algorithm — already answered on 09-11, as a shadow.** `objective_rollup` IS the
  attainment term of `MASTERPLAN_GOAL_ATTAINMENT_SPEC` phase 2 (attribution-based, hours-weighted,
  recorded beside the live score on every score event). What remains is that spec's phase-3 flip,
  and it is gated on a ledger that cannot fill without usage: three rows on 09-16, all identical
  (live 70.0 / shadow 42.5), **1 of 3 objectives measured**, because two objectives have nothing
  housed under them and two tasks are unhoused. Owner's call 2026-09-16: **do not flip**; revisit
  when `objectives_measured ≥ 2` and the rows differ. Same shape as `SOAK-THEN-FLIP-1` — the
  lever is housing work under objectives, not building.

### Original step 3 notes

Cheap on paper — **0 goals, 1 plan, 9 tasks (6 on the plan)** — with one piece that needs care.

1. `plan_phases` and `plan_strategies` tables, additive, `IF NOT EXISTS` guarded per
   `MIGRATION_POLICY.md`.
2. `tasks.strategy_id` and `tasks.phase_id`, nullable, additive.
3. Optionally `goals.masterplan_id` if question 1 resolves toward plan-scoped goals; also empty.

**The six existing rows are the non-trivial piece, and they need a human, not an algorithm:**

- Tasks 12–16 become `plan_phases` rows (`ordinal` 1–5, seeded from `structure_json["phases"]`,
  which still holds the descriptions and durations).
- **Their hard-dependency chain 12→13→14→15→16 must be PRESERVED, not discarded.** An earlier
  draft said to drop it. That was wrong, and verifying it showed why: the chain feeds
  `sys.v1.tasks.get_graph_context` → `eta_service._scope_plan_from_graph`, which derives
  `critical_depth` (the longest remaining dependency chain, `eta_service.py:159`) and uses it in
  `_project_days` to set a **sequential floor** on the ETA:

  ```python
  sequential_days = (critical_depth / chain_rate) if (critical_depth > 1 and chain_rate > 0) else 0.0
  ```

  Drop the chain and `critical_depth` collapses to 1, the sequential floor vanishes, and the plan
  projects as if all five phases could be done at once. `dependency_cascade.py:87` reads it too.
  The phase order is load-bearing — carry it onto `plan_phases` as ordering **plus** an explicit
  dependency edge, not as `ordinal` alone.
- Task 17 ("Fix Nodus Issues", now `completed`) gets `phase_id` = phase 1 and stays a task. It is
  the only row in the six that was ever meant to be one — and it is now also the system's only
  Trajectory sample (§3), so it must survive the migration intact.
- The five phase-rows should be **deleted, not archived** — they are not work, were never
  actionable, and leaving them keeps the ambiguity this whole spec is about.

Objectives seed separately from `structure_json["core_domains"]` (3 rows) per
`MASTERPLAN_REFINE_VS_REVISE_SPEC`.

One user, one plan, six rows. Write the migration by hand and read it before running it.

**Deprecations, not drops.** `master_plans.phase` and the six threshold columns stop being read
(§5). Additive-only policy: leave the columns in place. `evaluate_phase()` is rewritten against
`plan_phases`, and `wcu_service`'s WCU computation is untouched — it is the gate that is wrong,
not the arithmetic.

**Order matters.** Nothing should read `plan_phases` until the six rows have moved, or the plan
will briefly have five phases in one table and five phases-as-tasks in another — which is the
condition §3 is complaining about, added to rather than removed.

## 9. What this spec does not claim

It no longer has open questions — §6 is fully resolved as of 2026-09-07. What it still does not
claim is that the *implementation* will survive contact: the migration in §8 moves six live rows
by hand, and `plan_objectives` is specified in `MASTERPLAN_REFINE_VS_REVISE_SPEC` rather than
here, so the two documents have to land together or not at all.

It also no longer claims to be the primary document for this layer. `MASTERPLAN_REFINE_VS_REVISE_SPEC`
got here first (§0); this spec supplies the live evidence, the phase axis and the migration.

It does claim, on evidence rather than argument, that **the current model is flattened**: a
twelve-month phase and an afternoon's work are the same row type, distinguished by nothing. That
is not a judgement about the design; it is what the six rows on the live plan look like.

The register entry this most affects is `MASTERPLAN-GOALS-UNLINKED-1`, which §3 reframes — goals
are empty rather than unlinked, and the content to fill them is already sitting in
`structure_json`.
