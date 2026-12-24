---
title: "Capacity and runway — money as feasibility, not as score"
last_verified: "2026-12-23"
api_version: "1.0"
status: draft
owner: "app-team"
---

# Capacity and runway — money as feasibility, not as score

**Status:** written 2026-08-16; **re-scoped 2026-12-23** against what has been built since (§3). **All six decisions
taken by the owner 2026-12-23, as recommended** (§9). **Phase 1 built the same day** (§7): the table, `/apps/capacity`
and the Runway panel on the MasterPlan page. **Phase 2 built 2026-12-23** (runway in the pace and phase-advance
proposals). **Phase 3 built 2026-12-23** (runway asked for at the money check-in). **The planner line (decision 5) built 2026-12-23.** Everything this
spec scoped is built; §10's last open question stays out of scope. *(Until 2026-12-23 the line read "spec, not
started", and §3, §4 and §6 described the August codebase.)*

**What the re-scope changed, in one paragraph.** Two things the August spec planned to build now exist in another
form. Posture is no longer inert: pace reads drift against it and proposes (§4). A monthly money reading with an
email reminder exists too: the Financial Freedom check-in (`GOALS_LAYER_SPEC` §11.2). So runway is no longer "the
missing input to an idle posture". It is the one question nothing answers yet, *can I afford this pace and this
phase*. It is refreshed at the check-in the owner already does, and needs no new scheduler or channel.

---

## 1. The question, and why it kept feeling intractable

> *"It should be both — your economic reality matters to the plan and it can give value to the
> plan. But it depends on what happens as well: a paycheck this week, but you spend it by Monday,
> versus save it for a month… humans are hard to model when it comes to money."*

Two different questions were sharing one word. Separated, both become tractable:

| | Question it answers | Nature | Belongs to |
|---|---|---|---|
| **Attribution / progress** | Did the plan *produce* value? How far toward the money goal? | Flow — a discrete event | **Worth axis**; since 12-20 also the **Financial Freedom check-in** |
| **Capacity** | Can I *afford* to run the plan? | Stock — a balance over time | **Feasibility** — never the score |

**A paycheck does not make the plan more valuable. It makes it more affordable.** That is why
salary felt like it belonged and simultaneously didn't. Fold it into Worth and the score reports
"you're winning" every payday, which is precisely backwards — it would reward income the plan had
nothing to do with.

**The spent-Monday vs saved-a-month example is the proof.** Identical income, identical
attribution, completely different runway. The variable being pointed at is not the earning — it is
the *persistence*. Which means the thing worth modelling was never revenue.

---

## 2. Do not model the human

Modelling spending psychology — will they save it, what does a "big spend" mean to them — is both
very hard and unnecessary. **Model the observable outcome, not the behaviour that produced it:**

```
runway_months = liquid_balance / monthly_burn
```

The system never needs to know *why* money moved. It needs to notice that runway changed. That
sidesteps the intractable part entirely and leaves a two-number model a person can actually
maintain.

---

## 3. What exists today — audited 2026-12-23

The August audit (*"nothing usable"*) still holds for runway itself: **no balance, no burn, no runway anywhere in
`apps/`** (grep for `runway`, `liquid_balance`, `monthly_burn`, `capacity_decl`: only docs). What changed around it:

