---
title: "Self-Trust — calibration as a first-class signal"
last_verified: "2026-12-24"
api_version: "1.0"
status: current
owner: "app-team"
---

# Self-Trust — calibration as a first-class signal

**Status:** written 2026-08-06; **re-scoped 2026-12-24** against what has been built and recorded since (§2). The
August design rested on two calibrations and the gap between them. The audit finds the first ("model calibration")
measures the loop's predictor of the Infinity score, not the person, and the second ("declaration calibration") has
**4** pairs. The re-scope keeps the question, drops the model side and the quadrants, splits declarations by kind, and
starts with the cheapest thing that makes the record accumulate (§6). Amended the same day with the owner's proposal that the agent estimate every task it creates, kept as the agent's
(§5.5). **All ten decisions taken by the owner 2026-12-24, as recommended. Phases A and B built the same day**
(§6): `tasks.estimate_source` / `agent_estimate_hours` (migration `st1estimates0001`; existing estimates recorded as
the person's), `task.create` requires `estimated_hours` and marks it the agent's, as do tasks from accepted agent
proposals (`plan_refine`); the start prompt on the Tasks page; `services/track_record.py`, `GET
/apps/tasks/track-record`, the Tasks page lines and the planner's `tasks.track_record_context` block; never-the-score
test `tests/unit/test_track_record.py`.

The August text is in git history (`git log -p -- docs/specs/SELF_TRUST_CALIBRATION_SPEC.md`); what of it survives is
said where it applies.

---

## 1. The question (unchanged)

> **How much confidence should you place in your own predictions, commitments and estimates, based on your observed
> history?**

Answerable with one user and no network. A **mirror, not a credential**: no third party has to believe the number,
so no attestation is needed (`SURFACE_IDENTITY_BRIEF.md` §4).

Two August rules stand, and the re-scope depends on them:

- **Ambition stays separate from calibration.** The safest person must not look best by making tiny commitments.
- **A mirror, not a verdict.** Old misses must stop counting, or the number becomes something avoided.

---

## 2. What exists today — audited 2026-12-24 (read-only, the owner's account and all accounts)

### 2.1 "Model calibration" is the loop's predictor, not the person

`infinity_expectation_predictions`: **980 rows, all scored, 4 users**, 2026-07-23 → today; the owner's **338**, 132 in
the last 30 days. Each row is the learned-recursion calibrator predicting the **Infinity score after a loop decision**
(`continue_highest_priority_task` 148, `reprioritize_tasks` 131, `review_plan` 45, `create_new_task` 14).

That is the system predicting its own loop, not the person predicting themselves: nothing in a row is something the
owner declared. August's divergence table (*Breakout*, *Anomaly*) compared a declaration with a model's prediction **of
that declaration**; no model predicts declarations, so the quadrants have nothing to compare.

A finding for another track, recorded here because the audit found it: on the owner's rows the **learned** prediction
is further from the actual score than the **heuristic** one (mean absolute error **3.47** against **2.43** Infinity
points; actual scores 26.7–75.4, mean 46.4). The four models were retrained 2026-12-24 (holdout MAE 3.41–13.55). That
belongs to the learned-recursion Phase 2 decision (it drives only after a soak), not to self-trust.

### 2.2 Effort estimates: 4 pairs

The owner's **41 tasks** (25 completed, 16 pending): 18 carry an estimate (`duration`, hours), 15 a timed actual
(`time_spent`, seconds). Both, on a completed task: **4**, the only 4 on the server.

| Estimate | Actual | Ratio |
|---|---|---|
| 1 h | 0.93 h | 0.93 |
| 5 h | 2.22 h | 0.44 |
| 6 h | 3.17 h | 0.53 |
| 4 h | 4.86 h | 1.22 |

Where the other pairs went: **11 completed tasks were timed but never estimated**, 13 pending tasks are estimated and
not yet run, 1 completed task was estimated and never timed. The Tasks form requires an estimate (`TaskDashboard.jsx`);
the gap is tasks made elsewhere and tasks finished without the timer.

**The agent's estimates are indistinguishable from the person's.** The agent's `task.create` takes `estimated_hours`
as optional and writes it to the same `duration` the form writes, and no column says who estimated. So an agent's
guess, when it gives one, would count as the person's declaration; and when it gives none, the task has no estimate.

Estimates matter beyond self-trust: `duration` feeds the Volume axis and the ETA's task days
(`eta_service`, `projection_basis="duration"`). Estimates that run 0.5× or 2× make the ETA wrong by the same factor.

### 2.3 Dates: 2 pairs

12 tasks carry a due date; 2 are completed (`end_time`, set at completion, `task_service.py`): one 3 days early, one
5 days late.

The plan's **five phases** declare 12 months each and none has started (`started_at` empty), so phase duration has no
actual yet. The **anchor** (USD 1,000,000 by 2030-12-31) has an ETA of 2031-09-06, 249 days late, but an ETA is a
projection, not an outcome.

### 2.4 Outcomes: already the Goals layer's

The anchor goal has monthly check-ins (**1**, 2026-12-22) and the pace reading; the attainment shadow has **561**
records since 2026-09-12; strategies record how they ended (1 concluded *worked*, 1 displaced, 2 active). "Did you
achieve what you set out to" is answered there, as pace and attainment, and August's plan-level calibration (which
waited on the Domain Engine, now overtaken) would duplicate it.

