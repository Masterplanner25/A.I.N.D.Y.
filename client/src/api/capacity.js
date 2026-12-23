import { authRequest } from "./_core.js";

// Capacity and runway (CAPACITY_AND_RUNWAY_SPEC): dated readings of what you can spend and what goes out each month.
// Runway is derived from them and is never part of a score.
export function getCapacity() {
  return authRequest("/apps/capacity");
}

export function recordCapacity({ liquidBalance, monthlyBurn, currency, scope, asOf, note }) {
  return authRequest("/apps/capacity", {
    method: "POST",
    body: JSON.stringify({
      liquid_balance: liquidBalance,
      monthly_burn: monthlyBurn,
      currency: currency || null,
      scope: scope || null,
      as_of: asOf || null,
      note: note || null,
    }),
  });
}

export function deleteCapacityReading(id) {
  return authRequest(`/apps/capacity/${encodeURIComponent(id)}`, { method: "DELETE" });
}
