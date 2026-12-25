import { fireEvent, render, screen, waitFor } from "@testing-library/react";

const { mockGetTasks, mockSetDeps } = vi.hoisted(() => ({
  mockGetTasks: vi.fn(),
  mockSetDeps: vi.fn(),
}));

vi.mock("../api/tasks.js", () => ({
  getTasks: mockGetTasks,
  createTask: vi.fn(),
  completeTask: vi.fn(),
  startTask: vi.fn(),
  getTrackRecord: vi.fn().mockRejectedValue(new Error("absent")),
  deleteTask: vi.fn(),
  setTaskDependencies: mockSetDeps,
}));

import TaskDashboard from "../components/app/TaskDashboard";

// COGNITIVE_OPERATIONS_SPEC §4.2: the person says what a task waits on. The row shows it ("After: …"), and the
// picker offers the other open tasks; a completed one is not offered.
describe("TaskDashboard: what a task waits on", () => {
  beforeEach(() => {
    mockGetTasks.mockReset();
    mockSetDeps.mockReset();
    mockSetDeps.mockResolvedValue({ task_name: "Publish", after: ["Draft"] });
    mockGetTasks.mockResolvedValue([
      { task_id: 1, task_name: "Draft", status: "pending", depends_on: [] },
      { task_id: 2, task_name: "Publish", status: "blocked", depends_on: [{ task_id: 3, dependency_type: "hard" }] },
      { task_id: 3, task_name: "Edit", status: "pending", depends_on: [] },
      { task_id: 4, task_name: "Old", status: "completed", depends_on: [] },
    ]);
  });

  it("shows what a task waits on and saves a new choice", async () => {
    render(<TaskDashboard />);
    expect(await screen.findByTestId("task-after")).toHaveTextContent("After: Edit");

    fireEvent.click(screen.getByRole("button", { name: "What Publish waits on" }));
    const picker = await screen.findByTestId("task-after-picker");
    expect(picker).toHaveTextContent("Draft");
    expect(picker).not.toHaveTextContent("Old");
    fireEvent.click(screen.getByLabelText("Draft"));
    fireEvent.click(screen.getByLabelText("Edit")); // untick
    fireEvent.click(screen.getByRole("button", { name: "Save" }));

    await waitFor(() => expect(mockSetDeps).toHaveBeenCalledWith("Publish", ["Draft"]));
    await waitFor(() => expect(mockGetTasks).toHaveBeenCalledTimes(2));
  });
});
