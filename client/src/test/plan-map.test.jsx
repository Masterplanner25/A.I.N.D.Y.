import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

// MASTERPLAN_REFINE_VS_REVISE_SPEC §7.6 (owner, 2026-12-20): one read-only view of how goals, objectives, strategies
// and tasks fit together, with the gaps named where they are.

afterEach(() => {
  vi.resetModules();
  vi.clearAllMocks();
  vi.doUnmock("../api/masterplan.js");
  vi.doUnmock("../api/goals.js");
  vi.doUnmock("../api/tasks.js");
});

const LAYER = {
  objectives: [
    { id: "o1", name: "Platform Enablement" },
    { id: "o2", name: "Partnership Development" },
    { id: "o3", name: "Ethical AI Framework" },
  ],
  phases: [{ id: "p1", name: "Foundation Building" }],
  strategies: [
    { id: "s1", name: "Build Intellectual Property", status: "active", objective_id: "o1", phase_id: "p1" },
    { id: "s2", name: "Establish Authority", status: "active", objective_id: "o1", phase_id: "p1" },
    { id: "s3", name: "Build a working technical prototype", status: "concluded", objective_id: "o2", phase_id: "p1" },
    { id: "s4", name: "Write the laws to human-ai synergy", status: "displaced", objective_id: "o3", phase_id: "p1" },
    { id: "s5", name: "Live demos", status: "active", objective_id: null, phase_id: null },
  ],
  strategy_task_counts: {
    s1: { total: 3, completed: 1 },
    s2: { total: 2, completed: 2 },
    s3: { total: 4, completed: 4 },
  },
};

const GOALS = {
  proposed: [],
  goals: [
    { id: "g1", name: "Financial Freedom", measure: "anchor", progress: null, objectives: [{ id: "o1", name: "Platform Enablement" }],
      check_in: { cadence: "monthly", count: 0, due: true } },
    { id: "g2", name: "Formation of strategic partnerships", measure: "objectives", progress: 1,
      objectives: [{ id: "o2", name: "Partnership Development" }] },
    { id: "g3", name: "Sustainable funding models in place", measure: "declared", objectives: [] },
  ],
};

const TASKS = [
  { task_id: 97, task_name: "Write The Masterplan Project", status: "pending", masterplan_id: 10, strategy_id: "s1" },
  { task_id: 25, task_name: "Write a chapter", status: "completed", masterplan_id: 10, strategy_id: "s1" },
  { task_id: 98, task_name: "Write Duality Of Progress", status: "in_progress", masterplan_id: 10, strategy_id: "s1" },
  { task_id: 50, task_name: "Loose idea", status: "pending", masterplan_id: 10, strategy_id: null },
  { task_id: 60, task_name: "Another plan's task", status: "pending", masterplan_id: 99, strategy_id: null },
];

async function renderMap({ layer = LAYER, goals = GOALS, tasks = TASKS } = {}) {
  vi.doMock("../api/masterplan.js", () => ({
    getStrategyLayer: vi.fn().mockResolvedValue(layer),
    getRefinements: vi.fn().mockResolvedValue({ refinements: [] }),
    refinePlan: vi.fn(),
  }));
  vi.doMock("../api/goals.js", () => ({ getGoalsOverview: vi.fn().mockResolvedValue(goals) }));
  vi.doMock("../api/tasks.js", () => ({ getTasks: vi.fn().mockResolvedValue(tasks) }));
  const { default: PlanMap } = await import("../components/app/PlanMap.jsx");
  render(<PlanMap planId={10} />);
  return screen.findByTestId("plan-map-legend");
}

describe("PlanMap", () => {
  it("explains each layer in plain words", async () => {
    const legend = await renderMap();
    expect(legend).toHaveTextContent("A goal is what you want");
    expect(legend).toHaveTextContent("A strategy is the approach you are taking to an objective");
    expect(legend).toHaveTextContent("A task is an action");
  });

  it("puts each goal above what serves it, and names a goal nothing serves", async () => {
    await renderMap();
    const goals = screen.getAllByTestId("plan-map-goal");
    expect(goals[0]).toHaveTextContent("Financial Freedom");
    expect(goals[0]).toHaveTextContent("check-in due");
    expect(goals[0]).toHaveTextContent("served by Platform Enablement");
    expect(goals[0]).not.toHaveTextContent("No open task");
    expect(goals[1]).toHaveTextContent("No open task serves this goal.");
    expect(goals[2]).toHaveTextContent("Nothing in the plan serves this goal.");
  });

  it("holds each objective's strategies, with their phase and task counts, and names the gaps", async () => {
    await renderMap();
    const [platform, partnership, ethics] = screen.getAllByTestId("plan-map-objective");
    expect(platform).toHaveTextContent("serves Financial Freedom");
    expect(platform).toHaveTextContent("Build Intellectual Property");
    expect(platform).toHaveTextContent("Foundation Building");
    expect(platform).toHaveTextContent("2 open · 1 done");
    expect(platform).toHaveTextContent("An active strategy with no open tasks");
    expect(partnership).toHaveTextContent("No active strategy");
    expect(partnership).not.toHaveTextContent("Build a working technical prototype"); // finished, hidden by default
    expect(ethics).toHaveTextContent("serves no goal yet");
    fireEvent.click(screen.getByRole("button", { name: /show 2 finished strategies/i }));
    expect(partnership).toHaveTextContent("Build a working technical prototype");
  });

  it("expands a strategy to its task names", async () => {
    await renderMap();
    const [platform] = screen.getAllByTestId("plan-map-objective");
    fireEvent.click(within(platform).getByRole("button", { name: /2 open · 1 done/ }));
    expect(platform).toHaveTextContent("Write The Masterplan Project");
    expect(platform).toHaveTextContent("Write Duality Of Progress(in_progress)");
  });

  it("names strategies that serve no objective and this plan's tasks that belong to no strategy", async () => {
    await renderMap();
    expect(screen.getByTestId("plan-map-unhoused")).toHaveTextContent("A strategy serves no objective");
    expect(screen.getByTestId("plan-map-loose")).toHaveTextContent("Live demos");
    const loose = screen.getByTestId("plan-map-loose-tasks");
    expect(loose).toHaveTextContent("1 open task belongs to no strategy: Loose idea");
    expect(loose).not.toHaveTextContent("Another plan's task");
  });

  it("shows nothing broken when goals or tasks cannot be read", async () => {
    vi.doMock("../api/masterplan.js", () => ({
      getStrategyLayer: vi.fn().mockResolvedValue(LAYER),
      getRefinements: vi.fn().mockResolvedValue({ refinements: [] }),
      refinePlan: vi.fn(),
    }));
    vi.doMock("../api/goals.js", () => ({ getGoalsOverview: vi.fn().mockRejectedValue(new Error("down")) }));
    vi.doMock("../api/tasks.js", () => ({ getTasks: vi.fn().mockRejectedValue(new Error("down")) }));
    const { default: PlanMap } = await import("../components/app/PlanMap.jsx");
    render(<PlanMap planId={10} />);
    expect(await screen.findAllByTestId("plan-map-objective")).toHaveLength(3);
    expect(screen.queryByTestId("plan-map-goals")).toBeNull();
  });
});
