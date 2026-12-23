import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

// CAPACITY_AND_RUNWAY_SPEC phase 1: runway shown with its age and trend, a stale reading flagged (never shrunk), no
// reading reads "No reading yet" (never 0 months), and a reading is recorded or deleted by the person.

afterEach(() => {
  vi.resetModules();
  vi.clearAllMocks();
  vi.doUnmock("../api/capacity.js");
});

async function renderPanel(api) {
  vi.doMock("../api/capacity.js", () => ({
    recordCapacity: vi.fn().mockResolvedValue({}),
    deleteCapacityReading: vi.fn().mockResolvedValue({}),
    ...api,
  }));
  const { default: RunwayPanel } = await import("../components/app/RunwayPanel.jsx");
  render(<RunwayPanel />);
}

const READING = {
  id: "r1", liquid_balance: 21000, monthly_burn: 3000, currency: "USD", scope: "combined", as_of: "2026-11-19",
  runway_months: 7, staleness_days: 34, stale: true, trend: [10, 8, 7], note: null,
};

describe("RunwayPanel", () => {
  it("says there is no reading, never 0 months", async () => {
    await renderPanel({ getCapacity: vi.fn().mockResolvedValue({ current: [], recent: [], count: 0 }) });
    expect(await screen.findByTestId("runway-empty")).toHaveTextContent("No reading yet.");
  });

  it("shows runway, its trend, and flags a stale reading", async () => {
    await renderPanel({ getCapacity: vi.fn().mockResolvedValue({ current: [READING], recent: [READING], count: 1 }) });
    const current = await screen.findByTestId("runway-current");
    expect(current).toHaveTextContent("7 months");
    expect(current).toHaveTextContent("trend 10 → 8 → 7");
    expect(screen.getByTestId("runway-stale")).toHaveTextContent("From 34 days ago. Still about right?");
  });

  it("records a reading and deletes one", async () => {
    const recordCapacity = vi.fn().mockResolvedValue({});
    const deleteCapacityReading = vi.fn().mockResolvedValue({});
    await renderPanel({
      getCapacity: vi.fn().mockResolvedValue({ current: [READING], recent: [READING], count: 1 }),
      recordCapacity,
      deleteCapacityReading,
    });
    fireEvent.change(await screen.findByLabelText("Available to spend"), { target: { value: "12000" } });
    fireEvent.change(screen.getByLabelText("Out each month"), { target: { value: "4000" } });
    fireEvent.change(screen.getByLabelText("Whose money"), { target: { value: "business" } });
    fireEvent.click(screen.getByRole("button", { name: "Record" }));
    await waitFor(() => expect(recordCapacity).toHaveBeenCalledWith(
      { liquidBalance: 12000, monthlyBurn: 4000, scope: "business", asOf: "", note: "" }));
    fireEvent.click(screen.getByRole("button", { name: "Delete the reading of 2026-11-19" }));
    await waitFor(() => expect(deleteCapacityReading).toHaveBeenCalledWith("r1"));
  });
});