| Then (08-16) | Now (12-23) | Effect on this spec |
|---|---|---|
| Posture "sensed, not actuated" | **Pace actuates it** (`apps/masterplan/services/pace.py`, STRATEGY_LAYER 3b, 09-16): posture sets a drift tolerance; past it the plan proposes a retarget, and names the posture the pace implies | §4 rewritten: runway joins the pace proposal, not a bare posture label |
| No phase dates | Phases carry `duration_months`; phase advance is a proposal the person confirms (`phase_advance.py`, `phase_window`) | The "a phase starts" prompt (§6) is derivable |
| No money reading of any kind | **`goal_check_ins`** (12-20, #688): the owner records the amount earned or lost each month against Financial Freedom; the goal's value is their sum. First check-in 12-22 | A monthly money moment exists; §6 rides on it |
| No reminder had ever been sent | The check-in reminder: a daily `schedule_job(..., outward=True)` that emails once per due period (`goal_check_ins.remind_due`) | August's phase 4 (scheduled reminders) collapses into one more line in an email that already goes |
| `register_scheduled_job` called directly, 9 jobs | Jobs go through `apps._shared.environment.schedule_job` with `@outward_job`, so the laptop's dev stack never mails | Any job here follows that rule |
| — | The planner sees the plan block (`planning_context._plan_summary`: posture, ETA, drift) and open proposals | Whether runway joins it is decision 5 |
| — | MCP `work_context` lets claude.ai and ChatGPT read the owner's state | Whether runway is exposed there is decision 6 |

**The owner's live state (read-only, 12-23):** one active plan, posture **Stable**, 5-year horizon from 2026-09-05;
five phases of 12 months each, **none started**; four active goals, of which *Financial Freedom* (USD anchor, monthly
check-ins, one check-in so far) and *Sustainable funding models in place* (declared, priority 0.7) are about money.

Still true from August: the 13 manual-calculator input tables (`capital`, `expenses` among them) are dead schema
behind the parked drawer, and `realized_revenue` (`three_axis_service._realized_revenue`) reads only Freelance, so
non-freelance income has no representation in Worth (`SOAK_AUDIT_2026-08-15` §8). This spec still does not close that
gap.

---

## 4. Where it pays off — pace and phases, which act today

August's framing was *"runway is the missing input to an inert posture."* Posture is no longer inert, so the claim
moves to the two places that propose today:

1. **Pace.** A Stable plan tolerates drift of 20 % of the remaining horizon (floor 30 days) before proposing a
   retarget. The proposal does not know what the drift costs. *"18 months behind, retarget?"* means one thing with
   24 months of runway and another with 4. **Runway appears in the pace evidence**: the runway in months next to the
   new target date. A retarget past the point where the money runs out is named, as the pace already names an implied
   posture. It is shown, never offered as a button.
2. **Phase advance.** Each phase says how long it takes (12 months each, today). When the plan proposes the next phase,
   the proposal says *"this phase assumes 12 months; your last runway was 7 months (as of 34 days ago)"*. That is the
   moment the person is choosing to commit time, the moment affordability matters.

**The test, carried over:** if runway does not change what a pace or phase proposal says, this feature has not landed.

---

## 5. Design

### 5.1 Declared, not tracked

No bank integration, no transaction ingest, no spending inference. The user states two numbers and
refreshes them occasionally.

This fits the system's existing grain: it already separates **declared** from **observed**
everywhere, and `intent_value_declarations` is the precedent — a user-stated prior that feeds a
computation without pretending to be measured truth.

It also leaves room to grow correctly. If a real feed ever arrives, runway becomes *observed*, and
the gap between declared and observed is itself a signal — the same Breakout/Anomaly divergence
structure as `SELF_TRUST_CALIBRATION_SPEC.md` §2. Designing it as a declaration now keeps that
door open; designing it as an integration now closes it.

### 5.2 Not the check-in

The obvious shortcut is to derive runway from the Financial Freedom check-ins. **It does not work, and the two stay
separate tables** (decision 1):

- A check-in is a **flow**: earned or lost since the last one. Its sum is progress toward a target. It never says what
  is available today, and says nothing about burn.
- The goal can be any money target. If Financial Freedom is ever measured as revenue, its sum and a balance diverge on
  the first month with spending.
- The anchor already has a meaning, the Infinity side (goal attainment shadow, ranking). Overloading it with
  affordability would leak capacity into a scored path, the one thing §5.5 forbids.

What they share is the **moment** (§6): the check-in form and its email are where the runway reading is asked for.

### 5.3 The model

New app-owned table, `capacity_declarations`, owned by `masterplan` (it serves plan feasibility, not analytics
scoring, and putting it in `analytics` would invite someone to score it). Migration with `IF NOT EXISTS`.

| Column | Notes |
|---|---|
| `id` | uuid pk |
| `user_id` | uuid, indexed |
| `liquid_balance` | float — what is actually available to spend, not net worth |
| `monthly_burn` | float — what goes out per month, **outgoings only**, never net of income (§10) |
| `currency` | `String(3)`; the Goals UI's currency (USD for the owner); single currency per user, said in the UI |
| `scope` | `personal` \| `business` \| `combined` (decision 2; one default until asked) |
| `as_of` | date the user is asserting this was true |
| `source` | `declared` \| `observed` — `declared` only, for now |
| `note` | free text ("post-payday", "after the laptop") |
| `created_at` | append-only: no `updated_at`, rows are never edited in place |

**Append-only, deliberately.** Each entry is a dated reading, not a mutable current value. That gives runway a
*trend* for free: runway falling for three months is a far stronger signal than one number. A mistaken entry is
corrected by a newer one, or deleted by the person.

### 5.4 Derived on read, never stored

```
runway_months  = liquid_balance / monthly_burn          # None when burn <= 0
staleness_days = today - as_of
trend          = runway_months of the last 3 readings   # shown, not scored
```

**Runway is never persisted:** a stored runway silently ages into a lie, and `as_of` exists so the system knows how
old the claim is. A stale reading is **flagged, never decayed** (§10).

### 5.5 What consumes it

- **The pace and phase-advance proposals** (§4): evidence only. Neither gains a new decision button.
- **The plan surface:** runway, its age and its trend on the MasterPlan page beside the Goals panel, not on a finance
  page.
- **Explicitly NOT the Infinity score.** Not Worth, not `master_score`, not any KPI, not goal attainment, not the
  goal ranking. Capacity is not achievement. This is the load-bearing constraint of the whole spec, and phase 1 adds a
  test that no scoring module imports the capacity service.

---

## 6. Asking for it — at moments the person is already there

Declared data decays. A runway number from six weeks ago is worse than none, because it looks current. The prompt to
refresh is part of the feature. The August spec planned four kinds of prompt and a new reminder job. The re-scope uses
moments that exist:

1. **The monthly check-in** (Financial Freedom, already due monthly). The check-in form gains an optional second line,
   *"Balance available and monthly outgoings — so the plan can tell you whether the next phase is affordable"*. The
   reminder email gains one sentence when the runway reading is older than the check-in period. **No new job, no new
   email.** The reading stays optional: skipping it changes nothing but the staleness shown.
2. **On the plan surface:** *"Runway from 34 days ago. Still about right?"* with the update control inline, computed on
   read.
3. **On a proposal:** a pace or phase-advance proposal whose runway reading is stale says so in its evidence, instead
   of quoting an old number as current.

Every prompt names what it unlocks (*"so the plan can tell you whether the next phase is affordable"*), and none fires
when nothing downstream would change: without a pending proposal or a due check-in there is no prompt beyond the
on-read staleness line.

**Do not:** no streaks, no badges, no separate runway email, no payday calendar (§10: the check-in already gives a
monthly rhythm; a payday date returns only if the owner asks for one).

---

## 7. Rollout

1. **Phase 1: model, entry, staleness.** Table and migration, service, `GET`/`POST` (and `DELETE` of one reading)
   under `/apps/capacity` (its own prefix, clear of `/apps/masterplans/{id}`), the runway panel on the MasterPlan page with the on-read staleness line, and the
   not-scored test (§5.5). Nothing else reads it yet. **Built 2026-12-23**: `apps/masterplan/capacity.py`,
   `services/capacity.py`, `routes/capacity_router.py`, migration `cr1capacity0001`, `RunwayPanel.jsx`; the
   not-scored test is `tests/unit/test_capacity_runway.py::test_nothing_that_scores_reads_capacity` (an allow-list of
   the modules that may read capacity). A reading is stale after 31 days.
2. **Phase 2: in the proposals.** Runway in the pace evidence and in the phase-advance proposal (§4), with staleness.
   Evidence only: no flag needed, because nothing it changes acts without a confirmation.
   **Built 2026-12-23**: the two proposal routes (`GET /apps/masterplans/{id}/pace` and `/phase-advance`) attach
   `runway` from `capacity.for_proposal`: per scope, the months, the reading's age, the day it runs out (counted from
   `as_of`), and `short` when that day is before the date the proposal commits to (the retarget's projected
   completion; the phase confirming would open, from today for its `duration_months`; otherwise the current phase's
   end). Months and dates only, never amounts. `pace.py` and `phase_advance.py` are unchanged: the routes attach it,
   so nothing else that reads a proposal sees it. `RunwayNote.jsx` shows it inside each proposal box, and asks for a
   reading when there is none.
