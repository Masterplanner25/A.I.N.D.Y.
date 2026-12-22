import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

// MASTERPLAN_REFINE_VS_REVISE_SPEC §7.11 (owner, 2026-12-21): the agent proposes, the owner answers on the plan map.
// Accepting stages the change in the review with the agent's why as the reason to edit (decision 1); a phase or pace
// proposal opens the same review (decision 6); the Collaborator shows how many wait.

afterEach(() => {
  vi.resetModules();
  vi.clearAllMocks();
  vi.doUnmock("../api/masterplan.js");
  vi.doUnmock("../api/goals.js");
  vi.doUnmock("../api/tasks.js");
  vi.doUnmock("../api/search.js");
  vi.doUnmock("../api/rippletrace.js");
});

const LAYER = {
  objectives: [{ id: "o1", name: "Platform Enablement" }],
  phases: [{ id: "p1", name: "Foundation Building" }],
  strategies: [{ id: "s1", name: "Build Intellectual Property", status: "active", objective_id: "o1", phase_id: "p1" }],
  strategy_task_counts: {},
};
const NEW = {
  id: "pr1", kind: "new_strategy", why: "No strategy reaches partners.", on_rule_card: false,
  change: { op: "add_strategy", name: "Partner with platforms", objective_id: "o1", phase_id: "p1", origin: "planned",
    tasks: [{ name: "Draft the pitch" }] },
};
const CONCLUDE = {
  id: "pr2", kind: "conclude_strategy", why: "Nothing moved in six weeks.", on_rule_card: false,
  change: { op: "conclude", strategy_id: "s1", outcome: "inconclusive" },
};

async function renderMap({ proposals = [NEW, CONCLUDE], seed = null } = {}) {
  const api = {
    getStrategyLayer: vi.fn().mockResolvedValue(LAYER),
    getRefinements: vi.fn().mockResolvedValue({ refinements: [] }),
    refinePlan: vi.fn().mockResolvedValue({ refinement: {}, applied: 2, failed: null }),
    getPlanProposals: vi.fn().mockResolvedValue({ proposals }),
    dismissPlanProposal: vi.fn().mockResolvedValue({ status: "dismissed" }),
  };
  vi.doMock("../api/masterplan.js", () => api);
  vi.doMock("../api/goals.js", () => ({ getGoalsOverview: vi.fn().mockResolvedValue({ goals: [] }) }));
  vi.doMock("../api/tasks.js", () => ({ getTasks: vi.fn().mockResolvedValue([]) }));
  const { default: PlanMap } = await import("../components/app/PlanMap.jsx");
  const onApplied = vi.fn();
  render(<PlanMap planId={10} seed={seed} onApplied={onApplied} />);
  await screen.findAllByTestId("plan-map-objective");
  return { api, onApplied };
}

describe("the agent's proposals on the plan map", () => {
  it("shows each beside what it changes, and changes nothing until accepted and confirmed", async () => {
    const { api, onApplied } = await renderMap();
    const cards = await screen.findAllByTestId("plan-proposal");
    expect(cards).toHaveLength(2);
    expect(screen.getByTestId("plan-proposals-count").textContent).toContain("2 changes");
    // The conclude sits on its strategy; the new strategy under its objective.
    const strategy = screen.getAllByTestId("plan-map-strategy")[0];
    expect(within(strategy).getByTestId("plan-proposal").textContent).toContain('Conclude "Build Intellectual Property"');
    const card = cards.find((c) => c.textContent.includes("Partner with platforms"));
    expect(card.textContent).toContain("Draft the pitch");
    expect(api.refinePlan).not.toHaveBeenCalled();

    fireEvent.click(within(card).getByRole("button", { name: "Accept into the review" }));
    const bar = await screen.findByTestId("review-bar");
    expect(within(bar).getByTestId("staged-change").textContent).toContain("(proposed by the agent)");
    // The agent's why is offered as the reason, for the owner to keep or rewrite.
    expect(within(bar).getByLabelText("Why the plan is changing").value).toBe("No strategy reaches partners.");
    fireEvent.change(within(bar).getByLabelText("Why the plan is changing"), { target: { value: "Partners are the gap." } });
    fireEvent.click(within(bar).getByRole("button", { name: "Confirm changes" }));

    await waitFor(() => expect(api.refinePlan).toHaveBeenCalledTimes(1));
    expect(api.refinePlan).toHaveBeenCalledWith(10, {
      reason: "Partners are the gap.",
      changes: [NEW.change],
      proposalIds: ["pr1"],
    });
    await waitFor(() => expect(onApplied).toHaveBeenCalled());
  });

  it("dismisses with a note the agent is shown", async () => {
    const { api } = await renderMap({ proposals: [NEW] });
    const card = await screen.findByTestId("plan-proposal");
    fireEvent.click(within(card).getByRole("button", { name: "Dismiss" }));
    fireEvent.change(within(card).getByLabelText("Why not (optional, the agent sees it)"), { target: { value: "not yet" } });
    fireEvent.click(within(card).getByRole("button", { name: "Dismiss" }));
    await waitFor(() => expect(api.dismissPlanProposal).toHaveBeenCalledWith(10, "pr1", "not yet"));
    await waitFor(() => expect(screen.queryByTestId("plan-proposal")).toBeNull());
  });

  it("leaves a conclude the rule also asks for to the rule's card", async () => {
    await renderMap({ proposals: [{ ...CONCLUDE, on_rule_card: true }] });
    await screen.findByTestId("plan-map");
    expect(screen.queryByTestId("plan-proposal")).toBeNull();
  });

  it("opens the review from a phase proposal, with its change staged and its evidence kept", async () => {
    const seed = {
      id: "phase-1", trigger: "phase_advance", evidence: { work_complete: true }, reason: "Foundation is done.",
      changes: [{ op: "close_phase", phase_id: "p1", label: 'Close the phase "Foundation Building"' }],
    };
    const { api } = await renderMap({ proposals: [], seed });
    const bar = await screen.findByTestId("review-bar");
    expect(within(bar).getByTestId("staged-change").textContent).toContain('Close the phase "Foundation Building"');
    fireEvent.click(within(bar).getByRole("button", { name: "Confirm changes" }));
    await waitFor(() => expect(api.refinePlan).toHaveBeenCalledWith(10, {
      reason: "Foundation is done.",
      changes: [{ op: "close_phase", phase_id: "p1" }],
      trigger: "phase_advance",
      evidence: { work_complete: true },
    }));
  });
});

