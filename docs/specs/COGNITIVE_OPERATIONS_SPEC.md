---
title: "Cognitive Operations — what kind of thinking are we doing"
last_verified: "2026-12-23"
api_version: "1.0"
status: draft
owner: "app-team"
---

# Cognitive Operations — what kind of thinking are we doing

**Status:** written 2026-08-06; **re-scoped 2026-12-23** against what has been built since (§2). **All five decisions
taken by the owner 2026-12-23, as recommended** (§6). **Phase 1 (the ETA's phase term, §4.1) built the same day**;
**phase 2 (recording dependencies, §4.2) built the same
day**; phase 3 is not built. **The anchor stays 2030-12-31** (owner, 2026-12-23): the phases as declared run about 8
months past it, and that gap is a real signal, not a date to move. *(Until 2026-12-23 the line read
"spec, not started", and the rollout planned to surface the loop's decision types and grow them into a vocabulary.)*

**What the re-scope found, in one paragraph.** The August thesis holds: an operation should produce something the
system can hold, measure and be wrong about. Since then the vocabulary did grow, but as **proposals** (phase advance,
pace, strategy conclude, goals, market, RippleTrace, SEO), not as loop decision types. The operation the thesis
named first, *sequencing* (a graph with a critical path feeding the ETA), is built and wired, and **produces a wrong
answer on the owner's plan**: the ETA counts the five 12-month phases as five task-sized steps, so it projects
2027-01-17 against a 2031-09-04 target, "1,444 days ahead" at high confidence, and the pace proposal offers to move the
target there. Making the plan's time physics right comes before any new operation.

---

## 1. The question (August, still true)

> *All AIs can plan. What makes Genesis — and the agent — different?*

Any model will produce a plan. Ask one to sequence five tasks and you get a numbered list that is forgotten when the
context closes. The plan is prose: articulate, unowned, and incapable of being wrong later because nothing recorded
what it promised.

> "Sequence these" should not return a list. It should return a **typed graph with a computed critical path**,
> persisted, attached to a plan, feeding ETA, and measurable afterwards against what actually happened.

A plan that can be wrong later is a plan that means something when it is right.

Two August rules carry over unchanged:

- **Inferred, not selected.** No mode picker. The system names the operation from state and offers the machinery;
  selection stays available as an override (§3 of the August text, below in §7).
- **Typed output.** Every operation produces an artifact the system can hold, measure and be wrong about; one that
  returns prose is a conversation, not an operation.

---

## 2. What exists today — audited 2026-12-23

### 2.1 The loop's four decision types: recorded, mostly unseen

`loop_adjustments` on the server (all users), 2026-12-23:

| Decision type | Recorded | Last |
|---|---|---|
| `review_plan` | 287 | 2026-12-23 |
| `continue_highest_priority_task` | 215 | 2026-12-24 |
| `reprioritize_tasks` | 135 | 2026-12-13 |
| `create_new_task` | 30 | 2026-09-16 |

667 decisions (210 in August). They reach the person only through the admin Observability dashboard's loop activity,
and the planner through the reasoning block. The August rollout's phase 1 (*surface what is already chosen*) was
partly met another way: the Collaborator's **"What to ask" starting points** (#607, 2026-11-11) name jobs the agent's
tools do well, and the planner carries the recommendation.

### 2.2 The vocabulary grew as proposals

The house pattern since September is *the system proposes, the person confirms or declines*, and each proposal is a
typed, recorded artifact. Against the August inventory:

| August operation | Built since, as | Typed output |
|---|---|---|
| Review | pace proposal (09-16), phase-advance proposal (09-07) | evidence + options, a dismissal recorded against the drift or the work count |
| Retrospective (*"nothing found"*) | phase-advance confirm returns a **review** (early by N days, open work carried); strategy conclude with an outcome (concluded / abandoned / displaced) | the review; `outcome` + note on the strategy |
| Gap analysis (*"scoped, not built"*) | goal alignment (GOALS_LAYER §11.1, 12-20): a top goal no open task serves is flagged | the flag on the loop decision |
| Decomposition | Genesis seeds objectives, phases, strategies (09-07); `masterplan.propose` for new strategies | strategy-layer rows |
| Critique | `genesis.audit`; refine vs revise (`MASTERPLAN_REFINE_VS_REVISE_SPEC`) | refinements, versioned |
| Feasibility (not in the August list) | runway in the pace and phase proposals (12-23) | `runway` evidence |

So the August plan to grow `decision_type` into a vocabulary of operations is **superseded**: proposals are the
operations the person sees. The loop's four types stay what they are, the loop's internal choice.

### 2.3 Sequencing: built, wired to the ETA, and inert or wrong

| Piece | State |
|---|---|
| Task graph: `build_task_graph`, topological order, `critical_weight`, `critical_duration`, `ready`, `blocked` (`apps/tasks/services/task_service.py`) | ✅ built |
| ETA reads it: remaining effort over velocity, floored by the critical path (`eta_service.calculate_eta`) | ✅ wired |
| Phase chain floor: `_apply_phase_chain_depth` raises `critical_depth` to the length of the chain of incomplete phases | ✅ wired, **in task units** |
| A way to record a dependency | ❌ none used. `POST /apps/tasks/create` accepts `dependencies`, the client never sends them, and the agent's `task.create` has no such argument. Only the legacy `sync_masterplan_tasks` writes one |

**The owner's plan, read 2026-12-23** (read-only): 41 tasks, **0 with a dependency**; 22 on the plan, 16 open, 65
estimated hours open; velocity 0.71 tasks a day; five phases of 12 months, none started; target 2031-09-04.
`projected_completion_date` **2027-01-17**, `days_ahead_behind` **+1,444**, `eta_confidence` **high**.

**The defect.** The ETA projects the plan's 16 open tasks at the owner's pace, about three weeks of work, and the phase
floor adds five *task-sized* steps. The phases' declared months never enter it. A five-year plan with 22 tasks
"finishes" in January. Pace then reads that as a plan far ahead of its Stable posture and proposes a retarget to
2027-01-17 — the proposal open on the owner's MasterPlan page today. **Nothing in the proposal is wrong arithmetic;
the plan's time physics is missing its biggest term.**

---

## 3. The re-scoped claim

The first operation that has to be right is **"how long does the rest take"**, because the plan, the pace, the runway
evidence and the phase proposals all read it. The plan sequences at two grains, and the ETA must read both:

- **Phases**: declared, ordered (`depends_on_phase_id`), each with `duration_months`. The coarse sequence, and today the
  only one with data.
- **Tasks**: estimated (`duration`, hours) and, if the person records them, dependent on each other. The fine
  sequence inside a phase.

---

## 4. Design

### 4.1 The ETA reads the phases (phase 1)

```
eta = finish of the current phase's remaining work
      + the declared months of each later phase in the chain

current phase's remaining work:
    the later of
      - its window end (phase start + duration_months), when the window is the binding constraint, and
      - today + its open tasks at the person's velocity (the task-graph projection as today, scoped to the phase)
    but never before today; a phase whose work is done and whose window remains ends at "work complete",
    the same evidence the phase-advance proposal uses (it proposes closing early).
```

Plan tasks with no phase count in the current phase (as `resolve_phase` already places them). A plan without
`plan_phases` keeps today's projection unchanged.

**Why the later of the two:** a phase is declared as N months; finishing its tasks early does not make the phase
over until the person confirms it (the phase-advance proposal is how the plan moves early). So drift reads as *the
work is outrunning or lagging the declared window*, which is what pace should talk about.

**What it changes for the owner** (estimate, to be confirmed by the PR's own read): the current phase's window runs to
about 2027-09; four more phases add 48 months; ETA about 2031-09, drift about 0, the pace proposal withdrawn. The ETA
then moves when the person closes a phase early or late, or edits a phase's months, which is the plan behaving like
physics.

**Built 2026-12-23** (`eta_service._phase_schedule`; `tests/unit/test_eta_phase_months.py`): the current phase is
the frontier phase; its start is `started_at`, else the plan's schedule (`phase_advance.phase_window`); the task scope
is that phase's tasks plus unphased ones; with no recent pace the schedule alone gives the date at
`insufficient_data` confidence, so pace proposes nothing on it; a plan with a phase that has no length, or with no
phases, keeps the task-based projection. The response carries `current_phase_end` and `later_phases`, and the ETA panel
shows them. `days_ahead_behind` is still measured against `anchor_date` (the owner's is 2030-12-31, the target date
2031-09-04): a projection on the declared schedule reads about 248 days behind the anchor, inside the Stable
tolerance.

**Confidence:** the task-graph term keeps its confidence rules; the phase term is declared, so the projection records
`projection_basis = "phases"` and says the remaining phases are taken at their declared length.

### 4.2 Dependencies get a way in (phase 2, if decided)

- **Agent tool `task.sequence`**: `{task_ids: [ordered]}` or `{task_id, after: [ids]}` on the caller's existing
  tasks, validated by the existing `_validate_dependencies` (a cycle is refused). Existing tasks only, because a step
  cannot read an earlier step's result (FR-46), so a run cannot create and link in one go.
- **On the task row** (MasterPlan page): an optional "after" picker from the plan's open tasks.
- Nothing infers dependencies. They are declared, like everything else that drives the plan.

**Built 2026-12-23**: `task_service.set_task_dependencies` (replace) and `sequence_tasks` (chain, adding), both by
name and both checking the proposed edges for a cycle before writing; `sys.v1.task.sequence` and the agent tool
`task.sequence` (`task_names`, first to last, risk low); `POST /apps/tasks/dependencies`; on the Tasks page each open
task has **⇢ After…** (the other open tasks, ticked) and shows "After: …". The picker is on the Tasks page, where task
rows live, not the MasterPlan page. A dependency is hard, so a waiting task reads `blocked` until its predecessors are
completed (`start_task` and `complete_task` already refused it).

### 4.3 Show the sequence (phase 3)

The task graph already computes `ready`, `blocked` and the critical path. Show them where the plan is: which open
tasks can start now, which wait, and which chain sets the phase's end. Only worth building once phase 2 has put
dependencies in.

### 4.4 Measured afterwards

The ETA is recalculated daily and stored (`eta_last_calculated`). Recording the projection per phase at the moment a
phase opens, and comparing it with when the phase actually closes, is the per-operation calibration the August spec
wanted (§5 there) and feeds `SELF_TRUST_CALIBRATION_SPEC`. Declared here, built after phase 1 has run a phase.

---

## 5. What this does not do

- No mode picker, and no expansion of the loop's `decision_type` vocabulary (§2.2).
- No inferred dependencies; no auto-sequencing of the person's tasks.
- Does not change pace's tolerance or the phase-advance rules; it changes the ETA they read.
- Does not touch the Infinity score.

---

## 6. Decisions — **all five taken by the owner, 2026-12-23, as recommended**

1. **Fix the ETA's phase term (§4.1)?** *Recommended: yes, first, as its own PR.* It corrects a projection the plan,
   pace, runway evidence and planner all read. Alternatives: a schedule-only floor (ETA = end of the phase chain,
   ignoring task progress), or leave it and lower the confidence when the plan's tasks cover a small share of its
   horizon. The first loses "ahead or behind"; the second keeps a wrong number with a softer label.
2. **The open pace proposal on the owner's plan:** *Recommended: leave it unconfirmed;* it withdraws itself when the
   ETA is fixed (drift falls inside tolerance). Dismissing it now records today's drift and is harmless either way.
3. **Build the dependency input (§4.2)?** *Recommended: yes, small, after decision 1*: the agent tool first, then the
   "after" picker. With none recorded, the critical-path machinery stays inert. If the owner's work inside a phase is
   rarely ordered, skip it; strategies and phases already carry the order that matters.
4. **Surface the loop's decision types on the Collaborator?** *Recommended: no.* `review_plan` and
   `continue_highest_priority_task` are most of them and say little to a person; the proposals and the "What to ask"
   starting points are the surfaced operations.
5. **Retire the August vocabulary plan (§2.2)?** *Recommended: yes:* operations are proposals with typed output; the
   loop's four types stay internal.

---

## 7. The August text, kept for the record

**§3 (inferred, not selected), as written:** a twenty-four-item mode picker is a surface everyone bypasses, and it
puts the burden of naming the operation on the person least able to name it. The system can see the plan, the task
graph, the unresolved dependencies, the score history and the throughput, so *the system names the operation you are
already in, and offers the machinery for it*. Selection stays available as an override.

**§5 (what defines an operation):** a name, a trigger (the state that makes it right now), inputs, a typed output and
an expectation model. Because `infinity_expectation_predictions` keys on `decision_type`, calibration was already
per-operation.

**§10 (open questions), with where they stand:** *how many verbs before the vocabulary is noise* — answered by
decision 5; *what happens when the system is wrong about the operation* — the proposal pattern's dismissal is the
cheap decline; *does the user ever pick* — the agent's objective box is the override; *reversibility* — every
proposal acts only on confirmation, and phase advance can be reopened (`reopen_phase`).
