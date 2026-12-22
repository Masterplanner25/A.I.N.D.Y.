import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getWaitingPlanProposals } from "../../api/masterplan.js";

// The Collaborator's count of the agent's plan proposals (AGENT_DOMAIN_ACCESS_SPEC decision 6): they are answered on
// the MasterPlan page, beside what they change, so this only says how many wait and where.
export default function PlanProposalsNotice() {
  const [waiting, setWaiting] = useState(0);
  useEffect(() => {
    let cancelled = false;
    Promise.resolve()
      .then(() => getWaitingPlanProposals())
      .then((res) => {
        const n = Number((res?.waiting ?? res?.data?.waiting) || 0);
        if (!cancelled) setWaiting(n);
      })
      .catch(() => {});
    return () => { cancelled = true; };
  }, []);
  if (!waiting) return null;
  return (
    <p data-testid="plan-proposals-waiting" className="mb-4 text-[12px] text-sky-300">
      The agent proposed {waiting === 1 ? "a change" : `${waiting} changes`} to your plan.{" "}
      <Link to="/masterplan" className="underline hover:text-sky-200">Answer on the MasterPlan page</Link>
    </p>
  );
}
