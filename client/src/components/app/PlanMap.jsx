import { useEffect, useMemo, useRef, useState } from "react";
import { dismissPlanProposal, getPlanProposals, getStrategyLayer, refinePlan } from "../../api/masterplan.js";
import { getGoalsOverview } from "../../api/goals.js";
import { getTasks } from "../../api/tasks.js";
import { safeMap } from "../../utils/safe";
import { refusalMessage } from "../../lib/apiError.js";
import { AddStrategy, ProposalCard, RefinementHistory, ReviewBar, StrategyEdit } from "./PlanRefine.jsx";
import { forServer, proposalIdsOf, stagedFromProposal } from "../../utils/planRefine.js";

// How the plan fits together (MASTERPLAN_REFINE_VS_REVISE_SPEC §7.6, owner 2026-12-20: "the user needs to know how
// the objectives, strategies, tasks and goals fit together with your masterplan"). Read-only. Goals sit above the
// objectives that serve them; each objective holds its strategies and each strategy its tasks. The gaps are named
// where they are, because they are what a refine acts on. "Refine the plan" turns it into the review (§7.2): changes
// are staged here, confirmed with one reason, and recorded as one refinement. Nothing here is new data: the plan's strategy layer, the
// goals and the task list.

const FINISHED = new Set(["concluded", "abandoned", "displaced"]);
const STATUS_COLOR = {
  proposed: "text-zinc-400 border-zinc-700",
  active: "text-yellow-300 border-yellow-700/60",
  concluded: "text-[#00ffaa] border-[#00ffaa]/40",
  abandoned: "text-red-400 border-red-800/60",
  displaced: "text-violet-300 border-violet-800/60",
};

// The goals overview comes back wrapped or not depending on the path; the Goals panel reads it the same way.
function unwrapGoals(response) {
  return response?.data && !response?.proposed ? response.data : response;
}

function goalState(goal) {
  if (goal.check_in?.due) return "check-in due";
  if (goal.measure === "declared") return "declared";
  if (goal.progress === null || goal.progress === undefined) {
    return goal.check_in?.cadence && !goal.check_in.count ? "no check-in yet" : "not measured yet";
  }
  return `${Math.round(goal.progress * 100)}%`;
}

function Gap({ children, testId }) {
  return (
    <p data-testid={testId || "plan-map-gap"} className="mt-1 text-[11px] text-amber-400">
      {children}
    </p>
  );
}

