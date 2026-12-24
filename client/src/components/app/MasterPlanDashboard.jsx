import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  listMasterPlans,
  getMasterPlan,
  activateMasterPlan,
  setMasterplanAnchor,
  getMasterplanProjection,
  revisePlan,
} from "../../api/masterplan.js";
import { writeStoredSessionId } from "../../utils/genesisSession.js";
import { refusalMessage } from "../../lib/apiError.js";
import { Toast } from "../shared/Toast";
import { LoadingPanel } from "../shared/LoadingPanel";
import { EmptyState } from "../shared/EmptyState";
import { safeMap } from "../../utils/safe";
import { useToast } from "../../utils/useToast";
import { useMasterplanProjection } from "../../context/MasterplanProjectionContext.jsx";
import GoalsPanel from "./GoalsPanel.jsx";
import RunwayPanel from "./RunwayPanel.jsx";
import PlanMap from "./PlanMap.jsx";
import PhasePanel from "./PhasePanel.jsx";
import PacePanel from "./PacePanel.jsx";
import PlanStructure from "./PlanStructure.jsx";

const STATUS_BADGE = {
  active: { label: "ACTIVE", color: "#00ffaa" },
  locked: { label: "LOCKED", color: "#facc15" },
  draft: { label: "DRAFT", color: "#71717a" },
  archived: { label: "ARCHIVED", color: "#52525b" }
};

function StatusBadge({ status, isActive }) {
  const key = isActive ? "active" : status || "draft";
  const badge = STATUS_BADGE[key] || STATUS_BADGE.draft;
  return (
    <span style={{
      fontSize: "10px",
      color: badge.color,
      border: `1px solid ${badge.color}`,
      padding: "2px 6px",
      borderRadius: "4px"
    }}>
      {badge.label}
    </span>);

}

function AnchorModal({ planId, onClose, onSaved }) {
  const [anchorDate, setAnchorDate] = useState("");
  const [goalValue, setGoalValue] = useState("");
  const [goalUnit, setGoalUnit] = useState("");
  const [goalDescription, setGoalDescription] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    try {
      await setMasterplanAnchor(planId, {
        anchor_date: anchorDate || null,
        goal_value: goalValue ? parseFloat(goalValue) : null,
        goal_unit: goalUnit || null,
        goal_description: goalDescription || null
      });
      onSaved();
      onClose();
    } catch (err) {
      setError(err.message || "Failed to save anchor");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div style={{
      position: "fixed", inset: 0, background: "rgba(0,0,0,0.8)",
      display: "flex", alignItems: "center", justifyContent: "center", zIndex: 1000
    }}>
      <div style={{
        background: "#0c0c0e", border: "1px solid #27272a", borderRadius: "12px",
        padding: "32px", width: "420px", color: "#fff"
      }}>
        <h3 style={{ margin: "0 0 24px", fontSize: "16px", fontWeight: "800" }}>
          SET <span style={{ color: "#00ffaa" }}>ANCHOR</span>
        </h3>

        <label style={{ display: "block", marginBottom: "16px" }}>
          <span style={{ fontSize: "12px", color: "#71717a", display: "block", marginBottom: "6px" }}>
            TARGET DATE
          </span>
          <input
            type="date"
            value={anchorDate}
            onChange={(e) => setAnchorDate(e.target.value)}
            style={{ width: "100%", padding: "8px", background: "#18181b", border: "1px solid #27272a", borderRadius: "6px", color: "#fff", boxSizing: "border-box" }} />

        </label>

        <label style={{ display: "block", marginBottom: "16px" }}>
          <span style={{ fontSize: "12px", color: "#71717a", display: "block", marginBottom: "6px" }}>
            GOAL VALUE
          </span>
          <input
            type="number"
            value={goalValue}
            onChange={(e) => setGoalValue(e.target.value)}
            placeholder="e.g. 100000"
            style={{ width: "100%", padding: "8px", background: "#18181b", border: "1px solid #27272a", borderRadius: "6px", color: "#fff", boxSizing: "border-box" }} />

        </label>

        <label style={{ display: "block", marginBottom: "16px" }}>
          <span style={{ fontSize: "12px", color: "#71717a", display: "block", marginBottom: "6px" }}>
            UNIT (e.g. USD, tasks, books)
          </span>
          <input
            type="text"
            value={goalUnit}
            onChange={(e) => setGoalUnit(e.target.value)}
            placeholder="USD"
            style={{ width: "100%", padding: "8px", background: "#18181b", border: "1px solid #27272a", borderRadius: "6px", color: "#fff", boxSizing: "border-box" }} />

        </label>

        <label style={{ display: "block", marginBottom: "24px" }}>
          <span style={{ fontSize: "12px", color: "#71717a", display: "block", marginBottom: "6px" }}>
            GOAL DESCRIPTION
          </span>
          <textarea
            value={goalDescription}
            onChange={(e) => setGoalDescription(e.target.value)}
            placeholder="What does reaching this goal mean?"
            rows={3}
            style={{ width: "100%", padding: "8px", background: "#18181b", border: "1px solid #27272a", borderRadius: "6px", color: "#fff", resize: "vertical", boxSizing: "border-box" }} />

        </label>

        {error && <p style={{ color: "#f87171", fontSize: "13px", marginBottom: "16px" }}>{error}</p>}

        <div style={{ display: "flex", gap: "12px" }}>
          <button
            onClick={handleSave}
            disabled={saving}
            style={{ flex: 1, padding: "10px", backgroundColor: "#00ffaa", color: "#000", border: "none", borderRadius: "6px", fontWeight: "800", cursor: "pointer", fontSize: "13px" }}>

            {saving ? "SAVING..." : "SAVE ANCHOR"}
          </button>
          <button
            onClick={onClose}
            style={{ padding: "10px 16px", backgroundColor: "#18181b", color: "#71717a", border: "1px solid #27272a", borderRadius: "6px", cursor: "pointer", fontSize: "13px" }}>

            Cancel
          </button>
        </div>
      </div>
    </div>);

}

