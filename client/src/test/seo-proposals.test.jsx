import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

// AGENT_DOMAIN_ACCESS_SPEC §11.1 (owner, 2026-12-22): the agent's proposals for an SEO draft, answered beside it.
// Accepting applies the change to the saved draft, so it waits while the editor holds unsaved changes.

afterEach(() => {
  vi.resetModules();
  vi.clearAllMocks();
  vi.doUnmock("../api/search.js");
});

const LINK = {
  id: "sp1", kind: "own_link", why: "The draft leans on that essay.",
  change: { phrase: "The Duality of Progress", piece_title: "The Duality of Progress", url: "https://dev.to/me/d" },
};
const TITLE = { id: "sp2", kind: "title", why: "Name the claim.", change: { title: "Accountability Is the Thread" } };

async function renderIt({ dirty = false, proposals = [LINK, TITLE] } = {}) {
  const api = {
    getDraftProposals: vi.fn().mockResolvedValue({ proposals }),
    acceptSeoProposal: vi.fn().mockResolvedValue({ proposal: {}, draft: {} }),
    dismissSeoProposal: vi.fn().mockResolvedValue({ status: "dismissed" }),
  };
  vi.doMock("../api/search.js", () => api);
  const { default: SeoProposals } = await import("../components/app/SeoProposals.jsx");
  const onApplied = vi.fn().mockResolvedValue(undefined);
  render(<SeoProposals draftId="d1" dirty={dirty} onApplied={onApplied} />);
  return { api, onApplied };
}

describe("the agent's proposals beside a draft", () => {
  it("shows each with its why, and accepting applies it and reloads the draft", async () => {
    const { api, onApplied } = await renderIt();
    const cards = await screen.findAllByTestId("seo-proposal");
    expect(cards).toHaveLength(2);
    expect(cards[0].textContent).toContain("The Duality of Progress");
    expect(within(cards[0]).getByRole("link").getAttribute("href")).toBe("https://dev.to/me/d");
    expect(cards[1].textContent).toContain("Accountability Is the Thread");

    fireEvent.click(within(cards[0]).getByRole("button", { name: "Accept" }));
    await waitFor(() => expect(api.acceptSeoProposal).toHaveBeenCalledWith("sp1"));
    await waitFor(() => expect(onApplied).toHaveBeenCalled());
    expect((await screen.findByTestId("seo-proposals-notice")).textContent).toContain("Link added");
    expect(screen.getAllByTestId("seo-proposal")).toHaveLength(1);
  });

  it("waits for a save while the editor holds unsaved changes", async () => {
    const { api } = await renderIt({ dirty: true });
    const card = (await screen.findAllByTestId("seo-proposal"))[0];
    expect(within(card).getByRole("button", { name: "Accept" })).toBeDisabled();
    expect(screen.getByText(/Save your edits to accept/)).toBeInTheDocument();
    expect(api.acceptSeoProposal).not.toHaveBeenCalled();
  });

  it("dismisses with a note the agent is shown", async () => {
    const { api } = await renderIt({ proposals: [TITLE] });
    const card = await screen.findByTestId("seo-proposal");
    fireEvent.click(within(card).getByRole("button", { name: "Dismiss" }));
    fireEvent.change(within(card).getByLabelText("Why not (optional, the agent sees it)"), { target: { value: "no" } });
    fireEvent.click(within(card).getByRole("button", { name: "Dismiss" }));
    await waitFor(() => expect(api.dismissSeoProposal).toHaveBeenCalledWith("sp2", "no"));
  });

  it("shows nothing when there are none", async () => {
    await renderIt({ proposals: [] });
    await new Promise((r) => setTimeout(r, 0));
    expect(screen.queryByTestId("seo-proposals")).toBeNull();
  });
});
