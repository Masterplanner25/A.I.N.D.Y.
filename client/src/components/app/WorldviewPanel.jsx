import { useCallback, useEffect, useState } from "react";
import {
  abandonPosition, decideChallenge, decidePosition, getPositions, holdPositionAgain, rewordPosition,
  statePosition,
} from "../../api/worldview.js";
import { safeMap } from "../../utils/safe";
import { refusalMessage } from "../../lib/apiError.js";

// Worldview (WORLDVIEW_AND_KNOWLEDGE_SPEC, decided 2026-12-23): the positions you hold, in one sentence each.
// Proposed from your published writing (with the passages that state them) or stated by you; only you decide them.
// A denied one is never proposed or used again; an abandoned one is kept. Never part of a score.

const BOX = { background: "#111113", border: "1px solid #27272a", borderRadius: 12, padding: 16, marginBottom: 16 };
const SMALL = { fontSize: 11, color: "#71717a" };
const BTN = {
  padding: "4px 10px", background: "transparent", border: "1px solid #3f3f46", color: "#a1a1aa",
  borderRadius: 6, cursor: "pointer", fontSize: 11, fontWeight: 700,
};
const PRIMARY = { ...BTN, background: "#00ffaa", color: "#000", border: "none" };

function unwrap(response) {
  return response?.data && response?.held === undefined ? response.data : response;
}

function provenance(p) {
  const parts = [];
  if (p.first_stated) parts.push(`first stated ${p.first_stated}`);
  if (p.pieces) parts.push(`${p.pieces} piece${p.pieces === 1 ? "" : "s"}`);
  if (p.last_developed && p.last_developed !== p.first_stated) parts.push(`last developed ${p.last_developed}`);
  if (p.source === "stated") parts.push("stated by you");
  return parts.join(" · ");
}

function Evidence({ items }) {
  if (!items?.length) return null;
  return (
    <ul style={{ margin: "4px 0 0 16px", padding: 0, ...SMALL }}>
      {safeMap(items, (e, i) => (
        <li key={i}>
          “{e.quote}”{e.piece_title ? " — " : ""}
          {e.piece_title && (e.piece_url
            ? <a href={e.piece_url} target="_blank" rel="noreferrer" style={{ color: "#a1a1aa" }}>{e.piece_title}</a>
            : e.piece_title)}
          {e.published_on ? ` (${e.published_on})` : ""}
          {e.context &&
            <details>
              <summary style={{ cursor: "pointer" }}>What you wrote around it</summary>
              <div style={{ color: "#a1a1aa", padding: "2px 0 4px" }}>{e.context}</div>
            </details>}
        </li>
      ))}
    </ul>
  );
}

// The reader can cut a point short or word it badly: say it yourself. The passages it came from stay with it.
function InMyWords({ position, busy, onSave, label = "In my words", title }) {
  const [text, setText] = useState(null);
  if (text === null) {
    return <button type="button" disabled={busy} style={BTN} title={title} aria-label={`${label}: ${position.statement}`}
      onClick={() => setText(position.statement)}>{label}</button>;
  }
  const submit = async (e) => {
    e.preventDefault();
    if (await onSave(text.trim())) setText(null);
  };
  return (
    <form onSubmit={submit} style={{ flexBasis: "100%", display: "flex", flexWrap: "wrap", gap: 6 }}>
      <textarea aria-label="The position in your words" value={text} maxLength={300} rows={3} autoFocus
        onChange={(e) => setText(e.target.value)}
        style={{ flexBasis: "100%", padding: "7px 12px", background: "#0c0c0e", border: "1px solid #27272a",
          borderRadius: 6, color: "#e4e4e7", fontSize: 12, fontFamily: "inherit", resize: "vertical" }} />
      <button type="submit" disabled={busy || !text.trim()} style={PRIMARY}>Hold it like this</button>
      <button type="button" disabled={busy} style={BTN} onClick={() => setText(null)}>Cancel</button>
    </form>
  );
}

// Phase D: something you wrote later pushes against a position you hold. Nothing changes until you answer.
function Challenge({ challenge, busy, onDecide }) {
  const { earlier, later } = challenge;
  const side = (label, p) => (
    <div style={{ marginTop: 6 }}>
      <div style={SMALL}>{label}{p.last_developed ? ` (${p.last_developed})` : ""}</div>
      <div style={{ fontSize: 13, color: "#e4e4e7" }}>{p.statement}</div>
      <Evidence items={(p.evidence || []).slice(-1)} />
    </div>
  );
  return (
    <div data-testid="position-challenge" style={{ padding: "8px 0", borderBottom: "1px solid #1f1f23" }}>
      <div style={{ fontSize: 12, color: "#a1a1aa" }}>{challenge.why}</div>
      {side("You hold", earlier)}
      {side(later.status === "held" ? "You also hold, from later" : "You wrote later", later)}
      <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 6 }}>
        <button type="button" disabled={busy} style={PRIMARY} title="The earlier one is kept as something you held before"
          onClick={() => onDecide("changed")}>I changed my mind</button>
        <button type="button" disabled={busy} style={BTN} onClick={() => onDecide("both")}>I hold both</button>
        {later.status !== "held" &&
          <button type="button" disabled={busy} style={BTN} onClick={() => onDecide("earlier")}>Only the earlier one</button>}
        <InMyWords position={later} busy={busy} label="Both, but in my words"
          title="Hold both, with the later one put the way you mean it" onSave={(text) => onDecide("both", text)} />
      </div>
    </div>
  );
}