// The plan itself. The list endpoint carries metadata only; `structure_json` — the vision,
// the mechanism, the domains, the success criteria, the owner's own words for what the plan
// is — comes from the single-plan GET and, until this, was never shown after locking.
function PlanDetail({ planId, wide = false }) {
  const [open, setOpen] = useState(false);
  const [structure, setStructure] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const toggle = async () => {
    if (open) { setOpen(false); return; }
    setOpen(true);
    if (structure) return;
    setLoading(true);
    setError(null);
    try {
      const plan = await getMasterPlan(planId);
      setStructure(plan?.structure_json || plan?.masterplan_get_result?.structure_json || null);
    } catch (err) {
      setError(err?.message || "Could not load the plan.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ marginTop: "8px" }}>
      <button
        onClick={toggle}
        aria-expanded={open}
        style={{
          width: "100%", padding: "7px", backgroundColor: "transparent", color: "#71717a",
          border: "1px solid #27272a", borderRadius: "6px", cursor: "pointer",
          fontWeight: "600", fontSize: "11px",
        }}>
        {open ? "HIDE PLAN" : "VIEW PLAN"}
      </button>
      {open &&
        <div data-testid="plan-detail" style={{ marginTop: "10px", padding: "12px", background: "#111113", borderRadius: "6px", border: "1px solid #27272a" }}>
          {loading && <p style={{ margin: 0, fontSize: "12px", color: "#52525b" }}>Loading the plan...</p>}
          {error && <p style={{ margin: 0, fontSize: "12px", color: "#f87171" }}>{error}</p>}
          {!loading && !error && !structure &&
            <p style={{ margin: 0, fontSize: "12px", color: "#52525b" }}>This plan has no structure recorded.</p>
          }
          {structure && <PlanStructure structure={structure} compact={!wide} wide={wide} />}
        </div>
      }
    </div>);
}

function ETAProjectionPanel({ planId }) {
  const { projections } = useMasterplanProjection();
  const pushed = projections[planId];
  const [fetched, setFetched] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getMasterplanProjection(planId);
      setFetched(data);
    } catch {
      setError("ETA unavailable");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {load();}, [planId]);

  // A projection pushed from a task completion elsewhere (fresher, cascade-aware)
  // takes precedence over the panel's own fetched baseline — so the panel
  // reflects the recomputed ETA reactively, without waiting for a refetch.
  const projection = pushed ?? fetched;

  // Keep showing available data while a refetch is in flight — only block on the
  // very first load when nothing is available yet.
  if (loading && !projection) return <p style={{ fontSize: "12px", color: "#52525b", margin: "8px 0 0" }}>Computing ETA...</p>;
  if (error && !projection) return <p style={{ fontSize: "12px", color: "#52525b", margin: "8px 0 0" }}>{error}</p>;
  if (!projection) return null;

  const confidenceColor = {
    high: "#00ffaa",
    medium: "#facc15",
    low: "#f87171",
    insufficient_data: "#52525b"
  }[projection.eta_confidence] || "#52525b";

  const dab = projection.days_ahead_behind;
  const dabLabel = dab === null ? null :
  dab >= 0 ? `${dab}d ahead` : `${Math.abs(dab)}d behind`;
  const dabColor = dab === null ? "#71717a" : dab >= 0 ? "#00ffaa" : "#f87171";

  return (
    <div style={{ marginTop: "12px", padding: "10px", background: "#111113", borderRadius: "6px", border: "1px solid #27272a" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "6px" }}>
        <span style={{ display: "flex", alignItems: "center", gap: "6px" }}>
          <span style={{ fontSize: "11px", color: "#71717a", fontWeight: "700", letterSpacing: "0.05em" }}>ETA PROJECTION</span>
          {(projection.projection_basis === "cascade" || projection.projection_basis === "duration" || projection.projection_basis === "phases") &&
          <span title={{
            duration: "Continuous-time projection (effort-weighted critical path)",
            cascade: "Dependency-aware projection (critical path)",
            phases: "The current phase's end (its window, or its open work at your pace if later), then each later phase at its declared length",
          }[projection.projection_basis]} style={{ fontSize: "9px", color: "#00ffaa", border: "1px solid #14532d", borderRadius: "4px", padding: "1px 5px" }}>{projection.projection_basis}</span>
          }
        </span>
        <span style={{ fontSize: "11px", color: confidenceColor }}>{projection.eta_confidence}</span>
      </div>
      <div style={{ fontSize: "12px", color: "#a1a1aa" }}>
        <p style={{ margin: "3px 0" }}>
          <strong>Velocity:</strong> {projection.velocity?.toFixed(2)} tasks/day
        </p>
        {projection.projected_completion_date &&
        <p style={{ margin: "3px 0" }}>
            <strong>ETA:</strong> {projection.projected_completion_date}
          </p>
        }
        {dabLabel &&
        <p style={{ margin: "3px 0", color: dabColor, fontWeight: "700" }}>
            {dabLabel}
          </p>
        }
        <p style={{ margin: "3px 0" }}>
          {projection.completed_tasks} / {projection.total_tasks} tasks complete
        </p>
        {projection.current_phase_end &&
        <p style={{ margin: "3px 0" }} data-testid="eta-phases">
            <strong>Phases:</strong> {`current ends ~${projection.current_phase_end}`}
            {projection.later_phases ? `, then ${projection.later_phases} more at their declared length` : ""}
          </p>
        }
        {projection.projection_basis !== "phases" && typeof projection.critical_depth === "number" && projection.critical_depth > 1 &&
        <p style={{ margin: "3px 0" }}>
            <strong>Critical chain:</strong> {`${projection.critical_depth} deep`}
          </p>
        }
        {typeof projection.remaining_effort === "number" && projection.remaining_effort > 0 &&
        <p style={{ margin: "3px 0" }}>
            <strong>Effort left:</strong> {`~${projection.remaining_effort}h`}
          </p>
        }
        {(typeof projection.ready_tasks === "number" || typeof projection.blocked_tasks === "number") &&
        <p style={{ margin: "3px 0", color: "#71717a" }}>
            {`${projection.ready_tasks ?? 0} ready · ${projection.blocked_tasks ?? 0} blocked`}
          </p>
        }
      </div>
    </div>);

}

// Panels that sit side by side on a wide screen and stack on a narrow one: auto-fit wraps a column
// below `min` without a media query, which inline styles cannot carry.
function Row({ min, children, testId }) {
  return (
    <div data-testid={testId} style={{
      display: "grid",
      gridTemplateColumns: `repeat(auto-fit, minmax(min(${min}, 100%), 1fr))`,
      gap: "16px",
      alignItems: "start",
    }}>
      {children}
    </div>);
}

function PlanMeta({ plan }) {
  const parts = [
    plan.posture && ["Posture", plan.posture],
    plan.created_at && ["Created", new Date(plan.created_at).toLocaleDateString()],
    plan.locked_at && ["Locked", new Date(plan.locked_at).toLocaleDateString()],
  ].filter(Boolean);
  return (
    <span style={{ display: "flex", flexWrap: "wrap", gap: "16px", fontSize: "13px", color: "#a1a1aa" }}>
      {safeMap(parts, ([label, value]) =>
        <span key={label}><strong>{label}:</strong> {value}</span>
      )}
    </span>);
}

// The active plan is the one the owner works in, so it gets the page's width: the read-outs (ETA,
// pace) in a row, the working surface (objectives, phases, strategies) beside the goals, and the
// plan's own words below. It was a 280px card in a grid built for many versions, with one version.
function ActivePlan({ plan, onSetAnchor }) {
  const navigate = useNavigate();
  const [revising, setRevising] = useState(false);
  // A phase or pace proposal opens the review on the plan map (MASTERPLAN_REFINE_VS_REVISE_SPEC §7.11 decision 6);
  // a confirmed review reloads the cards beneath it.
  const [reviewSeed, setReviewSeed] = useState(null);
  const [panelsKey, setPanelsKey] = useState(0);
  const [reviseError, setReviseError] = useState(null);

  // A revise changes what the plan aims at, so it happens in Genesis, seeded from this plan
  // (MASTERPLAN_REFINE_VS_REVISE_SPEC §7.3). Locking it there makes the next version.
  const startRevise = async () => {
    setRevising(true);
    setReviseError(null);
    try {
      const data = await revisePlan(plan.id);
      writeStoredSessionId(data.session_id);
      navigate("/collaborator?mode=genesis");
    } catch (err) {
      setReviseError(refusalMessage(err, "Could not open the revise."));
      setRevising(false);
    }
  };

  return (
    <div data-testid="active-plan" style={{
      padding: "24px",
      border: "1px solid #27272a",
      borderRadius: "12px",
      background: "rgba(0, 255, 170, 0.03)",
    }}>
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "12px" }}>
        <span style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "16px" }}>
          <span style={{ fontWeight: "900", fontSize: "18px", color: "#00ffaa" }}>
            {plan.version_label || plan.version || `#${plan.id}`}
          </span>
          <StatusBadge status={plan.status} isActive={plan.is_active} />
          <PlanMeta plan={plan} />
        </span>
        <button
          onClick={onSetAnchor}
          style={{
            padding: "7px 14px", backgroundColor: "transparent", color: "#71717a",
            border: "1px solid #27272a", borderRadius: "6px", cursor: "pointer",
            fontWeight: "600", fontSize: "11px",
          }}>
          SET ANCHOR
        </button>
        <button
          onClick={startRevise}
          disabled={revising}
          title="Change what the plan aims at: a new version that keeps what still holds"
          style={{
            padding: "7px 14px", backgroundColor: "transparent", color: "#71717a",
            border: "1px solid #27272a", borderRadius: "6px", cursor: revising ? "wait" : "pointer",
            fontWeight: "600", fontSize: "11px",
          }}>
          {revising ? "OPENING GENESIS..." : "REVISE THIS PLAN"}
        </button>
      </div>
      {reviseError && <p role="alert" style={{ color: "#fbbf24", fontSize: "12px", margin: "8px 0 0" }}>{reviseError}</p>}

      <PlanMap planId={plan.id} seed={reviewSeed} onApplied={() => setPanelsKey((k) => k + 1)} />

      <Row min="340px" testId="plan-readouts">
        <ETAProjectionPanel planId={plan.id} />
        <PacePanel key={`pace-${panelsKey}`} planId={plan.id} onReview={setReviewSeed} />
        {/* Runway: whether you can afford the plan, never a score (CAPACITY_AND_RUNWAY_SPEC) */}
        <RunwayPanel />
      </Row>

      <Row min="440px" testId="plan-workspace">
        <PhasePanel key={`phase-${panelsKey}`} planId={plan.id} onReview={setReviewSeed} />
        <GoalsPanel />
      </Row>

      <PlanDetail planId={plan.id} wide />
    </div>);
}

