---
title: "App HTTP REST API Reference"
last_verified: "2026-12-20"
api_version: "1.0"
status: current
owner: "apps-team"
---
# API Reference

> **Related:** [`API_CONTRACTS.md`](./API_CONTRACTS.md) is the
> repo's router-file → URL inventory and mount/ownership map (runtime + app routes),
> validated by `scripts/check_api_contracts.py`. This reference documents the
> app-owned endpoint request/response shapes, and its `/apps/*` coverage is guarded
> by `scripts/check_api_reference.py`.

## HTTP API Reference

### ARM — Autonomous Reasoning

#### POST /apps/arm/analyze
Analyze Code

**Body:** complexity: number | null, context: string | null, file_path: string (required), urgency: number | null

**Response 200:** unspecified

#### GET /apps/arm/config
Get Config

**Response 200:** unspecified

#### PUT /apps/arm/config
Update Config

**Body:** updates: map[unspecified] (required)

**Response 200:** unspecified

#### GET /apps/arm/config/suggest
Get Config Suggestions

**Parameters:** window (query): integer

**Response 200:** unspecified

#### POST /apps/arm/config/auto-tune
Auto Tune Config — apply (or, by default, preview) the low-risk config changes ARM's
suggestion engine already computed, behind a safety gate (whitelist, bounds,
min-sessions, cooldown, max-per-run). Dry run unless `apply=true`; every applied run
is auditable and revertible.

**Parameters:** apply (query): boolean (default false), window (query): integer

**Response 200:** unspecified

#### POST /apps/arm/config/auto-tune/revert
Revert Auto Tune — restore the config snapshot captured before a specific auto-tune run.

**Body:** log_id: string (required)

**Response 200:** unspecified

#### GET /apps/arm/config/auto-tune/history
Auto Tune History — list this user's auto-tune runs (applied changes, snapshots, revert state).

**Parameters:** limit (query): integer

**Response 200:** unspecified

#### POST /apps/arm/generate
Generate Code

**Body:** analysis_id: string | null, complexity: number | null, generation_type: string | null, language: string | null, original_code: string | null, prompt: string (required), urgency: number | null

**Response 200:** unspecified

#### GET /apps/arm/logs
Get Arm Logs

**Parameters:** limit (query): integer

**Response 200:** unspecified

#### GET /apps/arm/metrics
Get Arm Metrics

**Parameters:** window (query): integer

**Response 200:** unspecified

### Agent

#### GET /apps/agent/next-action/outcomes
Get Next Action Outcomes — recent Next-Action dispatch outcomes (FR-3): what the runtime
did with each chosen `trigger_execution` (disposition, follow-up run, reason), the
CHOSEN→DISPATCHED chain, and a per-disposition summary. Read-only observability for
soaking autonomous acting (`AINDY_NEXT_ACTION_ACTING`) before flipping it on.

**Parameters:** trace_id (query): string | null, limit (query): integer

**Response 200:** unspecified

#### POST /apps/agent/run
Create Agent Run

**Body:** goal: string (required)

**Response 200:** unspecified

#### GET /apps/agent/runs
List Agent Runs

**Parameters:** status (query): string | null, limit (query): integer

**Response 200:** unspecified

#### GET /apps/agent/runs/{run_id}
Get Agent Run

**Parameters:** run_id (path): string

**Response 200:** unspecified

#### POST /apps/agent/runs/{run_id}/approve
Approve Agent Run

**Parameters:** run_id (path): string

**Response 200:** unspecified

#### GET /apps/agent/runs/{run_id}/events
Get Run Events

**Parameters:** run_id (path): string

**Response 200:** unspecified

#### POST /apps/agent/runs/{run_id}/recover
Recover Agent Run

**Parameters:** run_id (path): string, force (query): boolean

**Response 200:** unspecified

#### POST /apps/agent/runs/{run_id}/reject
Reject Agent Run

**Parameters:** run_id (path): string

**Response 200:** unspecified

#### POST /apps/agent/runs/{run_id}/replay
Replay Agent Run

**Parameters:** run_id (path): string

**Response 200:** unspecified

#### POST /apps/agent/runs/{run_id}/resume
Resume Agent Run

**Parameters:** run_id (path): string

**Response 200:** unspecified

#### GET /apps/agent/runs/{run_id}/steps
Get Run Steps

**Parameters:** run_id (path): string

**Response 200:** unspecified

#### GET /apps/agent/suggestions
Get Tool Suggestions

**Response 200:** unspecified

#### GET /apps/agent/tools
List Tools

**Response 200:** unspecified

#### GET /apps/agent/trust
Get Trust Settings

**Response 200:** unspecified

#### PUT /apps/agent/trust
Update Trust Settings

**Body:** allowed_auto_grant_tools: array[string] | null, auto_execute_low: boolean | null, auto_execute_medium: boolean | null

**Response 200:** unspecified

### Authorship

#### POST /apps/authorship/reclaim
Reclaim Authorship Endpoint

**Parameters:** content (query): string, author (query): string, motto (query): string

**Response 200:** unspecified

### Automation

#### GET /apps/automation/logs
Get Automation Logs

**Parameters:** status (query): string | null, source (query): string | null, limit (query): integer

**Response 200:** unspecified

#### GET /apps/automation/logs/{log_id}
Get Automation Log

**Parameters:** log_id (path): string

**Response 200:** unspecified

#### POST /apps/automation/logs/{log_id}/replay
Replay Automation Log

**Parameters:** log_id (path): string

**Response 200:** unspecified

#### GET /apps/automation/scheduler/status
Get Scheduler Status

**Access:** operator only: an admin session or a `platform.admin` key. Anyone else gets 403 (2026-11-08).

**Response 200:** unspecified

#### POST /apps/automation/tasks/{task_id}/trigger
Trigger Task Automation

**Parameters:** task_id (path): integer

**Body:** automation_config: map[unspecified] | null, automation_type: string | null

**Response 200:** unspecified

### Autonomy

#### GET /apps/autonomy/decisions
Get Recent Autonomy Decisions

**Parameters:** limit (query): integer

**Response 200:** unspecified


### Capacity

#### GET /apps/capacity
Capacity Overview Route

CAPACITY_AND_RUNWAY_SPEC phase 1. The caller's latest reading per scope (`combined`, `personal`, `business`) with
`runway_months` (balance over monthly outgoings; null when outgoings are 0), `staleness_days`, `stale` (older than
`stale_after_days`, 31) and `trend` (the last three runways, oldest first); `recent` (six readings, newest first) and
`count`. No reading gives an empty `current`, never a runway of 0. Runway is derived on read, never stored, and never
part of a score.

**Response 200:** `{current, recent, count, stale_after_days}`

#### POST /apps/capacity
Capacity Record Route

**Body:** liquid_balance: number (available to spend, 0 or more), monthly_burn: number (outgoings per month, 0 or more,
never net of income), currency: string | null (three letters; USD when null), scope: string | null (combined |
personal | business; combined when null), as_of: date | null (today when null; never in the future), note: string |
null (500 at most)

Appends a reading; an earlier one is never edited. 422 for a refused value.

**Response 200:** the overview, as `GET /apps/capacity`

#### DELETE /apps/capacity/{reading_id}
Capacity Delete Route

**Parameters:** reading_id (path): string

Deletes one of the caller's readings. 404 for a reading that is not the caller's.

**Response 200:** the overview, as `GET /apps/capacity`

### Compute

#### POST /apps/compute/ai_productivity_boost
Process Ai Productivity Boost

**Body:** tasks_with_ai: number (required), tasks_without_ai: number (required), time_saved: number (required)

**Response 200:** unspecified

#### POST /apps/compute/attention_value
Process Attention Value

**Body:** content_output: number (required), platform_presence: number (required), time: number (required)

**Response 200:** unspecified

#### POST /apps/compute/batch_calculations
Process Batch Calculations

**Body:** ai_efficiencies: array[object], ai_productivity_boost: array[object], attention_values: array[object], business_growths: array[object], decision_efficiency: array[object], efficiencies: array[object], engagement_rates: array[object], engagements: array[object], execution_speeds: array[object], impacts: array[object], lost_potential: array[object], monetization_efficiencies: array[object], revenue_scalings: array[object], tasks: array[object]

**Response 200:** unspecified

#### POST /apps/compute/business_growth
Process Business Growth

**Body:** expenses: number (required), revenue: number (required), scaling_friction: number (required)

**Response 200:** unspecified

#### POST /apps/compute/calculate_ai_efficiency
Process Ai Efficiency

**Body:** ai_contributions: integer (required), human_contributions: integer (required), total_tasks: integer (required)

**Response 200:** unspecified

#### POST /apps/compute/calculate_effort
Process Effort

**Body:** ai_utilization: integer (required), skill_level: integer (required), task_complexity: integer (required), task_difficulty: integer (required), task_name: string (required), time_spent: number (required)

**Response 200:** unspecified

#### POST /apps/compute/calculate_engagement
Process Engagement

**Body:** clicks: integer (required), comments: integer (required), likes: integer (required), shares: integer (required), time_on_page: number (required), total_views: integer (required)

**Response 200:** unspecified

#### POST /apps/compute/calculate_impact_score
Process Impact Score

**Body:** conversion: integer (required), engagement: integer (required), reach: integer (required)

**Response 200:** unspecified

#### POST /apps/compute/calculate_productivity
Process Productivity

**Body:** ai_utilization: integer (required), skill_level: integer (required), task_complexity: integer (required), task_difficulty: integer (required), task_name: string (required), time_spent: number (required)

**Response 200:** unspecified

#### POST /apps/compute/calculate_twr
Process Task

**Body:** ai_utilization: integer (required), skill_level: integer (required), task_complexity: integer (required), task_difficulty: integer (required), task_name: string (required), time_spent: number (required)

**Response 200:** unspecified

#### POST /apps/compute/calculate_virality
Process Virality

**Body:** conversion_rate: number (required), engagement_rate: number (required), share_rate: number (required), time_factor: number (required)

**Response 200:** unspecified

#### POST /apps/compute/create_masterplan
Create Masterplan

**Body:** books_required: integer (required), duration_years: integer (required), name: string | null, platform_required: boolean (required), playbooks_required: integer (required), revenue_target: number (required), start_date: string (required), studio_required: boolean (required), wcu_target: number (required)

**Response 200:** unspecified

#### POST /apps/compute/decision_efficiency
Process Decision Efficiency

**Body:** automated_decisions: number (required), manual_decisions: number (required), processing_time: number (required)

**Response 200:** unspecified

#### POST /apps/compute/engagement_rate
Process Engagement Rate

**Body:** total_interactions: number (required), total_views: number (required)

**Response 200:** unspecified

#### POST /apps/compute/execution_speed
Process Execution Speed

**Body:** ai_automations: number (required), decision_lag: number (required), systemized_workflows: number (required)

**Response 200:** unspecified

#### POST /apps/compute/income_efficiency
Process Income Efficiency

**Body:** ai_utilization: number (required), capital: number (required), focused_effort: number (required), time: number (required)

**Response 200:** unspecified

#### POST /apps/compute/lost_potential
Process Lost Potential

**Body:** gains_from_action: number (required), missed_opportunities: number (required), time_delayed: number (required)

**Response 200:** unspecified

#### GET /apps/compute/masterplans
Get Masterplans

**Response 200:** unspecified

#### POST /apps/compute/monetization_efficiency
Process Monetization Efficiency

**Body:** audience_size: number (required), total_revenue: number (required)

**Response 200:** unspecified

#### GET /apps/compute/results
Get Results

**Response 200:** unspecified

#### POST /apps/compute/revenue_scaling
Process Revenue Scaling

**Body:** ai_leverage: number (required), audience_engagement: number (required), content_distribution: number (required), time: number (required)

**Response 200:** unspecified

### Coordination

#### GET /apps/coordination/agents
Get Agents

**Access:** operator only: an admin session or a `platform.admin` key. Anyone else gets 403 (runtime 2.31.3, DEC-114).

**Response 200:** unspecified

#### POST /apps/coordination/agents/register
Register Agent

**Access:** operator only: an admin session or a `platform.admin` key. Anyone else gets 403 (runtime 2.31.3, DEC-114).

**Body:** agent_id: string (required), capabilities: array[string], current_state: map[unspecified], health_status: string, load: number

**Response 200:** unspecified

#### GET /apps/coordination/agents/status
Get Agents Status

**Access:** operator only: an admin session or a `platform.admin` key. Anyone else gets 403 (runtime 2.31.3, DEC-114).

**Response 200:** unspecified

#### DELETE /apps/coordination/agents/{agent_id}
Deregister Agent

**Access:** operator only: an admin session or a `platform.admin` key. Anyone else gets 403 (runtime 2.31.3, DEC-114).

**Parameters:** agent_id (path): string

**Response 200:** unspecified

#### POST /apps/coordination/agents/{agent_id}/heartbeat
Heartbeat Agent

**Access:** operator only: an admin session or a `platform.admin` key. Anyone else gets 403 (runtime 2.31.3, DEC-114).

**Parameters:** agent_id (path): string

**Body:** object | null

**Response 200:** unspecified

#### POST /apps/coordination/conflict/memory
Detect Memory Conflict Route

**Body:** agent_id: string | null, memory_path: string (required)

**Response 200:** unspecified

#### POST /apps/coordination/conflict/run
Detect Run Conflict Route

**Body:** agent_id: string | null, objective: string (required)

**Response 200:** unspecified

#### GET /apps/coordination/graph
Get Coordination Graph

**Access:** any signed-in user. A non-operator sees only the agents in their own events (runtime 2.31.3, DEC-114).

**Response 200:** unspecified

#### GET /apps/coordination/memory/shared
Get Shared Memory

**Parameters:** limit (query): integer, tags (query): string | null

**Response 200:** unspecified

#### GET /apps/coordination/messages/inbox
Get Coordination Inbox

**Parameters:** agent_id (query): string, message_type (query): string | null, include_acknowledged (query): boolean, limit (query): integer

**Response 200:** unspecified

#### POST /apps/coordination/messages/{message_id}/acknowledge
Acknowledge Coordination Message

**Parameters:** message_id (path): string

**Body:** agent_id: string (required)

**Response 200:** unspecified

#### GET /apps/coordination/runs
Get Coordination Runs

**Response 200:** unspecified

#### GET /apps/coordination/runs/{parent_run_id}/children
Get Coordination Run Children

**Parameters:** parent_run_id (path): string

**Response 200:** unspecified

### Dashboard Overview

#### GET /apps/dashboard/overview
Get System Overview

**Response 200:** map[unspecified]

### Flow Engine

#### GET /platform/flows/registry
Get Flow Registry

**Response 200:** unspecified

#### GET /platform/flows/runs
List Flow Runs

**Parameters:** status (query): string | null, workflow_type (query): string | null, limit (query): integer

**Response 200:** unspecified

#### GET /platform/flows/runs/{run_id}
Get Flow Run

**Parameters:** run_id (path): string

**Response 200:** unspecified

#### GET /platform/flows/runs/{run_id}/history
Get Flow Run History

**Parameters:** run_id (path): string

**Response 200:** unspecified

#### POST /platform/flows/runs/{run_id}/resume
Resume Flow Run

**Parameters:** run_id (path): string

