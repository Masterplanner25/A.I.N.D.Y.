import { authRequest } from "./_core.js";

// Goals: what you are working toward, above any one plan (GOALS_LAYER_SPEC). Proposals from your plan act on nothing
// until you confirm them.
export function getGoalsOverview() {
  return authRequest("/apps/goals/overview");
}

// The person's active goals, highest priority first. A plain read: unlike the overview, it never makes proposals.
export function listActiveGoals() {
  return authRequest("/apps/goals");
}

export function confirmGoal(id, edits = {}) {
  return authRequest(`/apps/goals/${encodeURIComponent(id)}/confirm`, { method: "POST", body: JSON.stringify(edits) });
}

export function dropGoal(id) {
  return authRequest(`/apps/goals/${encodeURIComponent(id)}/drop`, { method: "POST" });
}

export function updateGoal(id, edits) {
  return authRequest(`/apps/goals/${encodeURIComponent(id)}`, { method: "PATCH", body: JSON.stringify(edits) });
}

// A target (number, unit, date) is shown only: it never makes a stated goal measured (owner, 2026-11-11).
export function createGoal({ name, description, objectiveIds = [], priority = 0.5, targetValue, unit, targetDate }) {
  return authRequest("/apps/goals", {
    method: "POST",
    body: JSON.stringify({
      name,
      description: description || null,
      objective_ids: objectiveIds,
      priority,
      target_value: targetValue ?? null,
      unit: unit || null,
      target_date: targetDate || null,
    }),
  });
}

// GOALS_LAYER_SPEC §11.2: an amount earned (or, negative, lost) since the last check-in, against a goal measured by a
// number. The goal's value is the sum of its check-ins.
// CAPACITY_AND_RUNWAY_SPEC §6.1: a money goal's check-in may carry a runway reading (both numbers or neither).
export function checkInGoal(id, { amount, recordedOn, note, liquidBalance, monthlyBurn }) {
  const runway = liquidBalance !== undefined && monthlyBurn !== undefined
    ? { liquid_balance: liquidBalance, monthly_burn: monthlyBurn }
    : {};
  return authRequest(`/apps/goals/${encodeURIComponent(id)}/check-ins`, {
    method: "POST",
    body: JSON.stringify({ amount, recorded_on: recordedOn || null, note: note || null, ...runway }),
  });
}
