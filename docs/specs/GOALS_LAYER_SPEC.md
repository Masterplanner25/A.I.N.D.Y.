---
title: "Goals layer"
last_verified: "2026-11-09"
api_version: "1.0"
status: draft
owner: "app-team"
---

# Goals layer: what the person is working toward, above any one plan

**Status:** scoped 2026-11-09; §8 decided the same day (all six as recommended). Not built.

**Origin.** The 2026-11-01 audit found Goals to be a dead twin (finding 6), and the owner decided on 2026-11-08 (D2) to
**wire it up as a separate user-level layer**, the model `STRATEGY_LAYER_SPEC` §6 Q1 and Q6 preserved. The owner asked
first for a look at what the masterplan section does today (§1), and for this spec before any code, because the Goals
code paths already act as soon as one goal exists (§3).

---

## 1. Where Goals sits today (read 2026-11-08)

The masterplan domain's live pieces:

- **The plan** (`master_plans`, 1 row): Genesis output, and a scalar **anchor**.
- **The strategy layer:**
  - three objectives (`plan_objectives`), seeded from the Genesis draft's `core_domains`;
  - five phases;
  - four strategies, each owned by an objective and scheduled into a phase.
  - Hours roll up from task to strategy to objective (`phase_advance.objective_rollup`, `objective_attainment`). Phase
    advance is a proposal the person confirms.
- **Works** (9), the Resolution Check, drafts, ETA, pace, the market.
- **The goal-attainment shadow** (`goal_attainment_shadow_records`, 64 rows): it resolves the plan's anchor and its
  objectives, and is recorded only (`AINDY_MASTERPLAN_GOAL_ATTAINMENT` is off).

**Goals is the one piece with no data, ever.**
- `goals` and `goal_states` have never held a row.
- Nothing in the client calls its 3 routes, and the client has never had a Goals UI (the git history has none).

The owner's plan, as Goals would see it:

| | |
|---|---|
| Anchor | **1,000,000 USD, "Financial Freedom", by 2030-12-31** |
| Success criteria (Genesis draft, never stored as rows) | "Establishment of a widely adopted ethical AI framework"; "Successful deployment of enabling platforms"; "Formation of strategic partnerships"; "Positive feedback from users and stakeholders"; "Sustainable funding models in place" |
| Objectives | 1 Ethical AI Framework · 2 Partnership Development · 3 Platform Enablement |

Three of the five criteria line up with the three objectives. Two ("positive feedback", "sustainable funding") have no
objective. All five are qualitative; only the anchor has a number.

**Already settled in the specs:**
- **Objective and goal are "the same statement at different grain"** (`STRATEGY_LAYER_SPEC` §6 Q1, 2026-09-07):
  - objectives belong to one plan;
  - goals belong to the person and outlive plan versions;
  - strategies are never linked to goals.
- **Seed goals from the success criteria, with the anchor as one of them** (§6 Q6). It was "not yet", for two reasons:
  1. there was no UI;
  2. a qualitative criterion would read as permanently unresolved.

## 2. What a Goal is

A **goal** is something the person is working toward, stated by them or seeded from their plan. It belongs to the
person, not to a plan version, so a new plan does not erase it.

The existing table keeps its columns (`apps/masterplan/goals.py`): `name`, `description`, `goal_type`, `priority`,
`status` (`active` | `completed` | `dropped`) and `success_metric` (JSONB). New, all nullable and additive:

| Column | Meaning |
|---|---|
| `source` | `anchor` \| `success_criterion` \| `stated`: where the goal came from |
| `masterplan_id` | the plan it was seeded from (provenance only; the goal outlives it) |
| `measure` | `anchor` \| `objectives` \| `declared` (§4) |
| `target_value`, `unit`, `target_date` | for a goal with a number (the anchor) |

**A new link table, `goal_objectives`** (`goal_id`, `objective_id`): the objectives that serve a goal.
- The link is a pointer from the person's layer into a plan.
- When the plan changes, the links to its objectives are re-proposed, and never silently moved.
- Strategies stay unlinked (Q1).

## 3. What already reads goals, and will act the moment one exists

These run today and get an empty list. Wiring Goals up changes their behaviour; it is not only a screen.

