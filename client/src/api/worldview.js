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

// Put a proposed or held position in your own words; it is then held, with the evidence it had.
export function rewordPosition(id, statement) {
  return authRequest(`/apps/positions/${encodeURIComponent(id)}/reword`, {
    method: "POST",
    body: JSON.stringify({ statement }),
  });
}

// Where later writing pushes against a position you hold: changed (the earlier one is given up) | both | earlier.
// With a statement, the later one is held in those words.
export function decideChallenge(id, decision, statement) {
  return authRequest(`/apps/positions/challenges/${encodeURIComponent(id)}/decide`, {
    method: "POST",
    body: JSON.stringify(statement ? { decision, statement } : { decision }),
  });
}

export function abandonPosition(id) {
  return authRequest(`/apps/positions/${encodeURIComponent(id)}/abandon`, { method: "POST" });
}

export function holdPositionAgain(id) {
  return authRequest(`/apps/positions/${encodeURIComponent(id)}/hold`, { method: "POST" });
}
