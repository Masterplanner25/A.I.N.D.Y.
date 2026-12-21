import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { reviseChoicesReady } from "../utils/genesisSession.js";

// MASTERPLAN_REFINE_VS_REVISE_SPEC §7.3 (owner, 2026-12-20): before a revise locks, the owner sees what carries into
// the new version, and a strategy under a dropped objective must be re-homed or set aside before the lock is allowed.

afterEach(() => {
  vi.resetModules();
  vi.clearAllMocks();
  vi.doUnmock("../api/masterplan.js");
});

const PREVIEW = {
  revises_plan_id: 10,
  revises_version: "V1",
  new_objectives: ["Platform Enablement", "Creator Platforms"],
  objectives: [
    { id: "o1", name: "Platform Enablement", kept_as: "Platform Enablement", goal_links: 2, work_links: 8 },
    { id: "o2", name: "Partnership Development", kept_as: null, goal_links: 1, work_links: 0 },
  ],
  strategies: [
    { id: "s1", name: "Build Intellectual Property", status: "active", objective_id: "o1" },
    { id: "s2", name: "Partner outreach", status: "proposed", objective_id: "o2" },
  ],
};

async function renderPanel() {
  vi.doMock("../api/masterplan.js", () => ({ getRevisePreview: vi.fn().mockResolvedValue(PREVIEW) }));
  const { default: RevisePanel } = await import("../components/app/RevisePanel.jsx");
  const onChange = vi.fn();
  render(<RevisePanel sessionId={7} draftKey={{}} onChange={onChange} />);
  await screen.findByText("What carries into the new version");
  return onChange;
}

describe("RevisePanel", () => {
  it("shows what is kept, dropped and new, and holds the lock until the stranded strategy is placed", async () => {
    const onChange = await renderPanel();
    expect(screen.getByText(/New in this version: Creator Platforms/)).toBeInTheDocument();
    expect(screen.getByText("its objective is dropped: choose")).toBeInTheDocument();
    await waitFor(() => expect(onChange).toHaveBeenLastCalledWith(expect.any(Object), false));

    fireEvent.change(screen.getByLabelText("Place Partner outreach"), { target: { value: "Creator Platforms" } });
    const [choices, ready] = onChange.mock.calls.at(-1);
    expect(ready).toBe(true);
    expect(choices.strategies).toEqual({ s2: "Creator Platforms" });
  });

  it("keeping a renamed objective places its strategies without a separate choice", async () => {
    const onChange = await renderPanel();
    fireEvent.change(screen.getByLabelText("Keep Partnership Development as"), {
      target: { value: "Creator Platforms" },
    });
    const [choices, ready] = onChange.mock.calls.at(-1);
    expect(ready).toBe(true);
    expect(choices.objectives).toEqual({ o2: "Creator Platforms" });
    expect(screen.queryByText("its objective is dropped: choose")).not.toBeInTheDocument();
  });
});

describe("reviseChoicesReady", () => {
  it("is ready only when every strategy under a dropped objective has an answer", () => {
    expect(reviseChoicesReady(PREVIEW, { objectives: {}, strategies: {} })).toBe(false);
    expect(reviseChoicesReady(PREVIEW, { objectives: {}, strategies: { s2: "displace" } })).toBe(true);
    expect(reviseChoicesReady(PREVIEW, { objectives: { o1: null }, strategies: { s2: "displace" } })).toBe(false);
    expect(reviseChoicesReady(null, {})).toBe(false);
  });
});
