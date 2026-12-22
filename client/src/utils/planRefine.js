import { safeMap } from "./safe";

// Text for the plan's refinements (MASTERPLAN_REFINE_VS_REVISE_SPEC §7.2), shared by the review and its history.

// A staged change is the server's change plus `label` and `key`, which are only for the page and never sent.
const PAGE_ONLY = new Set(["label", "key", "proposal_id"]);

export function forServer(staged) {
  return safeMap(staged || [], (c) => Object.fromEntries(Object.entries(c).filter(([k]) => !PAGE_ONLY.has(k))));
}

// The agent's proposals a review accepts: the staged changes that came from one.
export function proposalIdsOf(staged) {
  return safeMap(staged || [], (c) => c.proposal_id).filter(Boolean);
}

// How a proposal reads, and its change as the review stages it. `names` maps ids to names on the plan.
export function describeProposal(p, names = {}) {
  const c = p?.change || {};
  if (p?.kind === "conclude_strategy") {
    const outcome = String(c.outcome || "").replace(/_/g, " ");
    return `Conclude "${names[c.strategy_id] || "a strategy"}": ${outcome}`;
  }
  const where = names[c.objective_id] ? ` to ${names[c.objective_id]}` : "";
  const tasks = (c.tasks || []).length;
  return `Add strategy "${c.name}"${where}${tasks ? ` with ${tasks} ${tasks === 1 ? "task" : "tasks"}` : ""}`;
}

export function stagedFromProposal(p, names = {}) {
  return { ...(p?.change || {}), proposal_id: p?.id, label: `${describeProposal(p, names)} (proposed by the agent)` };
}

export const TRIGGER = { owner: null, phase_advance: "after a phase closed", pace: "from the pace", divergence: "divergence",
  agent: "proposed by the agent" };

function named(x, none) {
  return x?.name || none;
}

export function describeChange(c) {
  const label = c.label || "";
  switch (c.kind) {
    case "strategy_added": return `Added the strategy "${label}"`;
    case "strategy_started": return `Started "${label}"`;
    case "strategy_concluded": return `Concluded "${label}"`;
    case "strategy_abandoned": return `Abandoned "${label}"`;
    case "strategy_displaced": return `Set aside "${label}"`;
    case "strategy_objective_changed":
      return `"${label}" now serves ${named(c.to, "no objective")} (was ${named(c.from, "none")})`;
    case "strategy_phase_changed": return `Moved "${label}" to ${named(c.to, "no phase")} (was ${named(c.from, "none")})`;
    case "strategy_renamed": return `Renamed or redescribed "${label}"`;
    case "task_added": return `Added the task "${label}"${c.to?.strategy ? ` to "${c.to.strategy.name}"` : ""}`;
    case "task_removed": return `Removed the task "${label}"`;
    case "tasks_attached": {
      const n = c.to?.task_ids?.length || 0;
      return `${n} ${n === 1 ? "task" : "tasks"} joined "${label}"`;
    }
    case "task_promoted": return `A task became the strategy "${label}"`;
    case "phase_closed": return `Closed the phase "${label}"`;
    case "phase_opened": return `Opened the phase "${label}"`;
    case "phase_reopened": return `Reopened the phase "${label}"`;
    case "target_date_moved": return `Moved the target date to ${String(c.to || "").slice(0, 10)}`;
    default: return `${c.kind}: ${label}`;
  }
}