| Reader | What it does with goals | Where |
|---|---|---|
| The loop's next action | weights the decision by goal; at `ranked_priority` ≥ 0.70 it can replace the next action with `review_plan`, "Realign work toward goal: X" | `apps/analytics/services/reasoning/decision_engine.py:194-264` |
| The planner | sees that recommendation as "Suggested focus"; it has no goal block of its own | `apps/agent/agents/runtime_extensions.py:120-149` |
| The autonomy gate | goal alignment is 0.20 of a trigger's priority; the scheduled jobs pass their own alignment, so only the rank call runs there | `apps/agent/agents/triggers.py:104-119` |
| Agent ranking | up to +0.15 for an agent aligned with a top goal | `apps/masterplan/agents/ranking.py:36-50` |
| Goal completion | progress ≥ 0.999 marks the goal `completed` and runs a full Infinity loop | `goal_service.py:117-131`, `apps/analytics/bootstrap.py:89` |
| Progress today | every execution event nudges the top 5 goals by **keyword overlap** with the run's text | `goal_service.py:153-214`, wired at `apps/masterplan/bootstrap.py:389-401` |

The last row is the measurement the strategy layer deliberately chose not to repeat (`strategy_layer.py:68-71`). It is
the main thing this spec replaces (§4).

## 4. How a goal's progress is measured

The measure follows from the goal's kind. Keyword overlap goes.

- **`anchor`** (a number, a unit and a date):
  - Resolved the way the attainment shadow already resolves the plan's anchor
    (`apps/analytics/services/integration/goal_attainment.py:178-260`).
  - **Where nothing measures the unit, the goal says so.** For example, USD revenue is zero by the 2026-07-16 decision
    that freelance revenue is observability-only. In that case progress is *no measurement yet*, never 0%. Nothing is
    manufactured (audit D4).
- **`objectives`** (linked to objectives):
  - Progress is the attainment of the linked objectives (`objective_attainment`, hours attributed task → strategy →
    objective), averaged.
  - It moves when work the person did is attributed, not when a run's text shares words with the goal.
- **`declared`** (qualitative, nothing linked):
  - **No progress number.** The goal shows as declared, with its recent related work listed, and the person marks it
    done.
  - This answers Q6's blocker: a qualitative criterion is not "permanently unresolved", it is unmeasured by design and
    says so.

`goal_states.progress` keeps its meaning (0–1) for the first two, and is null for `declared`. `success_signal` and
`recent_actions` are kept, from the same sources.

## 5. Seeding, and the person's say

- **At plan lock**, Genesis proposes goals; it does not write them silently:
  - the anchor becomes one goal (`source=anchor`, `measure=anchor`);
  - each success criterion becomes one (`source=success_criterion`), with the objectives that obviously serve it
    proposed as links (`measure=objectives`), or no links (`measure=declared`).
  - The person confirms, edits or drops each, like phase advance and Work proposals.
- **The existing plan** gets the same proposal once, on first visit after this ships: its anchor and five criteria, with
  three criteria proposed against the three objectives that match them (§1).
- **Stated goals:** the person can add a goal of their own (`source=stated`).
- **A new plan version** does not touch existing goals. It proposes links from them to the new plan's objectives.

## 6. What the person sees

A **Goals** panel on the MasterPlan page, above Phases:
- each goal with its source, its measure and its progress, or *declared* / *no measurement yet*;
- the objectives it links to;
- its priority and status, which the person can edit;
- proposals to confirm.

No score is shown on it.

The planner gets **one line per active goal** in its context, beside the plan block, so goals reach it directly rather
than only through the loop's recommendation.

## 7. What it does not do

- **It does not feed the Infinity score.** Goal progress stays information for the person, the loop and the planner
  until it has been measured for a while, as the Resolution Check's decision 5 and `ARTICLE_ANSWERS_SPEC` decision 4 did.
  The attainment shadow and its flag are unchanged.
- **It does not link strategies to goals** (Q1).
- **It does not invent progress** for a goal nothing measures.

## 8. Decisions: the owner's, **all six taken 2026-11-09, as recommended**

1. **Seeding: DECIDED, proposed.** At plan lock and once for the existing plan, each goal is proposed with suggested
   objective links; the person confirms, edits or drops each.
   - Not chosen: written directly.