### 2.5 What August got right about sequencing

*"Declaration calibration needs the loop walked a few dozen times before it says anything."* Four months later it has
been walked 4 times for effort and twice for dates. At the owner's pace (25 completed tasks since September, 10 in
December) and with every started task estimated, **10 effort pairs is one to two months away**.

---

## 3. What changes from August

| August | Re-scoped | Why |
|---|---|---|
| Model calibration + declaration calibration, and their divergence | **Declarations only.** The loop predictor's accuracy is a system metric (§2.1) | No model predicts the person's declarations |
| Quadrants (Steady, Breakout, Known over-commit, Anomaly) | **Dropped** until something predicts declarations | Nothing to put on the other axis |
| A self-trust score, a recency-weighted mean | **A sentence per kind of declaration**, from the last 20 pairs | A score invites blending; a sentence is a mirror |
| Plan-level calibration on the Domain Engine | **Stays with the Goals layer** (pace, attainment) | Already built there |
| Estimates and commitments averaged? (open question) | **Never averaged**: effort and dates are separate lines | A guess about effort and a promise about a date mean different things |
| Abandoned tasks as misses? (open question) | **Excluded.** Only completed tasks with both halves | Dropping bad work is a good decision |
| What makes a low score recoverable? (open question) | **A window of the last 20 pairs**, by count | Twenty new pairs replace the record entirely |
| Should Breakout notify? (open question) | **No** | No Breakout without a model; and it cheapens fast |
| (not in August) | **The agent estimates every task it creates, recorded as the agent's** (owner, 2026-12-24) | An estimate not based on what the person thinks: a second, outside view of the same work |

---

## 4. The re-scoped claim

The system keeps **your track record for each kind of declaration you make** (how long a task will take; when it will
be done) and tells you, in a sentence, how your declarations have compared with what happened, once there are enough
to say anything. The agent estimates every task it creates, and its estimates keep **their own** record, so you can
see how an outside estimate of your work compares with yours. It never becomes a score, never joins `master_score`,
and asks you for the one thing that makes the record grow: an estimate when you start a task that has none.

---

## 5. Design

### 5.1 The unit trap (August §5, unchanged)

```
Task.duration    = estimated effort, HOURS
Task.time_spent  = elapsed, SECONDS
analytics TaskInput.time_spent = hours (API surface, different again)
```

A ratio that forgets the conversion is wrong by 3,600 and reads as spectacular over-delivery. Convert once, at the
boundary, and assert it in a test.

### 5.2 Effort

Per completed task with an estimate and a timed actual: `ratio = actual_hours / estimated_hours`. Over the last 20 such
tasks, the **median ratio**, and how spread they are (the middle half). The median, not the mean, because one task
left running overnight should not move it.

Shown only from **10 pairs**: *"Your estimates: tasks took about 0.7× what you estimated (median of your last 14; most
between 0.5× and 1.0×)."* Below 10: *"4 of 10 tasks needed before this says anything."*

August's log-ratio score (so 2× over and 2× under weigh the same) is the right measure if a number is ever wanted;
the sentence does not need one.

### 5.3 Dates

Per completed task with a due date: days early or late (`end_time` against `due_date`). From 10: *"Due dates: 7 of your
last 10 met; the late ones by a median 4 days."* Phases join when one has started and finished.

### 5.4 Making the record grow

- **An estimate when the timer starts.** Starting a task with no estimate asks *"About how long will this take?"*
  first (skippable). The 11 timed-but-unestimated tasks are exactly what this would have caught. The estimate must be
  given **before** the work, or it is a report, not a declaration.