**Body:** event_type: string (required), payload: map[unspecified]

**Response 200:** unspecified

### Freelance

#### GET /apps/freelance/clients
List Clients

**Response 200:** unspecified

#### GET /apps/freelance/clients/{client_id}
Get Client Lineage

**Parameters:** client_id (path): integer

**Response 200:** unspecified

#### POST /apps/freelance/clients/onboard
Onboard Client — Phase 3 client-workflow flow. Convert a qualified lead into a client
+ order, then dispatch delivery generation when requested — one multi-step, observable
flow (`freelance_client_onboarding`). Requires an `Idempotency-Key` header.

**Body:** auto_generate_delivery: boolean, client_email: string (required), client_name: string | null, delivery_config: map[unspecified] | null, delivery_type: string | null, lead_id: integer (required), price: number | null, project_details: string | null, service_type: string (required)

**Response 201:** unspecified

#### POST /apps/freelance/deliver/{order_id}
Deliver Order

**Parameters:** order_id (path): integer, ai_output (query): string | null

**Response 200:** unspecified

#### PUT /apps/freelance/delivery/{order_id}
Update Delivery Configuration

**Parameters:** order_id (path): integer

**Body:** delivery_config: map[unspecified] | null, delivery_type: string | null

**Response 200:** unspecified

#### GET /apps/freelance/feedback
Get All Feedback

**Response 200:** unspecified

#### POST /apps/freelance/feedback
Collect Feedback

**Body:** feedback_text: string | null (required), order_id: integer (required), rating: integer | null (required)

**Response 200:** unspecified

#### POST /apps/freelance/generate/{order_id}
Generate Delivery

**Parameters:** order_id (path): integer

**Response 200:** unspecified

#### GET /apps/freelance/intake/actioned-leads
List Actioned Leads — leads the Search Execution Layer has drafted outreach for,
ready to convert into a client + order.

**Parameters:** limit (query): integer

**Response 200:** unspecified

#### POST /apps/freelance/intake/from-action
Intake From Action — convert a Search-actioned lead (LeadAction) into a client +
order. Requires an `Idempotency-Key` header. Completes the lead -> outreach -> client
-> priced-order chain; the order price defaults from the service-price catalog when
none is supplied.

**Body:** action_id: integer (required), client_email: string (required), service_type: string (required), client_name: string | null, price: number | null, project_details: string | null, delivery_type: string | null, delivery_config: map[unspecified] | null, auto_generate_delivery: boolean

**Response 201:** unspecified

#### POST /apps/freelance/intake/from-lead
Intake From Lead

**Body:** auto_generate_delivery: boolean, client_email: string (required), client_name: string | null, delivery_config: map[unspecified] | null, delivery_type: string | null, lead_id: integer (required), price: number | null, project_details: string | null, service_type: string (required)

**Response 201:** unspecified

#### GET /apps/freelance/metrics/latest
Get Latest Metrics

**Response 200:** unspecified

#### POST /apps/freelance/metrics/update
Update Metrics

**Response 200:** unspecified

#### POST /apps/freelance/order
Create Freelance Order

**Body:** auto_generate_delivery: boolean, automation_config: map[unspecified] | null, automation_type: string | null, client_email: string (required), client_name: string (required), delivery_config: map[unspecified] | null, delivery_type: string | null, masterplan_id: integer | null, price: number | null, project_details: string | null, service_type: string (required), task_id: integer | null

**Response 201:** unspecified

#### GET /apps/freelance/orders
Get All Orders

**Response 200:** unspecified

#### POST /apps/freelance/orders/{order_id}/fulfill
Fulfill Order — Phase 3 client-workflow flow. Attach the deliverable to an order, then
refresh revenue metrics so they reflect the delivery — one multi-step flow
(`freelance_order_fulfillment`).

**Parameters:** order_id (path): integer

**Body:** ai_output: string | null, generated_by_ai: boolean

**Response 200:** unspecified

#### GET /apps/freelance/pricing
Get Pricing Catalog — the studio's current default price per service type (the apply
target of the Revenue Intelligence Loop).

**Response 200:** unspecified

#### POST /apps/freelance/pricing/optimize
Optimize Pricing — recommend (and optionally apply) gated, revertible service-price
adjustments from realized outcomes (paid revenue, acceptance, refund rate, ratings).
Dry run unless `apply=true`. Applying writes an internal default price for future
quotes; it never changes an existing order or charges a customer.

**Parameters:** apply (query): boolean (default false)

**Response 200:** unspecified

#### GET /apps/freelance/pricing/recommendations
List Pricing Recommendations — this user's recommendation runs (decisions, status,
revert state).

**Parameters:** limit (query): integer

**Response 200:** unspecified

#### POST /apps/freelance/pricing/revert
Revert Pricing — restore the default price in effect before an applied recommendation.

**Body:** recommendation_id: integer (required)

**Response 200:** unspecified

#### POST /apps/freelance/refund/{order_id}
Refund Order

**Parameters:** order_id (path): integer

**Body:** object | null

**Response 200:** unspecified

#### POST /apps/freelance/subscription/{order_id}/cancel
Cancel Subscription

**Parameters:** order_id (path): integer

**Body:** object | null

**Response 200:** unspecified

### Genesis

#### POST /apps/genesis/audit
Audit Genesis Draft

**Body:** session_id: integer (required)

**Response 200:** unspecified

#### GET /apps/genesis/draft/{session_id}
Get Genesis Draft

**Parameters:** session_id (path): integer

**Response 200:** unspecified

#### POST /apps/genesis/import
Import An Existing Plan — seeds a Genesis session from a plan the user already wrote, in
whatever form it is in. The plan becomes the opening exchange of the conversation so it
can be discussed and refined before being synthesized and locked; it does not create a
MasterPlan directly. Reuses the active session when one exists.

**Body:** content: string (required)

**Response 200:** unspecified

#### POST /apps/genesis/lock
Lock Masterplan Draft. For a session that revises a plan (`MASTERPLAN_REFINE_VS_REVISE_SPEC` §7.3) the lock carries forward what the new version keeps and makes it the active plan; its body takes `revise`: {objectives: {old_objective_id: new objective name | null}, strategies: {strategy_id: new objective name | "displace"}, reason?}. A live strategy under a dropped objective that has no answer refuses the lock with 409 `revise_needs_decisions` (the preview, with `unanswered`), and nothing is locked. The response adds `version` and `revise` (what was kept, retired, carried and moved, or `{error: "carry_failed"}`).

**Body:** map[unspecified]

**Response 200:** unspecified

#### POST /apps/genesis/message
Send Genesis Message

**Body:** map[unspecified]

**Response 200:** unspecified

#### GET /apps/genesis/revise/{session_id}
Revise Preview — for a Genesis session that revises a plan, what locking its draft would carry forward: the plan's objectives (each with `kept_as`, the draft objective of the same name, and its goal and work link counts), the draft's objectives (`new_objectives`) and the plan's live strategies (`MASTERPLAN_REFINE_VS_REVISE_SPEC` §7.3). 404 `not_a_revise` for a session that revises nothing, or another user's.

**Parameters:** session_id (path): integer

**Response 200:** revises_plan_id, revises_version, new_objectives: [string], objectives: [{id, name, kept_as, goal_links, work_links}], strategies: [{id, name, status, objective_id}]

#### POST /apps/genesis/session
Create Genesis Session

**Response 200:** unspecified

#### GET /apps/genesis/session/{session_id}
Get Genesis Session

**Parameters:** session_id (path): integer

**Response 200:** unspecified

#### POST /apps/genesis/synthesize
Synthesize Genesis Draft

**Body:** map[unspecified]

**Response 200:** unspecified

#### POST /apps/genesis/{plan_id}/activate
Activate Masterplan

**Parameters:** plan_id (path): integer

**Response 200:** unspecified

### Goals

#### GET /apps/goals
List Goals

**Response 200:** unspecified

#### POST /apps/goals
Create Goal Route

**Body:** description: string | null, goal_type: string, name: string (required), objective_ids: [string], priority: number, status: string, success_metric: map[unspecified], target_date: string | null, target_value: number | null, unit: string | null

A goal the caller states (`source=stated`): measured by the objectives it links to, else `declared`. An optional target
(`target_value` above 0, `unit` up to 32 characters, `target_date` as `YYYY-MM-DD`) is **shown only**: it never makes the
goal measured. 422 for a unit or date without a number.

**Response 201:** unspecified

#### GET /apps/goals/state
List Goal State

**Response 200:** unspecified

#### GET /apps/goals/overview
Goals Overview Route

`GOALS_LAYER_SPEC` §5 (phase B). The caller's active plan is proposed as goals the first time this is read: its anchor
(`measure=anchor`) and each success criterion, linked to the objectives whose names it shares a word with
(`measure=objectives`), else `measure=declared`. A proposal has status `proposed` and acts on nothing until confirmed. Each
goal carries `progress` (null when declared or unmeasured, never 0), `measured`, `source` and its `objectives`.

**Response 200:** proposed: [goal], goals: [goal], objectives: [{id, name}]

#### POST /apps/goals/{goal_id}/confirm
Confirm Goal Route

**Body:** name: string | null, description: string | null, priority: number | null (0 to 1), objective_ids: [string] | null

Accept a proposed goal, with any edits; it becomes `active` and is measured from then on. Links are kept only to the
caller's own objectives; a non-anchor goal with no links is `declared`. 404 for a goal that is not the caller's, 422 for
one that is not `proposed`.

**Response 200:** goal

#### POST /apps/goals/{goal_id}/drop
Drop Goal Route

Drop a proposal or a goal (status `dropped`). A dropped proposal is never proposed again. 404 for a goal that is not the
caller's.

**Response 200:** goal

#### PATCH /apps/goals/{goal_id}
Update Goal Route

**Body:** name, description, priority, objective_ids (as confirm), check_in_cadence: `weekly` | `monthly` | `none` |
null, status: `completed` | `active` | null

Edit a goal. `status: completed` marks a **declared** goal done; a measured goal completes from its measure (422 if
asked). `active` reopens one. `check_in_cadence` (GOALS_LAYER_SPEC §11.2) is for an anchor goal only (422 otherwise):
the goal is then measured by its check-ins, and the person is emailed once per week or month while one is due; `none`
stops it and keeps what was recorded. 404 for a goal that is not the caller's.

**Response 200:** goal (with `check_in`: {cadence, total, count, last_on, due, recent: [{id, amount, recorded_on, note}]},
or null)

#### POST /apps/goals/{goal_id}/check-ins
Check In Goal Route

**Body:** amount: number (earned since the last check-in; negative for a loss), recorded_on: date | null (today when
null; never in the future), note: string | null (500 at most), liquid_balance: number | null, monthly_burn: number |
null (CAPACITY_AND_RUNWAY_SPEC §6.1: an optional runway reading recorded with the check-in, as of `recorded_on`, in the
goal's currency when its unit is one; both or neither, checked before anything is written; the response then carries
`runway_recorded: true`)

GOALS_LAYER_SPEC §11.2. Records an amount against an active anchor goal; the goal's value is the sum of its check-ins and
its progress that sum over its target (0 for a net loss). 422 for a goal not measured by a number, or not active; 404 for
a goal that is not the caller's.

**Response 200:** goal

### Health

#### GET /health
Check Health

**Response 200:** unspecified

#### GET /health/
Check Health (Legacy Alias)

**Response 200:** unspecified

#### GET /health/deep
Check Deep Health

**Response 200:** unspecified

#### GET /health/detail
Check Detailed Health

**Response 200:** unspecified

#### GET /health/details
Check Detailed Health (Legacy Alias)

**Response 200:** unspecified

#### GET /ready
Check Readiness

**Response 200:** map[unspecified]

### Health Dashboard

#### GET /apps/dashboard/health
Get Health Logs

**Access:** operator only: an admin session or a `platform.admin` key. Anyone else gets 403 (2026-11-08).

**Parameters:** limit (query): integer, 1 to 500

**Response 200:** unspecified

### Identity Layer

#### GET /apps/identity/
Get Identity

**Response 200:** unspecified

#### PUT /apps/identity/
Update Identity

**Body:** avoided_tools: array[string] | null, communication_notes: string | null, decision_notes: string | null, detail_preference: string | null, learning_notes: string | null, learning_style: string | null, preferred_languages: array[string] | null, preferred_tools: array[string] | null, risk_tolerance: string | null, speed_vs_quality: string | null, tone: string | null

**Response 200:** unspecified

#### GET /apps/identity/boot
Boot Identity

**Response 200:** unspecified

#### GET /apps/identity/context
Get Identity Context

**Response 200:** unspecified

#### GET /apps/identity/evolution
Get Identity Evolution

**Response 200:** unspecified

#### GET /apps/identity/inference
Get Identity Inference — inspect the evidence behind each inferred identity dimension:
the currently committed value, what the accumulated evidence points to, and its
confidence, support, and full distribution (the probabilistic inference, made
transparent).

**Response 200:** unspecified

### Infinity Score

#### GET /apps/scores/feedback
Get Score Feedback

**Parameters:** limit (query): integer

**Response 200:** unspecified

#### POST /apps/scores/feedback
Record Score Feedback

**Body:** feedback_text: string | null, feedback_value: integer (required), loop_adjustment_id: string | null, source_id: string | null, source_type: enum(arm, agent, manual) (required)

**Response 200:** unspecified

#### GET /apps/scores/me
Get My Score

**Response 200:** unspecified

#### GET /apps/scores/me/history
Get Score History

**Parameters:** limit (query): integer

**Response 200:** unspecified

#### POST /apps/scores/me/recalculate
Recalculate My Score

**Response 200:** unspecified

### Lead Generation

#### GET /apps/leadgen/
List All Leads

**Response 200:** unspecified

#### POST /apps/leadgen/
Generate B2B Leads

**Parameters:** query (query): string

**Response 200:** unspecified

#### GET /apps/leadgen/search
Preview Lead Search

**Parameters:** query (query): string

**Response 200:** unspecified

