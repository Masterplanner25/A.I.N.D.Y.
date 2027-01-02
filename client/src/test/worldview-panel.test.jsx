import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

// WORLDVIEW_AND_KNOWLEDGE_SPEC phases A and B: proposals decided only by the person (with their passages), held positions
// with their provenance, stated ones added, abandoned ones kept; nothing shown where the route is absent.

afterEach(() => {
  vi.resetModules();
  vi.clearAllMocks();
  vi.doUnmock("../api/worldview.js");
});

async function renderPanel(api) {
  vi.doMock("../api/worldview.js", () => ({
    statePosition: vi.fn().mockResolvedValue({}),
    decidePosition: vi.fn().mockResolvedValue({}),
    decideChallenge: vi.fn().mockResolvedValue({}),
    rewordPosition: vi.fn().mockResolvedValue({}),
    abandonPosition: vi.fn().mockResolvedValue({}),
    holdPositionAgain: vi.fn().mockResolvedValue({}),
    ...api,
  }));
  const { default: WorldviewPanel } = await import("../components/app/WorldviewPanel.jsx");
  return render(<WorldviewPanel />);
}

const PROPOSAL = {
  id: "p1", statement: "Capability is not a product", status: "proposed", source: "writing",
  first_stated: "2026-02-10", last_developed: "2026-08-02", pieces: 3,
  evidence: [{ quote: "A capability is not yet a product.", piece_title: "Agents", piece_url: "https://example.com/agents",
    published_on: "2026-02-10" }],
};
const HELD = { id: "h1", statement: "Approval alone is not governance", status: "held", source: "stated",
  first_stated: "2026-12-23", last_developed: "2026-12-23", pieces: 0, evidence: [] };

