import { authRequest } from "./_core.js";
import { ROUTES } from "./_routes.js";

export function runResearch(query, summary) {
  return authRequest(ROUTES.SEARCH.RESEARCH_QUERY, {
    method: "POST",
    body: JSON.stringify({ query, summary }),
  });
}

/**
 * Record a feedback signal against one search result.
 *
 * Fire-and-forget by contract: the caller must never await this in a path that affects what
 * the user sees. Feedback is telemetry — a failure to record it is not a failure the user
 * should ever learn about, and must not delay or block navigating to the result.
 *
 * Idempotent server-side per (user, query, result_ref, signal), so repeat clicks are safe.
 */
export function recordSearchFeedback(query, resultRef, signal) {
  return authRequest(ROUTES.SEARCH.FEEDBACK, {
    method: "POST",
    body: JSON.stringify({ query, result_ref: resultRef, signal }),
  });
}

export function getSearchHistory(searchType = null, limit = 25) {
  const params = new URLSearchParams({ limit: String(limit) });
  if (searchType) params.append("search_type", searchType);
  return authRequest(`${ROUTES.SEARCH.HISTORY}?${params.toString()}`, { method: "GET" });
}

export function getSearchHistoryItem(historyId) {
  return authRequest(ROUTES.SEARCH.HISTORY_ITEM(historyId), { method: "GET" });
}

export function deleteSearchHistoryItem(historyId) {
  return authRequest(ROUTES.SEARCH.HISTORY_ITEM(historyId), { method: "DELETE" });
}

export function runLeadGen(query) {
  return authRequest(`${ROUTES.SEARCH.LEAD_GEN}?query=${encodeURIComponent(query)}`, {
    method: "POST",
  });
}

// ── Leads + outreach (the Search Execution Layer) ─────────────────────────────────────
//
// Persisted leads are what `runLeadGen` saved; outreach acts on them behind the server-side
// gate. `channel=email` sends REAL mail only when the server has AINDY_SEARCH_OUTREACH_SEND
// on AND the lead carries a hand-entered contact — the UI never decides that, it only shows
// the outcome the server reports (drafted | queued | sent | failed). A `sent` action cannot be
// reverted; the server refuses and the UI does not offer it.

export function listLeads() {
  return authRequest(ROUTES.SEARCH.LEADS, { method: "GET" });
}

/** `contactEmail` null or "" clears the contact. 422 if it is not an email address. */
export function setLeadContact(leadId, contactEmail) {
  return authRequest(ROUTES.SEARCH.LEAD_CONTACT(leadId), {
    method: "PATCH",
    body: JSON.stringify({ contact_email: contactEmail || null }),
  });
}

/** Dry run: which leads WOULD be actioned and why the rest are gated. Persists nothing. */
export function previewLeadActions() {
  return authRequest(`${ROUTES.SEARCH.LEAD_EXECUTE}?apply=false`, { method: "POST" });
}

export function executeLeadActions(channel = "draft") {
  const params = new URLSearchParams({ apply: "true", channel });
  return authRequest(`${ROUTES.SEARCH.LEAD_EXECUTE}?${params.toString()}`, { method: "POST" });
}

export function revertLeadAction(actionId) {
  return authRequest(ROUTES.SEARCH.LEAD_EXECUTE_REVERT, {
    method: "POST",
    body: JSON.stringify({ action_id: actionId }),
  });
}

export function listLeadActions(limit = 20) {
  return authRequest(`${ROUTES.SEARCH.LEAD_ACTIONS}?limit=${limit}`, { method: "GET" });
}