3. **Phase 3: at the check-in.** The optional line on the check-in form and the sentence in its reminder email (§6.1).
   **Built 2026-12-23**: a goal whose unit is a three-letter currency code (Financial Freedom: USD) shows an optional
   "runway" line on its check-in form; `POST /apps/goals/{id}/check-ins` takes `liquid_balance` and `monthly_burn`
   (both or neither, checked before the check-in is written) and records the reading as of the check-in's date. The
   reminder email adds one sentence when there is no reading or the latest is older than the check-in period (7 days
   weekly, 31 monthly), worded as optional; a failure computing it never stops the reminder.
4. **Then, by decision:** the planner context (decision 5) and the MCP read (decision 6).
   **Built 2026-12-23**: decision 5. `masterplan.planning_context` (read only by the agent's planner) carries
   `runway` from `capacity.for_planner`: per scope, months, `as_of`, age and the stale flag, never amounts. The plan
   block prints one line, *"Runway (how long the user's money lasts with no new income; feasibility, never
   progress): 7.0 months, as of 2026-12-01."*, or nothing when no reading exists (the planner is not told to ask).
   Decision 6 needed no code: MCP `work_context` does not read the planning context, and nothing else exposes runway.
5. **Not planned:** non-freelance income into Worth (`SOAK_AUDIT` §8). Runway answers what that gap was mostly about;
   it reopens only if the owner asks.