describe("the Collaborator's count", () => {
  it("says how many wait and where to answer them", async () => {
    vi.doMock("../api/masterplan.js", () => ({ getWaitingPlanProposals: vi.fn().mockResolvedValue({ waiting: 2 }) }));
    vi.doMock("../api/search.js", () => ({ getWaitingSeoProposals: vi.fn().mockResolvedValue({ waiting: 0 }) }));
    vi.doMock("../api/rippletrace.js", () => ({ getWaitingRippleProposals: vi.fn().mockResolvedValue({ waiting: 0 }) }));
    const { default: PlanProposalsNotice } = await import("../components/app/PlanProposalsNotice.jsx");
    render(<MemoryRouter><PlanProposalsNotice /></MemoryRouter>);
    const notice = await screen.findByTestId("plan-proposals-waiting");
    expect(notice.textContent).toContain("2 changes");
    expect(within(notice).getByRole("link").getAttribute("href")).toBe("/masterplan");
  });

  it("says nothing when none wait", async () => {
    vi.doMock("../api/masterplan.js", () => ({ getWaitingPlanProposals: vi.fn().mockResolvedValue({ waiting: 0 }) }));
    vi.doMock("../api/search.js", () => ({ getWaitingSeoProposals: vi.fn().mockResolvedValue({ waiting: 0 }) }));
    vi.doMock("../api/rippletrace.js", () => ({ getWaitingRippleProposals: vi.fn().mockResolvedValue({ waiting: 0 }) }));
    const { default: PlanProposalsNotice } = await import("../components/app/PlanProposalsNotice.jsx");
    const { container } = render(<MemoryRouter><PlanProposalsNotice /></MemoryRouter>);
    await new Promise((r) => setTimeout(r, 0));
    expect(container.textContent).toBe("");
  });

  it("counts the SEO drafts' proposals too, with their own link", async () => {
    vi.doMock("../api/masterplan.js", () => ({ getWaitingPlanProposals: vi.fn().mockResolvedValue({ waiting: 0 }) }));
    vi.doMock("../api/search.js", () => ({ getWaitingSeoProposals: vi.fn().mockResolvedValue({ waiting: 1 }) }));
    vi.doMock("../api/rippletrace.js", () => ({ getWaitingRippleProposals: vi.fn().mockResolvedValue({ waiting: 3 }) }));
    const { default: PlanProposalsNotice } = await import("../components/app/PlanProposalsNotice.jsx");
    render(<MemoryRouter><PlanProposalsNotice /></MemoryRouter>);
    const seo = await screen.findByTestId("seo-proposals-waiting");
    expect(seo.textContent).toContain("a change to your SEO drafts");
    expect(within(seo).getByRole("link").getAttribute("href")).toBe("/search/seo");
    const ripple = screen.getByTestId("ripple-proposals-waiting");
    expect(ripple.textContent).toContain("3 changes about your published pieces");
    expect(within(ripple).getByRole("link").getAttribute("href")).toBe("/rippletrace");
  });
});
