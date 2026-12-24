import { safeMap } from "../../utils/safe";

// CAPACITY_AND_RUNWAY_SPEC §4 (phase 2): your runway beside a pace or phase-advance proposal. Evidence only: it says
// whether the date the proposal commits to is past the day your money runs out; it never changes what confirming does.
// `kind` is "pace" (the retarget date) or "phase" (the phase confirming would open).

function fmt(iso) {
  if (!iso) return "—";
  try {
    return new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
  } catch {
    return iso;
  }
}

function line(r) {
  const scope = r.scope === "combined" ? "" : ` (${r.scope})`;
  if (r.runway_months === null || r.runway_months === undefined) return `Runway${scope}: no outgoings declared.`;
  return `Runway${scope}: ${r.runway_months} months as of ${fmt(r.as_of)}, so it runs out around ${fmt(r.runs_out_on)}.`;
}

export default function RunwayNote({ runway, kind }) {
  if (!runway) return null;
  const readings = runway.readings || [];
  const style = { margin: "0 0 8px", fontSize: "11px", color: "#a1a1aa" };
  if (readings.length === 0) {
    return (
      <p data-testid="runway-note" style={style}>
        No runway reading: record one in the Runway panel to see whether this is affordable.
      </p>
    );
  }
  const stale = readings.filter((r) => r.stale);
  return (
    <div data-testid="runway-note" style={style}>
      {safeMap(readings, (r) => <p key={r.scope} style={{ margin: 0 }}>{line(r)}</p>)}
      {runway.short &&
        <p data-testid="runway-short" style={{ margin: "2px 0 0", color: "#fbbf24", fontWeight: "700" }}>
          {kind !== "phase"
            ? `Moving the target to ${fmt(runway.until)} is past the day your runway runs out.`
            : runway.needs_months
              ? `The next phase assumes ${runway.needs_months} months (to about ${fmt(runway.until)}): longer than your runway.`
              : `This phase runs to about ${fmt(runway.until)}: past the day your runway runs out.`}
        </p>}
      {stale.length > 0 &&
        <p data-testid="runway-note-stale" style={{ margin: "2px 0 0", color: "#71717a" }}>
          That reading is {stale[0].staleness_days} days old: update it in the Runway panel if it has changed.
        </p>}
    </div>
  );
}