export default function WorldviewPanel() {
  const [data, setData] = useState(null);
  const [unavailable, setUnavailable] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [statement, setStatement] = useState("");

  const load = useCallback(
    () => getPositions().then((r) => setData(unwrap(r)), () => setUnavailable(true)),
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

  // The Memory page also serves the runtime-only profile, where this route does not exist: say nothing then.
  if (unavailable || !data) return null;
  const challenges = data.challenges || [];
  const proposed = data.proposed || [];
  const held = data.held || [];
  const abandoned = data.abandoned || [];

  const submit = async (e) => {
    e.preventDefault();
    if (!statement.trim()) return;
    if (await run(() => statePosition(statement.trim()))) setStatement("");
  };

  return (
    <section style={BOX} data-testid="worldview-panel">
      <div style={{ fontSize: 14, fontWeight: 800, color: "#fff" }}>Worldview</div>
      <div style={{ ...SMALL, marginTop: 2, marginBottom: 10 }}>
        The positions you hold, one sentence each. Proposed from your writing or stated by you; only you decide them.
        A denied one is never proposed or used again. Never part of a score.
      </div>
      {error && <p role="alert" style={{ fontSize: 12, color: "#f87171", margin: "0 0 8px" }}>{error}</p>}

      {challenges.length > 0 &&
        <div data-testid="position-challenges" style={{ marginBottom: 12 }}>
          <div style={{ ...SMALL, textTransform: "uppercase", letterSpacing: 1 }}>Have you changed your mind?</div>
          {safeMap(challenges, (c) => (
            <Challenge key={c.id} challenge={c} busy={busy} onDecide={(...answer) => run(() => decideChallenge(c.id, ...answer))} />
          ))}
        </div>}

      {proposed.length > 0 &&
        <div data-testid="position-proposals" style={{ marginBottom: 12 }}>
          <div style={{ ...SMALL, textTransform: "uppercase", letterSpacing: 1 }}>From your writing: do you hold this?</div>
          {safeMap(proposed, (p) => (
            <div key={p.id} data-testid="position-proposal" style={{ padding: "8px 0", borderBottom: "1px solid #1f1f23" }}>
              <div style={{ fontSize: 13, color: "#e4e4e7" }}>{p.statement}</div>
              <div style={SMALL}>{provenance(p)}</div>
              <Evidence items={p.evidence} />
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6, marginTop: 6 }}>
                <button type="button" disabled={busy} style={PRIMARY} onClick={() => run(() => decidePosition(p.id, "held"))}>I hold this</button>
                <InMyWords position={p} busy={busy} title="Hold it, put the way you mean it"
                  onSave={(text) => run(() => rewordPosition(p.id, text))} />
                <button type="button" disabled={busy} style={BTN} onClick={() => run(() => decidePosition(p.id, "denied"))}>I don&apos;t</button>
                <button type="button" disabled={busy} style={BTN} onClick={() => run(() => decidePosition(p.id, "skipped"))}>Skip</button>
              </div>
            </div>
          ))}
        </div>}

      {held.length === 0
        ? <div style={{ ...SMALL, marginBottom: 10 }} data-testid="worldview-empty">No positions yet.</div>
        : <ul style={{ listStyle: "none", margin: "0 0 10px", padding: 0 }}>
          {safeMap(held, (p) => (
            <li key={p.id} data-testid="position-held" style={{ padding: "6px 0", borderBottom: "1px solid #1f1f23" }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                <span style={{ fontSize: 13, color: "#e4e4e7" }}>{p.statement}</span>
                <button type="button" disabled={busy} style={BTN} aria-label={`No longer hold: ${p.statement}`}
                  title="Kept as a record that you changed your mind"
                  onClick={() => run(() => abandonPosition(p.id))}>No longer</button>
              </div>
              <div style={SMALL}>{provenance(p)}</div>
              <Evidence items={p.evidence} />
              <div style={{ display: "flex", flexWrap: "wrap", marginTop: 4 }}>
                <InMyWords position={p} busy={busy} label="Reword"
                  onSave={(text) => run(() => rewordPosition(p.id, text))} />
              </div>
            </li>
          ))}
        </ul>}

      <form onSubmit={submit} style={{ display: "flex", gap: 8 }}>
        <input aria-label="A position you hold" value={statement} maxLength={300}
          onChange={(e) => setStatement(e.target.value)} placeholder="A position you hold, in one sentence"
          style={{ flex: 1, padding: "7px 12px", background: "#0c0c0e", border: "1px solid #27272a",
            borderRadius: 6, color: "#e4e4e7", fontSize: 12, outline: "none" }} />
        <button type="submit" disabled={busy || !statement.trim()} style={PRIMARY}>Add</button>
      </form>

      {abandoned.length > 0 &&
        <details style={{ marginTop: 10, ...SMALL }}>
          <summary style={{ cursor: "pointer" }}>Held before ({abandoned.length})</summary>
          <ul style={{ margin: "4px 0 0 0", padding: 0, listStyle: "none" }}>
            {safeMap(abandoned, (p) => (
              <li key={p.id} data-testid="position-abandoned" style={{ padding: "4px 0" }}>
                {p.statement}{" "}
                <button type="button" disabled={busy} style={BTN} onClick={() => run(() => holdPositionAgain(p.id))}>Hold again</button>
                {p.replaced_by && <div>now: {p.replaced_by}</div>}
              </li>
            ))}
          </ul>
        </details>}
      {(data.denied_count > 0 || data.skipped_count > 0 || data.pieces_read > 0) &&
        <div style={{ ...SMALL, marginTop: 6 }} data-testid="worldview-counts">
          {[data.pieces_read > 0 && `${data.pieces_read} piece${data.pieces_read === 1 ? "" : "s"} of your writing read`,
            data.denied_count > 0 && `${data.denied_count} denied`,
            data.skipped_count > 0 && `${data.skipped_count} skipped`].filter(Boolean).join(" · ")}
        </div>}
    </section>
  );
}