2. **Qualitative goals: DECIDED, declared.** No progress number; recent related work is listed; the person marks one done.
   - Not chosen: a proxy measure each, which risks a number that means nothing.
3. **Keyword-overlap progress: DECIDED, retired.** Progress comes only from the anchor resolver and objective attainment.
   - Not chosen: keeping it as a related-work list.
4. **The loop's `review_plan` override: DECIDED, measured goals only.** It stays at `ranked_priority` ≥ 0.70, for goals
   with a measure (`anchor` or `objectives`), so a declared goal cannot steer the loop on priority alone.
   - Not chosen: keeping it for any goal; removing it.
5. **A planner block: DECIDED, yes.** One line per active goal, with its measure and progress, beside the plan block.
   - Not chosen: the loop's recommendation only.
6. **Score effect: DECIDED, none yet.** Goal progress stays information until it has been measured for a while; the
   question comes back in phase D.
   - Not chosen: blending it in now.
   - **Phase D, 2026-12-06 (owner): still none.** Four weeks of real goals left nothing worth blending (§10).

**Found live, decided 2026-11-09 (owner):**
- **An objectives goal never completes by itself.** Its percentage is planned work done out of planned work: *Partnership
  Development* had one task, done, so "Formation of strategic partnerships" read 100% and completed the moment it was
  confirmed. At 100% it reads "all planned work done", and the person marks it done. Only an anchor completes from its
  number. The partnerships goal was reopened.
- **An anchor whose value is 0 reads "no measurement yet"**, as §4 said. The USD resolver reported 0, since freelance
  revenue has never held a row, and the goal read 0.000.

## 9. Phases

| Phase | What | Schema |
|---|---|---|
| **A** ✅ **built 2026-11-09** | Measures (§4): progress from the anchor resolver and objective attainment; keyword overlap retired (per decision 3); the readers in §3 unchanged. As built:
  - `goal_service.measure_goal` / `refresh_goal_states`;
  - the anchor goes through the `analytics.resolve_goal_attainment` job (masterplan imports no analytics);
  - `update_goals_from_execution` recomputes from the measures;
  - a goal's `measured` flag gates the loop's `review_plan` override (decision 4);
  - migration `gl1layer0001` (`goal_states.progress` nullable) | columns on `goals`, the `goal_objectives` table |
| **B** ✅ **built 2026-11-09** | Seeding and proposals (§5): at lock and once for the existing plan; confirm, edit, drop; stated goals. As built:
  - `goal_seeding.py`: a proposal is a goal with status `proposed`, read by nothing until confirmed;
  - suggested links: objectives sharing a word (first five letters) with the criterion;
  - `GET /apps/goals/overview` proposes once;
  - `POST …/confirm`, `…/drop`, `PATCH /apps/goals/{id}` (marks a declared goal done);
  - plan lock calls `propose_goals`;
  - `POST /apps/goals` takes `objective_ids` | none beyond A |
| **C** ✅ **built 2026-11-09** | The Goals panel (§6) and the planner line. As built:
  - `GoalsPanel.jsx`, above Phases on the MasterPlan page: proposals with objective checkboxes, confirm or drop; each goal's measure and progress, or *no measurement yet* / *declared*; mark done (declared only), reopen, drop; add your own;
  - the planner block lists the active goals, one line each, from `masterplan.planning_context` (`goal_lines`), with or without a plan;
  - **added 2026-11-11 (owner):** a priority control on each active goal (low 0.3, normal 0.5, high 0.7, top 0.9; `PATCH /apps/goals/{id}`), and an optional target (number, unit, date) on a goal you add. **A stated goal's target is shown only:** the goal stays `declared` or `objectives`, so it never completes by itself, never steers the loop (decision 4) and is not in the planner line. Set at creation; to change one, drop the goal and add it again | none |
| **D** ✅ **read 2026-12-06** | Watch the readers act on real goals for a while (§3); then the score question (decision 6). Read in §10; decision 6 stays *none* (owner) | none |

Each phase is one PR. A reaches nothing until B writes the first goal, so A ships behind no flag and changes no
behaviour on its own.

## 10. Phase D read (2026-12-06, the server, the owner's goals since 2026-11-09)

