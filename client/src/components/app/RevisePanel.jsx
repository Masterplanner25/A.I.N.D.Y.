import { useEffect, useState } from "react";
import { getRevisePreview } from "../../api/masterplan.js";
import { safeMap } from "../../utils/safe";
import { reviseChoicesReady } from "../../utils/genesisSession.js";

// MASTERPLAN_REFINE_VS_REVISE_SPEC §7.3: before a revise locks, what carries into the new version.
// An objective the draft keeps (by name, or by the owner's choice) takes its goals, works, strategies
// and open tasks with it; one it drops stays on the old version as the record. A strategy under a
// dropped objective is never moved silently: it is re-homed or set aside here, and the lock waits.
export default function RevisePanel({ sessionId, draftKey, onChange }) {
  const [preview, setPreview] = useState(null);
  const [error, setError] = useState(null);
  const [choices, setChoices] = useState({ objectives: {}, strategies: {}, reason: "" });

  useEffect(() => {
    let live = true;
    getRevisePreview(sessionId)
      .then((data) => {
        if (!live) return;
        const fresh = { objectives: {}, strategies: {}, reason: "" };
        setPreview(data);
        setChoices(fresh);
        onChange(fresh, reviseChoicesReady(data, fresh));
      })
      .catch((err) => live && setError(err?.message || "Could not read what this revise carries."));
    return () => {
      live = false;
    };
    // onChange is the parent's setter wrapper; the preview depends on the session and its draft only.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId, draftKey]);

  if (error) return <p className="text-xs text-amber-400">{error}</p>;
  if (!preview) return <p className="text-xs text-zinc-500">Reading what carries forward…</p>;

  const newNames = Array.isArray(preview.new_objectives) ? preview.new_objectives : [];
  const objectives = Array.isArray(preview.objectives) ? preview.objectives : [];
  const strategies = Array.isArray(preview.strategies) ? preview.strategies : [];
  const version = preview.revises_version || "the current version";

  const keptAs = (objectiveId) => {
    if (objectiveId in choices.objectives) return choices.objectives[objectiveId];
    return objectives.find((o) => o.id === objectiveId)?.kept_as ?? null;
  };
  const keptNames = new Set(safeMap(objectives, (o) => keptAs(o.id)).filter(Boolean));
  const added = newNames.filter((n) => !keptNames.has(n));

  const update = (next) => {
    setChoices(next);
    onChange(next, reviseChoicesReady(preview, next));
  };
  const setObjective = (id, value) =>
    update({ ...choices, objectives: { ...choices.objectives, [id]: value || null } });
  const setStrategy = (id, value) => {
    const strategiesChosen = { ...choices.strategies };
    if (value) strategiesChosen[id] = value;
    else delete strategiesChosen[id];
    update({ ...choices, strategies: strategiesChosen });
  };

  return (
    <div className="mb-4 rounded-xl border border-zinc-800 bg-zinc-950 p-4 text-sm text-zinc-200 space-y-4">
      <div>
        <p className="font-bold text-white">What carries into the new version</p>
        <p className="text-xs text-zinc-500 mt-1">
          A kept objective brings its goals, works, live strategies and open tasks. A dropped one stays on {version},
          with everything done under it.
        </p>
      </div>

      <div className="space-y-2">
        {safeMap(objectives, (o) => (
          <div key={o.id} className="flex flex-wrap items-center justify-between gap-2">
            <span>
              {o.name}
              <span className="ml-2 text-xs text-zinc-500">
                {o.goal_links} goal{o.goal_links === 1 ? "" : "s"} · {o.work_links} work{o.work_links === 1 ? "" : "s"}
              </span>
            </span>
            <select
              aria-label={`Keep ${o.name} as`}
              value={keptAs(o.id) || ""}
              onChange={(e) => setObjective(o.id, e.target.value)}
              className="rounded border border-zinc-700 bg-zinc-900 px-2 py-1 text-xs">
              {safeMap(newNames, (n) => (
                <option key={n} value={n}>Keep as {n}</option>
              ))}
              <option value="">Drop (stays on {version})</option>
            </select>
          </div>
        ))}
        {added.length > 0 && (
          <p className="text-xs text-zinc-400">New in this version: {added.join(", ")}</p>
        )}
      </div>

      {strategies.length > 0 && (
        <div className="space-y-2">
          <p className="text-xs uppercase tracking-wide text-zinc-500">Strategies being pursued</p>
          {safeMap(strategies, (s) => {
            const follows = s.objective_id ? keptAs(s.objective_id) : null;
            const needsAnswer = Boolean(s.objective_id) && !follows && !choices.strategies[s.id];
            return (
              <div key={s.id} className="flex flex-wrap items-center justify-between gap-2">
                <span className={needsAnswer ? "text-amber-400" : ""}>
                  {s.name}
                  {needsAnswer && <span className="ml-2 text-xs">its objective is dropped: choose</span>}
                </span>
                <select
                  aria-label={`Place ${s.name}`}
                  value={choices.strategies[s.id] || ""}
                  onChange={(e) => setStrategy(s.id, e.target.value)}
                  className="rounded border border-zinc-700 bg-zinc-900 px-2 py-1 text-xs">
                  <option value="">
                    {follows ? `Follows ${follows}` : s.objective_id ? "Choose…" : "Comes along, serving no objective"}
                  </option>
                  {safeMap(newNames, (n) => (
                    <option key={n} value={n}>Move under {n}</option>
                  ))}
                  <option value="displace">Set aside (stays on {version})</option>
                </select>
              </div>
            );
          })}
        </div>
      )}

      <label className="block text-xs text-zinc-500">
        Why the plan is changing (optional, kept with the record)
        <input
          value={choices.reason}
          maxLength={1000}
          onChange={(e) => update({ ...choices, reason: e.target.value })}
          className="mt-1 w-full rounded border border-zinc-700 bg-zinc-900 px-2 py-1 text-sm text-zinc-100"
        />
      </label>
    </div>
  );
}