#### POST /apps/leadgen/segment-search
Find buyers inside a confirmed market segment (`MARKET_MODEL_SPEC.md` §5) — `{segment, where?}`; `segment` is a confirmed segment's id or name, `where` is `hiring` (job boards, default) · `channels` (the segment's confirmed channel entries) · `web`. Results are from the last month. For each, the model reports facts (organisation type, fit to the segment's buyer, evidence of the problem) and the code decides: only an end user that fits is a buyer, saved as a lead tagged with the segment; a vendor is proposed as an alternative, an agency as an intermediary, a publisher as a voice; anything else is dropped. The segment's saved leads this search did not return are judged again (up to 20, none with outreach begun), and one that no longer qualifies leaves the leads. One web search, and one model call per result and per re-judged lead

**Response 200:** rejudged, segment, segment_status, where, query, leads: [{id, company, url, context, overall_score, reasoning}], count, proposed: [{kind, name}], dropped, dropped_detail: [{name, kind, org_type, reason}], retired, failed; 422 when the segment is not confirmed, or has no channels for `where=channels`

#### PATCH /apps/leadgen/leads/{lead_id}/contact
Set Lead Contact — enter (or clear) the recipient address for one of your leads by hand.
Discovery never sets it; the `email` channel sends only to leads that have one.

**Parameters:** lead_id (path): integer

**Body:** contact_email: string | null (null or "" clears)

**Response 200:** `{id, company, url, contact_email}` · 404 lead not yours · 422 not an email address

#### POST /apps/leadgen/execute
Execute Lead Actions — the Search Execution Layer. Act on scored leads by drafting
outreach for those that clear a safety gate (score threshold, data quality, dedup vs
already-actioned, max-per-run). Dry run unless `apply=true`; every action is tracked.
`channel=email` with `AINDY_SEARCH_OUTREACH_SEND` on delivers through the runtime's email
channel (registered `email` connector, else SMTP) to leads with a `contact_email`; a lead
without one is left `queued`. Action status: drafted | queued | sent | failed | reverted.
A `sent` action cannot be reverted.

**Parameters:** apply (query): boolean (default false), channel (query): string (draft | email | handoff; default draft)

**Response 200:** unspecified

#### POST /apps/leadgen/execute/revert
Revert Lead Action — mark an action reverted so its lead is eligible for action again.

**Body:** action_id: integer (required)

**Response 200:** unspecified

#### GET /apps/leadgen/actions
List Lead Actions — this user's lead actions (drafts, decisions, status, revert state).

**Parameters:** limit (query): integer

**Response 200:** unspecified

### MasterPlans

#### GET /apps/masterplans/
List Masterplans

**Response 200:** unspecified

#### POST /apps/masterplans/lock
Lock From Genesis

**Body:** map[unspecified]

**Response 200:** unspecified

#### GET /apps/masterplans/{plan_id}
Get Masterplan

**Parameters:** plan_id (path): integer

**Response 200:** unspecified

#### POST /apps/masterplans/{plan_id}/activate
Activate Masterplan

**Parameters:** plan_id (path): integer

**Response 200:** unspecified

#### POST /apps/masterplans/{plan_id}/activate-cascade
Activate Cascade

**Parameters:** plan_id (path): integer

**Response 200:** unspecified

#### PUT /apps/masterplans/{plan_id}/anchor
Set Masterplan Anchor

**Parameters:** plan_id (path): integer

**Body:** anchor_date: string | null, goal_description: string | null, goal_unit: string | null, goal_value: number | null

**Response 200:** unspecified

#### POST /apps/masterplans/{plan_id}/lock
Lock Plan

**Parameters:** plan_id (path): integer

**Response 200:** unspecified

#### GET /apps/masterplans/{plan_id}/phase-advance
Get Phase Advance Proposal — what the system proposes about the plan's current phase; writes nothing (`STRATEGY_LAYER_SPEC` §6 Q8)

**Parameters:** plan_id (path): integer

**Response 200:** proposed: boolean, reason: string | null, phase, next_phase, evidence, runway

`runway` (CAPACITY_AND_RUNWAY_SPEC §4, evidence only): {readings: [{scope, runway_months, as_of, staleness_days, stale, runs_out_on, short}], until (the end of the phase confirming would open, or of the current phase), needs_months (that phase's months), short, stale}; months and dates, never amounts; `readings` is empty when the caller has declared none.

#### POST /apps/masterplans/{plan_id}/phase-advance/confirm
Confirm Phase Advance — the human's half: closes the proposed phase, opens the next, carries open work forward and returns the review

**Parameters:** plan_id (path): integer

**Body:** phase_id: string, reason: string | null

**Response 200:** completed, activated, plan_phase: integer, review; 409 when the phase is not current or nothing proposes closing it

#### POST /apps/masterplans/{plan_id}/phase-advance/dismiss
Dismiss Phase Advance — the human's other half, "not done"; the proposal returns when the phase's attached tasks change

**Parameters:** plan_id (path): integer

**Body:** phase_id: string, reason: string | null (accepted, not recorded: a dismissal changes nothing)

**Response 200:** phase, dismissed: {at, task_count}, returns_when; 409 when nothing is proposed

#### GET /apps/masterplans/{plan_id}/pace
Pace Proposal — the plan's ETA drift (`days_ahead_behind`, from the daily ETA job) read against
its posture's tolerance (Aggressive 5 % / Accelerated 10 % / Stable 20 % / Reduced 35 % of the
remaining horizon, floored at 7 / 14 / 30 / 45 days). Proposes only on a confident projection
that drifts past the tolerance. Reads only.

**Parameters:** plan_id (path): integer

**Response 200:** proposed: boolean, reason, direction: behind | ahead | null, evidence: {posture, tolerance_days, days_ahead_behind, eta_confidence, target_date, projected_completion_date, implied_posture, …}, options: [{decision, kind, label, consequence}], dismissed, runway

`runway` (CAPACITY_AND_RUNWAY_SPEC §4, evidence only): {readings: [{scope, runway_months, as_of, staleness_days, stale, runs_out_on, short}], until (the projected completion a retarget would move to), needs_months (null), short, stale}; months and dates, never amounts; `readings` is empty when the caller has declared none.

#### POST /apps/masterplans/{plan_id}/pace/confirm
Confirm Pace — `retarget` moves target_date to the projected completion (a refine), clears any
dismissal, and recomputes the ETA at once.

**Parameters:** plan_id (path): integer

**Body:** decision: string ("retarget"), reason: string | null

**Response 200:** decision, kind, target_date_from, target_date_to, eta, proposal; 409 when nothing is proposed or the decision is unknown

#### POST /apps/masterplans/{plan_id}/pace/dismiss
Dismiss Pace — "noted"; records the drift it was measured against and returns when drift moves by more than the tolerance

**Parameters:** plan_id (path): integer

**Response 200:** dismissed: {at, days_ahead_behind}, returns_when; 409 when nothing is proposed

#### GET /apps/masterplans/{plan_id}/strategy-conclusions
Strategy conclusion proposals — which active strategies have finished every attached task and are asking for a verdict. Reads only. The third instance of the proposal shape (`STRATEGY_LAYER_SPEC` §8 step 3b(v)): the rule is binary (every task `completed`, at least one), a strategy with no tasks is never proposed, and confirming is the EXISTING verdict — `POST …/strategies/{strategy_id}/conclude {outcome}` or `/abandon` — because a strategy is judged, never measured.

**Parameters:** plan_id (path): integer

**Response 200:** proposed: [{strategy, reason: "work_complete", evidence: {tasks_total, tasks_completed, hours_total, hours_completed, work_complete}, agent: {id, why, outcome} | null (the agent's open conclude on the same strategy, shown on this card: `MASTERPLAN_REFINE_VS_REVISE_SPEC` §7.11 decision 5)}], dismissed: [same shape + dismissed: {at, task_count}]

#### POST /apps/masterplans/{plan_id}/strategies/{strategy_id}/conclusion/dismiss
Dismiss Strategy Conclusion — "not done" (it was under-tasked); records the task count the proposal was built on and returns when the strategy's attached tasks change. The agent's open conclude on the same strategy is dismissed with it

**Parameters:** plan_id (path): integer, strategy_id (path): string

**Response 200:** strategy, dismissed: {at, task_count}, returns_when; 409 `conclusion_refused` when nothing is proposed, the strategy is not active, or it is not on this plan

#### POST /apps/masterplans/{plan_id}/phases/{phase_id}/reopen
Reopen Phase — reverse a confirmation; only the most recently closed phase can reopen, and tasks stay where they are

**Parameters:** plan_id (path): integer, phase_id (path): string

**Body (optional):** reason: string | null

**Response 200:** reopened, stepped_back, plan_phase: integer; 409 when the phase is not complete or not the most recently closed

#### GET /apps/masterplans/{plan_id}/projection
Get Masterplan Projection — recalculates and stores the plan's ETA

**Parameters:** plan_id (path): integer

**Response 200:** velocity, projected_completion_date, days_ahead_behind (against `anchor_date`), eta_confidence,
task counts, critical_depth, remaining_effort, critical_path_effort, work_velocity, `projection_basis` (phases |
duration | cascade | velocity | insufficient_data), `current_phase_end`, `later_phases`. On `phases`
(COGNITIVE_OPERATIONS_SPEC §4.1): the current phase ends at the later of its window and its open work at the
person's pace, never before today, and each later phase adds its declared months.

#### POST /apps/masterplans/{plan_id}/strategies
Create Strategy — how a phase gets done; weeks or months, finishes with a verdict (`STRATEGY_LAYER_SPEC` §5)

**Parameters:** plan_id (path): integer

**Body:** description: string | null, name: string, objective_id: string | null, origin: string | null, phase_id: string | null, reason: string | null

**Response 200:** the strategy; 409 when the phase is not on the plan

#### POST /apps/masterplans/{plan_id}/strategies/promote
Promote Task — a task that is really a strategy becomes one on its phase; the task row is deleted and its estimate kept in the description; a completed task is refused

**Parameters:** plan_id (path): integer

**Body:** objective_id: string | null, task_id: integer, reason: string | null

**Response 200:** strategy, task_deleted: boolean, task_id: integer

#### POST /apps/masterplans/{plan_id}/strategies/{strategy_id}/abandon
Abandon Strategy — tried it, it did not work: a RESULT; incomplete tasks are released, completed ones stay attached

**Parameters:** plan_id (path): integer, strategy_id (path): string

**Body:** note: string | null, outcome: string | null, reason: string | null (defaults to the note)

**Response 200:** the strategy, tasks_released: integer

#### POST /apps/masterplans/{plan_id}/strategies/{strategy_id}/conclude
Conclude Strategy — judge how it went: worked | did_not_work | inconclusive

**Parameters:** plan_id (path): integer, strategy_id (path): string

**Body:** note: string | null, outcome: string | null, reason: string | null (defaults to the note)

**Response 200:** the strategy; 409 without an outcome or for a displaced strategy

#### POST /apps/masterplans/{plan_id}/strategies/{strategy_id}/displace
Displace Strategy — never tried, something else was done instead: a CHOICE, no outcome ever

**Parameters:** plan_id (path): integer, strategy_id (path): string

**Body:** note: string | null, outcome: string | null, reason: string | null (defaults to the note)

**Response 200:** the strategy, tasks_released: integer

#### POST /apps/masterplans/{plan_id}/strategies/{strategy_id}/move
Move Strategy — reschedule to another phase; its tasks follow

**Parameters:** plan_id (path): integer, strategy_id (path): string

**Body:** phase_id: string | null, reason: string | null

**Response 200:** the strategy

#### POST /apps/masterplans/{plan_id}/strategies/{strategy_id}/objective
Set Strategy Objective — which objective the strategy serves (null un-houses); ownership, not scheduling, and what lets hours roll up to purpose (`STRATEGY_LAYER_SPEC` §5b)

**Parameters:** plan_id (path): integer, strategy_id (path): string

**Body:** objective_id: string | null, reason: string | null

**Response 200:** the strategy; 409 when the objective is not on the plan

#### POST /apps/masterplans/{plan_id}/strategies/{strategy_id}/start
Start Strategy — proposed → active

**Parameters:** plan_id (path): integer, strategy_id (path): string

**Body (optional):** reason: string | null

**Response 200:** the strategy; 409 for a finished strategy

#### POST /apps/masterplans/{plan_id}/strategies/{strategy_id}/tasks
Attach Tasks — existing tasks join the strategy and move to its phase

**Parameters:** plan_id (path): integer, strategy_id (path): string

**Body:** task_ids: array[integer], reason: string | null

**Response 200:** attached: integer, requested: integer

#### GET /apps/masterplans/{plan_id}/refinements
Plan Refinements — what changed in the plan in place, why and what prompted it, newest first (`MASTERPLAN_REFINE_VS_REVISE_SPEC` §7.2). Every route that changes a plan (strategy create, promote, start, conclude, abandon, displace, objective, move, tasks; phase-advance confirm; phase reopen; pace confirm) appends one, with the body's optional `reason`; a move that changes nothing, a refusal and a dismissal append none.

**Parameters:** plan_id (path): integer

**Response 200:** masterplan_id, refinements: [{id, kind: refine | revise, trigger: owner | phase_advance | pace | divergence | agent, reason, evidence, changes: [{kind, target_id, label, from, to}], created_at}] (at most 100); 404 for another user's plan

#### POST /apps/masterplans/{plan_id}/refine
Refine Plan — the review: several changes staged together and confirmed with one reason (required), recorded as one refinement (`MASTERPLAN_REFINE_VS_REVISE_SPEC` §7.2). Every change is checked against the plan before any applies; then they apply in order. A change that fails while applying stops the review there: what applied stays applied and is recorded, with `stopped_at` in the evidence. Only how the plan is pursued; objectives, vision and success change in a new version (Genesis).

**Parameters:** plan_id (path): integer

**Body:** reason: string (≤1000, required), changes: array (1–50) of {op, …}, trigger: string | null (owner | phase_advance | pace | divergence; `agent` only with proposal_ids), evidence: object | null, proposal_ids: array (≤10) | null (the agent's open proposals this review accepts, §7.11: the trigger is then `agent`, their ids and why go in the evidence, and they are marked accepted with the refinement's id). Ops: `add_strategy` {name, objective_id?, phase_id?, description?, origin?, tasks?: [{name, estimated_hours?}] (≤10)}; `start` / `abandon` {strategy_id, note?}; `conclude` {strategy_id, outcome, note?}; `displace` {strategy_id, note?}; `set_objective` {strategy_id, objective_id | null}; `move` {strategy_id, phase_id | null}; `rename_strategy` {strategy_id, name?, description?}; `add_task` {strategy_id, name, estimated_hours?}; `remove_task` {task_id} (open tasks only); `attach_tasks` {strategy_id, task_ids}; `close_phase` {phase_id} (confirms the phase-advance proposal: the phase closes, the next opens, open work moves; its review goes in the evidence as `phase_advance`); `retarget` {} (confirms the pace proposal: the target date moves to the projected completion)

**Response 200:** refinement (or null when nothing changed), applied: integer (changes recorded; a new strategy with tasks counts each), failed: {index, op, message} | null; 409 `refine_refused` (no reason, an unknown change, a strategy, objective, phase or task not on this plan, or a proposal that is not open on it) before anything applies

#### GET /apps/masterplans/proposals/waiting
Waiting Plan Proposals — how many of the agent's proposals wait on the caller's active plan: the Collaborator's count (`MASTERPLAN_REFINE_VS_REVISE_SPEC` §7.11). Reads only.

**Response 200:** masterplan_id: integer | null, waiting: integer

#### GET /apps/masterplans/{plan_id}/proposals
Plan Proposals — the agent's open proposals for this plan (`masterplan.propose`: a new strategy or a strategy concluded, each with why). A proposal changes nothing; accepting one is `POST /refine` with its change and `proposal_ids`. Open proposals whose subject changed (the strategy finished, a strategy of that name exists, the plan is no longer active) are closed as `stale` on read.

**Parameters:** plan_id (path): integer

**Response 200:** masterplan_id, proposals: [{id, masterplan_id, kind: new_strategy | conclude_strategy, change: {op, …}, why, evidence, status, note, refinement_id, created_at, decided_at, on_rule_card: boolean (a conclude the rule's card also asks for, shown there)}], max_open: 3; 404 for another user's plan

#### POST /apps/masterplans/{plan_id}/proposals/{proposal_id}/dismiss
Dismiss Plan Proposal — closes one of the agent's proposals, with an optional note the agent is shown. The plan does not change. A dismissed proposal is not made again (a conclude may return once its strategy's tasks change).

**Parameters:** plan_id (path): integer, proposal_id (path): string

**Body:** note: string | null (≤600)

**Response 200:** the proposal, status `dismissed`; 409 `proposal_refused` (not on this plan, or already answered)

#### POST /apps/masterplans/{plan_id}/revise
Revise Plan — opens the Genesis session that revises this plan, seeded from it: its vision, horizon, objectives, phases and verified worth declarations, with an opening turn that says what the plan is now (`MASTERPLAN_REFINE_VS_REVISE_SPEC` §7.3). Changes nothing about the plan; the revise happens when that session locks. Returns the open revise session if there is one; an open session with no conversation becomes the revise.

**Parameters:** plan_id (path): integer

**Response 200:** session_id, status, revises_plan_id, synthesis_ready, summarized_state, transcript; 409 `genesis_session_open` (another Genesis conversation is in progress) with its session_id; 404 for a plan that is not the caller's

#### GET /apps/masterplans/{plan_id}/strategy-layer
Get Strategy Layer — objectives, phases, strategies and unhoused emergent strategies for one plan

**Parameters:** plan_id (path): integer

**Response 200:** masterplan_id, phase: integer, objectives, phases, task_counts: {phase_id | "unphased": {total, completed}}, strategy_task_counts: {strategy_id: {total, completed, hours_total, hours_completed}}, objective_rollup: {objective_id | "unhoused": {strategies, strategies_by_status, tasks, completed, hours_total, hours_completed}}, strategies, unhoused_emergent

### Memory

#### GET /apps/memory/agents
List Agents

**Response 200:** unspecified

#### GET /apps/memory/agents/{namespace}/recall
Recall From Agent Endpoint

**Parameters:** namespace (path): string, query (query): string | null, limit (query): integer | null

**Response 200:** unspecified

#### POST /apps/memory/execute
Execute With Memory

**Body:** auto_feedback: boolean | null, input: map[unspecified] (required), recall_before: boolean | null, remember_after: boolean | null, session_tags: array[string] | null, workflow: string (required)

**Response 200:** unspecified

#### POST /apps/memory/execute/complete
Complete Memory Loop

**Body:** context: map[unspecified] | null, outcome: enum(success, failure, neutral) (required), outcome_content: string (required), recalled_node_ids: array[string] | null, session_tags: array[string] | null, workflow: string (required)

**Response 200:** unspecified

#### POST /apps/memory/federated/recall
Federated Recall

**Body:** agent_namespaces: array[string] | null, limit: integer | null, query: string | null, tags: array[string] | null

**Response 200:** unspecified

#### POST /apps/memory/links
Create Link

**Body:** link_type: string | null, source_id: string (required), target_id: string (required), weight: number | null

**Response 201:** unspecified

#### GET /apps/memory/metrics
Get Memory Metrics

**Response 200:** unspecified

#### GET /apps/memory/metrics/dashboard
Get Memory Metrics Dashboard

**Response 200:** unspecified

#### GET /apps/memory/metrics/detail
Get Memory Metrics Detail

**Response 200:** unspecified

#### GET /apps/memory/nodes
Search Nodes By Tags

**Parameters:** tags (query): string, mode (query): string, limit (query): integer

**Response 200:** unspecified

#### POST /apps/memory/nodes
Create Node

**Body:** content: string (required), extra: map[unspecified] | null, node_type: enum(decision, outcome, insight, relationship) | null, source: string | null, tags: array[string] | null

**Response 201:** unspecified

#### POST /apps/memory/nodes/expand
Expand Nodes

**Body:** include_linked: boolean | null, include_similar: boolean | null, limit_per_node: integer | null, node_ids: array[string] (required)

**Response 200:** unspecified

#### POST /apps/memory/nodes/search
Search Similar Nodes

**Body:** limit: integer | null, min_similarity: number | null, node_type: enum(decision, outcome, insight, relationship) | null, query: string (required)

**Response 200:** unspecified

#### GET /apps/memory/nodes/{node_id}
Get Node

**Parameters:** node_id (path): string

**Response 200:** unspecified

#### PUT /apps/memory/nodes/{node_id}
Update Node

**Parameters:** node_id (path): string

**Body:** content: string | null, node_type: enum(decision, outcome, insight, relationship) | null, source: string | null, tags: array[string] | null

**Response 200:** unspecified

#### POST /apps/memory/nodes/{node_id}/feedback
Record Node Feedback

**Parameters:** node_id (path): string

**Body:** context: string | null, outcome: enum(success, failure, neutral) (required)

**Response 200:** unspecified

#### GET /apps/memory/nodes/{node_id}/history
Get Node History

**Parameters:** node_id (path): string, limit (query): integer | null

**Response 200:** unspecified

#### GET /apps/memory/nodes/{node_id}/links
Get Linked Nodes

**Parameters:** node_id (path): string, direction (query): string

**Response 200:** unspecified

#### GET /apps/memory/nodes/{node_id}/performance
Get Node Performance

**Parameters:** node_id (path): string

**Response 200:** unspecified

#### POST /apps/memory/nodes/{node_id}/share
Share Memory Node

**Parameters:** node_id (path): string

**Response 200:** unspecified

#### GET /apps/memory/nodes/{node_id}/traverse
Traverse From Node

**Parameters:** node_id (path): string, max_depth (query): integer | null, link_type (query): string | null, min_strength (query): number | null

**Response 200:** unspecified

#### POST /apps/memory/nodus/execute
Execute Nodus Task

**Body:** allowed_operations: array[string] | null, capability_token: map[unspecified] | null, context: map[unspecified] | null, execution_id: string | null, operation_code: string | null, operation_name: string | null, session_tags: array[string] | null, task_code: string | null, task_name: string | null

**Response 200:** unspecified

#### POST /apps/memory/recall
Recall Memories

**Body:** limit: integer | null, node_type: enum(decision, outcome, insight, relationship) | null, query: string | null, tags: array[string] | null

**Response 200:** unspecified

#### POST /apps/memory/recall/v3
Recall V3

**Body:** expand_results: boolean | null, limit: integer | null, node_type: enum(decision, outcome, insight, relationship) | null, query: string | null, tags: array[string] | null

**Response 200:** unspecified

#### POST /apps/memory/suggest
Get Suggestions

**Body:** context: string | null, limit: integer | null, query: string | null, tags: array[string] | null

**Response 200:** unspecified

#### GET /apps/memory/traces
List Traces

**Parameters:** limit (query): integer

**Response 200:** unspecified

#### POST /apps/memory/traces
Create Trace

**Body:** description: string | null, extra: map[unspecified] | null, source: string | null, title: string | null

**Response 201:** unspecified

#### GET /apps/memory/traces/{trace_id}
Get Trace

**Parameters:** trace_id (path): string

**Response 200:** unspecified

#### POST /apps/memory/traces/{trace_id}/append
Append Trace Node

**Parameters:** trace_id (path): string

**Body:** node_id: string (required), position: integer | null

**Response 201:** unspecified

#### GET /apps/memory/traces/{trace_id}/nodes
Get Trace Nodes

**Parameters:** trace_id (path): string, limit (query): integer, include_nodes (query): boolean

**Response 200:** unspecified

### Network Bridge

#### GET /apps/network_bridge/authors
List Authors

**Parameters:** platform (query): string | null, limit (query): integer

**Response 200:** unspecified

#### POST /apps/network_bridge/connect
Connect External Author

**Body:** author_name: string (required), connection_type: string, notes: string | null, platform: string (required)

**Response 200:** map[unspecified]

#### POST /apps/network_bridge/user_event
Log User Event

**Body:** action: string, name: string (required), platform: string, tagline: string (required)

**Response 200:** unspecified

### Observability

#### GET /platform/observability/dashboard
Get Observability Dashboard

**Parameters:** window_hours (query): integer, request_limit (query): integer, event_limit (query): integer, agent_limit (query): integer, health_limit (query): integer

**Response 200:** unspecified

#### GET /platform/observability/execution_graph/{trace_id}
Get Execution Graph

**Parameters:** trace_id (path): string

**Response 200:** unspecified

#### GET /platform/observability/llm/status
Get Llm Status

**Response 200:** unspecified

#### POST /platform/observability/queue/dlq/drain
Drain Queue Dlq

**Body:** max_items: integer, requeue: boolean

**Response 200:** unspecified

#### GET /platform/observability/queue/metrics
Get Queue Metrics

**Response 200:** unspecified

#### GET /platform/observability/requests
Get Request Metrics

**Parameters:** limit (query): integer, error_limit (query): integer, window_hours (query): integer

**Response 200:** unspecified

#### GET /platform/observability/scheduler/status
Get Scheduler Status

**Response 200:** unspecified

### Platform

#### GET /platform/flows
List Flows

**Response 200:** unspecified

#### POST /platform/flows
Create Flow

**Body:** edges: map[array[string]], end: array[string] (required), name: string (required), nodes: array[string] (required), overwrite: boolean, start: string (required)

**Response 201:** unspecified

#### DELETE /platform/flows/{name}
Delete Flow

**Parameters:** name (path): string

**Response 204:** unspecified

#### GET /platform/flows/{name}
Get Flow

**Parameters:** name (path): string

**Response 200:** unspecified

#### POST /platform/flows/{name}/run
Run Flow Endpoint

**Parameters:** name (path): string

**Body:** state: map[unspecified]

**Response 200:** unspecified

#### GET /platform/keys
List Keys

**Response 200:** unspecified

#### POST /platform/keys
Create Key

**Body:** expires_at: string | null, name: string (required), scopes: array[string] (required)

**Response 201:** unspecified

#### DELETE /platform/keys/{key_id}
Revoke Key

**Parameters:** key_id (path): string

**Response 204:** unspecified

#### GET /platform/keys/{key_id}
Get Key

**Parameters:** key_id (path): string

**Response 200:** unspecified

#### GET /platform/memory
List Memory Path

**Parameters:** path (query): string, limit (query): integer, query (query): string | null, tags (query): string | null

**Response 200:** unspecified

#### GET /platform/memory/trace
Memory Trace

**Parameters:** path (query): string, depth (query): integer

**Response 200:** unspecified

#### GET /platform/memory/tree
Memory Tree

**Parameters:** path (query): string, limit (query): integer

**Response 200:** unspecified

#### GET /platform/nodes
List Nodes

**Response 200:** unspecified

#### POST /platform/nodes/register
Register Node

**Body:** handler: string (required), name: string (required), overwrite: boolean, secret: string | null, timeout_seconds: integer, type: string (required)

**Response 201:** unspecified

#### DELETE /platform/nodes/{name}
Delete Node

**Parameters:** name (path): string

**Response 204:** unspecified

#### GET /platform/nodes/{name}
Get Node

**Parameters:** name (path): string

**Response 200:** unspecified

#### POST /platform/nodus/flow
Compile And Run Nodus Flow

**Body:** flow_name: string (required), input: map[unspecified], register: boolean, run: boolean, script: string (required)

**Response 200:** unspecified

#### POST /platform/nodus/run
Run Nodus Script

**Body:** error_policy: string, input: map[unspecified], script: string | null, script_name: string | null

**Response 200:** unspecified

#### GET /platform/nodus/schedule
List Nodus Schedules

**Response 200:** unspecified

#### POST /platform/nodus/schedule
Create Nodus Schedule

**Body:** cron: string (required), error_policy: string, input: map[unspecified], job_name: string | null, max_retries: integer, script: string | null, script_name: string | null

**Response 201:** unspecified

#### DELETE /platform/nodus/schedule/{job_id}
Delete Nodus Schedule

**Parameters:** job_id (path): string

**Response 204:** unspecified

#### GET /platform/nodus/scripts
List Nodus Scripts

**Response 200:** unspecified

#### GET /platform/nodus/trace/{trace_id}
Get Nodus Trace

**Parameters:** trace_id (path): string, limit (query): integer

**Response 200:** unspecified

#### POST /platform/nodus/upload
Upload Nodus Script

**Body:** content: string (required), description: string | null, name: string (required), overwrite: boolean

**Response 201:** unspecified

#### POST /platform/syscall
Dispatch Syscall

**Body:** name: string (required), payload: map[unspecified]

**Response 200:** unspecified

#### GET /platform/syscalls
List Syscalls

**Parameters:** version (query): string | null

**Response 200:** unspecified

#### GET /platform/tenants/{tenant_id}/usage
Get Tenant Usage

**Parameters:** tenant_id (path): string

**Response 200:** unspecified

#### GET /platform/webhooks
List Webhook Subscriptions

**Response 200:** unspecified

#### POST /platform/webhooks
Create Webhook

**Body:** callback_url: string (required), event_type: string (required), secret: string | null

**Response 201:** unspecified

#### DELETE /platform/webhooks/{subscription_id}
Delete Webhook Subscription

**Parameters:** subscription_id (path): string

**Response 204:** unspecified

#### GET /platform/webhooks/{subscription_id}
Get Webhook Subscription

**Parameters:** subscription_id (path): string

**Response 200:** unspecified

### Research

#### GET /apps/research/
List Results

**Response 200:** unspecified

#### POST /apps/research/
Create Result

**Body:** query: string (required), summary: string (required)

**Response 200:** unspecified

#### POST /apps/research/query
Run Research Query

**Body:** query: string (required), summary: string (required)

**Response 200:** unspecified

### RippleTrace

#### GET /apps/rippletrace/causal/chain/{drop_point_id}
Get Causal Chain View

**Parameters:** drop_point_id (path): string, depth (query): integer

**Response 200:** unspecified

#### GET /apps/rippletrace/causal/graph
Get Causal Graph

**Response 200:** unspecified

#### GET /apps/rippletrace/influence/graph
Get Influence Graph

**Response 200:** unspecified

#### POST /apps/rippletrace/detect
Detect Ripples — search the web for echoes of this user's drop points that are due for a
check, recording each new external reference as a ping. Results on the drop point's own
host, the drop point itself, and pages published before it are rejected rather than
recorded. Returns 503 when `PERPLEXITY_API_KEY` is unset.

**Parameters:** limit (query): integer (default 5, max 10)

**Response 200:** unspecified

#### POST /apps/rippletrace/drop_points/{drop_point_id}/detect
Detect Ripples For Drop Point

**Parameters:** drop_point_id (path): string

**Response 200:** unspecified

#### POST /apps/rippletrace/drop_points/{drop_point_id}/share_drafts
Queue Share Drafts

Ask for a piece's share drafts (an older piece, or one again). Queued, not written in the request: the
`rippletrace_share_drafts` job writes them into the Drafts section within about ten minutes. A copy of a
cross-posted piece queues its earliest copy. 404 when not yours; 409 `no_text` when the piece has no
stored text. New pieces get them without asking.

**Parameters:** drop_point_id (path): string

**Response 200:** queued: boolean, drop_point_id: string

#### POST /apps/rippletrace/drop_points/{drop_point_id}/answers
Queue Piece Answers Route

**Parameters:** drop_point_id (path): string

Ask for what one of your pieces answers (`ARTICLE_ANSWERS_SPEC` B2). New pieces get answers
automatically; this is for an older piece, or one again. It is queued, not read here: the
`rippletrace_piece_answers` job reads it within about ten minutes. A copy of a cross-posted piece
queues its earliest copy. 404 for a piece that is not yours, 409 when it has no stored text. 10/min.

**Response 200:** queued: boolean, drop_point_id: string

#### GET /apps/rippletrace/drop_points/{drop_point_id}/answers
Get Piece Answers Route

**Parameters:** drop_point_id (path): string

What one of your pieces answers, as stored: read from its current text when that reading exists,
else the newest one, with `stale: true`. A copy reads its earliest copy's answers (`read_from`). 404
for a piece that is not yours. 60/min.

**Response 200:** found: boolean, drop_point_id: string, read_from: string, status: string | null, stale: boolean, answers: array, raised: array, range: object, model: string | null, read_at: string | null

#### GET /apps/rippletrace/drop_points/{drop_point_id}/links
Get Piece Links Route

**Parameters:** drop_point_id (path): string

How one of your pieces connects to your other pieces (`ARTICLE_ANSWERS_SPEC` §3, B3). `links_to` is
your pieces it links to; `linked_from` is your pieces that link to it (inbound). A piece is every copy
of it: a link to any copy counts. `series` gives, per confirmed series, its position and the previous
and next piece, with whether each pair links (`this_links_to_it`, `it_links_here`). `unread_copies`
counts copies whose links are unknown, so a gap is not read as "links to nothing". Computed on
request from stored links; only your pieces are read. 404 for a piece that is not yours. 60/min.

**Response 200:** found: boolean, drop_point_id: string, title: string, links_to: [{title, copies, published}], linked_from: [{title, copies, published}], other_links: integer, unread_copies: integer, series: [{name, position, of, previous, next}]

#### POST /apps/rippletrace/drop_points/{drop_point_id}/citations
Record Citation

Record a page the author found citing one of their drop points — the replacement for the
automated mention sweep, which was retired 2026-09-16 as a product decision
(`RIPPLE-PINGS-NOT-ECHOES-1`: a phrase-indexing provider costs more than the signal is worth; a
regular author is cited rarely and finds it by accident). Discovery is the author's; recording
and verification are the system's. The page is fetched and checked with the same verifier
detection used (contains the drop point's URL or its distinctive title). A page that does not
reference the drop point is refused with **422 `not_a_citation`** and nothing is written; a
page that cannot be read (publisher refuses scripted fetches, JavaScript-rendered body) is kept
`unverified` with the reason and does not score. Only `verified` scores. The drop point's own
URL is refused. The ping id is the same identity a sweep would produce, so a hand-recorded
citation and a later-detected one are one row.

**Parameters:** drop_point_id (path): string

**Body:** url: string (required)

**Response 200:** drop_point_id, ping_id, url, verification (`verified` | `unverified`), note, created, upgraded, scores {narrative_score, velocity_score, spread_score}

#### POST /apps/rippletrace/drop_point
Create Drop Point

**Body:** core_themes: array[string] (required), date_dropped: string | null, id: string (required), intent: string (required), platform: string (required), tagged_entities: array[string] (required), title: string (required), url: string | null

**Response 200:** unspecified

#### GET /apps/rippletrace/content/archive
Published writing status (`WORK_MODEL_SPEC.md` §5) — how much of the owner's writing is stored and recallable, per platform

**Response 200:** pieces, stored, recallable, no_text, pending, platforms: {<platform>: {pieces, stored, recallable, no_text}}

#### POST /apps/rippletrace/content/archive
Store and remember a batch now — fetches the text of up to 40 pieces that have none (DEV and Substack by their own url, Medium from its feed; YouTube has none), then writes memory chunks (source `published_work`, tagged with the piece, its series and the owner's Works) for up to 40 pieces whose text changed. The same step runs by itself every 10 minutes

**Response 200:** fetched, none, failed, remembered, chunks, status: {the status above}

#### GET /apps/rippletrace/containers/candidates
List Container Candidates

Phrases recurring across enough of this author's titles to be worth asking about — the project
or series a piece belongs to (`TITLE_AS_CONTAINER_SPEC` §4).

★ **Detection proposes; it never writes.** Calling this tags nothing and creates no record.
Candidates are derived on demand rather than stored: an unanswered question is a measurement of
the current corpus, and a stored list would drift out of step with the drops it came from. A
candidate already confirmed or dismissed is not offered again.

**Response 200:** candidates: array of {name, normalized, drop_count, corpus_size, share, examples}

`name` is rendered with the casing the author used, and `examples` carries up to three of the
titles it was drawn from — the question needs the evidence far more than it needs a percentage.

#### GET /apps/rippletrace/containers
List Containers

**Response 200:** containers: array of {id, name, normalized, status, drop_count_at_decision, created_at}

`status` is `confirmed` or `dismissed`. There is no `pending`: an undecided candidate has no row.

#### GET /apps/rippletrace/containers/performance
Container Performance

What each confirmed container has actually done. ★ **Computed, never stored** — owner's call
2026-09-07: aggregate over the tag rather than build a second record, because every performance
question about a series is already answerable from the drops that carry it. A stored summary
would be a copy of numbers that move whenever a ping lands.

**Response 200:** containers: array of the container, each with `performance`:
drops, pings, avg_narrative, first_published, last_published, span_days, platforms,
cadence_days, trajectory

`trajectory` compares the first half of the series against the second — `{available, early_avg,
late_avg, change, early_count, late_count}`. Both halves are reported, not just the delta:
"+28.4" says nothing about whether the series started at 3 or at 40. It is `available: false`
with a stated reason on a series too short for a half to mean anything.

#### GET /apps/rippletrace/containers/{container_id}
Container Detail

One container with its member pieces, **best-travelled first** — date order buries the question
a writer actually has about a series.

**Response 200:** the container and its `performance`, plus `pieces`: array of
{id, title, url, platform, published, narrative_score, pings}

#### POST /apps/rippletrace/containers/confirm
Confirm Container

Records that this is a work of yours, and writes it into `tagged_entities` on every drop whose
title carries it. New drops join it automatically at ingest without being asked again — the
identity was decided once.

**Body:** name: string (required), note: string | null

**Response 200:** the container, plus `drop_count` (how many drops were tagged)

#### POST /apps/rippletrace/containers/dismiss
Dismiss Container

Records that this is **not** a container, so it stops being proposed. Drops already tagged keep
the entity: a dismissal says "stop asking", not "pretend it was never true", and silently
rewriting history the engines have reasoned over is the failure this feature exists to avoid.

**Body:** name: string (required)

**Response 200:** the container, with `status: "dismissed"`

#### GET /apps/rippletrace/drop_points
All Drop Points

**Response 200:** unspecified

#### POST /apps/rippletrace/event
Log Ripple Event

**Body:** drop_point_id: string | null, notes: string | null, ping_type: string (required), source_platform: string | null, summary: string | null, url: string | null

**Response 200:** unspecified

#### GET /apps/rippletrace/event/{event_id}/downstream
Get Event Downstream

**Parameters:** event_id (path): string

**Response 200:** unspecified

#### GET /apps/rippletrace/event/{event_id}/upstream
Get Event Upstream

**Parameters:** event_id (path): string

**Response 200:** unspecified

#### POST /apps/rippletrace/ingest
Ingest Content Url

Ingest a published URL. A feed (RSS/Atom) is registered as a recurring content source and its entries become drop points; a page becomes a single drop point and reports any feed it advertises under `suggested_feeds`.

**Body:** url: string (required)

**Response 200:** unspecified

#### POST /apps/rippletrace/learning/adjust
Adjust Learning Thresholds

**Access:** an operator only; anyone else gets 403.

**Response 200:** unspecified

#### POST /apps/rippletrace/learning/evaluate/{drop_point_id}
Evaluate Learning Outcome

**Parameters:** drop_point_id (path): string

**Response 200:** unspecified

#### GET /apps/rippletrace/learning/stats
Get Learning Stats

**Access:** an operator only; anyone else gets 403.

**Response 200:** unspecified

#### GET /apps/rippletrace/narrative/summary
Get Narrative Summary

**Parameters:** limit (query): integer

**Response 200:** unspecified

#### GET /apps/rippletrace/narrative/{drop_point_id}
Get Narrative

**Parameters:** drop_point_id (path): string

**Response 200:** unspecified

#### POST /apps/rippletrace/ping
Create Ping

**Body:** connection_summary: string | null, date_detected: string | null, drop_point_id: string (required), external_url: string | null, id: string (required), ping_type: string (required), reaction_notes: string | null, source_platform: string (required), strength: number | null

**Response 200:** unspecified

#### GET /apps/rippletrace/pings
All Pings

**Response 200:** unspecified

#### GET /apps/rippletrace/playbooks
List Playbooks View

**Access:** an operator only; anyone else gets 403.

**Response 200:** unspecified

#### GET /apps/rippletrace/playbooks/match/{drop_point_id}
Match Playbooks View

**Access:** an operator only; anyone else gets 403.

**Parameters:** drop_point_id (path): string

**Response 200:** unspecified

#### GET /apps/rippletrace/playbooks/{playbook_id}
Get Playbook View

**Access:** an operator only; anyone else gets 403.

**Parameters:** playbook_id (path): string

**Response 200:** unspecified

#### GET /apps/rippletrace/predictions/summary
Get Predictions Summary

**Parameters:** limit (query): integer

**Response 200:** unspecified

#### GET /apps/rippletrace/predictions/{drop_point_id}
Get Drop Point Prediction

**Parameters:** drop_point_id (path): string, record_learning (query): boolean

**Response 200:** unspecified

#### GET /apps/rippletrace/recent
Recent Ripples

**Parameters:** limit (query): integer

**Response 200:** unspecified

#### GET /apps/rippletrace/recommendations/summary
Get Recommendations Summary

**Parameters:** limit (query): integer

**Response 200:** unspecified

#### GET /apps/rippletrace/recommendations/system
Get System Recommendations

**Parameters:** limit (query): integer

**Response 200:** unspecified

#### GET /apps/rippletrace/recommendations/{drop_point_id}
Get Drop Point Recommendation

**Parameters:** drop_point_id (path): string

**Response 200:** unspecified

#### GET /apps/rippletrace/ripples/{drop_point_id}
Get Ripples

**Parameters:** drop_point_id (path): string

**Response 200:** unspecified

#### GET /apps/rippletrace/sources
List Content Sources

**Response 200:** unspecified

#### PATCH /apps/rippletrace/sources/{source_id}
Update Content Source

**Parameters:** source_id (path): string

**Body:** active: boolean (required)

**Response 200:** unspecified

#### DELETE /apps/rippletrace/sources/{source_id}
Delete Content Source

**Parameters:** source_id (path): string

**Response 200:** unspecified

#### POST /apps/rippletrace/sources/{source_id}/poll
Poll Content Source

**Parameters:** source_id (path): string

**Response 200:** unspecified

#### GET /apps/rippletrace/strategies
List Strategies View

**Access:** an operator only; anyone else gets 403.

**Response 200:** unspecified

#### GET /apps/rippletrace/strategies/build
Build Strategies View

**Access:** an operator only; anyone else gets 403.

**Response 200:** unspecified

#### GET /apps/rippletrace/strategies/match/{drop_point_id}
Match Strategies View

**Access:** an operator only; anyone else gets 403.

**Parameters:** drop_point_id (path): string

**Response 200:** unspecified

#### GET /apps/rippletrace/strategies/{strategy_id}
Get Strategy View

**Access:** an operator only; anyone else gets 403.

**Parameters:** strategy_id (path): string

**Response 200:** unspecified

#### GET /apps/rippletrace/proposals
Ripple Proposals — the agent's open proposals about the caller's pieces (`AGENT_DOMAIN_ACCESS_SPEC` §11.2, `rippletrace.propose`), each shown beside its piece: a link to add, share drafts for an older piece, a citation to check. A proposal that no longer applies (the link is there, the piece has drafts, the page is recorded, the piece is gone) is closed as `stale` on read.

**Response 200:** proposals: [{id, drop_point_id, kind: link | share_drafts | citation, change: {from_title, from_url, to_title, to_url, to_key} | {title, url}, why, status, note, result, created_at, decided_at}], max_open: 5

#### POST /apps/rippletrace/proposals/{proposal_id}/accept
Accept Ripple Proposal — a link adds a task, `Link "A" to "B": <B's address>` (the owner edits A on its platform); share drafts are queued as "Make share drafts" does; a citation is checked by the citation verifier, which records it as `verified` or `unverified` or reports it is not a citation. The proposal is `accepted` in every case, with what was done in `result`.

**Parameters:** proposal_id (path): string

**Response 200:** the proposal, status `accepted`, result: {task_id, task_name} | {queued, drop_point_id} | {verification: verified | unverified | rejected, note | message}; 409 `proposal_refused` (already answered, or it no longer applies: it is then `stale`); 404 for another user's proposal

#### POST /apps/rippletrace/proposals/{proposal_id}/dismiss
Dismiss Ripple Proposal — closes it, with an optional note the agent is shown; the same proposal is not made again. Nothing about the piece changes.

**Parameters:** proposal_id (path): string

**Body:** note: string | null (≤600)

**Response 200:** the proposal, status `dismissed`; 409 `proposal_refused` when already answered; 404 for another user's proposal

#### GET /apps/rippletrace/proposals/waiting
Waiting Ripple Proposals — how many of the agent's RippleTrace proposals wait: the Collaborator's count. Reads only.

**Response 200:** waiting: integer

#### GET /apps/rippletrace/{trace_id}
Get Trace Graph

**Parameters:** trace_id (path): string

**Response 200:** unspecified

### SEO

#### POST /apps/seo/analyze
Analyze Seo

**Body:** text: string (required), top_n: integer | null, title: string | null, target_keywords: array of string | null

`target_keywords` changes the question the analysis answers: without it the response carries
`top_keywords` (what words appear most often), with it the response also carries
`keyword_coverage` (whether the draft covers what it is aiming at). Every target reports
`occurrences`, `density`, a `verdict` and the `thresholds` that produced it, plus placement —
`in_opening`, `in_heading`, `in_title`. Placement fields are `null`, not `false`, when the
answer is unknowable: no headings were found, or no title was supplied.

Every analysis also carries `repetition` — `repeated_phrases` (with the paragraphs they fall in
and whether they cluster), `sentence_openers` and `overused_words`. It needs no new input, so
it is always computed. Nothing in it is replacement text.

**Response 200:** unspecified

#### POST /apps/seo/analyze_seo/
Analyze Seo Compat

**Body:** content: string (required), title: string | null, target_keywords: array of string | null

**Response 200:** unspecified

#### POST /apps/seo/generate_meta/
Generate Meta Compat

**Body:** content: string (required), title: string | null, target_keywords: array of string | null


A description written by a model from the **whole article's central point**, keeping the framing of
`title` when one is sent (until 2026-10-25 it was the article's first 160 characters). Costs a model
call, so 15/min. Over budget is kept and marked, never trimmed. `reason` is non-null exactly when
`meta_description` is empty; there is no opening-lines fallback.

**Response 200:** meta_description: string, central_point: string, characters: integer, budget: integer, over_by: integer, serp_preview: string, truncated: boolean, reason: string | null

#### POST /apps/seo/meta
Generate Meta

**Body:** limit: integer | null, text: string (required), title: string | null


A description written by a model from the **whole article's central point**, keeping the framing of
`title` when one is sent (until 2026-10-25 it was the article's first 160 characters). Costs a model
call, so 15/min. Over budget is kept and marked, never trimmed. `reason` is non-null exactly when
`meta_description` is empty; there is no opening-lines fallback.

**Response 200:** meta_description: string, central_point: string, characters: integer, budget: integer, over_by: integer, serp_preview: string, truncated: boolean, reason: string | null

#### POST /apps/seo/answers
Article Answers Route

**Body:** text: string (required), title: string | null

What questions the article answers, and which it raises and leaves open (`ARTICLE_ANSWERS_SPEC` §2,
phase A). One gpt-5.5 call at low reasoning effort (`AINDY_ANSWERS_MODEL`, `AINDY_ANSWERS_REASONING_EFFORT`),
about 20 to 50 s, so 6/min and run on a button. Each passage is checked against the text: `passage_found`
is false when the model's quote is not in the article word for word. `range` counts answers by kind; it is
a spread, not a score. `reason` is non-null exactly when nothing usable came back. Never suggests wording.

**Response 200:** answers: [{question, passage, kind (what_is | how | why | compared_with | who | other), passage_found}], raised: [{question, passage, passage_found}], range: object, model: string, reason: string | null, truncated_input: boolean

#### POST /apps/seo/claims
Article Claims Route

**Body:** text: string (required), title: string | null

What a draft claims, and what each claim leans on (`ARTICLE_ANSWERS_SPEC` §4, phase D1; decided 2026-11-08). A claim is
a checkable fact: a number, a date or event, an attribution, a statement about a named product, person or organisation,
or a cause or comparison stated as fact. One gpt-5.5 call at low reasoning effort (`AINDY_CLAIMS_MODEL`,
`AINDY_CLAIMS_REASONING_EFFORT`), paid with the caller's own key (402 without one), about 20 to 50 s, so 6/min and run on
a button. Claims about the caller's Works (read through `sys.v1.work.get_claim_truth`) are `contradicts` (says what the
caller denied), `confirmed` (matches a fact) or `new`; any other claim is `sourced` (a link in the draft backs it) or
`unsourced`. The model only points into the lists it is given; a pointer is kept only when the Work exists, the fact or
denial is that Work's, and the link is in the draft. `found` is false when a quoted claim is not in the text word for
word. Information only: it never judges truth or suggests wording. `reason` is non-null exactly when nothing usable came
back; `sources` still lists the draft's links then.

**Response 200:** claims: [{claim, kind (number | date_event | attribution | named | cause_comparison), found, work: string | null, status (contradicts | confirmed | new | sourced | unsourced), fact: string | null, denied: string | null, source: string | null}], counts: object, sources: [{url, own, claims: [index]}], works_checked: integer, model: string, reason: string | null, truncated_input: boolean

#### POST /apps/seo/structure
Structure Route

**Body:** text: string (required), title: string | null, series: string | null

The draft's structure, free (`ARTICLE_ANSWERS_SPEC` §5, phase D2; decided 2026-11-08): it reveals that there is a
structure, never grades it. No model call; the SEO tool calls it after every analysis (30/min). `skeleton`: sections in
order with their share of the words (markdown and HTML headings, and a short standalone line, which is how a platform feed
keeps a heading), how the piece opens and closes. `openings`: sentences that start the same way (digits folded), every
instance quoted, with the repeated phrases that live inside them. `repeats`: the rest of the repetition report
(`editing_aid.repetition_report`) folded in. `series`: one of the caller's confirmed series, from `series` or the title's
prefix, with `options` to pick from and `shape`, what its published pieces share (headings in at least half of them,
recurring openings and closings, the usual closing heading and length), each shared heading marked `in_draft`. Only the
caller's pieces are read.

**Response 200:** skeleton: {sections: [{heading, words, paragraphs, share}], words, paragraphs, opening, closing, closing_heading}, openings: [{opening, count, instances, repeats}], repeats: {phrases, overused_words, single_word_openers}, series: {name: string | null, options: [string], shape: object | null, titles: [string]}

#### POST /apps/seo/structure/patterns
Structure Patterns Route

**Body:** text: string (required), title: string | null

What's the structure? (§5, phase D2): the draft's patterns named (contrast, list, naming sequence, refrain, parallel,
question and answer, other), every instance quoted. One gpt-5.5 call at low reasoning effort (`AINDY_STRUCTURE_MODEL`,
`AINDY_STRUCTURE_REASONING_EFFORT`), paid with the caller's own key (402 without one), about 20 to 50 s, so 6/min and run
on a button. Each instance is checked against the text; a pattern with fewer than two instances found is dropped.
`reason` is non-null exactly when nothing usable came back.

**Response 200:** patterns: [{name, kind, instances: [string], dropped_instances}], model: string, reason: string | null, truncated_input: boolean

#### POST /apps/seo/own_links
Own Links Route

**Body:** text: string (required), title: string | null, exclude_url: string | null, limit: integer | null (1 to 20, default 8)

Authority as the owner defines it: links back to the caller's own pieces (`ARTICLE_ANSWERS_SPEC` §3,
phase A). `linked` is the caller's pieces the draft links to, any copy of a cross-posted piece counting
as the piece. `missing` is relevant pieces it does not link to, ranked by semantic similarity over the
caller's `published_work` memory, each with the passage that makes it relevant. `other_links` is
everything else. `title` and `exclude_url` keep the draft itself out of `missing`. Only the caller's
pieces are read. Nothing is fetched or inserted. 15/min.

**Response 200:** linked: [{title, copies, linked_urls}], missing: [{title, copies, similarity, passage}], other_links: [string], pieces_known: integer, reason: string | null

#### POST /apps/seo/drafts
Create Seo Draft

A draft is the unit that makes the tool a loop rather than a set of readings taken once
(`SEO_EDITING_AID_SPEC` §4). It holds its own content, title and target keywords, so two
analyses of one draft cannot silently have been measured against different targets.

**Body:** name: string (required), content: string | null, title: string | null, target_keywords: array of string | null

**Response 200:** id, name, title, target_keywords, published_url, content, created_at, updated_at, analysis_count

#### GET /apps/seo/drafts
List Seo Drafts

**Response 200:** drafts: array of the above, without `content` (the largest field; a picker does not need it)

#### GET /apps/seo/drafts/{draft_id}
Get Seo Draft

**Response 200:** the draft, plus `analyses` (newest first), `latest` (with the full stored result), `deltas` and `retention`.

`deltas` carries `since_previous` and `since_baseline` — both, because "since last time" is
what you act on during a session and "since the first reading" is what says whether the session
went anywhere. A metric is `null`, not `0`, when the older analysis did not measure it.

`retention` is a **proposal**: `prune_suggested`, `total`, `prunable_ids`, `prunable_count`,
`keeps_recent`, `keeps_baseline`. Reading a draft never deletes anything.

#### PATCH /apps/seo/drafts/{draft_id}
Update Seo Draft

**Body:** name, content, title, target_keywords, published_url — all optional. `null` means
"not supplied" and never wipes a field; an explicit empty value clears one.

`published_url` is what makes a draft matchable to the RippleTrace drop point it becomes after
publication.

#### DELETE /apps/seo/drafts/{draft_id}
Delete Seo Draft

Removes the draft, its analyses and the agent's proposals for it. **Response 200:** deleted: bool, draft_id: string

#### GET /apps/seo/drafts/{draft_id}/proposals
Seo Draft Proposals — the agent's open proposals for one of the caller's drafts (`AGENT_DOMAIN_ACCESS_SPEC` §11.1, `seo.propose`): a new title, or a phrase to link to one of the caller's own published pieces. A proposal that no longer applies (the draft is published, its title moved, the phrase is gone or no longer once, the piece is already linked) is closed as `stale` on read.

**Parameters:** draft_id (path): string

**Response 200:** draft_id, proposals: [{id, draft_id, kind: title | own_link, change: {title, before} | {phrase, piece_title, piece_key, url}, why, status, note, replaced, created_at, decided_at}], max_open: 3; 404 for a draft that is not the caller's

#### POST /apps/seo/proposals/{proposal_id}/accept
Accept Seo Proposal — applies it to the saved draft: the title is set, or the phrase's one occurrence becomes `[phrase](url)`. What it replaced is kept on the proposal (`replaced`).

**Parameters:** proposal_id (path): string

**Response 200:** proposal (status `accepted`), draft: {id, title, content}; 409 `proposal_refused` (already answered, or the draft changed so it no longer applies: it is then `stale`); 404 for another user's proposal

#### POST /apps/seo/proposals/{proposal_id}/dismiss
Dismiss Seo Proposal — closes it, with an optional note the agent is shown; the same proposal is not made again. The draft does not change.

**Parameters:** proposal_id (path): string

**Body:** note: string | null

**Response 200:** the proposal, status `dismissed`; 409 `proposal_refused` when already answered; 404 for another user's proposal

#### GET /apps/seo/proposals/waiting
Waiting Seo Proposals — how many of the agent's proposals wait across the caller's drafts: the Collaborator's count. Reads only.

**Response 200:** waiting: integer

#### POST /apps/seo/drafts/{draft_id}/analyze
Analyze Seo Draft

Analyses the draft as stored and keeps the reading. The request carries no text — the draft is
the source of the content, the title and the targets.

**Body:** top_n: integer | null

**Response 200:** analysis (the full scorecard), recorded (the stored row), deltas, retention

#### POST /apps/seo/drafts/{draft_id}/prune
Prune Seo Draft Analyses

Deletes the analyses a person confirmed. Never called by the system on its own: retention is
proposed and confirmed, because a silent cap would remove the earliest readings, which are
exactly what a before/after comparison is measured against.

Takes explicit ids rather than re-deriving what is prunable — between a proposal and its answer
a new analysis may have been recorded. A baseline is refused even when asked for.

**Body:** analysis_ids: array of string (required)

**Response 200:** deleted: integer, refused: integer, requested: integer, not_found: integer

#### POST /apps/seo/title
Generate Title

Propose title options for an article. Proposals only — the response carries no single
"best" title and never returns a replacement for `current_title`, which is echoed back
untouched. Each candidate is measured against the SERP character budget the scorecard uses.
Costs a model call, so this route is rate-limited to 15/min where the analysis routes allow 30.

**Body:** text: string (required), count: integer | null, current_title: string | null, target_keywords: array of string | null

**Response 200:** candidates: array of {title, characters, words, budget, minimum, over_by, verdict, serp_preview, truncated, shared_keywords}, count: integer, budget: integer, current_title: string, reason: string | null

`reason` is non-null exactly when `candidates` is empty — the model was unavailable, or
returned nothing usable. There is deliberately no local fallback: a title assembled from word
frequencies would be indistinguishable from a real suggestion.

#### POST /apps/seo/analyze — note

`SEOInput` and the `/analyze_seo/` compat body both accept an optional `title`. When it is
absent the response is unchanged; when present it carries a `title_analysis` object of the
same shape as a candidate above.

#### POST /apps/seo/suggest
Suggest Improvements

**Body:** text: string (required), top_n: integer | null, title: string | null, target_keywords: array of string | null


The analysis's own findings, each `{metric, issue, suggestion, severity}` beside the measurement that
produced it; a `readability` finding also carries `passages` (the longest sentences, `{opening, words}`).
`title` and `target_keywords` add the title and coverage findings. Until 2026-10-25 this was a separate
list built from word counts.

**Response 200:** suggestions: array of object, seo_suggestions: string (the same, as text), learning_context: object

#### POST /apps/seo/suggest_improvements/
Suggest Improvements Compat

**Body:** content: string (required), title: string | null, target_keywords: array of string | null


The analysis's own findings, each `{metric, issue, suggestion, severity}` beside the measurement that
produced it; a `readability` finding also carries `passages` (the longest sentences, `{opening, words}`).
`title` and `target_keywords` add the title and coverage findings. Until 2026-10-25 this was a separate
list built from word counts.

**Response 200:** suggestions: array of object, seo_suggestions: string (the same, as text), learning_context: object

### Search History

#### GET /apps/search/history
List Search History

**Parameters:** limit (query): integer, search_type (query): string | null

**Response 200:** unspecified

#### DELETE /apps/search/history/{history_id}
Delete Search History Detail

**Parameters:** history_id (path): string

**Response 200:** unspecified

#### GET /apps/search/history/{history_id}
Get Search History Detail

**Parameters:** history_id (path): string

**Response 200:** unspecified

### Search Feedback

#### POST /apps/search/feedback
Record Search Feedback

Record implicit (click / dwell / convert / dismiss) or explicit (thumbs_up / thumbs_down) feedback on a search result. Idempotent per (user, query, result_ref, signal); an explicit vote clears the opposing thumbs.

**Body:** query: string (required), result_ref: string (required), signal: string (required), history_id: string | null

**Response 200:** unspecified

#### GET /apps/search/feedback/weights
Get Search Feedback Weights

Aggregated per-result outcome weight for a query (implicit + explicit blended).

**Parameters:** query (query): string (required)

**Response 200:** unspecified

### Social Layer

#### GET /apps/social/analytics
Get Social Analytics

**Response 200:** unspecified

#### GET /apps/social/feed
Get Feed

**Parameters:** limit (query): integer, trust_filter (query): string | null

**Response 200:** unspecified

#### POST /apps/social/post
Create Post

**Body:** ai_context: map[unspecified] | null, author_id: string (required), author_username: string (required), boosts: integer, clicks: integer, comments_count: integer, content: string (required), conversion_signal: number, created_at: string, engagement_score: number, id: string, impressions: integer, likes: integer, media_url: string | null, tags: array[string], trust_tier_required: string

**Response 200:** unspecified

#### GET /apps/social/posts/{post_id}/comments
List Post Comments

**Parameters:** post_id (path): string, limit (query): integer

**Response 200:** unspecified

#### POST /apps/social/posts/{post_id}/comments
Create Post Comment

**Parameters:** post_id (path): string

**Body:** author_username: string | null, content: string (required), parent_comment_id: string | null

**Response 200:** unspecified

#### POST /apps/social/posts/{post_id}/interact
Record Post Interaction

**Parameters:** post_id (path): string

**Body:** action: string (required), amount: integer

**Response 200:** unspecified

#### POST /apps/social/profile
Upsert Profile

**Body:** bio: string | null, id: string, joined_at: string, metrics_snapshot: map[number], tagline: string | null, tags: array[string], updated_at: string, username: string (required)

**Response 200:** unspecified

#### GET /apps/social/profile/{username}
Get Profile

**Parameters:** username (path): string

**Response 200:** unspecified

### Tasks

#### POST /apps/tasks/complete
Complete Task

**Body:** name: string (required)

**Response 200:** unspecified

#### POST /apps/tasks/create
Create Task

**Body:** automation_config: map[unspecified] | null, automation_type: string | null, category: string | null, dependencies: array[object], dependency_type: string | null, due_date: string | null, masterplan_id: integer | null, name: string | null, parent_task_id: integer | null, phase_id: string | null, priority: string | null, recurrence: string | null, reminder_time: string | null, scheduled_time: string | null, strategy_id: string | null, title: string | null

**Response 200:** unspecified

#### POST /apps/tasks/delete
Delete Task

**Body:** name: string (required)

**Response 200:** unspecified

**Response 404:** the named task does not exist for the caller

#### POST /apps/tasks/dependencies
Set Task Dependencies Route — what a task waits on (COGNITIVE_OPERATIONS_SPEC §4.2)

**Body:** name: string (required), after: [string] (the caller's task names this one waits on; empty clears it)

A hard dependency: the task is `blocked` until those are completed. Replaces the list.

**Response 200:** {task_name, status, after: [names]}

**Response 404:** a named task does not exist for the caller

**Response 422:** the order would make a cycle, or a task would wait on itself

#### GET /apps/tasks/list
List Tasks

**Response 200:** unspecified

#### POST /apps/tasks/pause
Pause Task

**Body:** name: string (required)

**Response 200:** unspecified

#### POST /apps/tasks/recurrence/check
Trigger Recurrence

**Response 200:** unspecified

#### POST /apps/tasks/start
Start Task

**Body:** name: string (required), estimated_hours: number (optional; the person's own estimate, taken only on the
first start of a task with none of theirs, SELF_TRUST_CALIBRATION_SPEC §5.4)

**Response 200:** unspecified

#### GET /apps/tasks/track-record
Track Record — how estimates compared with timed work (SELF_TRUST_CALIBRATION_SPEC §5)

The person's record (estimates they set) and the agent's (`agent_estimate_hours`), never merged: over the last 20
completed, timed tasks, the median of actual / estimated and the middle half; nothing is said below 10. `closer` counts,
where both estimated, whose estimate was nearer. A sentence each, never a score.

**Response 200:** {person: {pairs, needed, shown, median, low, high, sentence}, agent: {…same}, closer: {pairs, yours,
agent, shown, sentence}}

### Market

Who the owner's work is for, what surrounds that buyer, and why each bet is believed (`MARKET_MODEL_SPEC.md`). A segment is a bet with a status (hypothesis · testing · validated · abandoned) and needs a buyer; entries are one of five kinds (alternative · channel · intermediary · voice · exemplar). The agent proposes (`market.propose`); only the owner confirms. Refusals are `{error: "market_refused", message}`.

#### GET /apps/market
The market — segments (with the works that serve them and their evidence), entries, the owner's works, the vocabularies, and `agent_block`, the exact text the planner is sent

**Response 200:** segments: [{id, name, buyer, problem, trigger, category_terms, status, provenance, created_at, works: [{id, name}], evidence: [...]}], entities: [{id, segment_id, kind, name, url, note, provenance, created_at, evidence: [...]}], works_available, vocabulary, agent_block

#### GET /apps/market/proposals
Market proposals — saved leads nobody acted on (were they market research?), and what the agent proposed. Reads only; answered ones drop out

**Response 200:** proposals: [{key, source: "lead" | "agent", question, kind, name, url, note, segment, buyer, problem, trigger, category_terms, works, evidence: [{claim, source_url}], lead_id}]

#### POST /apps/market/proposals/confirm
Confirm a proposal — `{key, kind?, name?, url?, note?, segment_id?, buyer?, problem?, trigger?, category_terms?, status?, work_ids?}`; the owner's fields replace the suggestion. A lead proposal needs a `kind`, a segment needs a `buyer`. Its evidence is carried across; a confirmed lead proposal retires the saved lead (never one with outreach)

**Response 200:** kind, record, lead_retired; 404 when the proposal is no longer open; 422 without a kind or a buyer

#### POST /apps/market/proposals/dismiss
Dismiss a proposal — `{key}`; it is not asked again. A dismissed lead proposal stays a lead

**Response 200:** dismissed, key; 404 when the proposal is no longer open

#### POST /apps/market/segments
Declare a segment — `name` and `buyer` required; `problem`, `trigger`, `category_terms: [...]`, `status` (default hypothesis), `work_ids`

**Response 200:** the segment (`provenance: "declared"`); 422 without a buyer or on an unknown status; 409 when a segment of that name exists

#### PATCH /apps/market/segments/{segment_id}
Edit a segment or move its status; changed fields are recorded in `market_revisions`

**Parameters:** segment_id (path): string

**Response 200:** the segment; 404 when not yours

#### DELETE /apps/market/segments/{segment_id}
Delete a segment, with its work ties, evidence and revisions; its entries are kept, untied

**Parameters:** segment_id (path): string

**Response 200:** deleted, id

#### PUT /apps/market/segments/{segment_id}/works
Set the works that serve a segment — `{work_ids: [...]}`, replacing the current set; only the owner's works

**Parameters:** segment_id (path): string

**Response 200:** segment_id, work_ids; 404 when a work is not yours

#### POST /apps/market/entities
Add an entry — `{kind, name, url?, note?, segment_id?}`

**Response 200:** the entry; 422 on an unknown kind

#### DELETE /apps/market/entities/{entity_id}
Remove an entry, with its evidence

**Parameters:** entity_id (path): string

**Response 200:** deleted, id

#### POST /apps/market/evidence
Record evidence — `{claim, segment_id | entity_id, source_url?, stance: supports | contradicts}`

**Response 200:** the evidence (`source_kind: "owner"`); 422 unless exactly one of segment_id / entity_id

### Resolution

The resolution check (`RESOLUTION_CHECK_SPEC.md`): does AI search resolve the owner's entities, correctly and connected. Questions are generated from the owner's confirmed Works, links and presence; asked of Perplexity, ChatGPT (OpenAI, web search) and Claude (web search); each answer judged against the confirmed facts. A check is answered a few questions a minute by the scheduled `masterplan_resolution_tick`. Refusals are `{error: "resolution_refused", message}`.

#### GET /apps/resolution
The latest check, answer by answer, and the owner's own self-descriptions side by side

**Response 200:** latest: {id, scope, status, engines, calls, questions: [{key, kind, text, subject, link?}], expected, answered, answers: [{question_key, engine, answer, citations, claims, scores: {resolution, other_entities, claims_correct, claims_incorrect, claims_unverifiable, facts_covered, facts_total, links_stated, links_total, own_sources_cited, citations}, error}], created_at, finished_at} | null, self_descriptions: [{work, kind, platform, url, self_description}], entities, claims: {claims: [{work_id, work, claim, engines, count}], pending}, spend: {month_usd, ceiling_usd, estimated}, trend: {runs: [{id, scope, date, cost_usd}], questions: [{question, points: {<engine>: [{run_id, resolution, value, coverage, connections}]}}]}, answered_in_writing: {<question_key>: {question, kind, subjects, engines, pieces: [{title, url, drop_point_id, question, passage, passage_found}]}}

`answered_in_writing` (`ARTICLE_ANSWERS_SPEC` phase C): for each question of the latest finished check the engines did not fully resolve (any engine not `resolved` or `listed`), your published pieces that answer questions **about** its subject, each with the question it answers. Matched on names in the answered question and the answer kind; never a claim that a piece closes the gap. Built from stored piece answers, so it grows as pieces are read.

#### POST /apps/resolution/runs
Start a check — `{scope: core | full}` (default core: the person and brand, three projects, three links)

**Response 200:** the run (`status: "pending"`); 409 while another check is running; 422 when there is nothing to check, or when the check's estimated cost would take the month past its ceiling (`AINDY_RESOLUTION_MONTHLY_CEILING_USD`, default $10)

#### POST /apps/resolution/claims
Settle a claim an engine made that the confirmed facts could not — `{work_id, claim, decision: true | false | skip}`. `true` becomes a confirmed fact for the next check, `false` a denied claim the judge marks incorrect when repeated, `skip` is not asked again

**Response 200:** work_id, claim, decision; 422 on an unknown decision; 404 when the work is not yours

#### GET /apps/resolution/runs/{run_id}
One check, answer by answer

**Parameters:** run_id (path): string

**Response 200:** as `latest` above; 404 when not yours

### Releases

The release handoff (`RELEASE_HANDOFF_SPEC.md`, phases 1 and 3): the owner hands off a tagged release and A.I.N.D.Y. follows the tag's `publish.yml` run to the end. The scheduled `release_handoff_watch` reads GitHub once a minute (`AINDY_GITHUB_TOKEN`, Actions: read) and moves `stage` forward: `requested → running → at_gate → approved → published → done`, or `failed`. It emails the owner at `at_gate`, `done` and `failed`, once each. At `done` it completes the release task, writes an `outcome` memory note and creates the adoption task. With `AINDY_GITHUB_APPROVE_TOKEN` set (Deployments: write), the owner can also approve or reject the gate from here or by replying `APPROVE`/`REJECT` to the gate email, whose subject then carries a code; the watcher reads the mail account's Sent Mail for the reply (phase 3). The stage still moves only when the watcher reads GitHub. `history` also holds `{stage: "decision", state, via: "collaborator"|"email", at}` and `{stage: "reply", word, message_id, sent, at, outcome}`. Refusals are `{error: "release_refused", message}`.

#### GET /apps/releases
Your handoffs, newest first — `?active=true` for the ones still being followed, `?limit=` (default 10, max 50)

**Response 200:** handoffs: [{id, repo, tag, version, run_id, run_url, stage, stage_at, history: [{stage, at, detail}], approved_by, approved_at, gate_wait_seconds, decision: {stage: "decision", state, via, at} | null, can_decide, failure: {reason, job, conclusion, url} | null, notified: {<stage>: {success, route, error, at, subject}}, task_id, task_name, adoption_task_id, memory_node_id, created_at, finished_at}], repos

#### POST /apps/releases
Hand off a release — `{repo, tag}` (`repo` defaults to `Masterplanner25/aindy-runtime`; `AINDY_RELEASE_REPOS` lists the allowed ones)

**Access:** an operator only; anyone else gets 403.

**Response 200:** the handoff (`stage: "requested"`), its release task created and started; 409 while the same tag is already handed off, or once it is released; 422 for a repository not allowed or a tag not like `v2.28.0`; 503 when `AINDY_GITHUB_TOKEN` is not set

#### POST /apps/releases/{handoff_id}/approve
Approve the gate as the owner: GitHub publishes to PyPI — `{comment?}`. Re-reads GitHub's pending deployments first and sends one review for `production` (comment `Approved from A.I.N.D.Y. (collaborator)`), never retried

**Access:** an operator only; anyone else gets 403.

**Response 200:** the handoff, with `decision` set and `stage` still `at_gate` until the next tick; 404 for a handoff that is not yours; 409 when it is not at the gate, was already decided from A.I.N.D.Y., or GitHub no longer has the gate pending; 502 when GitHub refuses or cannot be reached; 503 when `AINDY_GITHUB_APPROVE_TOKEN` is not set

#### POST /apps/releases/{handoff_id}/reject
Reject the gate as the owner — `{comment?}`. Same checks and refusals as approve; the next tick reads the rejection and the handoff ends `failed` (`reason: "rejected"`)

**Access:** an operator only; anyone else gets 403.

**Response 200:** the handoff, with `decision` set

### Directing

Prompts the person sent an agent (`DIRECTING_TIME_SPEC.md`): what the watcher cannot see while an agent does the work. One event per typed prompt, carrying times, ids and the project folder only, **never the prompt's text**. Written by the Claude Code hook and the transcript backfill (phase B); read by the derived sessions and the `directing_minutes` shadow (phase C), which nothing in the score reads.

#### POST /apps/directing/events
Store directing events — `{events: [{source, project, agent_session_id, source_event_id, occurred_at, agent_until?}]}`, up to 500. Idempotent on `(caller, source, source_event_id)`: a repeat is a duplicate, and moves `agent_until` on when later. The caller is the authenticated user; the body is closed, so a `user_id`, `content` or any other extra field is a 422

**Access:** a session, or a platform key holding `watcher.signals` (the person's watcher key from `POST /watcher/keys`) or `platform.admin` (`get_activity_caller`, runtime 2.37.0, FR-70). Any other platform key is a 403; the shared `X-API-Key` alone is a 401.

**Response 200:** {accepted, duplicates, extended, rejected}

#### GET /apps/directing/sessions
Directing sessions that start in `[from, to)` (dates `YYYY-MM-DD` or ISO times; default the last 7 days, at most 92), derived when read (§2): a prompt joins the session when it comes within 20 minutes of the session's end so far, and each prompt's end is the agent's last line capped at 20 minutes. Two sources: Claude Code prompts and the agent runs the person started from the Collaborator (`source: "collaborator"`); agent-spawned runs are left out. A reversed or longer range, or a bad bound, is a 422

**Access:** a signed-in session

**Response 200:** {from, to, gap_minutes, sessions: [{start, end, minutes, prompts, projects, sources}]}

#### GET /apps/directing/summary
Directing minutes per local day beside the watcher's tracked minutes (`session_ended` durations), over the last `days` (1–90, default 7) days in `tz` (an IANA name, default UTC; an unknown one is a 422). A session counts on the day it starts. This is the `directing_minutes` shadow: `in_score` is always false, and nothing in the score reads it

**Access:** a signed-in session

**Response 200:** {days, time_zone, daily: [{date, directing_minutes, sessions, prompts, watcher_minutes}], totals: {directing_minutes, sessions, prompts, watcher_minutes}, gap_minutes, in_score}

### Works

What the owner has made, how the works relate, and which plan objectives they serve (`WORK_MODEL_SPEC.md`). A Work holds intent (summary in the owner's words, role, lifecycle), never measurement. Nothing is inferred into it: proposals are derived on demand and written only when the owner confirms them. Refusals are `{error: "work_refused", message}`.

#### GET /apps/works
List Works — every work, its links, its objectives, and the closed vocabularies (`kinds`, `roles`, `statuses`, `relations`)

**Response 200:** works: [{id, name, kind, summary, role, status, started_on, ended_on, url, declared_target, success_criteria, container_id, provenance, created_at, objectives: [{id, name}]}], links: [{id, from_work_id, to_work_id, relation, note}], vocabulary

#### POST /apps/works
Declare a Work — `name` and `summary` required; `kind` (project · product · series · practice · publication · other, default project), `role` (creator · author · maintainer · contributor, default creator), `status` (active · finished · paused · planned, default active), `started_on`/`ended_on` (YYYY-MM-DD), `url`, `declared_target`, `success_criteria` (how you judge it, in your words; told to the planner and to `content.draft`)

**Response 200:** the work (`provenance: "declared"`); 422 on a missing summary or an unknown vocabulary value; 409 when a work of that name exists

#### PATCH /apps/works/{work_id}
Edit a Work — any field of `POST /apps/works`; changed fields are recorded in `work_revisions`, never overwritten silently

**Parameters:** work_id (path): string

**Response 200:** the work; 404 when not yours

#### DELETE /apps/works/{work_id}
Delete a Work, with its links, objective ties and revisions

**Parameters:** work_id (path): string

**Response 200:** deleted, id

#### POST /apps/works/{work_id}/presence
Where a Work is on the web — `{platform, url?, self_description?}`: its header or bio there, in the owner's words. Declared, never crawled; a control and a connection for the resolution check

**Parameters:** work_id (path): string

**Response 200:** the presence entry; 422 without a platform; 404 when the work is not yours

#### PATCH /apps/works/presence/{presence_id}
Edit a presence entry

**Parameters:** presence_id (path): string

**Response 200:** the presence entry; 404 when not yours

#### DELETE /apps/works/presence/{presence_id}
Remove a presence entry

**Parameters:** presence_id (path): string

**Response 200:** deleted, id

#### POST /apps/works/{work_id}/links
Relate two Works — `{to_work_id, relation, note?}`; `relation` is one of built_on · executes · demonstrates · part_of · informs · precedes

**Parameters:** work_id (path): string

**Response 200:** the link; 422 on an unknown relation or a self-link; 409 when it exists; 404 when either work is not yours

#### DELETE /apps/works/links/{link_id}
Remove a relation

**Parameters:** link_id (path): string

**Response 200:** deleted, id

#### PUT /apps/works/{work_id}/objectives
Set the objectives a Work serves — `{objective_ids: [...]}`, replacing the current set; only objectives of the owner's own plans

**Parameters:** work_id (path): string

**Response 200:** work_id, objective_ids; 404 when an objective is not in your plan

#### GET /apps/works/proposals
Work proposals — what the system can already see and asks about: the active MasterPlan's `key_assets`, and the series confirmed in RippleTrace. Reads only; answered, dismissed and already-existing ones drop out

**Response 200:** proposals: [{key, source: "key_asset" | "container", question, evidence, name, summary, kind, role, status, container_id}]

#### POST /apps/works/proposals/confirm
Confirm a proposal — `{key, name?, summary?, kind?, role?, status?}`; the owner's fields replace the suggestion, and a proposal with no description needs a `summary`

**Response 200:** the work (`provenance: "confirmed"`); 404 when the proposal is no longer open; 422 without a summary

#### GET /apps/works/drafts
Drafts — what the agent wrote for you (`content.draft`), newest first, without their text

**Response 200:** drafts: [{id, title, brief, run_id, work_id, work_name, newest_for_work, kind, drop_point_id, sources: [{title, url, platform, kind}], model, created_at, updated_at, words}] — `newest_for_work` is true on the newest draft about each Work. `kind` is null for a document, or a share draft written from a published piece (`linkedin_post`, `short_post`, `meta_description`, `series_footer`), which `drop_point_id` names; its `brief` starts with the point the model read the piece as

#### GET /apps/works/drafts/{draft_id}
One draft, with its text (markdown; sources cited inline as [S1] and listed at the end)

**Parameters:** draft_id (path): string

**Response 200:** the draft with `body`; 404 when not yours

#### PATCH /apps/works/drafts/{draft_id}
Edit a draft's `title` or `body`

**Parameters:** draft_id (path): string

**Response 200:** the draft; 422 on an empty title or body; 404 when not yours

#### DELETE /apps/works/drafts/{draft_id}
Delete a draft

**Parameters:** draft_id (path): string

**Response 200:** deleted, id

#### POST /apps/works/proposals/dismiss
Dismiss a proposal — `{key}`; it is not asked again

**Response 200:** dismissed, key; 404 when the proposal is no longer open

### analytics

#### GET /apps/analytics/kpi-weights
Get Kpi Weights. `weights` is what the master is composed with; `held: true` while the weights are held at the
defaults (`INFINITY_SCORE_MODEL.md` §9.7), and then `is_personalized` is false whatever `adapted_count` says.

**Response 200:** unspecified

#### POST /apps/analytics/kpi-weights/adapt
Adapt Kpi Weights Endpoint. While the weights are held: `{"status": "held", "reason", "weights"}`, nothing written.

**Response 200:** unspecified

#### POST /apps/analytics/linkedin/manual
Ingest Linkedin Manual

**Body:** audience_quality_score: number, comments: number, follows: number, impressions: number (required), likes: number, link_clicks: number, masterplan_id: integer (required), members_reached: number (required), new_followers: number, period_end: string (required), period_start: string (required), period_type: string (required), profile_views: number, scope_id: string | null, scope_type: string (required), search_appearances: number, shares: number, watch_time_minutes: number

**Response 200:** unspecified

#### GET /apps/analytics/masterplan/{masterplan_id}
Get Masterplan Analytics

**Parameters:** masterplan_id (path): integer, period_type (query): string | null, platform (query): string | null, scope_type (query): string | null

**Response 200:** unspecified

#### GET /apps/analytics/masterplan/{masterplan_id}/summary
Get Masterplan Summary

**Parameters:** masterplan_id (path): integer, group_by (query): string | null

**Response 200:** unspecified

#### GET /apps/analytics/policy-thresholds
Get Policy Thresholds

**Response 200:** unspecified

#### POST /apps/analytics/policy-thresholds/adapt
Adapt Policy Thresholds Endpoint

**Response 200:** unspecified

#### GET /apps/analytics/goal-attainment
Get Goal Attainment — resolves the active MasterPlan's declared goal (`goal_value` +
`goal_unit`) against real domain signals. Phase 0: read-only and **not wired into scoring**
(`masterplan_progress` is unchanged). `supported: false` is a normal answer carrying a
`reason` — undeclared goal, unsupported unit, or a degraded domain — and means the existing
formula applies. Only the `tasks` unit resolves today; `supported_units` reports the live set.

**Response 200:** unspecified

#### GET /apps/analytics/goal-attainment/shadow
Get Goal Attainment Shadow Report — what `masterplan_progress` would have been with
attribution-based attainment (hours completed against each objective, `task → strategy →
objective`) blended in by the §5 formula, next to what it was, per score event; plus
`mean_divergence` over rows where attainment was measurable. Records accrue while
`AINDY_MASTERPLAN_GOAL_ATTAINMENT_SHADOW` is on (default on). Nothing here moves a score;
`AINDY_MASTERPLAN_GOAL_ATTAINMENT` (default off) is the flip.

**Parameters:** limit (query): integer

**Response 200:** shadow_enabled, live_enabled, count, measured, mean_divergence, records[]

#### GET /apps/analytics/three-axis
Get Three Axis Snapshot — observability snapshot of the Volume / Worth / Trajectory axes
alongside the (unchanged) `master_score` (three-axis score model, Phase A; measurement only,
does not drive scoring).

**Response 200:** unspecified

#### GET /apps/analytics/three-axis/shadow
Get Three Axis Shadow Report — recent shadow-ledger records (the axes logged next to
`master_score` on each score event) + a mean-per-axis summary (the divergence signal, Phase B).
Records accrue only while `AINDY_INFINITY_THREE_AXIS_SHADOW` is on.

**Parameters:** limit (query): integer

**Response 200:** unspecified

#### GET /apps/analytics/three-axis/advisory
Get Three Axis Advisory Preview — read-only "advisory vs. behavioral" comparison from the
user's current KPIs (three-axis score model, Phase C). Shows what the bounded Worth+Trajectory
blend would make `master_score`. The blend only *moves* the persisted score while
`AINDY_INFINITY_THREE_AXIS_ADVISORY` is on (default off); this preview works either way.

**Response 200:** unspecified

#### POST /apps/analytics/worth/declare
Declare Worth — declare what a task / masterplan / project is worth (the Worth axis's prior).
Upserts per (user, target_type, target_id, **kind**) — one target may hold several kinds of
worth at once, since the same project can be strategically important *and* have monetary
potential.

**Body:** target_type: string (required), declared_value: string | number (required), target_id: string | null, label: string | null, kind: string, note: string | null

`declared_value` is interpreted by `kind`:

| kind | type | accepted values |
|---|---|---|
| `monetary_potential` | number | dollars, >= 0 — genuinely cardinal |
| `intrinsic`, `strategic` | string | `low` \| `moderate` \| `high` \| `critical` |

A number sent for an ordinal kind is **rejected, not coerced** (422): accepting `8` for
`"high"` would reintroduce the false precision the ordinal scale exists to prevent.

**Response 200:** unspecified

#### GET /apps/analytics/worth/declarations
List Worth Declarations — this user's declared-worth entries.

**Parameters:** limit (query): integer

**Response 200:** unspecified

### auth

#### POST /auth/login
Login

**Body:** email: string (required), password: string (required)

**Response 200:** access_token: string (required), token_type: string

#### POST /auth/register
Register

**Body:** email: string (required), password: string (required), username: string | null

**Response 201:** access_token: string (required), token_type: string

### root

#### GET /
Home

**Response 200:** unspecified

## Syscall Reference

### agent

#### sys.v1.agent.execute
Execute an approved AgentRun via the deterministic runtime.

**Status:** stable
**Capabilities:** agent.execute
**Input:** run_id: string (required)
**Output:** run_result: dict (required)

### event

#### sys.v1.event.emit
Emit a SystemEvent on the A.I.N.D.Y. event bus.

**Status:** stable
**Capabilities:** event.emit
**Input:** event_type: string (required), payload: dict
**Output:** unspecified

### flow

#### sys.v1.flow.execute_intent
Top-level intent execution with learned strategy selection.

**Status:** stable
**Capabilities:** flow.execute
**Input:** intent_data: dict (required)
**Output:** intent_result: dict (required)

#### sys.v1.flow.run
Execute a registered flow by name.

**Status:** stable
**Capabilities:** flow.run
**Input:** flow_name: string (required), initial_state: dict
**Output:** unspecified

### job

#### sys.v1.job.submit
Submit a named async job to the automation pipeline.

**Status:** stable
**Capabilities:** job.submit
**Input:** max_attempts: int, payload: dict, source: string, task_name: string (required)
**Output:** log_id: string (required), source: string, task_name: string

### masterplan

#### sys.v1.masterplan.assert_owned
Assert that the given user owns the given MasterPlan.

**Status:** experimental
**Capabilities:** masterplan.read
**Input:** masterplan_id: string (required), user_id: string (required)
**Output:** masterplan_id: string, owned: bool (required)

### memory

#### sys.v1.memory.list
List nodes at a MAS path prefix.

**Status:** experimental
**Capabilities:** memory.list
**Input:** limit: int, path: string (required)
**Output:** count: int (required), nodes: list (required)

#### sys.v1.memory.read
Recall memory nodes for the calling user.

**Status:** stable
**Capabilities:** memory.read
**Input:** limit: int, node_type: string, path: string, query: string, tags: list
**Output:** count: int (required), nodes: list (required)

#### sys.v1.memory.search
Semantic search over user memory nodes.

**Status:** stable
**Capabilities:** memory.search
**Input:** limit: int, path: string, query: string (required)
**Output:** count: int (required), nodes: list (required)

#### sys.v1.memory.trace
Follow the causal chain from a node at a path.

**Status:** experimental
**Capabilities:** memory.trace
**Input:** depth: int, path: string (required)
**Output:** chain: list (required), depth: int (required)

#### sys.v1.memory.tree
Return a hierarchical tree of nodes under a path.

**Status:** experimental
**Capabilities:** memory.tree
**Input:** limit: int, path: string (required)
**Output:** node_count: int (required), tree: dict (required)

#### sys.v1.memory.write
Persist a new memory node.

**Status:** stable
**Capabilities:** memory.write
**Input:** content: string (required), node_type: string, path: string, tags: list
**Output:** node: dict (required), path: string

#### sys.v2.memory.read
Enhanced memory recall with structured field filters (v2).

**Status:** experimental
**Capabilities:** memory.read
**Input:** filters: dict, limit: int, node_type: string, path: string, query: string, tags: list
**Output:** count: int (required), nodes: list (required), version: string

### nodus

#### sys.v1.nodus.execute
Execute a Nodus script via flow-backed orchestration.

**Status:** stable
**Capabilities:** nodus.execute
**Input:** error_policy: string, input_payload: dict, node_max_retries: int, script: string (required), trace_id: string, workflow_type: string
**Output:** nodus_result: dict (required)

### task

#### sys.v1.task.get
Get a task by ID for the current user.

**Status:** experimental
**Capabilities:** task.read
**Input:** task_id: integer (required), user_id: string
**Output:** task: dict (required)

#### sys.v1.task.get_user_tasks
Return the minimal task snapshot analytics needs for scoring.

**Status:** experimental
**Capabilities:** task.read
**Input:** user_id: string
**Output:** tasks: array[unspecified] (required)

#### sys.v1.task.queue_automation
Update task automation settings and queue task automation.

**Status:** experimental
**Capabilities:** task.write
**Input:** automation_config: dict, automation_type: string, reason: string, task_id: integer (required), user_id: string
**Output:** automation_task_trigger_result: dict (required)

### Worldview

#### GET /apps/positions
Positions Overview Route

WORLDVIEW_AND_KNOWLEDGE_SPEC phases A and D. `challenges` are questions, one per held position that something written
later pushes against: {id, why, earlier, later}, both positions as below. The caller's positions: `proposed` (waiting for a decision), `held`, `abandoned`
(kept, never deleted), each {id, statement, status, source (writing | stated), first_stated, last_developed, pieces,
evidence: [{quote, piece_title, piece_url, memory_node_id, published_on}], decided_at}; and `denied_count`, `skipped_count`, `pieces_read` (published pieces read for positions, phase B). A proposal a question covers is in `challenges` only; an abandoned position also
has `replaced_by` (the later statement, or null). In `challenges` and `proposed`, evidence also has `context`: the quote with
the text around it in the piece, or null. Never part of a score.

**Response 200:** `{challenges, proposed, held, abandoned, denied_count, skipped_count, pieces_read}`

#### POST /apps/positions
Positions State Route

**Body:** statement: string (one sentence, 300 at most)

A position the caller states is held at once; their word outranks an earlier denial of the same position. 422 for an
empty statement.

**Response 200:** the position

#### POST /apps/positions/challenges/{challenge_id}/decide
Positions Challenge Route

**Parameters:** challenge_id (path): string

**Body:** decision: string (changed | both | earlier), statement: string (optional, 300 at most: the later position in
the caller's own words, held in place of the words it was read as; 422 with `earlier`)

Answers a question. `changed`: the earlier position is abandoned (kept) and the later one held. `both`: both are held.
`earlier`: only the earlier one; a later one that was a proposal is skipped. 422 for an unknown decision or a question no
longer open; 404 for one that is not the caller's.

**Response 200:** `{id, decision, earlier, later}`

#### POST /apps/positions/{position_id}/decide
Positions Decide Route

**Parameters:** position_id (path): string

**Body:** decision: string (held | denied | skipped)

Decides a proposal; a denied one is never proposed or used again, reworded or not. 422 for a position that is not a
proposal or an unknown decision; 404 for one that is not the caller's.

**Response 200:** the position

#### POST /apps/positions/{position_id}/reword
Positions Reword Route

**Parameters:** position_id (path): string

**Body:** statement: string (one sentence, 300 at most)

Puts a proposed or held position in the caller's own words and holds it; its evidence and dates stay. Open questions about
the old words are dropped and the position is compared again. 422 for an empty statement, one the caller already has as
another position, or a position that is neither proposed nor held; 404 for one that is not the caller's.

**Response 200:** the position

#### POST /apps/positions/{position_id}/abandon
Positions Abandon Route

**Parameters:** position_id (path): string

A held position the caller no longer holds; kept. 422 unless it is held.

**Response 200:** the position

#### POST /apps/positions/{position_id}/hold
Positions Hold Route

**Parameters:** position_id (path): string

Holds an abandoned position again. 422 unless it is abandoned.

**Response 200:** the position