| Goal | Measure | Priority | Progress | Last moved |
|---|---|---|---|---|
| Financial Freedom | anchor | top (0.9) | no measurement yet | 11-16 |
| Sustainable funding models in place | declared | high (0.7) | none (declared) | 11-16 |
| Successful deployment of enabling platforms | objectives (1 linked) | normal | 0.147 | 11-09 |
| Formation of strategic partnerships | objectives (1 linked) | normal | 1.0, not marked done | 11-09 |

Progress moves only when a measure does, and no work was attributed to either linked objective. Two goals were dropped
at confirmation.

What the readers in §3 did:
- **The loop's next action** read the goals in every decision, about 155 (`loop_adjustments`): 66
  `continue_highest_priority_task`, 88 `reprioritize_tasks`, 1 `review_plan`. The top goal was Financial Freedom
  (ranked 0.555) from 11-16 on. **`goal_alignment` was 0.00 in every one**, and the one `review_plan` came from
  `focus_below_threshold`, not a goal.
  - `calculate_goal_alignment` is still keyword overlap between the next action's text and the goal's name and
    description: the measure decision 3 retired for progress. Task titles share no words with these goals, so the
    goal weighting has done nothing.
  - The override needs `ranked_priority` ≥ 0.70 (decision 4). `rank_goals` gives an unmeasured goal a gap of 0.5, so a
    top-priority unmeasured goal ranks 0.9 × 0.45 + 0.5 × 0.30 = 0.555. Only a measured goal at top priority and near 0%
    progress reaches 0.70.
- **The planner line, agent ranking and the autonomy gate:** not exercised. No agent run since 11-09.
- **Completion:** never fired. An objectives goal does not complete by itself (§8, found live).

**Decision 6 stays *none*** (owner, 2026-12-06). Blending now would add one number that has not moved since 11-09 and
three that are empty or static. What a later read would need:
1. **The anchor measured.** Financial Freedom is USD and nothing records revenue (freelance revenue is
   observability-only, 2026-07-16), so the top goal reads *no measurement yet* indefinitely.
2. **Alignment from the goal's measure, not its words.** Scoring alignment against the linked objectives, as progress
   now is, would let the loop's goal weighting act. Not scoped.


## 11. The two §10 follow-ups, scoped (2026-12-20)

Owner, 2026-12-20: scope the alignment fix; revenue is entered by the owner, and a goal measured that way needs a
weekly or monthly check-in reminder. Lead-finding, the route that was to bring revenue in through Freelance, is
parked (MARKET_MODEL_SPEC §8.1), so nothing else will ever record it.

### 11.1 Alignment: why it reads 0.00, and what replaces it

Read live on 2026-12-20: all 81 `loop_adjustments` of the last 14 days carry `goal_alignment` 0.0.

**It could never have been anything else, and not only because of the words.** `_apply_goal_weighting`
(`apps/analytics/services/reasoning/decision_engine.py`) runs inside `decide()`, **before the loop picks a task**.
At that point the next action is the generic *"Continue the highest-priority in-progress task"* or *"Reprioritize
current tasks around execution bottlenecks"*; `run_loop` fills in the real task (`_get_top_incomplete_task`,
`_reprioritize_tasks`) afterwards. So the keyword overlap compares a fixed sentence with the goals' names.

**What the links already say** (live, 2026-12-20):

| Goal | Measure | Priority | Linked objectives |
|---|---|---|---|
| Financial Freedom | anchor (USD 1,000,000) | 0.9 | none |
| Sustainable funding models in place | declared | 0.7 | none |
| Formation of strategic partnerships | objectives | 0.5 | Partnership Development |
| Successful deployment of enabling platforms | objectives | 0.5 | Platform Enablement |

Open tasks: 13 under a Platform Enablement strategy, 2 under no strategy.