August's posture flag `AINDY_CAPACITY_ADVISORY` is dropped: it guarded a posture annotation that might steer. Phase 2
only adds evidence to proposals the person already confirms or dismisses.

---

## 8. What this does not do

- Does not enter Worth, `master_score`, any KPI, goal attainment or goal ranking.
- Does not model spending behaviour, categorise transactions, or forecast cash flow.
- Does not touch bank accounts, ever, in any phase described here.
- Does not change the Financial Freedom check-in's meaning or sum (§5.2).
- Does not re-posture, retarget or advance anything: it adds evidence to proposals the person decides on.
- Does not resolve whether non-freelance income belongs in Worth.

---

## 9. Decisions — **all six taken by the owner, 2026-12-23, as recommended**

1. **Separate from the check-in, or derived from it?** *Recommended: separate table* (§5.2), asked for at the check-in.
2. **Whose money?** Personal and business runway are different instruments. *Recommended: one reading with a `scope`
   field, defaulting to `combined`*, so a split later is a second row, not a migration. If the owner already keeps the
   company's money apart, choose `business` and `personal` from the start.
3. **Where runway shows up first:** pace and phase-advance evidence (§4), as recommended, or only on the plan surface
   until there are a few readings? *Recommended: both in order*, phase 1 then phase 2. The owner's phases have not
   started, so the first phase-advance proposal is where it matters.
4. **Ask at the check-in** (§6.1)? *Recommended: yes, optional*, as the only reminder.
5. **Does the planner see runway?** The agent plans with the plan block. *Recommended: yes, as one line ("runway 7
   months, as of 12-01")*, never the balance or burn. Planning on the user's behalf is where affordability changes a
   plan.
6. **Do claude.ai and ChatGPT see it through MCP `work_context`?** *Recommended: no.* Financial state leaves the stack
   only when the owner asks for it.

---

## 10. The August open questions, answered or still open

- **Burn for irregular income:** answered by defining burn as **outgoings only** (§5.3). Outgoings are steadier than
  income, and runway is then "months this balance lasts with no new income", the conservative reading. Income is not
  asked for.
- **Does a stale runway degrade?** Answered: **flagged, never decayed** (§5.4). Decaying would invent data.
- **Whose money?** Decision 2.
- **Currency:** single currency per user, stated in the UI; conversion stays out.
- **User-set reminder cadence / payday:** answered by the check-in's monthly cadence (§6). A payday date only if the
  owner asks.
- **Still open:** whether *Sustainable funding models in place* (a declared goal) should ever read from runway. Not in
  this scope: a goal measured by runway would put capacity on a ranked path (§5.5).
