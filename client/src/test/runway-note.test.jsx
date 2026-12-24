import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import RunwayNote from "../components/app/RunwayNote.jsx";

// CAPACITY_AND_RUNWAY_SPEC phase 2: runway beside a pace or phase-advance proposal. Months and dates only; a shortfall
// is named, never refused; no reading asks for one.

const READING = {
  scope: "combined", runway_months: 7, as_of: "2026-12-01", staleness_days: 40, stale: true,
  runs_out_on: "2027-07-02", short: true,
};

describe("RunwayNote", () => {
  it("renders nothing without runway evidence", () => {
    const { container } = render(<RunwayNote runway={undefined} kind="pace" />);
    expect(container).toBeEmptyDOMElement();
  });

  it("asks for a reading when there is none", () => {
    render(<RunwayNote runway={{ readings: [], short: false }} kind="pace" />);
    expect(screen.getByTestId("runway-note")).toHaveTextContent("No runway reading");
  });

  it("names a retarget past the runway, and a stale reading", () => {
    render(<RunwayNote runway={{ readings: [READING], short: true, stale: true, until: "2028-01-01" }} kind="pace" />);
    expect(screen.getByTestId("runway-note")).toHaveTextContent("Runway: 7 months");
    expect(screen.getByTestId("runway-short")).toHaveTextContent("past the day your runway runs out");
    expect(screen.getByTestId("runway-note-stale")).toHaveTextContent("40 days old");
  });

  it("says how long the next phase assumes", () => {
    render(<RunwayNote runway={{ readings: [{ ...READING, stale: false }], short: true, until: "2027-12-23",
      needs_months: 12 }} kind="phase" />);
    expect(screen.getByTestId("runway-short")).toHaveTextContent("The next phase assumes 12 months");
    expect(screen.queryByTestId("runway-note-stale")).toBeNull();
  });

  it("says nothing about a shortfall when the runway covers it", () => {
    render(<RunwayNote runway={{ readings: [{ ...READING, short: false, stale: false }], short: false }} kind="pace" />);
    expect(screen.queryByTestId("runway-short")).toBeNull();
  });
});
