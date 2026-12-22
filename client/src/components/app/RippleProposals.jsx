import { useState } from "react";
import { acceptRippleProposal, dismissRippleProposal } from "../../api/rippletrace.js";
import { refusalMessage } from "../../lib/apiError.js";
import { safeMap } from "../../utils/safe";

// The agent's proposals about one piece, shown beside it (AGENT_DOMAIN_ACCESS_SPEC §11.2). The page loads them once
// (`getRippleProposals`) and hands each piece its own; `onAnswered` drops one from that list.
const MINI = "rounded border border-zinc-700 px-2 py-0.5 text-[11px] font-semibold text-zinc-300 hover:bg-zinc-800 disabled:opacity-40";

function describe(p) {
  const c = p.change || {};
  if (p.kind === "link") {
    return (
      <>Link this piece to <a href={c.to_url} target="_blank" rel="noreferrer" className="text-sky-300 underline">
        {c.to_title}</a>. Accepting adds a task: you edit the piece on its platform.</>
    );
  }
  if (p.kind === "share_drafts") return <>Write share drafts for this piece.</>;
  return (
    <>A page that seems to cite this piece:{" "}
      <a href={c.url} target="_blank" rel="noreferrer" className="break-all text-sky-300 underline">{c.url}</a>.
      Accepting checks the page; it counts only if it really cites the piece.</>
  );
}

function outcome(p) {
  const r = p.result || {};
  if (p.kind === "link") return `Task added: ${r.task_name || "link the pieces"}.`;
  if (p.kind === "share_drafts") return r.queued ? "Share drafts queued: they arrive within about ten minutes." : "The drafts could not be queued.";
  if (r.verification === "verified") return "Verified: that page cites this piece. It now counts.";
  if (r.verification === "rejected") return `Not a citation: ${r.message || "the page does not reference the piece"}.`;
  return "Recorded, unverified: the page could not be read. It does not count.";
}

function Card({ proposal, onAnswered }) {
  const [busy, setBusy] = useState(false);
  const [noting, setNoting] = useState(false);
  const [note, setNote] = useState("");
  const [error, setError] = useState(null);

  const answer = async (call, done) => {
    setBusy(true);
    setError(null);
    try {
      const res = await call();
      onAnswered(proposal.id, done(res?.data && res.status === undefined ? res.data : res));
    } catch (err) {
      setError(refusalMessage(err, "The proposal could not be answered."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <li data-testid="ripple-proposal" className="rounded-md border border-sky-800/60 bg-sky-950/20 p-2 text-[12px] text-zinc-300">
      <div className="text-[10px] font-bold uppercase tracking-wider text-sky-300">The agent proposes</div>
      <div>{describe(proposal)}</div>
      <p className="mt-0.5 text-[11px] text-zinc-400">Why: {proposal.why}</p>
      {noting ? (
        <form className="mt-1 flex flex-wrap items-center gap-1" onSubmit={(e) => {
          e.preventDefault();
          answer(() => dismissRippleProposal(proposal.id, note.trim() || null), () => "Dismissed.");
        }}>
          <input aria-label="Why not (optional, the agent sees it)" placeholder="why not (optional)" maxLength={600}
            className="rounded border border-zinc-800 bg-zinc-950 px-1 py-0.5 text-[11px] text-zinc-200"
            value={note} onChange={(e) => setNote(e.target.value)} />
          <button type="submit" disabled={busy} className={MINI}>Dismiss</button>
          <button type="button" className="text-[10px] text-zinc-500" onClick={() => setNoting(false)}>cancel</button>
        </form>
      ) : (
        <div className="mt-1 flex gap-1.5">
          <button type="button" disabled={busy} className={MINI}
            onClick={() => answer(() => acceptRippleProposal(proposal.id), (res) => outcome(res || proposal))}>
            {busy ? "…" : "Accept"}
          </button>
          <button type="button" disabled={busy} className={MINI} onClick={() => setNoting(true)}>Dismiss</button>
        </div>
      )}
      {error && <p className="mt-1 text-[11px] text-red-400">{error}</p>}
    </li>
  );
}

export default function RippleProposals({ proposals, onAnswered }) {
  if (!proposals || proposals.length === 0) return null;
  return (
    <ul className="mt-2 space-y-1.5" data-testid="ripple-proposals">
      {safeMap(proposals, (p) => <Card key={p.id} proposal={p} onAnswered={onAnswered} />)}
    </ul>
  );
}
