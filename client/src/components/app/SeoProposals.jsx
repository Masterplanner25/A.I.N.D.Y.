import { useEffect, useState } from "react";
import { acceptSeoProposal, dismissSeoProposal, getDraftProposals } from "../../api/search.js";
import { refusalMessage } from "../../lib/apiError.js";
import { safeMap } from "../../utils/safe";

// The agent's proposals for the open draft (AGENT_DOMAIN_ACCESS_SPEC §11.1): a new title, or a phrase to link to one
// of your own pieces. Accepting applies it to the saved draft; dismissing takes a note the agent is shown. `dirty`
// says the editor holds unsaved changes, which accepting would overwrite, so it waits for a save.
const MINI = "rounded border border-zinc-700 px-2 py-0.5 text-[11px] font-semibold text-zinc-300 hover:bg-zinc-800 disabled:opacity-40";

function describe(p) {
  const c = p.change || {};
  if (p.kind === "title") return <>Title: <span className="text-zinc-100">&ldquo;{c.title}&rdquo;</span></>;
  return (
    <>Link <span className="text-zinc-100">&ldquo;{c.phrase}&rdquo;</span> to your piece{" "}
      <a href={c.url} target="_blank" rel="noreferrer" className="text-sky-300 underline">{c.piece_title}</a></>
  );
}

function Card({ proposal, busy, dirty, onAccept, onDismiss }) {
  const [noting, setNoting] = useState(false);
  const [note, setNote] = useState("");
  return (
    <li data-testid="seo-proposal" className="rounded-lg border border-sky-800/60 bg-sky-950/20 p-2 text-[12px] text-zinc-300">
      <div>{describe(proposal)}</div>
      <p className="mt-0.5 text-[11px] text-zinc-400">Why: {proposal.why}</p>
      {noting ? (
        <form className="mt-1 flex flex-wrap items-center gap-1" onSubmit={(e) => { e.preventDefault(); onDismiss(note.trim()); }}>
          <input aria-label="Why not (optional, the agent sees it)" placeholder="why not (optional)" maxLength={600}
            className="rounded border border-zinc-800 bg-zinc-950 px-1 py-0.5 text-[11px] text-zinc-200"
            value={note} onChange={(e) => setNote(e.target.value)} />
          <button type="submit" disabled={busy} className={MINI}>Dismiss</button>
          <button type="button" className="text-[10px] text-zinc-500" onClick={() => setNoting(false)}>cancel</button>
        </form>
      ) : (
        <div className="mt-1 flex gap-1.5">
          <button type="button" disabled={busy || dirty} className={MINI} onClick={onAccept}
            title={dirty ? "Save your edits first: accepting changes the saved draft" : undefined}>Accept</button>
          <button type="button" disabled={busy} className={MINI} onClick={() => setNoting(true)}>Dismiss</button>
        </div>
      )}
    </li>
  );
}

export default function SeoProposals({ draftId, dirty, onApplied }) {
  const [proposals, setProposals] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setProposals([]);
    setNotice(null);
    if (!draftId) return undefined;
    Promise.resolve()
      .then(() => getDraftProposals(draftId))
      .then((res) => { if (!cancelled) setProposals(res?.proposals || res?.data?.proposals || []); })
      .catch(() => {});
    return () => { cancelled = true; };
  }, [draftId]);

  if (!draftId || (proposals.length === 0 && !notice && !error)) return null;

  const answer = async (p, call, done) => {
    setBusy(true);
    setError(null);
    try {
      await call();
      setProposals((list) => list.filter((x) => x.id !== p.id));
      setNotice(done);
      return true;
    } catch (err) {
      setError(refusalMessage(err, "The proposal could not be answered."));
      return false;
    } finally {
      setBusy(false);
    }
  };

  return (
    <div data-testid="seo-proposals" className="mb-4 rounded-lg border border-zinc-800 p-3">
      {proposals.length > 0 && (
        <>
          <div className="text-[11px] font-bold uppercase tracking-wider text-sky-300">The agent proposes</div>
          {dirty && <p className="mt-0.5 text-[11px] text-amber-400">Save your edits to accept: accepting changes the saved draft.</p>}
          <ul className="mt-1 space-y-1.5">
            {safeMap(proposals, (p) => (
              <Card key={p.id} proposal={p} busy={busy} dirty={dirty}
                onAccept={async () => {
                  const ok = await answer(p, () => acceptSeoProposal(p.id),
                    p.kind === "title" ? "Title changed in the saved draft." : "Link added to the saved draft.");
                  if (ok) await onApplied?.();
                }}
                onDismiss={(note) => answer(p, () => dismissSeoProposal(p.id, note || null), "Dismissed.")} />
            ))}
          </ul>
        </>
      )}
      {notice && <p data-testid="seo-proposals-notice" className="mt-1 text-[11px] text-[#00ffaa]">{notice}</p>}
      {error && <p className="mt-1 text-[11px] text-red-400">{error}</p>}
    </div>
  );
}