- Not proposed: asking *"how long did it take?"* at completion without the timer. A remembered duration is not a
  timed one, and mixing them blurs what the line says (decision 4's alternative).

### 5.5 The agent's estimates (owner, 2026-12-24)

The owner's point: the agent creates many of the tasks, and an estimate made by the agent is **not based on what the
person thinks**, which makes it worth having in its own right, not only as a gap-filler.

- **Every task the agent creates carries an estimate.** `estimated_hours` becomes required in `task.create`'s
  `args_schema`, and its description says to estimate the effort from the task and the plan. The stack runs
  `AINDY_TOOL_ARGS_VALIDATION=enforce`, so a step without one is refused, and the planner sees the field as required.
- **Recorded as the agent's.** A new `tasks.estimate_source` (`person` | `agent`) says who set `duration`, and the
  agent's figure is also kept in `tasks.agent_estimate_hours`, never overwritten. `duration` stays the working
  estimate the ETA and the Volume axis read, whoever made it.
- **Two records, never merged.** *"Your estimates"* counts only `person` estimates; *"The agent's estimates"* is the
  same sentence over the agent's: *"The agent's estimates: tasks took about 1.4× what it estimated (last 12)."* Where
  a task has both, the Tasks page can say which was closer, over the last 20 such tasks.
- **The timer prompt (§5.4) on an agent's task** (decision 10): recommended to ask the person too, **without showing
  the agent's figure**, so the two estimates are independent; skippable, as everywhere. Showing it would anchor the
  person to the agent's number and make the comparison meaningless.
- **Independence has a limit, said plainly:** once the planner gets the person's effort line (decision 5), the agent
  estimates with the person's history of **actual** times in view. That is history, not the person's opinion, so the
  agent's estimate stays an outside view; it just gets better informed.

### 5.6 Where it shows, and who reads it

- **The Tasks page**: the two lines under the task list, or the "N of 10 needed" line.
- **The planner** (decision 5): the effort line, as the runway line does: *"The user's estimates have run about 0.7× of
  what they set (last 14)."* An agent that creates tasks with `estimated_hours` can then estimate the way the person
  actually works.
- **Not the ETA, yet** (decision 6). Correcting the ETA's task days by the ratio is the most useful consumer and the
  riskiest; a shadow of the corrected ETA beside the real one first, once there are 20 pairs.
- **Never the score.** Not `master_score`, not the three axes, no KPI (August §6.4). Guarded by a test, as runway and
  positions are.

---

## 6. Rollout

1. **Phase A — capture.** The estimate prompt when the timer starts on a task without a person's estimate; the
   agent's required estimate in `task.create`; `estimate_source` and `agent_estimate_hours` (a migration; existing
   estimates are recorded as `person`, since nothing says otherwise). Nothing computed yet.
2. **Phase B — the effort lines.** `track_record` service (the person's and the agent's, with the unit test), the
   Tasks page lines (or "N of 10"), which was closer where both exist, the planner line, the never-the-score test. Can
   ship with A: below 10 pairs it only counts.
3. **Phase C — dates**, once 10 completed tasks carry due dates; phases when one has finished.
4. **Phase D — the ETA shadow**, once 20 effort pairs exist: the corrected projection recorded beside the real one,
   for the owner to judge before anything moves.

---

## 7. Decisions — **all ten taken by the owner 2026-12-24, as recommended**

1. **Drop model calibration and the quadrants.** *Recommended: yes.* The predictions are the loop's forecast of the
   Infinity score (§2.1), not of anything the person declared. The learned-vs-heuristic finding goes to the
   learned-recursion track.
2. **Declarations by kind, never averaged: effort and dates.** Outcomes stay with the Goals layer. *Recommended: yes.*
3. **A sentence, not a score; shown from 10 pairs; the last 20.** *Recommended: yes.* Alternative: a 0–1 score from
   August's log-ratio, which invites exactly the blending §1 rules out.
4. **The estimate prompt when the timer starts.** *Recommended: yes, skippable.* Alternative (not recommended): also
   ask for the actual at completion when the timer was not used.
5. **The planner gets the effort line**, once it shows. *Recommended: yes.*
6. **The ETA correction:** *Recommended: not now*; a shadow at 20 pairs (Phase D).
7. **Never the score**, guarded by a test. *Recommended: yes.*
8. **Build order:** *Recommended: A and B together now* (a prompt, a required tool field, two columns, a service, the
   lines, tests); C and D when their data exists.
9. **The agent estimates every task it creates, recorded as the agent's** (the owner's proposal, 2026-12-24).
   *Recommended: yes*, required in `task.create` and kept in its own record (§5.5). Alternative: optional, as today,
   which leaves most agent tasks unestimated.
10. **On an agent's task, ask the person for their own estimate too, without showing the agent's.** *Recommended:
    yes, skippable*, so the two can be compared. Alternative: the agent's estimate stands and the person is not asked,
    which grows the agent's record only.

---

## 8. What this does not do

- Does not fold into `master_score` or the three axes.
- Does not measure ambition, and does not reward small commitments: a ratio near 1 on tiny tasks says the estimates
  are good, not that the work mattered.
- Does not need a second user, a social graph or attestation.
- Does not judge outcomes: the Goals layer's pace and attainment do.
- Does not notify.