**The change:**
1. **A task serves a goal** when the task's strategy serves an objective the goal is linked to
   (task → `strategy_id` → strategy's `objective_id` → `goal_objectives`). No words are read. A task with no
   strategy serves no goal.
2. **Alignment is computed after the task is chosen**, in `run_loop`, for the task it names (for `reprioritize_tasks`,
   the share of the reprioritized tasks that serve a goal). It is the `ranked_priority` of the highest-ranked goal the
   task serves, 0 when it serves none. It is recorded on the adjustment as today (`goal_summary.goal_alignment`,
   `next_action.goal_alignment`), now with the goal it serves.
3. **The override moves with it.** Today: top goal ranked ≥ 0.70, measured, and alignment < 0.25 → `review_plan`.
   After: the top goal is ranked ≥ 0.70 and measured, and **no open task serves it** → `review_plan` with the title
   *"No open task serves {goal}"*. That is a fact the person can act on (link the goal to an objective, or plan work
   under one), where "realign work" was not.
4. **Any goal may be linked to objectives**, an anchor or declared one included, for alignment only. Its progress
   still comes from its measure (§4). Without this, Financial Freedom can never be served by any task.
5. **`calculate_goal_alignment`'s keyword overlap is retired**, as decision 3 retired it for progress. The autonomy
   gate's `goal_alignment` (`apps/agent/agents/triggers.py`) scores scheduled jobs (`task_recurrence_check`,
   the recalc), which serve no goal of the person's; it takes the trigger type's default, as it does when the job is
   missing.

**What it changes on the live data, once built:** the 13 Platform Enablement tasks read as serving *Successful
deployment of enabling platforms* (0.5 priority). Financial Freedom serves nothing until it is linked (decision 11.4).

**What it does not do:** pick a different task. `_get_top_incomplete_task` keeps its order; alignment is read and
recorded, and the override names the gap. Steering the choice is decision 11.3.

### 11.2 Check-ins: the person records an anchor's value, and is asked to

**A check-in** is a reading the person records against an anchor goal: an amount, a date, an optional note. A new
table `goal_check_ins` (goal_id, user_id, amount, recorded_on, note, created_at), migration with `IF NOT EXISTS`.

- **The goal's value** is the sum of its check-ins (*amount earned since the last one*), for a goal that has a
  check-in cadence. A goal without one keeps its domain resolver (§4): USD reads Freelance, tasks read tasks.
  Both at once would count Freelance revenue twice the day it is entered by hand as well.
- **A cadence per goal:** `weekly` or `monthly` (or none). Set on the goal in the Goals panel.
- **Due** when no check-in was recorded in the current week (Monday start) or calendar month.
- **The reminder:**
  - **Email**, through the runtime's `email_channel.send_email`, as the release handoff sends (§6 of
    RELEASE_HANDOFF_SPEC): once per due period, recorded on the goal so a failed send is not retried every run.
    A daily job, `schedule_job(..., outward=True)` with `@outward_job`, so the laptop's dev stack never mails.
  - **In the app:** the Goals panel shows *"Check-in due"* on the goal with the amount field, and the planner's goal
    line says when it was last checked in.
- **Nothing is manufactured.** A missed check-in does not record 0: the goal reads *last checked in N days ago*, its
  progress unchanged. "No measurement yet" stays until the first check-in.
- **Not in this scope:** replying to the reminder email with the amount (the release handoff's Sent Mail pattern,
  RELEASE_HANDOFF_SPEC phase 3b, would carry it; later if the email is where the person wants to answer).

**What it changes:** Financial Freedom gets a number at its first check-in. Ranked as today, a measured goal at 0.9
priority and near 0% progress ranks about 0.705, which is over the override's 0.70. **With 11.1 built and the goal
linked to no objective, every loop decision would then say "No open task serves Financial Freedom"** (the thrash guard
holds a repeated decision for 60 minutes). That is decision 11.4's reason.

### 11.3 Decisions: the owner's

1. **Build order.** *Recommended:* 11.1 (alignment) and 11.2 (check-ins) as two PRs, alignment first; it needs no
   data from the person.
2. **Check-in amount.** *Recommended:* amount earned since the last check-in, summed. Alternative: the running total
   to date, latest wins (simpler to answer if the person keeps a total elsewhere, but one wrong entry is the value).
3. **Steering.** *Recommended:* none yet: record alignment and name the gap, as above. Alternative: among the ready
   tasks of the same priority, prefer one that serves the highest-ranked goal.
4. **Financial Freedom's objectives.** Which plan objectives serve it, if any (the plan has three: Ethical AI
   Framework, Partnership Development, Platform Enablement)? *Recommended:* link it before or with 11.2, or the override in 11.2's last
   paragraph fires on every decision.
5. **Cadence.** Weekly or monthly for Financial Freedom. *Recommended:* monthly (income arrives monthly, and a weekly
   zero is noise); the per-goal setting allows either.
