import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

// AGENT_DOMAIN_ACCESS_SPEC §11.2 (owner, 2026-12-22): the agent's proposals about a published piece, answered beside
// it. Accepting says what it did: a task for a link, drafts queued, or the citation verifier's verdict.

afterEach(() => {
  vi.resetModules();
  vi.clearAllMocks();
  vi.doUnmock("../api/rippletrace.js");
});

const LINK = {
  id: "rp1", drop_point_id: "dp1", kind: "link", why: "No What's Next link.",
  change: { from_title: "Part One", to_title: "Part Two", to_url: "https://dev.to/me/two" },
};
const CITE = {
  id: "rp2", drop_point_id: "dp1", kind: "citation", why: "Seen while researching.",
  change: { title: "Part One", url: "https://example.com/p" },
};

async function renderIt(proposals = [LINK, CITE], accept = vi.fn()) {
  const api = { acceptRippleProposal: accept, dismissRippleProposal: vi.fn().mockResolvedValue({ status: "dismissed" }) };
  vi.doMock("../api/rippletrace.js", () => api);
  const { default: RippleProposals } = await import("../components/app/RippleProposals.jsx");
  const onAnswered = vi.fn();
  render(<RippleProposals proposals={proposals} onAnswered={onAnswered} />);
  return { api, onAnswered };
}

describe("the agent's proposals beside a piece", () => {
  it("shows each with what accepting will do and why", async () => {
    await renderIt();
    const cards = screen.getAllByTestId("ripple-proposal");
    expect(cards[0].textContent).toContain("Link this piece to Part Two");
    expect(cards[0].textContent).toContain("Accepting adds a task");
    expect(within(cards[0]).getByRole("link").getAttribute("href")).toBe("https://dev.to/me/two");
    expect(cards[1].textContent).toContain("it counts only if it really cites the piece");
  });

  it("accepting a link reports the task", async () => {
    const accept = vi.fn().mockResolvedValue({ ...LINK, status: "accepted",
      result: { task_id: 7, task_name: 'Link "Part One" to "Part Two"' } });
    const { onAnswered } = await renderIt([LINK], accept);
    fireEvent.click(screen.getByRole("button", { name: "Accept" }));
    await waitFor(() => expect(onAnswered).toHaveBeenCalledWith("rp1", 'Task added: Link "Part One" to "Part Two".'));
  });

  it("accepting a citation reports the verifier's verdict, whatever it is", async () => {
    const accept = vi.fn().mockResolvedValue({ ...CITE, status: "accepted",
      result: { verification: "rejected", message: "no reference to the piece" } });
    const { onAnswered } = await renderIt([CITE], accept);
    fireEvent.click(screen.getByRole("button", { name: "Accept" }));
    await waitFor(() => expect(onAnswered).toHaveBeenCalledWith("rp2", "Not a citation: no reference to the piece."));
  });

  it("dismisses with a note the agent is shown", async () => {
    const { api, onAnswered } = await renderIt([LINK]);
    fireEvent.click(screen.getByRole("button", { name: "Dismiss" }));
    fireEvent.change(screen.getByLabelText("Why not (optional, the agent sees it)"), { target: { value: "no" } });
    fireEvent.click(screen.getByRole("button", { name: "Dismiss" }));
    await waitFor(() => expect(api.dismissRippleProposal).toHaveBeenCalledWith("rp1", "no"));
    expect(onAnswered).toHaveBeenCalledWith("rp1", "Dismissed.");
  });
});
