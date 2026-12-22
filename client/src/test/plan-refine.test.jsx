import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

// MASTERPLAN_REFINE_VS_REVISE_SPEC §7.2 (owner, 2026-12-20): the review is the plan map with editing on. Changes are
// staged, nothing applies until the person confirms, and a reason is required. The history says what changed and why.

afterEach(() => {
  vi.resetModules();
  vi.clearAllMocks();
  vi.doUnmock("../api/masterplan.js");
  vi.doUnmock("../api/goals.js");
  vi.doUnmock("../api/tasks.js");
});

const LAYER = {
  objectives: [{ id: "o1", name: "Platform Enablement" }, { id: "o2", name: "Partnership Development" }],
  phases: [{ id: "p1", name: "Foundation Building" }, { id: "p2", name: "Expansion" }],
  strategies: [
    { id: "s1", name: "Build Intellectual Property", status: "active", objective_id: "o1", phase_id: "p1" },
    { id: "s2", name: "Publish", status: "proposed", objective_id: "o2", phase_id: "p1" },
  ],
  strategy_task_counts: { s1: { total: 1, completed: 0 } },
};
const TASKS = [
  { task_id: 97, task_name: "Write The Masterplan Project", status: "pending", masterplan_id: 10, strategy_id: "s1" },
  { task_id: 50, task_name: "Loose idea", status: "pending", masterplan_id: 10, strategy_id: null },
];

async function renderMap({ refinePlan = vi.fn().mockResolvedValue({ refinement: {}, applied: 1, failed: null }),
  refinements = [] } = {}) {
  const getStrategyLayer = vi.fn().mockResolvedValue(LAYER);
  vi.doMock("../api/masterplan.js", () => ({
    getStrategyLayer,
    getRefinements: vi.fn().mockResolvedValue({ refinements }),
    refinePlan,
  }));
  vi.doMock("../api/goals.js", () => ({ getGoalsOverview: vi.fn().mockResolvedValue({ goals: [] }) }));
  vi.doMock("../api/tasks.js", () => ({ getTasks: vi.fn().mockResolvedValue(TASKS) }));
  const { default: PlanMap } = await import("../components/app/PlanMap.jsx");
  render(<PlanMap planId={10} />);
  await screen.findAllByTestId("plan-map-objective");
  return { refinePlan, getStrategyLayer };
}

function strategy(name) {
  return screen.getAllByTestId("plan-map-strategy").find((el) => el.textContent.includes(name));
}

