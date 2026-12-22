import { useEffect, useState } from "react";
import { getRefinements } from "../../api/masterplan.js";
import { safeMap } from "../../utils/safe";
import { TRIGGER, describeChange, describeProposal } from "../../utils/planRefine.js";

// The review's parts (MASTERPLAN_REFINE_VS_REVISE_SPEC §7.2): the controls that stage a change on the plan map, the bar
// that holds the staged changes and the one reason (required), and the history of what changed. Nothing staged
// applies until the person confirms; the server checks every change against the plan before any applies.

const MINI = "rounded border border-zinc-700 px-1.5 py-0.5 text-[10px] font-semibold text-zinc-300 hover:bg-zinc-800";
const FIELD = "rounded border border-zinc-800 bg-zinc-950 px-1 py-0.5 text-[11px] text-zinc-200";
const OUTCOMES = [["worked", "it worked"], ["did_not_work", "it did not work"], ["inconclusive", "inconclusive"]];

export function StrategyEdit({ strategy, objectives, phases, stage }) {
  const [mode, setMode] = useState(null); // "rename" | "task" | "conclude"
  const [text, setText] = useState("");
  const [hours, setHours] = useState("");
  const name = strategy.name;
  const close = () => { setMode(null); setText(""); setHours(""); };
  const finished = ["concluded", "abandoned", "displaced"].includes(strategy.status);

  return (
    <div data-testid="strategy-edit" className="ml-2 mt-1 flex flex-wrap items-center gap-1.5">
      {strategy.status === "proposed" && (
        <button type="button" className={MINI}
          onClick={() => stage({ op: "start", strategy_id: strategy.id, label: `Start "${name}"` })}>Start</button>
      )}
      {strategy.status === "active" && (
        <>
          <button type="button" className={MINI} onClick={() => setMode("conclude")}>Conclude</button>
          <button type="button" className={MINI}
            onClick={() => stage({ op: "abandon", strategy_id: strategy.id, label: `Abandon "${name}" (tried, did not work)` })}>
            Abandon
          </button>
        </>
      )}
      {!finished && (
        <button type="button" className={MINI}
          onClick={() => stage({ op: "displace", strategy_id: strategy.id, label: `Set aside "${name}" (did something else)` })}>
          Set aside
        </button>
      )}
      <select aria-label={`Objective of ${name}`} className={FIELD} value={strategy.objective_id || ""}
        onChange={(e) => {
          const to = objectives.find((o) => o.id === e.target.value);
          stage({ op: "set_objective", strategy_id: strategy.id, objective_id: e.target.value || null,
            label: `"${name}" serves ${to ? to.name : "no objective"}` });
        }}>
        <option value="">serves: no objective</option>
        {safeMap(objectives, (o) => <option key={o.id} value={o.id}>serves: {o.name}</option>)}
      </select>
      <select aria-label={`Phase of ${name}`} className={FIELD} value={strategy.phase_id || ""}
        onChange={(e) => {
          const to = phases.find((p) => p.id === e.target.value);
          stage({ op: "move", strategy_id: strategy.id, phase_id: e.target.value || null,
            label: `Move "${name}" to ${to ? to.name : "no phase"}` });
        }}>
        <option value="">phase: none</option>
        {safeMap(phases, (p) => <option key={p.id} value={p.id}>phase: {p.name}</option>)}
      </select>
      <button type="button" className={MINI} onClick={() => { setMode("rename"); setText(name); }}>Rename</button>
      {!finished && <button type="button" className={MINI} onClick={() => setMode("task")}>+ task</button>}

      {mode === "conclude" && (
        <span className="flex items-center gap-1">
          {safeMap(OUTCOMES, ([value, words]) => (
            <button key={value} type="button" className={MINI}
              onClick={() => { stage({ op: "conclude", strategy_id: strategy.id, outcome: value,
                label: `Conclude "${name}": ${words}` }); close(); }}>
              {words}
            </button>
          ))}
          <button type="button" className="text-[10px] text-zinc-500" onClick={close}>cancel</button>
        </span>
      )}
      {mode === "rename" && (
        <form className="flex items-center gap-1" onSubmit={(e) => {
          e.preventDefault();
          if (text.trim() && text.trim() !== name) {
            stage({ op: "rename_strategy", strategy_id: strategy.id, name: text.trim(), label: `Rename "${name}" to "${text.trim()}"` });
          }
          close();
        }}>
          <input aria-label={`New name for ${name}`} className={FIELD} value={text} onChange={(e) => setText(e.target.value)} />
          <button type="submit" className={MINI}>Stage</button>
        </form>
      )}
      {mode === "task" && (
        <form className="flex items-center gap-1" onSubmit={(e) => {
          e.preventDefault();
          if (text.trim()) {
            stage({ op: "add_task", strategy_id: strategy.id, name: text.trim(),
              ...(hours ? { estimated_hours: Number(hours) } : {}),
              label: `Add task "${text.trim()}" to "${name}"${hours ? ` (${hours}h)` : ""}` });
          }
          close();
        }}>
          <input aria-label={`New task for ${name}`} placeholder="task" className={FIELD} value={text}
            onChange={(e) => setText(e.target.value)} />
          <input aria-label={`Hours for the new task on ${name}`} placeholder="hours" type="number" min="0" step="0.5"
            className={`${FIELD} w-16`} value={hours} onChange={(e) => setHours(e.target.value)} />
          <button type="submit" className={MINI}>Stage</button>
        </form>
      )}
    </div>
  );
}