describe("WorldviewPanel", () => {
  it("renders nothing where the route is absent", async () => {
    const { container } = await renderPanel({ getPositions: vi.fn().mockRejectedValue(new Error("404")) });
    await waitFor(() => expect(container).toBeEmptyDOMElement());
  });

  it("asks about a proposal with its passages, and records the decision", async () => {
    const decidePosition = vi.fn().mockResolvedValue({});
    await renderPanel({
      getPositions: vi.fn().mockResolvedValue({ proposed: [PROPOSAL], held: [HELD], abandoned: [], denied_count: 1, skipped_count: 0, pieces_read: 10 }),
      decidePosition,
    });
    const proposal = await screen.findByTestId("position-proposal");
    expect(proposal).toHaveTextContent("first stated 2026-02-10 · 3 pieces · last developed 2026-08-02");
    expect(proposal).toHaveTextContent("A capability is not yet a product.");
    expect(screen.getByRole("link", { name: "Agents" })).toHaveAttribute("href", "https://example.com/agents");
    expect(screen.getByTestId("worldview-counts")).toHaveTextContent("10 pieces of your writing read · 1 denied");
    expect(screen.getByTestId("position-held")).toHaveTextContent("stated by you");
    fireEvent.click(screen.getByRole("button", { name: "I don't" }));
    await waitFor(() => expect(decidePosition).toHaveBeenCalledWith("p1", "denied"));
  });

  it("adds a stated position and abandons a held one", async () => {
    const statePosition = vi.fn().mockResolvedValue({});
    const abandonPosition = vi.fn().mockResolvedValue({});
    await renderPanel({
      getPositions: vi.fn().mockResolvedValue({ proposed: [], held: [HELD], abandoned: [], denied_count: 0, skipped_count: 0 }),
      statePosition, abandonPosition,
    });
    fireEvent.change(await screen.findByLabelText("A position you hold"), { target: { value: "Ship weekly" } });
    fireEvent.click(screen.getByRole("button", { name: "Add" }));
    await waitFor(() => expect(statePosition).toHaveBeenCalledWith("Ship weekly"));
    fireEvent.click(screen.getByRole("button", { name: "No longer hold: Approval alone is not governance" }));
    await waitFor(() => expect(abandonPosition).toHaveBeenCalledWith("h1"));
  });

  it("asks whether later writing changed a held position, and records the answer", async () => {
    const decideChallenge = vi.fn().mockResolvedValue({});
    const challenge = { id: "c1", why: "You later say a partner, not a tool.",
      earlier: { ...HELD, statement: "AI is a tool", last_developed: "2025-03-25" },
      later: { ...PROPOSAL, statement: "AI is a partner, not a tool", last_developed: "2025-12-26" } };
    await renderPanel({
      getPositions: vi.fn().mockResolvedValue({ challenges: [challenge], proposed: [], held: [HELD],
        abandoned: [{ ...HELD, id: "a1", statement: "Old view", replaced_by: "New view" }] }),
      decideChallenge,
    });
    const asked = await screen.findByTestId("position-challenge");
    expect(asked).toHaveTextContent("You later say a partner, not a tool.");
    expect(asked).toHaveTextContent("You hold (2025-03-25)AI is a tool");
    expect(asked).toHaveTextContent("You wrote later (2025-12-26)AI is a partner, not a tool");
    expect(screen.getByTestId("position-abandoned")).toHaveTextContent("now: New view");
    fireEvent.click(screen.getByRole("button", { name: "I changed my mind" }));
    await waitFor(() => expect(decideChallenge).toHaveBeenCalledWith("c1", "changed"));
    fireEvent.click(screen.getByRole("button", { name: "Only the earlier one" }));
    await waitFor(() => expect(decideChallenge).toHaveBeenCalledWith("c1", "earlier"));
  });

  it("holds both with the later one in the person's words, and shows what surrounded the quote", async () => {
    const decideChallenge = vi.fn().mockResolvedValue({});
    const later = { ...PROPOSAL, statement: "An agent can do it alone",
      evidence: [{ ...PROPOSAL.evidence[0], context: "An agent can do it alone. and: you must be able to check it." }] };
    await renderPanel({
      getPositions: vi.fn().mockResolvedValue({ challenges: [{ id: "c1", why: "w", earlier: HELD, later }], proposed: [], held: [] }),
      decideChallenge,
    });
    expect(await screen.findByTestId("position-challenge")).toHaveTextContent("and: you must be able to check it.");
    fireEvent.click(screen.getByRole("button", { name: "Both, but in my words: An agent can do it alone" }));
    const box = screen.getByLabelText("The position in your words");
    expect(box).toHaveValue("An agent can do it alone");
    fireEvent.change(box, { target: { value: "An agent can do it alone, which is a risk" } });
    fireEvent.click(screen.getByRole("button", { name: "Hold it like this" }));
    await waitFor(() => expect(decideChallenge).toHaveBeenCalledWith("c1", "both", "An agent can do it alone, which is a risk"));
  });

  it("rewords a proposal and a held position, and keeps the words when it is refused", async () => {
    const rewordPosition = vi.fn().mockRejectedValueOnce(new Error("no")).mockResolvedValue({});
    await renderPanel({
      getPositions: vi.fn().mockResolvedValue({ proposed: [PROPOSAL], held: [HELD], abandoned: [] }), rewordPosition,
    });
    fireEvent.click(await screen.findByRole("button", { name: "In my words: Capability is not a product" }));
    fireEvent.change(screen.getByLabelText("The position in your words"), { target: { value: "Mine" } });
    fireEvent.click(screen.getByRole("button", { name: "Hold it like this" }));
    await screen.findByRole("alert");
    expect(screen.getByLabelText("The position in your words")).toHaveValue("Mine");
    fireEvent.click(screen.getByRole("button", { name: "Hold it like this" }));
    await waitFor(() => expect(screen.queryByLabelText("The position in your words")).toBeNull());
    expect(rewordPosition).toHaveBeenCalledWith("p1", "Mine");
    fireEvent.click(screen.getByRole("button", { name: "Reword: Approval alone is not governance" }));
    fireEvent.click(screen.getByRole("button", { name: "Hold it like this" }));
    await waitFor(() => expect(rewordPosition).toHaveBeenCalledWith("h1", "Approval alone is not governance"));
  });

  it("does not offer to drop a later position that is already held", async () => {
    await renderPanel({ getPositions: vi.fn().mockResolvedValue({ proposed: [], held: [HELD], abandoned: [],
      challenges: [{ id: "c1", why: "w", earlier: HELD, later: { ...PROPOSAL, status: "held" } }] }) });
    expect(await screen.findByTestId("position-challenge")).toHaveTextContent("You also hold, from later");
    expect(screen.queryByRole("button", { name: "Only the earlier one" })).toBeNull();
  });

  it("says there are no positions yet", async () => {
    await renderPanel({ getPositions: vi.fn().mockResolvedValue({ proposed: [], held: [], abandoned: [] }) });
    expect(await screen.findByTestId("worldview-empty")).toHaveTextContent("No positions yet.");
  });
});