function Tag({ children, className = "" }) {
  return (
    <span className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${className}`}>
      {children}
    </span>
  );
}

function StrategyRow({ strategy, counts, phaseName, tasks, edit, proposalCards }) {
  const [open, setOpen] = useState(false);
  const total = counts?.total || 0;
  const done = counts?.completed || 0;
  const openCount = total - done;
  const finished = FINISHED.has(strategy.status);
  return (
    <li data-testid="plan-map-strategy" className={`py-1 ${finished ? "opacity-60" : ""}`}>
      <div className="flex flex-wrap items-center gap-2">
        <Tag className={STATUS_COLOR[strategy.status] || STATUS_COLOR.proposed}>{strategy.status}</Tag>
        <span className="text-sm text-zinc-200">{strategy.name}</span>
        {phaseName && <Tag className="border-zinc-800 text-zinc-500">{phaseName}</Tag>}
        <button
          type="button"
          disabled={!total && !edit}
          onClick={() => setOpen((v) => !v)}
          className="text-[11px] text-zinc-500 hover:text-zinc-300 disabled:cursor-default disabled:hover:text-zinc-500">
          {total ? `${openCount} open · ${done} done${open ? " ▴" : " ▾"}` : "no tasks"}
        </button>
      </div>
      {strategy.status === "active" && openCount === 0 && (
        <Gap>An active strategy with no open tasks: nothing is being done on it.</Gap>
      )}
      {proposalCards}
      {edit && <StrategyEdit strategy={strategy} objectives={edit.objectives} phases={edit.phases} stage={edit.stage} />}
      {(open || (edit && tasks.length > 0)) && (
        <ul className="ml-4 mt-1 space-y-0.5">
          {tasks.length === 0 && total > 0 && <li className="text-[11px] text-zinc-500">Loading tasks…</li>}
          {safeMap(tasks, (t) => (
            <li key={t.task_id} className="text-[12px] text-zinc-400">
              <span className={t.status === "completed" ? "line-through text-zinc-600" : ""}>{t.task_name}</span>
              {t.status !== "completed" && t.status !== "pending" && (
                <span className="ml-1 text-[10px] text-zinc-500">({t.status})</span>
              )}
              {edit && t.status !== "completed" && (
                <button type="button" aria-label={`Remove the task ${t.task_name}`}
                  className="ml-2 text-[10px] text-zinc-500 hover:text-red-400"
                  onClick={() => edit.stage({ op: "remove_task", task_id: t.task_id, label: `Remove the task "${t.task_name}"` })}>
                  remove
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </li>
  );
}

// `seed` opens the review from a proposal elsewhere on the page (a phase closing, the pace): {id, changes, trigger,
// evidence, reason}. `onApplied` tells the page a review was confirmed, so the other panels read the plan again.
export default function PlanMap({ planId, seed = null, onApplied = null }) {
  const [layer, setLayer] = useState(null);
  const [goals, setGoals] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [failed, setFailed] = useState(false);
  const [showFinished, setShowFinished] = useState(false);
  const [editing, setEditing] = useState(false);
  const [staged, setStaged] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [proposals, setProposals] = useState([]);
  const [context, setContext] = useState(null);   // {trigger, evidence} of a review a proposal opened
  const [suggested, setSuggested] = useState("");
  const [answering, setAnswering] = useState(false);
  const barRef = useRef(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      getStrategyLayer(planId),
      getGoalsOverview().catch(() => null),
      getTasks().catch(() => null),
      // Optional, like goals and tasks: the map stands without them.
      Promise.resolve().then(() => getPlanProposals(planId)).catch(() => null),
    ])
      .then(([layerData, overview, taskData, proposalData]) => {
        if (cancelled) return;
        setLayer(layerData || null);
        // The rule's conclude card carries the agent's conclude on the same strategy (§7.11 decision 5).
        setProposals((proposalData?.proposals || proposalData?.data?.proposals || []).filter((p) => !p.on_rule_card));
        setGoals(unwrapGoals(overview)?.goals || []);
        setTasks(Array.isArray(taskData) ? taskData : []);
      })
      .catch(() => { if (!cancelled) setFailed(true); });
    return () => { cancelled = true; };
  }, [planId, reloadKey]);

  const view = useMemo(() => {
    if (!layer) return null;
    const objectives = layer.objectives || [];
    const strategies = layer.strategies || [];
    const counts = layer.strategy_task_counts || {};
    const phaseName = Object.fromEntries(safeMap(layer.phases || [], (p) => [p.id, p.name]));
    const planTasks = tasks.filter((t) => Number(t.masterplan_id) === Number(planId));
    const tasksBy = {};
    for (const t of planTasks) {
      if (t.strategy_id) (tasksBy[t.strategy_id] ||= []).push(t);
    }
    const open = (s) => (counts[s.id]?.total || 0) - (counts[s.id]?.completed || 0);
    const goalsBy = {};
    for (const g of goals) for (const o of g.objectives || []) (goalsBy[o.id] ||= []).push(g);
    const strategiesBy = {};
    const unhoused = [];
    for (const s of strategies) {
      if (s.objective_id && objectives.some((o) => o.id === s.objective_id)) (strategiesBy[s.objective_id] ||= []).push(s);
      else unhoused.push(s);
    }
    const objectiveOpen = (oid) => (strategiesBy[oid] || []).some((s) => !FINISHED.has(s.status) && open(s) > 0);
    return {
      objectives, counts, phaseName, tasksBy, goalsBy, strategiesBy, unhoused, objectiveOpen,
      looseTasks: planTasks.filter((t) => !t.strategy_id && t.status !== "completed"),
    };
  }, [layer, goals, tasks, planId]);

  // A newer choice for the same strategy's objective, phase or name replaces the staged one.
  const stage = (op) => {
    setNotice(null);
    setError(null);
    setStaged((list) => {
      const same = ["set_objective", "move", "rename_strategy"].includes(op.op)
        ? (c) => c.op === op.op && c.strategy_id === op.strategy_id
        : () => false;
      return [...list.filter((c) => !same(c)), { ...op, key: `${Date.now()}-${Math.random()}` }];
    });
  };

  const names = useMemo(() => Object.fromEntries([
    ...safeMap(layer?.objectives || [], (o) => [o.id, o.name]),
    ...safeMap(layer?.strategies || [], (st) => [st.id, st.name]),
  ]), [layer]);

  const openReview = () => {
    setEditing(true);
    setNotice(null);
    setTimeout(() => barRef.current?.scrollIntoView?.({ behavior: "smooth", block: "center" }), 0);
  };

  // A proposal from the phase or pace card: the review opens with its change staged and its evidence kept.
  useEffect(() => {
    if (!seed?.id) return;
    openReview();
    for (const op of seed.changes || []) stage(op);
    setContext({ trigger: seed.trigger || "owner", evidence: seed.evidence || null });
    if (seed.reason) setSuggested(seed.reason);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [seed?.id]);

  const accept = (p) => {
    if (staged.some((c) => c.proposal_id === p.id)) return;
    openReview();
    stage(stagedFromProposal(p, names));
    setSuggested(p.why);
  };

  const dismiss = async (p, note) => {
    setAnswering(true);
    setError(null);
    try {
      await dismissPlanProposal(planId, p.id, note || null);
      setProposals((list) => list.filter((x) => x.id !== p.id));
    } catch (err) {
      setError(refusalMessage(err, "The proposal could not be dismissed."));
    } finally {
      setAnswering(false);
    }
  };

  const endReview = () => {
    setEditing(false);
    setStaged([]);
    setContext(null);
    setSuggested("");
  };

  const cardsFor = (match) => safeMap(proposals.filter(match), (p) => (
    <ProposalCard key={p.id} proposal={p} names={names} busy={answering}
      staged={staged.some((c) => c.proposal_id === p.id)}
      onAccept={() => accept(p)} onDismiss={(note) => dismiss(p, note)} />
  ));

  const confirm = async (reason) => {
    setBusy(true);
    setError(null);
    try {
      // A plain review sends what it always has; a proposal adds where it came from.
      const ids = proposalIdsOf(staged);
      const res = await refinePlan(planId, {
        reason, changes: forServer(staged),
        ...(context ? { trigger: context.trigger, evidence: context.evidence } : {}),
        ...(ids.length ? { proposalIds: ids } : {}),
      });
      const result = res?.data && res.applied === undefined ? res.data : res;
      if (result?.failed) {
        setError(`Stopped at change ${result.failed.index + 1}: ${result.failed.message}. The ${result.applied} before it applied and are recorded.`);
      } else {
        setNotice(result?.applied
          ? `${result.applied} ${result.applied === 1 ? "change" : "changes"} applied and recorded.`
          : "Nothing changed: the plan already read that way.");
      }
      endReview();
      setReloadKey((k) => k + 1);
      onApplied?.();
    } catch (err) {
      setError(refusalMessage(err, "The review could not be applied."));
    } finally {
      setBusy(false);
    }
  };

  if (failed) return null;
  if (!view) {
    return <div data-testid="plan-map" className="mt-4 text-[12px] text-zinc-500">Loading how the plan fits together…</div>;
  }

  const finishedCount = (layer.strategies || []).filter((s) => FINISHED.has(s.status)).length;
  const edit = editing ? { objectives: view.objectives, phases: layer.phases || [], stage } : null;
  const strategiesOpen = (layer.strategies || []).filter((s) => !FINISHED.has(s.status));
  const shown = (list) => (showFinished ? list : list.filter((s) => !FINISHED.has(s.status)));

  return (
    <section data-testid="plan-map" className="mt-5 rounded-xl border border-zinc-800 bg-zinc-950/60 p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="m-0 text-sm font-extrabold tracking-wide text-zinc-100">How your plan fits together</h3>
        <span className="flex items-center gap-3">
          {finishedCount > 0 && (
            <button type="button" onClick={() => setShowFinished((v) => !v)}
              className="text-[11px] text-zinc-500 hover:text-zinc-300">
              {showFinished ? "Hide" : "Show"} {finishedCount} finished {finishedCount === 1 ? "strategy" : "strategies"}
            </button>
          )}
          {!editing && (
            <button type="button" onClick={() => { setEditing(true); setNotice(null); setError(null); }}
              className="rounded-lg border border-[#00ffaa]/50 px-3 py-1 text-[11px] font-bold uppercase tracking-wider text-[#00ffaa] hover:bg-[#00ffaa]/10">
              Refine the plan
            </button>
          )}
        </span>
      </div>
      {notice && <p data-testid="review-notice" className="mt-1 text-[11px] text-[#00ffaa]">{notice}</p>}
      {proposals.length > 0 && (
        <p data-testid="plan-proposals-count" className="mt-1 text-[11px] text-sky-300">
          The agent proposes {proposals.length === 1 ? "a change" : `${proposals.length} changes`}, shown beside what
          {proposals.length === 1 ? " it changes" : " each changes"}. Nothing changes until you accept and confirm.
        </p>
      )}
      <p data-testid="plan-map-legend" className="mt-1 text-[11px] leading-relaxed text-zinc-500">
        A <strong className="text-zinc-300">goal</strong> is what you want. An <strong className="text-zinc-300">objective</strong> is
        one of the plan&apos;s major outcomes, and it serves your goals. A <strong className="text-zinc-300">strategy</strong> is
        the approach you are taking to an objective. A <strong className="text-zinc-300">task</strong> is an action. Phases
        are <em>when</em>, shown on each strategy.
      </p>

      {goals.length > 0 && (
        <div data-testid="plan-map-goals" className="mt-3 flex flex-wrap gap-2">
          {safeMap(goals, (g) => {
            const served = (g.objectives || []).length > 0;
            const working = (g.objectives || []).some((o) => view.objectiveOpen(o.id));
            return (
              <div key={g.id} data-testid="plan-map-goal" className="min-w-[200px] flex-1 rounded-lg border border-zinc-800 px-3 py-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[13px] font-bold text-zinc-100">{g.name}</span>
                  <span className={`text-[11px] ${g.check_in?.due ? "text-amber-400" : "text-zinc-400"}`}>{goalState(g)}</span>
                </div>
                <p className="mt-0.5 text-[11px] text-zinc-500">
                  {served ? `served by ${safeMap(g.objectives, (o) => o.name).join(", ")}` : "served by no objective"}
                </p>
                {!served && <Gap>Nothing in the plan serves this goal.</Gap>}
                {served && !working && <Gap>No open task serves this goal.</Gap>}
              </div>
            );
          })}
        </div>
      )}

      <div className="mt-3 grid gap-3" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))" }}>
        {safeMap(view.objectives, (o) => {
          const list = view.strategiesBy[o.id] || [];
          const live = list.filter((s) => s.status === "active");
          return (
            <div key={o.id} data-testid="plan-map-objective" className="rounded-lg border border-zinc-800 p-3">
              <div className="text-[10px] font-bold uppercase tracking-wider text-zinc-500">Objective</div>
              <div className="text-[14px] font-bold text-[#00ffaa]">{o.name}</div>
              <p className="mt-0.5 text-[11px] text-zinc-500">
                {(view.goalsBy[o.id] || []).length
                  ? `serves ${safeMap(view.goalsBy[o.id], (g) => g.name).join(", ")}`
                  : "serves no goal yet"}
              </p>
              {live.length === 0 && <Gap>No active strategy: nothing is pursuing this objective.</Gap>}
              <ul className="mt-2 border-t border-zinc-900 pt-1">
                {safeMap(shown(list), (s) => (
                  <StrategyRow key={s.id} strategy={s} counts={view.counts[s.id]}
                    phaseName={view.phaseName[s.phase_id]} tasks={view.tasksBy[s.id] || []} edit={edit}
                    proposalCards={cardsFor((p) => p.kind === "conclude_strategy" && p.change?.strategy_id === s.id)} />
                ))}
              </ul>
              {cardsFor((p) => p.kind === "new_strategy" && p.change?.objective_id === o.id)}
              {editing && <AddStrategy objective={o} phases={layer.phases || []} stage={stage} />}
            </div>
          );
        })}
      </div>

      {(shown(view.unhoused).length > 0 || view.looseTasks.length > 0) && (
        <div data-testid="plan-map-loose" className="mt-3 rounded-lg border border-dashed border-amber-900/60 p-3">
          {shown(view.unhoused).length > 0 && (
            <>
              <Gap testId="plan-map-unhoused">
                {shown(view.unhoused).length === 1 ? "A strategy serves" : `${shown(view.unhoused).length} strategies serve`} no
                objective, so nothing it does reaches a goal.
              </Gap>
              <ul className="mt-1">
                {safeMap(shown(view.unhoused), (s) => (
                  <StrategyRow key={s.id} strategy={s} counts={view.counts[s.id]}
                    phaseName={view.phaseName[s.phase_id]} tasks={view.tasksBy[s.id] || []} edit={edit}
                    proposalCards={cardsFor((p) => p.kind === "conclude_strategy" && p.change?.strategy_id === s.id)} />
                ))}
              </ul>
            </>
          )}
          {view.looseTasks.length > 0 && (
            <Gap testId="plan-map-loose-tasks">
              {view.looseTasks.length === 1 ? "1 open task belongs" : `${view.looseTasks.length} open tasks belong`} to no
              strategy: {safeMap(view.looseTasks.slice(0, 5), (t) => t.task_name).join(", ")}
              {view.looseTasks.length > 5 ? ", …" : ""}
            </Gap>
          )}
          {editing && view.looseTasks.length > 0 && (
            <ul className="mt-1 space-y-1">
              {safeMap(view.looseTasks, (t) => (
                <li key={t.task_id} className="flex items-center gap-2 text-[12px] text-zinc-400">
                  {t.task_name}
                  <select aria-label={`Strategy for ${t.task_name}`} value=""
                    className="rounded border border-zinc-800 bg-zinc-950 px-1 py-0.5 text-[11px] text-zinc-200"
                    onChange={(e) => {
                      const to = strategiesOpen.find((s) => s.id === e.target.value);
                      if (to) stage({ op: "attach_tasks", strategy_id: to.id, task_ids: [t.task_id],
                        label: `"${t.task_name}" joins "${to.name}"` });
                    }}>
                    <option value="">join a strategy…</option>
                    {safeMap(strategiesOpen, (s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                  </select>
                  <button type="button" aria-label={`Remove the task ${t.task_name}`}
                    className="text-[10px] text-zinc-500 hover:text-red-400"
                    onClick={() => stage({ op: "remove_task", task_id: t.task_id, label: `Remove the task "${t.task_name}"` })}>
                    remove
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* A new strategy proposed for no objective, or one the map does not show, still has a place to be answered. */}
      {cardsFor((p) => p.kind === "new_strategy" && !view.objectives.some((o) => o.id === p.change?.objective_id))}

      {editing && (
        <div ref={barRef}>
          <ReviewBar staged={staged} busy={busy} error={error} suggestedReason={suggested}
            onUnstage={(i) => setStaged((list) => list.filter((_, j) => j !== i))}
            onConfirm={confirm}
            onCancel={() => { endReview(); setError(null); }} />
        </div>
      )}
      {!editing && error && <p data-testid="review-error" className="mt-2 text-[11px] text-red-400">{error}</p>}

      <RefinementHistory planId={planId} reloadKey={reloadKey} />
    </section>
  );
}