export function AddStrategy({ objective, phases, stage }) {
  const [name, setName] = useState("");
  const [phase, setPhase] = useState("");
  return (
    <form data-testid="add-strategy" className="mt-2 flex flex-wrap items-center gap-1" onSubmit={(e) => {
      e.preventDefault();
      if (!name.trim()) return;
      stage({ op: "add_strategy", name: name.trim(), objective_id: objective.id, phase_id: phase || null,
        label: `Add strategy "${name.trim()}" to ${objective.name}` });
      setName("");
    }}>
      <input aria-label={`New strategy for ${objective.name}`} placeholder="new strategy" className={FIELD}
        value={name} onChange={(e) => setName(e.target.value)} />
      <select aria-label={`Phase of the new strategy for ${objective.name}`} className={FIELD} value={phase}
        onChange={(e) => setPhase(e.target.value)}>
        <option value="">phase: none</option>
        {safeMap(phases, (p) => <option key={p.id} value={p.id}>phase: {p.name}</option>)}
      </select>
      <button type="submit" className={MINI}>Stage</button>
    </form>
  );
}

// One of the agent's proposals, beside what it would change (MASTERPLAN_REFINE_VS_REVISE_SPEC §7.11). Accept stages it
// in the review with the agent's why as a reason to edit; nothing applies until the review is confirmed.
export function ProposalCard({ proposal, names, staged, onAccept, onDismiss, busy }) {
  const [noting, setNoting] = useState(false);
  const [note, setNote] = useState("");
  const tasks = proposal.change?.tasks || [];
  return (
    <div data-testid="plan-proposal" className="mt-2 rounded-lg border border-sky-800/60 bg-sky-950/20 p-2 text-[12px]">
      <div className="text-[10px] font-bold uppercase tracking-wider text-sky-300">The agent proposes</div>
      <div className="text-zinc-200">{describeProposal(proposal, names)}</div>
      {tasks.length > 0 && (
        <ul className="ml-4 list-disc text-[11px] text-zinc-400">
          {safeMap(tasks, (t, i) => <li key={i}>{t.name}</li>)}
        </ul>
      )}
      <p className="mt-0.5 text-[11px] text-zinc-400">Why: {proposal.why}</p>
      {staged ? (
        <p className="mt-1 text-[11px] text-sky-300">Staged in the review below.</p>
      ) : noting ? (
        <form className="mt-1 flex flex-wrap items-center gap-1" onSubmit={(e) => { e.preventDefault(); onDismiss(note.trim()); }}>
          <input aria-label="Why not (optional, the agent sees it)" placeholder="why not (optional)" maxLength={600}
            className={FIELD} value={note} onChange={(e) => setNote(e.target.value)} />
          <button type="submit" disabled={busy} className={MINI}>Dismiss</button>
          <button type="button" className="text-[10px] text-zinc-500" onClick={() => setNoting(false)}>cancel</button>
        </form>
      ) : (
        <div className="mt-1 flex gap-1.5">
          <button type="button" disabled={busy} className={MINI} onClick={onAccept}>Accept into the review</button>
          <button type="button" disabled={busy} className={MINI} onClick={() => setNoting(true)}>Dismiss</button>
        </div>
      )}
    </div>
  );
}

