import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";

const { mockGetTasks, mockStartTask, mockTrackRecord } = vi.hoisted(() => ({
  mockGetTasks: vi.fn(),
  mockStartTask: vi.fn(),
  mockTrackRecord: vi.fn(),
}));

vi.mock("../api/tasks.js", () => ({
  getTasks: mockGetTasks,
  createTask: vi.fn(),
  completeTask: vi.fn(),
  startTask: mockStartTask,
  getTrackRecord: mockTrackRecord,
  deleteTask: vi.fn(),
  setTaskDependencies: vi.fn(),
}));

import TaskDashboard from "../components/app/TaskDashboard";

// The card a task's name sits in (name -> its column -> the card), so "Start" means that task's button.
async function startButton(name) {
  const card = (await screen.findByText(name)).parentElement.parentElement;
  return within(card).getByRole("button", { name: /Start/ });
}

// SELF_TRUST_CALIBRATION_SPEC §5.4–5.5: starting a task with none of your estimates asks for yours first (skippable),
// and the agent's figure stays hidden until then so it cannot anchor yours. Your own tasks start at once.
describe("TaskDashboard: your own estimate at the start", () => {
  beforeEach(() => {
    mockStartTask.mockReset().mockResolvedValue({});
    mockTrackRecord.mockReset().mockResolvedValue({
      person: { pairs: 4, needed: 10, shown: false, sentence: "4 of 10 timed tasks with your estimate needed before this says anything." },
      agent: { pairs: 0, needed: 10, shown: false, sentence: "0 of 10 timed tasks with the agent's estimate needed before this says anything." },
      closer: { pairs: 0, shown: false, sentence: null },
    });
    mockGetTasks.mockReset().mockResolvedValue([
      { task_id: 1, task_name: "Agent task", status: "pending", depends_on: [], time_spent: 0,
        estimated_hours: 3, estimate_source: "agent", agent_estimate_hours: 3 },
      { task_id: 2, task_name: "My task", status: "pending", depends_on: [], time_spent: 0,
        estimated_hours: 2, estimate_source: "person" },
    ]);
  });

  it("asks for your estimate on an agent's task without showing the agent's", async () => {
    render(<TaskDashboard />);
    await screen.findByText("Agent task");
    expect(screen.getByText(/Agent estimated/)).toBeInTheDocument();
    expect(screen.queryByText(/Agent est: 3h/)).not.toBeInTheDocument();

    fireEvent.click(await startButton("Agent task"));
    const form = await screen.findByTestId("own-estimate");
    expect(form).not.toHaveTextContent("3");
    fireEvent.change(screen.getByLabelText("About how long will this take?"), { target: { value: "5" } });
    fireEvent.click(within(form).getByRole("button", { name: "Start" }));
    await waitFor(() => expect(mockStartTask).toHaveBeenCalledWith("Agent task", 5));
  });

  it("can be skipped", async () => {
    render(<TaskDashboard />);
    fireEvent.click(await startButton("Agent task"));
    fireEvent.click(await screen.findByRole("button", { name: "Skip" }));
    await waitFor(() => expect(mockStartTask).toHaveBeenCalledWith("Agent task", undefined));
  });

  it("starts your own task at once", async () => {
    render(<TaskDashboard />);
    fireEvent.click(await startButton("My task"));
    await waitFor(() => expect(mockStartTask).toHaveBeenCalledWith("My task", undefined));
    expect(screen.queryByTestId("own-estimate")).not.toBeInTheDocument();
  });

  it("shows the track record line", async () => {
    render(<TaskDashboard />);
    expect(await screen.findByTestId("track-record")).toHaveTextContent("4 of 10 timed tasks with your estimate needed");
    expect(screen.getByTestId("track-record")).not.toHaveTextContent("the agent's estimate");
  });
});