export function analyzeSeo(content, title, targetKeywords) {
  // Both extras are optional and omitted when empty, so the request stays byte-identical to
  // the previous one for callers that do not pass them.
  const body = { content };
  if (title) body.title = title;
  if (targetKeywords?.length) body.target_keywords = targetKeywords;
  return authRequest(ROUTES.SEARCH.ANALYZE_SEO, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function generateMeta(content, title) {
  // The title is sent so the description keeps its framing; omitted when empty.
  const body = { content };
  if (title) body.title = title;
  return authRequest(ROUTES.SEARCH.GENERATE_META, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function generateTitles(content, currentTitle, targetKeywords) {
  return authRequest(ROUTES.SEARCH.GENERATE_TITLE, {
    method: "POST",
    body: JSON.stringify({
      text: content,
      current_title: currentTitle || null,
      target_keywords: targetKeywords || null,
    }),
  });
}

// ── What the article answers, and links to your own pieces (ARTICLE_ANSWERS_SPEC phase A) ──
//
// App-owned routes not in ui-kit's ROUTES, so the full /apps path is written directly. Both run a
// model or several embedding calls (18-30 s measured on 2026-11-08), past ui-kit's default 30 s, so
// each asks for its own timeout (FR-47). They run on a button, never on typing.
export const ARTICLE_ANSWERS_TIMEOUT_MS = 150_000;

export function getArticleAnswers(content, title) {
  const body = { text: content };
  if (title) body.title = title;
  return authRequest("/apps/seo/answers", {
    method: "POST",
    body: JSON.stringify(body),
    timeoutMs: ARTICLE_ANSWERS_TIMEOUT_MS,
  });
}

// What the draft claims, and what each claim leans on (ARTICLE_ANSWERS_SPEC §4, phase D1). Claims about
// your Works are checked against your facts and denied claims; the rest are sourced or not by the
// draft's own links. Information only. A gpt-5.5 call, so the same long timeout as the answers.
export function getArticleClaims(content, title) {
  const body = { text: content };
  if (title) body.title = title;
  return authRequest("/apps/seo/claims", {
    method: "POST",
    body: JSON.stringify(body),
    timeoutMs: ARTICLE_ANSWERS_TIMEOUT_MS,
  });
}

// The draft's structure (ARTICLE_ANSWERS_SPEC §5, phase D2). Free and fast: called after every analysis.
// `series` names one of your confirmed series; without it the series comes from the title's prefix.
export function getStructure(content, title, series) {
  const body = { text: content };
  if (title) body.title = title;
  if (series) body.series = series;
  return authRequest("/apps/seo/structure", { method: "POST", body: JSON.stringify(body) });
}

// What's the structure? The patterns named by a model (one gpt-5.5 call, 20-50 s), on a button.
export function getStructurePatterns(content, title) {
  const body = { text: content };
  if (title) body.title = title;
  return authRequest("/apps/seo/structure/patterns", {
    method: "POST",
    body: JSON.stringify(body),
    timeoutMs: ARTICLE_ANSWERS_TIMEOUT_MS,
  });
}

export function getOwnLinks(content, title) {
  const body = { text: content };
  if (title) body.title = title;
  return authRequest("/apps/seo/own_links", {
    method: "POST",
    body: JSON.stringify(body),
    timeoutMs: ARTICLE_ANSWERS_TIMEOUT_MS,
  });
}

export function suggestSeoImprovements(content, title, targetKeywords) {
  const body = { content };
  if (title) body.title = title;
  if (targetKeywords?.length) body.target_keywords = targetKeywords;
  return authRequest(ROUTES.SEARCH.SUGGEST_IMPROVEMENTS, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

// ── Drafts ────────────────────────────────────────────────────────────────────────────
//
// A draft holds its own content, title and target keywords, so `analyzeDraft` sends no body
// beyond the knob: two analyses of one draft are guaranteed to have been measured against the
// same targets, which is what makes them comparable.

export function listDrafts() {
  return authRequest(ROUTES.SEARCH.DRAFTS, { method: "GET" });
}

export function createDraft(payload) {
  return authRequest(ROUTES.SEARCH.DRAFTS, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getDraft(draftId) {
  return authRequest(`${ROUTES.SEARCH.DRAFTS}/${draftId}`, { method: "GET" });
}

export function updateDraft(draftId, payload) {
  return authRequest(`${ROUTES.SEARCH.DRAFTS}/${draftId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deleteDraft(draftId) {
  return authRequest(`${ROUTES.SEARCH.DRAFTS}/${draftId}`, { method: "DELETE" });
}

export function analyzeDraft(draftId) {
  return authRequest(`${ROUTES.SEARCH.DRAFTS}/${draftId}/analyze`, {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export function pruneDraftAnalyses(draftId, analysisIds) {
  return authRequest(`${ROUTES.SEARCH.DRAFTS}/${draftId}/prune`, {
    method: "POST",
    body: JSON.stringify({ analysis_ids: analysisIds }),
  });
}

// ── The agent's proposals for a draft (AGENT_DOMAIN_ACCESS_SPEC §11.1) ──────────────────────────────────────────────
// A new title, or a phrase to link to one of your own pieces. Accepting applies it to the saved draft.
export function getDraftProposals(draftId) {
  return authRequest(`${ROUTES.SEARCH.DRAFTS}/${draftId}/proposals`, { method: "GET" });
}

export function acceptSeoProposal(proposalId) {
  return authRequest(`${ROUTES.SEARCH.SEO_PROPOSALS}/${proposalId}/accept`, { method: "POST" });
}

export function dismissSeoProposal(proposalId, note = null) {
  return authRequest(`${ROUTES.SEARCH.SEO_PROPOSALS}/${proposalId}/dismiss`, { method: "POST", body: JSON.stringify({ note }) });
}

export function getWaitingSeoProposals() {
  return authRequest(`${ROUTES.SEARCH.SEO_PROPOSALS}/waiting`, { method: "GET" });
}
