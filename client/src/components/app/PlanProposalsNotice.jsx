import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getWaitingPlanProposals } from "../../api/masterplan.js";
import { getWaitingSeoProposals } from "../../api/search.js";
import { getWaitingRippleProposals } from "../../api/rippletrace.js";

// The Collaborator's count of the agent's proposals (AGENT_DOMAIN_ACCESS_SPEC decision 6): each is answered on its
// own page, beside what it changes, so this only says how many wait and where. The plan's (§7.11 of the refine spec)
// the SEO drafts' (§11.1) and RippleTrace's (§11.2).
function count(call) {
  return Promise.resolve()
    .then(call)
    .then((res) => Number((res?.waiting ?? res?.data?.waiting) || 0))
    .catch(() => 0);
}

const changes = (n) => (n === 1 ? "a change" : `${n} changes`);

export default function PlanProposalsNotice() {
  const [plan, setPlan] = useState(0);
  const [seo, setSeo] = useState(0);
  const [ripple, setRipple] = useState(0);
  useEffect(() => {
    let cancelled = false;
    count(() => getWaitingPlanProposals()).then((n) => { if (!cancelled) setPlan(n); });
    count(() => getWaitingSeoProposals()).then((n) => { if (!cancelled) setSeo(n); });
    count(() => getWaitingRippleProposals()).then((n) => { if (!cancelled) setRipple(n); });
    return () => { cancelled = true; };
  }, []);
  if (!plan && !seo && !ripple) return null;
  return (
    <div data-testid="plan-proposals-waiting" className="mb-4 space-y-0.5 text-[12px] text-sky-300">
      {plan > 0 && (
        <p>
          The agent proposed {changes(plan)} to your plan.{" "}
          <Link to="/masterplan" className="underline hover:text-sky-200">Answer on the MasterPlan page</Link>
        </p>
      )}
      {seo > 0 && (
        <p data-testid="seo-proposals-waiting">
          The agent proposed {changes(seo)} to your SEO drafts.{" "}
          <Link to="/search/seo" className="underline hover:text-sky-200">Answer beside the drafts</Link>
        </p>
      )}
      {ripple > 0 && (
        <p data-testid="ripple-proposals-waiting">
          The agent proposed {changes(ripple)} about your published pieces.{" "}
          <Link to="/rippletrace" className="underline hover:text-sky-200">Answer beside the pieces</Link>
        </p>
      )}
    </div>
  );
}