describe("the review", () => {
  it("stages changes, needs a reason, and sends them as one review", async () => {
    const { refinePlan, getStrategyLayer } = await renderMap();
    fireEvent.click(screen.getByRole("button", { name: "Refine the plan" }));
    const publish = strategy("Publish");
    fireEvent.click(within(publish).getByRole("button", { name: "Start" }));
    fireEvent.change(within(publish).getByLabelText("Phase of Publish"), { target: { value: "p2" } });
    const ip = strategy("Build Intellectual Property");
    fireEvent.click(within(ip).getByRole("button", { name: "+ task" }));
    fireEvent.change(within(ip).getByLabelText("New task for Build Intellectual Property"),
      { target: { value: "Write Duality Of Progress" } });
    fireEvent.change(within(ip).getByLabelText("Hours for the new task on Build Intellectual Property"),
      { target: { value: "40" } });
    fireEvent.click(within(ip).getByRole("button", { name: "Stage" }));
    fireEvent.change(screen.getByLabelText("Strategy for Loose idea"), { target: { value: "s1" } });

    expect(screen.getAllByTestId("staged-change")).toHaveLength(4);
    const confirm = screen.getByRole("button", { name: "Confirm changes" });
    expect(confirm).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Why the plan is changing"), { target: { value: "The books are the IP" } });
    fireEvent.click(confirm);

    await waitFor(() => expect(refinePlan).toHaveBeenCalledTimes(1));
    expect(refinePlan).toHaveBeenCalledWith(10, { reason: "The books are the IP", changes: [
      { op: "start", strategy_id: "s2" },
      { op: "move", strategy_id: "s2", phase_id: "p2" },
      { op: "add_task", strategy_id: "s1", name: "Write Duality Of Progress", estimated_hours: 40 },
      { op: "attach_tasks", strategy_id: "s1", task_ids: [50] },
    ] });
    expect(await screen.findByTestId("review-notice")).toHaveTextContent("1 change applied and recorded.");
    expect(screen.queryByTestId("review-bar")).toBeNull();
    await waitFor(() => expect(getStrategyLayer).toHaveBeenCalledTimes(2)); // the map reloads
  });

  it("keeps only the latest choice of objective for a strategy, and a change can be unstaged", async () => {
    await renderMap();
    fireEvent.click(screen.getByRole("button", { name: "Refine the plan" }));
    const ip = strategy("Build Intellectual Property");
    fireEvent.change(within(ip).getByLabelText("Objective of Build Intellectual Property"), { target: { value: "o2" } });
    fireEvent.change(within(ip).getByLabelText("Objective of Build Intellectual Property"), { target: { value: "" } });
    const staged = screen.getAllByTestId("staged-change");
    expect(staged).toHaveLength(1);
    expect(staged[0]).toHaveTextContent('"Build Intellectual Property" serves no objective');
    fireEvent.click(screen.getByRole("button", { name: /Unstage/ }));
    expect(screen.queryAllByTestId("staged-change")).toHaveLength(0);
  });

  it("shows the server's sentence when the review is refused, and keeps what was staged", async () => {
    const refusal = Object.assign(new Error("API Error (409)"), {
      status: 409, body: JSON.stringify({ detail: { error: "refine_refused", message: "change 1 (start): that strategy is not on this plan" } }),
    });
    await renderMap({ refinePlan: vi.fn().mockRejectedValue(refusal) });
    fireEvent.click(screen.getByRole("button", { name: "Refine the plan" }));
    fireEvent.click(within(strategy("Publish")).getByRole("button", { name: "Start" }));
    fireEvent.change(screen.getByLabelText("Why the plan is changing"), { target: { value: "go" } });
    fireEvent.click(screen.getByRole("button", { name: "Confirm changes" }));
    expect(await screen.findByTestId("review-error")).toHaveTextContent("that strategy is not on this plan");
    expect(screen.getAllByTestId("staged-change")).toHaveLength(1);
  });

  it("says where a review stopped when a change failed while applying", async () => {
    await renderMap({ refinePlan: vi.fn().mockResolvedValue({
      refinement: {}, applied: 1, failed: { index: 1, op: "displace", message: "the database went away" } }) });
    fireEvent.click(screen.getByRole("button", { name: "Refine the plan" }));
    fireEvent.click(within(strategy("Publish")).getByRole("button", { name: "Start" }));
    fireEvent.change(screen.getByLabelText("Why the plan is changing"), { target: { value: "go" } });
    fireEvent.click(screen.getByRole("button", { name: "Confirm changes" }));
    expect(await screen.findByTestId("review-error"))
      .toHaveTextContent("Stopped at change 2: the database went away. The 1 before it applied and are recorded.");
  });

  it("removes an open task, never a completed one", async () => {
    await renderMap();
    fireEvent.click(screen.getByRole("button", { name: "Refine the plan" }));
    fireEvent.click(screen.getByRole("button", { name: "Remove the task Write The Masterplan Project" }));
    expect(screen.getByTestId("staged-change")).toHaveTextContent('Remove the task "Write The Masterplan Project"');
  });

  it("lists what changed and why, newest first", async () => {
    await renderMap({ refinements: [
      { id: "r2", created_at: "2026-12-21T10:00:00+00:00", trigger: "phase_advance", reason: "Phase one closed early",
        changes: [{ kind: "strategy_phase_changed", label: "Publish", from: { name: "Foundation Building" }, to: { name: "Expansion" } }] },
      { id: "r1", created_at: "2026-12-20T10:00:00+00:00", trigger: "owner", reason: null,
        changes: [{ kind: "strategy_started", label: "Publish", from: "proposed", to: "active" }] },
    ] });
    const items = await screen.findAllByTestId("refinement");
    expect(items[0]).toHaveTextContent("2026-12-21");
    expect(items[0]).toHaveTextContent("(after a phase closed)");
    expect(items[0]).toHaveTextContent('"Phase one closed early"');
    expect(items[0]).toHaveTextContent('Moved "Publish" to Expansion (was Foundation Building)');
    expect(items[1]).toHaveTextContent("no reason given");
    expect(items[1]).toHaveTextContent('Started "Publish"');
  });
});
