import { useCallback, useEffect, useState } from "react";
import { deleteCapacityReading, getCapacity, recordCapacity } from "../../api/capacity.js";
import { safeMap } from "../../utils/safe";
import { refusalMessage } from "../../lib/apiError.js";

// Runway (CAPACITY_AND_RUNWAY_SPEC, decided 2026-12-23): what you can spend, divided by what goes out each month.
// You declare both now and then; runway is worked out when shown, an old reading is flagged and never shrunk, and
// none of it is ever part of a score. Capacity is whether you can afford the plan, not how well it is going.

const BUTTON = "px-3 py-1.5 rounded-lg text-[11px] font-bold uppercase tracking-wider transition-colors disabled:opacity-40";
const PRIMARY = `${BUTTON} bg-[#00ffaa] text-black hover:bg-[#00ffaa]/80`;
const INPUT = "rounded-lg border border-zinc-800 bg-zinc-950 px-3 py-1.5 text-xs text-zinc-200 placeholder:text-zinc-600";
const SCOPES = [["combined", "combined"], ["personal", "personal"], ["business", "business"]];

function unwrap(response) {
  return response?.data && response?.current === undefined ? response.data : response;
}

function money(value, currency) {
  return `${Number(value).toLocaleString(undefined, { maximumFractionDigits: 0 })} ${currency || ""}`.trim();
}

function runwayText(reading) {
  if (reading.runway_months === null || reading.runway_months === undefined) return "no outgoings declared";
  return `${reading.runway_months} months`;
}

function ageText(days) {
  if (days <= 0) return "today";
  return days === 1 ? "1 day ago" : `${days} days ago`;
}

function Current({ reading }) {
  const trend = (reading.trend || []).filter((v) => v !== null && v !== undefined);
  return (
    <li className="space-y-1" data-testid="runway-current">
      <p className="text-sm text-zinc-200">
        <span className="font-bold text-[#00ffaa]">{runwayText(reading)}</span>
        {reading.scope !== "combined" && <span className="text-zinc-500"> · {reading.scope}</span>}
      </p>
      <p className="text-[11px] text-zinc-500">
        {money(reading.liquid_balance, reading.currency)} available, {money(reading.monthly_burn, reading.currency)} out
        a month · as of {reading.as_of}
        {trend.length > 1 && <> · trend {trend.join(" → ")}</>}
      </p>
      {reading.stale &&
        <p className="text-[11px] font-bold text-amber-400" data-testid="runway-stale">
          From {ageText(reading.staleness_days)}. Still about right?
        </p>}
    </li>
  );
}

function Record({ busy, onRecord }) {
  const [balance, setBalance] = useState("");
  const [burn, setBurn] = useState("");
  const [scope, setScope] = useState("combined");
  const [asOf, setAsOf] = useState("");
  const [note, setNote] = useState("");
  const b = Number(balance);
  const o = Number(burn);
  const valid = balance.trim() !== "" && burn.trim() !== "" && Number.isFinite(b) && Number.isFinite(o) && b >= 0 && o >= 0;
  const submit = async (e) => {
    e.preventDefault();
    if (!valid) return;
    if (await onRecord({ liquidBalance: b, monthlyBurn: o, scope, asOf, note: note.trim() })) {
      setBalance("");
      setBurn("");
      setAsOf("");
      setNote("");
    }
  };
  return (
    <form className="space-y-2" onSubmit={submit} data-testid="runway-record">
      <div className="flex flex-wrap items-center gap-2">
        <input aria-label="Available to spend" type="number" step="any" min="0" placeholder="available to spend"
          value={balance} onChange={(e) => setBalance(e.target.value)} className={`w-40 ${INPUT}`} />
        <input aria-label="Out each month" type="number" step="any" min="0" placeholder="out each month"
          value={burn} onChange={(e) => setBurn(e.target.value)} className={`w-36 ${INPUT}`} />
        <select aria-label="Whose money" value={scope} onChange={(e) => setScope(e.target.value)} className={INPUT}>
          {safeMap(SCOPES, ([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
        <input aria-label="As of" type="date" value={asOf} onChange={(e) => setAsOf(e.target.value)} className={INPUT} />
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <input aria-label="Runway note" placeholder="note (optional)" maxLength={500} value={note}
          onChange={(e) => setNote(e.target.value)} className={`min-w-0 flex-1 ${INPUT}`} />
        <button type="submit" className={PRIMARY} disabled={busy || !valid}>Record</button>
      </div>
      <p className="text-[11px] text-zinc-600">
        Outgoings only, not net of income: runway is how long the money lasts with nothing new coming in. One currency (USD
        unless you say otherwise).
      </p>
    </form>
  );
}

export default function RunwayPanel() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(
    () => getCapacity().then((r) => setData(unwrap(r)), (e) => setError(refusalMessage(e, "Could not load your runway."))),
    [],
  );

  useEffect(() => {
    load();
  }, [load]);

  const run = async (action) => {
    setBusy(true);
    setError("");
    try {
      await action();
      await load();
      return true;
    } catch (e) {
      setError(refusalMessage(e, "That didn't work."));
      return false;
    } finally {
      setBusy(false);
    }
  };

  if (!data && !error) return null;
  const current = data?.current || [];
  const recent = data?.recent || [];

  return (
    <section className="border border-zinc-800/60 rounded-lg p-4 space-y-3" data-testid="runway-panel">
      <div>
        <p className="text-[10px] uppercase tracking-wider text-zinc-600">Runway</p>
        <p className="text-xs text-zinc-400 mt-1">
          Whether you can afford the plan: what you can spend divided by what goes out each month. Never part of a score.
        </p>
      </div>
      {error && <p role="alert" className="text-xs text-red-400">{error}</p>}
      {current.length === 0
        ? <p className="text-[11px] text-zinc-500" data-testid="runway-empty">No reading yet.</p>
        : <ul className="space-y-2">{safeMap(current, (r) => <Current key={r.id} reading={r} />)}</ul>}
      <Record busy={busy} onRecord={(entry) => run(() => recordCapacity(entry))} />
      {recent.length > 0 &&
        <details className="text-[11px] text-zinc-500">
          <summary className="cursor-pointer">Readings ({data.count})</summary>
          <ul className="mt-1 space-y-1">
            {safeMap(recent, (r) => (
              <li key={r.id} className="flex items-center gap-2" data-testid="runway-reading">
                <span>{r.as_of} · {r.scope} · {runwayText(r)}{r.note ? ` · ${r.note}` : ""}</span>
                <button type="button" disabled={busy} className="text-zinc-600 hover:text-red-400"
                  aria-label={`Delete the reading of ${r.as_of}`}
                  onClick={() => run(() => deleteCapacityReading(r.id))}>delete</button>
              </li>
            ))}
          </ul>
        </details>}
    </section>
  );
}