export function ReviewBar({ staged, onUnstage, onConfirm, onCancel, busy, error, suggestedReason }) {
  const [reason, setReason] = useState("");
  // A proposal opening the review offers its why as the reason; words already written stay.
  useEffect(() => {
    if (suggestedReason) setReason((r) => (r.trim() ? r : suggestedReason));
  }, [suggestedReason]);
  const ready = staged.length > 0 && reason.trim() && !busy;
  return (
    <div data-testid="review-bar" className="mt-4 rounded-lg border border-[#00ffaa]/40 bg-black/40 p-3">
      <div className="text-[12px] font-bold text-zinc-100">
        {staged.length ? `${staged.length} ${staged.length === 1 ? "change" : "changes"} staged` : "Nothing staged yet"}
      </div>
      <p className="mt-0.5 text-[11px] text-zinc-500">
        Change how the plan is pursued: strategies, phases, tasks. Nothing applies until you confirm. What the plan aims
        at (its objectives, vision and success) changes in a new version, in Genesis.
      </p>
      <ul className="mt-2 space-y-0.5">
        {safeMap(staged, (c, i) => (
          <li key={c.key} data-testid="staged-change" className="flex items-center gap-2 text-[12px] text-zinc-300">
            <span>{c.label}</span>
            <button type="button" aria-label={`Unstage: ${c.label}`} className="text-[11px] text-zinc-500 hover:text-red-400"
              onClick={() => onUnstage(i)}>✕</button>
          </li>
        ))}
      </ul>
      <label className="mt-2 block text-[11px] text-zinc-400">
        Why (required)
        <textarea aria-label="Why the plan is changing" rows={2} maxLength={1000} value={reason}
          onChange={(e) => setReason(e.target.value)} className={`${FIELD} mt-1 block w-full`} />
      </label>
      {error && <p data-testid="review-error" className="mt-1 text-[11px] text-red-400">{error}</p>}
      <div className="mt-2 flex gap-2">
        <button type="button" disabled={!ready} onClick={() => onConfirm(reason.trim())}
          className="rounded-lg bg-[#00ffaa] px-3 py-1.5 text-[11px] font-bold uppercase tracking-wider text-black disabled:opacity-40">
          {busy ? "Applying…" : "Confirm changes"}
        </button>
        <button type="button" onClick={onCancel}
          className="rounded-lg border border-zinc-700 px-3 py-1.5 text-[11px] font-bold uppercase tracking-wider text-zinc-400">
          Cancel
        </button>
      </div>
    </div>
  );
}

export function RefinementHistory({ planId, reloadKey }) {
  const [items, setItems] = useState(null);
  const [all, setAll] = useState(false);
  useEffect(() => {
    let cancelled = false;
    getRefinements(planId)
      .then((res) => { if (!cancelled) setItems(res?.refinements || res?.data?.refinements || []); })
      .catch(() => { if (!cancelled) setItems([]); });
    return () => { cancelled = true; };
  }, [planId, reloadKey]);
  if (!items || items.length === 0) return null;
  const shown = all ? items : items.slice(0, 5);
  return (
    <div data-testid="refinement-history" className="mt-4 border-t border-zinc-900 pt-3">
      <div className="text-[11px] font-bold uppercase tracking-wider text-zinc-500">What changed, and why</div>
      <ul className="mt-1 space-y-2">
        {safeMap(shown, (r) => (
          <li key={r.id} data-testid="refinement" className="text-[12px]">
            <div className="text-zinc-400">
              <span className="text-zinc-500">{String(r.created_at || "").slice(0, 10)}</span>
              {TRIGGER[r.trigger] && <span className="ml-2 text-[10px] text-zinc-500">({TRIGGER[r.trigger]})</span>}
              {" "}
              <span className="text-zinc-200">{r.reason ? `"${r.reason}"` : "no reason given"}</span>
            </div>
            <ul className="ml-4 list-disc text-zinc-400">
              {safeMap(r.changes || [], (c, i) => <li key={i}>{describeChange(c)}</li>)}
            </ul>
          </li>
        ))}
      </ul>
      {items.length > 5 && (
        <button type="button" className="mt-1 text-[11px] text-zinc-500 hover:text-zinc-300" onClick={() => setAll((v) => !v)}>
          {all ? "Show fewer" : `Show all ${items.length}`}
        </button>
      )}
    </div>
  );
}
