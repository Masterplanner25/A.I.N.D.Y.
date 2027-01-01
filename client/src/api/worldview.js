import { authRequest } from "./_core.js";

// Worldview (WORLDVIEW_AND_KNOWLEDGE_SPEC): the positions you hold. Proposed from your writing or stated by you, and
// decided only by you. Never part of a score.
export function getPositions() {
  return authRequest("/apps/positions");
}

export function statePosition(statement) {
  return authRequest("/apps/positions", { method: "POST", body: JSON.stringify({ statement }) });
}

// held | denied (never proposed or used again) | skipped
export function decidePosition(id, decision) {
  return authRequest(`/apps/positions/${encodeURIComponent(id)}/decide`, {
    method: "POST",
    body: JSON.stringify({ decision }),
  });
}

// Where later writing pushes against a position you hold: changed (the earlier one is given up) | both | earlier
export function decideChallenge(id, decision) {
  return authRequest(`/apps/positions/challenges/${encodeURIComponent(id)}/decide`, {
    method: "POST",
    body: JSON.stringify({ decision }),
  });
}

export function abandonPosition(id) {
  return authRequest(`/apps/positions/${encodeURIComponent(id)}/abandon`, { method: "POST" });
}

export function holdPositionAgain(id) {
  return authRequest(`/apps/positions/${encodeURIComponent(id)}/hold`, { method: "POST" });
}