export default function MasterPlanDashboard() {
  const navigate = useNavigate();
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activating, setActivating] = useState(null);
  const [anchorModalPlanId, setAnchorModalPlanId] = useState(null);
  const { toast, showToast, clearToast } = useToast();

  const fetchPlans = async () => {
    setLoading(true);
    try {
      const data = await listMasterPlans();
      setPlans(data.plans || []);
    } catch (err) {
      console.error("Error fetching plans:", err);
      showToast(err?.message || "Failed to load master plans.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPlans();
  }, []);

  const handleActivate = async (planId) => {
    setActivating(planId);
    try {
      await activateMasterPlan(planId);
      await fetchPlans();
    } catch (err) {
      showToast(err?.message || "Activation failed.");
    } finally {
      setActivating(null);
    }
  };

  const activePlan = (plans || []).find((plan) => plan.is_active) || null;
  const otherPlans = (plans || []).filter((plan) => plan !== activePlan);

  return (
    <div style={{ color: "#fff", backgroundColor: "transparent" }}>

      {/* HEADER */}
      <div style={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "flex-end",
        marginBottom: "40px",
        borderBottom: "1px solid #27272a",
        paddingBottom: "24px"
      }}>
        <div>
          <h2 style={{ fontSize: "2.5rem", fontWeight: "900", margin: 0, letterSpacing: "-0.02em" }}>
            MASTER <span style={{ color: "#00ffaa" }}>PLANS</span>
          </h2>
          <p style={{ color: "#71717a", margin: "8px 0 0 0" }}>
            Architect and monitor your long-term strategic evolution.
          </p>
        </div>
        <button
          onClick={() => navigate("/collaborator?mode=genesis")}
          style={{
            padding: "12px 24px",
            backgroundColor: "#00ffaa",
            color: "#000",
            border: "none",
            borderRadius: "8px",
            cursor: "pointer",
            fontWeight: "800",
            fontSize: "13px",
            textTransform: "uppercase",
            boxShadow: "0 0 20px rgba(0, 255, 170, 0.2)"
          }}>

          Initialize via Genesis
        </button>
      </div>

      {/* THE ACTIVE PLAN — full width */}
      {!loading && activePlan &&
      <section style={{ marginBottom: "40px" }}>
          <ActivePlan plan={activePlan} onSetAnchor={() => setAnchorModalPlanId(activePlan.id)} />
        </section>
      }

      {/* OTHER VERSIONS */}
      <section>
        {(loading || otherPlans.length > 0 || plans.length === 0) &&
        <h3 style={{ marginTop: 0, marginBottom: "20px", fontSize: "16px", color: "#f4f4f5" }}>
            {activePlan ? "Other versions" : "Deployment Log"}
          </h3>
        }
        {loading ?
        <LoadingPanel label="Loading master plans..." /> :

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: "16px" }}>
            {plans.length === 0 &&
          <div style={{ gridColumn: "1/-1" }}>
                <EmptyState
              message="No master plans yet."
              hint="Create your first plan to begin tracking objectives." />
              </div>
          }

            {safeMap(otherPlans, (plan) =>
          <div key={plan.id} style={{
            padding: "20px",
            border: "1px solid #27272a",
            borderRadius: "12px",
            background: plan.is_active ? "rgba(0, 255, 170, 0.03)" : "#0c0c0e",
            position: "relative"
          }}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "12px" }}>
                  <span style={{ fontWeight: "900", color: "#00ffaa" }}>
                    {plan.version_label || plan.version || `#${plan.id}`}
                  </span>
                  <StatusBadge status={plan.status} isActive={plan.is_active} />
                </div>

                <div style={{ fontSize: "13px" }}>
                  {plan.posture &&
              <p style={{ margin: "4px 0", color: "#a1a1aa" }}>
                      <strong>Posture:</strong> {plan.posture}
                    </p>
              }
                  {plan.created_at &&
              <p style={{ margin: "4px 0", color: "#a1a1aa" }}>
                      <strong>Created:</strong> {new Date(plan.created_at).toLocaleDateString()}
                    </p>
              }
                  {plan.locked_at &&
              <p style={{ margin: "4px 0", color: "#a1a1aa" }}>
                      <strong>Locked:</strong> {new Date(plan.locked_at).toLocaleDateString()}
                    </p>
              }
                </div>

                {/* ETA Projection — shown for active plans */}
                {plan.is_active && <ETAProjectionPanel planId={plan.id} />}

                {/* Pace — the ETA drift read against the plan's posture, as a proposal */}
                {(plan.is_active || plan.status === "locked") && <PacePanel planId={plan.id} />}

                {/* Goals — what you are working toward, above any one plan (GOALS_LAYER_SPEC §6) */}
                {/* Goals are the owner's, not a version's: once the active plan shows them, a card does not repeat them */}
                {!activePlan && (plan.is_active || plan.status === "locked") && <GoalsPanel />}

                {/* Phases and the phase-advance proposal — any plan with a strategy layer */}
                {(plan.is_active || plan.status === "locked") && <PhasePanel planId={plan.id} />}

                {/* The plan itself — vision, mechanism, domains, criteria */}
                <PlanDetail planId={plan.id} />

                {/* Anchor button — available on active or locked plans */}
                {(plan.is_active || plan.status === "locked") &&
            <button
              onClick={() => setAnchorModalPlanId(plan.id)}
              style={{
                marginTop: "8px",
                width: "100%",
                padding: "7px",
                backgroundColor: "transparent",
                color: "#71717a",
                border: "1px solid #27272a",
                borderRadius: "6px",
                cursor: "pointer",
                fontWeight: "600",
                fontSize: "11px"
              }}>

                    SET ANCHOR
                  </button>
            }

                {plan.status === "locked" && !plan.is_active &&
            <button
              onClick={() => handleActivate(plan.id)}
              disabled={activating === plan.id}
              style={{
                marginTop: "8px",
                width: "100%",
                padding: "8px",
                backgroundColor: "#18181b",
                color: "#00ffaa",
                border: "1px solid #00ffaa40",
                borderRadius: "6px",
                cursor: "pointer",
                fontWeight: "600",
                fontSize: "12px"
              }}>

                    {activating === plan.id ? "ACTIVATING..." : "ACTIVATE"}
                  </button>
            }
              </div>)
          }
          </div>
        }
      </section>

      {anchorModalPlanId &&
      <AnchorModal
        planId={anchorModalPlanId}
        onClose={() => setAnchorModalPlanId(null)}
        onSaved={fetchPlans} />

      }
      <Toast toast={toast} onDismiss={clearToast} />
    </div>);

}
