import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

// GOALS_LAYER_SPEC §6: proposals from the plan, confirmed with the objectives ticked; a goal shows how it is measured
// and its progress, or "no measurement yet" / "declared"; a declared goal is marked done by the person. Never a score.

afterEach(() => {
  vi.resetModules();
  vi.clearAllMocks();
  vi.doUnmock("../api/goals.js");
});

const OBJECTIVES = [{ id: "o1", name: "Ethical AI Framework" }, { id: "o2", name: "Platform Enablement" }];

async function renderPanel(api) {
  vi.doMock("../api/goals.js", () => ({
    confirmGoal: vi.fn().mockResolvedValue({}),
    dropGoal: vi.fn().mockResolvedValue({}),
    updateGoal: vi.fn().mockResolvedValue({}),
    createGoal: vi.fn().mockResolvedValue({}),
    checkInGoal: vi.fn().mockResolvedValue({}),
    ...api,
  }));
  const { default: GoalsPanel } = await import("../components/app/GoalsPanel.jsx");
  render(<GoalsPanel />);
}

describe("GoalsPanel", () => {
  it("confirms a proposal with the objectives ticked, and drops another", async () => {
    const getGoalsOverview = vi.fn().mockResolvedValue({
      proposed: [
        { id: "g1", name: "Successful deployment of enabling platforms", source: "success_criterion",
          measure: "objectives", objectives: [{ id: "o2", name: "Platform Enablement" }], status: "proposed" },
        { id: "g2", name: "Positive feedback from users and stakeholders", source: "success_criterion",
          measure: "declared", objectives: [], status: "proposed" },
      ],
      goals: [],
      objectives: OBJECTIVES,
    });
    const confirmGoal = vi.fn().mockResolvedValue({});
    const dropGoal = vi.fn().mockResolvedValue({});
    await renderPanel({ getGoalsOverview, confirmGoal, dropGoal });

    const proposals = await screen.findAllByTestId("goal-proposal");
    expect(proposals[0]).toHaveTextContent("measured through the objectives ticked");
    expect(proposals[1]).toHaveTextContent("declared: no number, you mark it done");
    fireEvent.click(proposals[0].querySelectorAll("input[type=checkbox]")[0]); // tick Ethical AI Framework too
    fireEvent.click(proposals[0].querySelector("button"));
    await waitFor(() => expect(confirmGoal).toHaveBeenCalledWith("g1", { objective_ids: ["o2", "o1"] }));
    fireEvent.click(screen.getAllByRole("button", { name: "Drop" })[1]);
    await waitFor(() => expect(dropGoal).toHaveBeenCalledWith("g2"));
  });

  it("shows each goal's measure and progress, never a made-up number, and marks a declared one done", async () => {
    const getGoalsOverview = vi.fn().mockResolvedValue({
      proposed: [],
      goals: [
        { id: "a", name: "Financial Freedom", source: "anchor", measure: "anchor", progress: null, status: "active",
          target_value: 1000000, unit: "USD", target_date: "2030-12-31T00:00:00+00:00", objectives: [] },
        { id: "b", name: "Formation of strategic partnerships", source: "success_criterion", measure: "objectives",
          progress: 0.4, status: "active", objectives: [{ id: "o3", name: "Partnership Development" }] },
        { id: "c", name: "Sustainable funding models in place", source: "success_criterion", measure: "declared",
          progress: null, status: "active", objectives: [] },
      ],
      objectives: OBJECTIVES,
    });
    const updateGoal = vi.fn().mockResolvedValue({});
    await renderPanel({ getGoalsOverview, updateGoal });

    const goals = await screen.findAllByTestId("goal");
    expect(goals[0]).toHaveTextContent("no measurement yet");
    expect(goals[0]).toHaveTextContent("anchor: 1,000,000 USD by 2030-12-31");
    expect(goals[1]).toHaveTextContent("40% attained");
    expect(goals[1]).toHaveTextContent("through Partnership Development");
    expect(goals[2]).toHaveTextContent("declared: you mark it done");
    expect(goals[0].textContent).not.toMatch(/0% attained/);
    expect(screen.getByTestId("goals-panel").textContent).not.toMatch(/score/i);

    // Mark done on the declared goal and on the objectives one, never on the anchor (owner, 2026-11-09).
    expect(goals[0].querySelector("button")?.textContent).not.toBe("Mark done");
    const markDone = screen.getAllByRole("button", { name: "Mark done" });
    expect(markDone).toHaveLength(2);
    fireEvent.click(markDone[1]);
    await waitFor(() => expect(updateGoal).toHaveBeenCalledWith("c", { status: "completed" }));
  });

  it("checks in an anchor goal monthly: amount earned or lost, due flagged, cadence set", async () => {
    // GOALS_LAYER_SPEC §11.2 (owner, 2026-12-20): revenue is entered by hand, monthly; a loss is negative.
    const getGoalsOverview = vi.fn().mockResolvedValue({
      proposed: [],
      goals: [
        { id: "a", name: "Financial Freedom", source: "anchor", measure: "anchor", progress: 0.0012, status: "active",
          target_value: 1000000, unit: "USD", objectives: [],
          check_in: { cadence: "monthly", total: 1200, count: 2, last_on: "2026-11-30", due: true, recent: [] } },
        { id: "b", name: "Formation of strategic partnerships", source: "success_criterion", measure: "objectives",
          progress: 0.4, status: "active", objectives: [{ id: "o3", name: "Partnership Development" }] },
      ],
      objectives: OBJECTIVES,
    });
    const checkInGoal = vi.fn().mockResolvedValue({});
    const updateGoal = vi.fn().mockResolvedValue({});
    await renderPanel({ getGoalsOverview, checkInGoal, updateGoal });

    const goals = await screen.findAllByTestId("goal");
    expect(goals[0]).toHaveTextContent("1,200 USD recorded · last 2026-11-30");
    expect(screen.getByTestId("check-in-due")).toHaveTextContent("Check-in due");
    expect(goals[1].querySelector("[data-testid=goal-check-in]")).toBeNull(); // only a goal measured by a number

    fireEvent.change(screen.getByLabelText("Amount for Financial Freedom"), { target: { value: "-250.5" } });
    fireEvent.change(screen.getByLabelText("Note for Financial Freedom"), { target: { value: "refund" } });
    fireEvent.click(screen.getByRole("button", { name: "Check in" }));
    await waitFor(() => expect(checkInGoal).toHaveBeenCalledWith("a", { amount: -250.5, note: "refund" }));

    fireEvent.change(screen.getByLabelText("Check-ins for Financial Freedom"), { target: { value: "weekly" } });
    await waitFor(() => expect(updateGoal).toHaveBeenCalledWith("a", { check_in_cadence: "weekly" }));
  });

  it("asks a money goal's check-in for runway, optionally, both numbers or neither", async () => {
    // CAPACITY_AND_RUNWAY_SPEC §6.1
    const getGoalsOverview = vi.fn().mockResolvedValue({
      proposed: [],
      goals: [
        { id: "a", name: "Financial Freedom", source: "anchor", measure: "anchor", progress: 0.0012, status: "active",
          target_value: 1000000, unit: "USD", objectives: [],
          check_in: { cadence: "monthly", total: 1200, count: 2, last_on: "2026-11-30", due: true, recent: [] } },
        { id: "p", name: "Posts", source: "stated", measure: "anchor", progress: 0.1, status: "active",
          target_value: 100, unit: "posts", objectives: [],
          check_in: { cadence: "monthly", total: 10, count: 1, last_on: "2026-11-30", due: false, recent: [] } },
      ],
      objectives: OBJECTIVES,
    });
    const checkInGoal = vi.fn().mockResolvedValue({});
    await renderPanel({ getGoalsOverview, checkInGoal });

    const goals = await screen.findAllByTestId("goal");
    expect(goals[1].querySelector("[data-testid=check-in-runway]")).toBeNull(); // not a currency
    fireEvent.change(screen.getByLabelText("Amount for Financial Freedom"), { target: { value: "500" } });
    fireEvent.change(screen.getByLabelText("Available to spend, with Financial Freedom"), { target: { value: "21000" } });
    expect(screen.getByTestId("check-in-runway")).toHaveTextContent("Both numbers, or neither.");
    const button = goals[0].querySelector("button[type=submit]");
    expect(button).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Out each month, with Financial Freedom"), { target: { value: "3000" } });
    fireEvent.click(button);
    await waitFor(() => expect(checkInGoal).toHaveBeenCalledWith(
      "a", { amount: 500, note: "", liquidBalance: 21000, monthlyBurn: 3000 }));
  });

  it("reads a checked-in goal with nothing recorded as no check-in yet", async () => {
    const getGoalsOverview = vi.fn().mockResolvedValue({
      proposed: [],
      goals: [{ id: "a", name: "Financial Freedom", source: "anchor", measure: "anchor", progress: null,
        status: "active", target_value: 1000000, unit: "USD", objectives: [],
        check_in: { cadence: "monthly", total: 0, count: 0, last_on: null, due: true, recent: [] } }],
      objectives: OBJECTIVES,
    });
    await renderPanel({ getGoalsOverview });
    const [goal] = await screen.findAllByTestId("goal");
    expect(goal).toHaveTextContent("no check-in yet");
    expect(goal.textContent).not.toMatch(/0% attained/);
  });

  it("adds a goal of your own", async () => {
    const getGoalsOverview = vi.fn().mockResolvedValue({ proposed: [], goals: [], objectives: OBJECTIVES });
    const createGoal = vi.fn().mockResolvedValue({});
    await renderPanel({ getGoalsOverview, createGoal });

    fireEvent.change(await screen.findByLabelText("New goal"), { target: { value: "Ship the runtime" } });
    fireEvent.click(screen.getByRole("button", { name: "Add" }));
    await waitFor(() => expect(createGoal).toHaveBeenCalledWith({ name: "Ship the runtime", objectiveIds: [] }));
  });

  it("sets a goal's priority", async () => {
    const getGoalsOverview = vi.fn().mockResolvedValue({
      proposed: [],
      goals: [{ id: "c", name: "Sustainable funding", source: "stated", measure: "declared", progress: null,
                status: "active", priority: 0.5, objectives: [] }],
      objectives: OBJECTIVES,
    });
    const updateGoal = vi.fn().mockResolvedValue({});
    await renderPanel({ getGoalsOverview, updateGoal });

    const select = await screen.findByLabelText("Priority of Sustainable funding");
    expect(select.value).toBe("0.5");
    fireEvent.change(select, { target: { value: "0.9" } });
    await waitFor(() => expect(updateGoal).toHaveBeenCalledWith("c", { priority: 0.9 }));
  });

  it("shows a stated goal's target without making it measured", async () => {
    const getGoalsOverview = vi.fn().mockResolvedValue({
      proposed: [],
      goals: [{ id: "s", name: "Publish weekly", source: "stated", measure: "declared", progress: null, status: "active",
                target_value: 50, unit: "posts", target_date: "2027-03-01T00:00:00+00:00", objectives: [] }],
      objectives: OBJECTIVES,
    });
    await renderPanel({ getGoalsOverview });
    const goal = await screen.findByTestId("goal");
    expect(goal).toHaveTextContent("declared · target 50 posts by 2027-03-01");
    expect(goal).toHaveTextContent("declared: you mark it done");
  });

  it("adds a goal with a target, and asks for a number before a unit alone", async () => {
    const getGoalsOverview = vi.fn().mockResolvedValue({ proposed: [], goals: [], objectives: OBJECTIVES });
    const createGoal = vi.fn().mockResolvedValue({});
    await renderPanel({ getGoalsOverview, createGoal });

    fireEvent.change(await screen.findByLabelText("New goal"), { target: { value: "Publish weekly" } });
    fireEvent.change(screen.getByLabelText("Target unit"), { target: { value: "posts" } });
    expect(screen.getByRole("button", { name: "Add" })).toBeDisabled();
    expect(screen.getByText("A unit or date needs a target number.")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Target number"), { target: { value: "50" } });
    fireEvent.change(screen.getByLabelText("Target date"), { target: { value: "2027-03-01" } });
    fireEvent.click(screen.getByRole("button", { name: "Add" }));
    await waitFor(() => expect(createGoal).toHaveBeenCalledWith({
      name: "Publish weekly", objectiveIds: [], targetValue: 50, unit: "posts", targetDate: "2027-03-01",
    }));
  });

  it("reads an objectives goal at 100% as all planned work done", async () => {
    const getGoalsOverview = vi.fn().mockResolvedValue({
      proposed: [],
      goals: [{ id: "p", name: "Formation of strategic partnerships", source: "success_criterion", measure: "objectives",
                progress: 1, status: "active", objectives: [{ id: "o3", name: "Partnership Development" }] }],
      objectives: OBJECTIVES,
    });
    await renderPanel({ getGoalsOverview });
    expect(await screen.findByTestId("goal")).toHaveTextContent("all planned work done");
  });
});
