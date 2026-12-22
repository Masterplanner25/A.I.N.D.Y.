// Genesis progress lives server-side, but the session id is what lets us find it again after
// a navigation. Persist it so returning to the page resumes instead of starting over. Shared so
// "Revise this plan" on the MasterPlan page can open Genesis on the session it just made.
const SESSION_STORAGE_KEY = "aindy.genesis.session_id";

export function readStoredSessionId() {
  try {
    const raw = window.localStorage.getItem(SESSION_STORAGE_KEY);
    return raw ? Number(raw) || null : null;
  } catch {
    return null; // storage blocked (private mode / embedded) — resume simply won't apply
  }
}

export function writeStoredSessionId(sessionId) {
  try {
    if (sessionId == null) window.localStorage.removeItem(SESSION_STORAGE_KEY);
    else window.localStorage.setItem(SESSION_STORAGE_KEY, String(sessionId));
  } catch {
    /* non-fatal: resume is a convenience, not a requirement */
  }
}

// MASTERPLAN_REFINE_VS_REVISE_SPEC §7.3. What the owner has chosen for a revise, and whether
// every live strategy under a dropped objective has an answer (the lock refuses until it does).
export function reviseChoicesReady(preview, choices) {
  if (!preview) return false;
  const objectives = Array.isArray(preview.objectives) ? preview.objectives : [];
  const strategies = Array.isArray(preview.strategies) ? preview.strategies : [];
  const keptAs = (objectiveId) => {
    const chosen = choices?.objectives || {};
    if (objectiveId in chosen) return chosen[objectiveId];
    return objectives.find((o) => o.id === objectiveId)?.kept_as ?? null;
  };
  return strategies.every((s) => {
    if (!s.objective_id || keptAs(s.objective_id)) return true;
    return Boolean(choices?.strategies?.[s.id]);
  });
}
