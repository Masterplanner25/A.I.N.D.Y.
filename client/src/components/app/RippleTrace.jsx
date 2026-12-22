import { useCallback, useEffect, useState } from "react";
import {
  confirmContainer,
  deleteContentSource,
  detectRipples,
  detectRipplesForDropPoint,
  dismissContainer,
  getContainerCandidates,
  getContainerPerformance,
  getContentSources,
  getPieceAnswers,
  getPieceLinks,
  getRippleDropPoints,
  ingestContentUrl,
  pollContentSource,
  queuePieceAnswers,
  queueShareDrafts,
  recordCitation,
  setContentSourceActive,
  getRippleProposals,
} from "../../api/rippletrace.js";
import RippleProposals from "./RippleProposals.jsx";
import { safeMap } from "../../utils/safe";
import { refusalDetail, refusalMessage } from "../../lib/apiError.js";

// What a piece's share drafts are doing (`share_drafts` on the drop point). Older pieces
// (`skipped`) say nothing: they get drafts only when asked.
const SHARE_STATUS = {
  due: "Share drafts: being written",
  made: "Share drafts: in Drafts on the Work page",
  failed: "Share drafts: could not be written — try again",
  cross_post: "Share drafts: with the earliest copy",
};

// A piece with no stored text (a video) is never due, so it says nothing rather than "being written".
const shareStatus = (point) =>
  point.share_drafts == null ? (point.content_hash ? SHARE_STATUS.due : null) : SHARE_STATUS[point.share_drafts];

// Routes return the handler dict flat, but the pipeline envelope can also arrive
// wrapped in `data`. Read through both rather than betting on one shape.
function unwrap(response, key) {
  if (!response) return undefined;
  if (response[key] !== undefined) return response[key];
  if (response.data && response.data[key] !== undefined) return response.data[key];
  return undefined;
}

// The whole result of a call, whether or not it arrived inside a `data` envelope. Both piece calls
// answer with `found`, so that is how the result is recognised.
function wholeResult(response) {
  if (!response) return null;
  if (response.found !== undefined) return response;
  return response.data && response.data.found !== undefined ? response.data : response;
}

function asList(value) {
  return Array.isArray(value) ? value : [];
}

function formatWhen(value) {
  if (!value) return "never";
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? "unknown" : parsed.toLocaleString();
}

const STATUS_STYLES = {
  ok: "text-emerald-400",
  unchanged: "text-zinc-400",
  // A feed that has worked before and is failing on and off (content_ingest FLAKY_STATUS): not the link.
  unavailable: "text-amber-300",
  error: "text-red-400",
};

// A piece waiting for the answers job: its status is unset (DUE), set by "Read what it answers" or for a new
// piece. The job reads one piece per owner every ten minutes, so an open panel asks again on this beat.
const ANSWERS_POLL_MS = 30_000;

function answersWaiting(answers) {
  return Boolean(answers) && answers.found !== false && (answers.status === null || answers.status === undefined);
}

export default function RippleTrace() {
  const [url, setUrl] = useState("");
  const [sources, setSources] = useState([]);
  const [dropPoints, setDropPoints] = useState([]);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [suggestedFeeds, setSuggestedFeeds] = useState([]);
  const [candidates, setCandidates] = useState([]);
  const [containers, setContainers] = useState([]);
  // A series named by hand: one too new or too small to recur across 10% of the titles, which is
  // the only way a candidate is offered above.
  const [seriesName, setSeriesName] = useState("");
  // "I found a citation" — one open form at a time, keyed by drop point id.
  const [citingFor, setCitingFor] = useState(null);
  const [citationUrl, setCitationUrl] = useState("");
  // What happened to a share-drafts request, shown beside the piece: the page notice sits above
  // the list, out of sight from the button (2026-11-02).
  const [shareNote, setShareNote] = useState(null);
  // The open "Answers & links" panel: one piece at a time.
  const [detailFor, setDetailFor] = useState(null);
  const [detail, setDetail] = useState(null);

  // While the open piece waits for the answers job, ask again until they land (owner, 2026-11-11: a click
  // that queued looked like it did nothing, because the panel never changed).
  const waitingFor = detailFor && detail && !detail.loading && (detail.queued || answersWaiting(detail.answers))
    ? detailFor : null;
  useEffect(() => {
    if (!waitingFor) return undefined;
    let alive = true;
    const timer = setInterval(async () => {
      try {
        const fresh = wholeResult(await getPieceAnswers(waitingFor));
        if (alive && fresh && fresh.found !== false && !answersWaiting(fresh)) {
          setDetail((current) => (current ? { ...current, answers: fresh, queued: false } : current));
        }
      } catch {
        // keep waiting; the next beat asks again
      }
    }, ANSWERS_POLL_MS);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [waitingFor]);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [sourceResponse, dropResponse, candidateResponse, containerResponse] =
        await Promise.all([
          getContentSources(),
          getRippleDropPoints(),
          // ★ Fetching candidates MEASURES. It does not tag anything and creates no record —
          // which is why it is safe to run on every load.
          getContainerCandidates().catch(() => null),
          getContainerPerformance().catch(() => null),
        ]);
      setCandidates(asList(unwrap(candidateResponse, "candidates")));
      setContainers(asList(unwrap(containerResponse, "containers")));
      setSources(asList(unwrap(sourceResponse, "sources")));
      // The drop points route returns a bare list.
      setDropPoints(
        asList(Array.isArray(dropResponse) ? dropResponse : unwrap(dropResponse, "data"))
      );
    } catch (err) {
      setError(err.message || "Failed to load tracked content");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // The agent's proposals about the pieces (AGENT_DOMAIN_ACCESS_SPEC §11.2), each shown beside its piece. Optional:
  // the page stands without them.
  const [proposals, setProposals] = useState([]);
  const [proposalNotes, setProposalNotes] = useState({});
  useEffect(() => {
    let cancelled = false;
    Promise.resolve()
      .then(() => getRippleProposals())
      .then((res) => { if (!cancelled) setProposals(asList(res?.proposals || res?.data?.proposals)); })
      .catch(() => {});
    return () => { cancelled = true; };
  }, []);
  const answeredProposal = (pieceId) => (id, text) => {
    setProposals((list) => list.filter((p) => p.id !== id));
    setProposalNotes((notes) => ({ ...notes, [pieceId]: text }));
  };

  async function decideContainer(name, confirmed) {
    setBusy(true);
    setError("");
    try {
      const result = await (confirmed ? confirmContainer(name) : dismissContainer(name));
      const count = unwrap(result, "drop_count");
      setNotice(
        !confirmed
          ? `Dismissed "${name}" — it will not be suggested again.`
          : count === 0
            ? `Confirmed "${name}", but no title carries it yet. Check the spelling; new pieces with it will be linked as they arrive.`
            : `Confirmed "${name}" — its pieces are now linked as one body of work.`,
      );
      await load();
      return true;
    } catch (err) {
      setError(err.message || "Could not record that");
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function handleNameSeries(event) {
    event.preventDefault();
    const name = seriesName.trim();
    if (!name) return;
    if (await decideContainer(name, true)) setSeriesName("");
  }

  async function handleIngest(event, overrideUrl) {
    event?.preventDefault();
    const target = (overrideUrl ?? url).trim();
    if (!target) return;
    setBusy(true);
    setError("");
    setNotice("");
    setSuggestedFeeds([]);
    try {
      const response = await ingestContentUrl(target);
      const kind = unwrap(response, "kind");
      const created = unwrap(response, "created") ?? 0;
      const updated = unwrap(response, "updated") ?? 0;
      const feeds = asList(unwrap(response, "suggested_feeds"));
      setNotice(
        kind === "feed"
          ? `Feed registered — ${created} new, ${updated} already tracked. It will keep polling on its own.`
          : `Page tracked — ${created} new, ${updated} updated.`
      );
      setSuggestedFeeds(feeds);
      setUrl("");
      await load();
    } catch (err) {
      // The API returns a specific reason (bad scheme, non-public host, HTTP status);
      // showing it beats a generic failure, since the user can usually fix the URL.
      setError(refusalMessage(err, "Could not ingest that URL"));
    } finally {
      setBusy(false);
    }
  }

  async function handlePoll(sourceId) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const response = await pollContentSource(sourceId);
      const created = unwrap(response, "created") ?? 0;
      const status = unwrap(response, "status");
      setNotice(
        status === "unchanged"
          ? "Nothing new since the last check."
          : `Checked — ${created} new drop point${created === 1 ? "" : "s"}.`
      );
      await load();
    } catch (err) {
      setError(err.message || "Could not check that source");
    } finally {
      setBusy(false);
    }
  }

  async function handleDetect(dropPointId) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const response = dropPointId
        ? await detectRipplesForDropPoint(dropPointId)
        : await detectRipples(5);
      const created = unwrap(response, "created") ?? 0;
      // A search that returns only your own site is working correctly, not failing —
      // say so, or "0 ripples" reads as a broken feature.
      const rejected = unwrap(response, "rejected");
      const filtered = rejected
        ? Object.values(rejected).reduce((total, count) => total + count, 0)
        : 0;
      setNotice(
        created > 0
          ? `Found ${created} new ripple${created === 1 ? "" : "s"}.`
          : filtered > 0
            ? `No new ripples — ${filtered} result${filtered === 1 ? "" : "s"} were your own pages or predate the post.`
            : "No new ripples found."
      );
      await load();
    } catch (err) {
      setError(refusalMessage(err, "Could not check for ripples"));
    } finally {
      setBusy(false);
    }
  }

  async function handleShareDrafts(dropPointId) {
    setBusy(true);
    setError("");
    setNotice("");
    setShareNote(null);
    try {
      await queueShareDrafts(dropPointId);
      const text = "Queued — the share drafts will be in Drafts on the Work page within about ten minutes.";
      setNotice(text);
      setShareNote({ id: dropPointId, text });
      await load();
    } catch (err) {
      const text = refusalMessage(err, "Could not queue share drafts");
      setError(text);
      setShareNote({ id: dropPointId, text, failed: true });
    } finally {
      setBusy(false);
    }
  }

  // What a piece answers (B2) and how it connects to your other pieces (B3). Both are read on
  // opening, never in the list itself: the list stays one request.
  async function toggleDetail(dropPointId) {
    if (detailFor === dropPointId) {
      setDetailFor(null);
      setDetail(null);
      return;
    }
    setDetailFor(dropPointId);
    setDetail({ loading: true });
    const [answers, links] = await Promise.allSettled([getPieceAnswers(dropPointId), getPieceLinks(dropPointId)]);
    setDetail({
      answers: answers.status === "fulfilled" ? wholeResult(answers.value) : null,
      links: links.status === "fulfilled" ? wholeResult(links.value) : null,
      failed: answers.status === "rejected" && links.status === "rejected",
    });
  }

  async function handleQueueAnswers(dropPointId) {
    setBusy(true);
    try {
      await queuePieceAnswers(dropPointId);
      setDetail((current) => ({ ...current, queued: true }));
    } catch (err) {
      const message = refusalMessage(err, "Could not ask for answers");
      setDetail((current) => ({ ...current, queueError: message }));
    } finally {
      setBusy(false);
    }
  }

  async function handleRecordCitation(dropPointId) {
    const target = citationUrl.trim();
    if (!target) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const response = await recordCitation(dropPointId, target);
      const verification = unwrap(response, "verification");
      const note = unwrap(response, "note");
      const created = unwrap(response, "created");
      const upgraded = unwrap(response, "upgraded");
      if (verification === "verified") {
        setNotice(
          created || upgraded
            ? "Verified — that page cites this piece. It now counts."
            : "Already recorded and verified."
        );
      } else {
        // Kept, but honestly: the page could not be read, so it does not score.
        setNotice(`Recorded as unverified — ${note || "the page could not be read"}. It won't score until it can be checked.`);
      }
      setCitingFor(null);
      setCitationUrl("");
      await load();
    } catch (err) {
      const detail = refusalDetail(err);
      setError(
        detail?.error === "not_a_citation" || detail?.error === "invalid_citation"
          ? `Not recorded — ${detail.message}`
          : refusalMessage(err, "Could not record that citation")
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleToggle(source) {
    setBusy(true);
    try {
      await setContentSourceActive(source.id, !source.active);
      await load();
    } catch (err) {
      setError(err.message || "Could not update that source");
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(sourceId) {
    setBusy(true);
    try {
      await deleteContentSource(sourceId);
      await load();
    } catch (err) {
      setError(err.message || "Could not remove that source");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="p-6 space-y-6">
      <header>
        <h1 className="text-xl font-semibold text-zinc-100">RippleTrace</h1>
        <p className="text-sm text-zinc-500 mt-1">
          Track what you publish elsewhere, so the system can measure what happened after.
        </p>
        {/* The other half of the sentence on the SEO tool. Publication is the boundary
            between the two surfaces, and this is the side where a piece can only be
            measured — `content_source.py` already puts it exactly this way: "a drop point
            is a thing you published somewhere else". */}
        <p className="text-sm text-zinc-500 mt-1">
          <span className="text-zinc-300">After you publish.</span>{" "}
          Still drafting? Analyse it in the{" "}
          <a href="/search/seo" className="text-blue-400 hover:text-blue-300 underline">
            AI SEO tool
          </a>{" "}
          first.
        </p>
      </header>

      <form
        onSubmit={handleIngest}
        className="border border-zinc-800 rounded-lg bg-zinc-950/70 p-4 space-y-3"
      >
        <label htmlFor="ripple-url" className="block text-sm font-semibold text-zinc-100">
          Add published content
        </label>
        <p className="text-xs text-zinc-500">
          Paste an article URL, or a feed URL (Substack, Medium, Ghost, WordPress, a YouTube
          channel) to keep tracking everything you publish there. LinkedIn and X have no feeds,
          so those go in one link at a time.
        </p>
        <div className="flex gap-2">
          <input
            id="ripple-url"
            type="url"
            value={url}
            onChange={(event) => setUrl(event.target.value)}
            placeholder="https://yourblog.com/feed"
            className="flex-1 rounded-md border border-zinc-800 bg-zinc-900/70 px-3 py-2 text-sm text-zinc-100 placeholder:text-zinc-600"
          />
          <button
            type="submit"
            disabled={busy || !url.trim()}
            className="rounded-md bg-blue-600 px-4 py-2 text-sm text-white disabled:opacity-40"
          >
            {busy ? "Working..." : "Track"}
          </button>
        </div>
        {error && <div className="text-xs text-red-400">{error}</div>}
        {notice && <div className="text-xs text-emerald-400">{notice}</div>}
        {suggestedFeeds.length > 0 && (
          <div className="text-xs text-zinc-400 space-y-1">
            <div>That site publishes a feed. Subscribe to keep it up to date automatically:</div>
            {safeMap(suggestedFeeds, (feed) => (
              <button
                key={feed}
                type="button"
                onClick={(event) => handleIngest(event, feed)}
                className="block text-blue-400 hover:text-blue-300 break-all"
              >
                {feed}
              </button>
            ))}
          </div>
        )}
      </form>

      {/* CONTAINERS — the project or series a piece belongs to.

              ★ Confirmed, never inferred. The corpus can measure which words recur across a
              catalogue; it cannot say that "2025 ChatGPT Case Study Series" is a work someone
              made — and three engines (influence graph, causality, strategies) reason from
              `tagged_entities` as though it were a fact about the author's body of work. So
              this asks, and nothing is written until it is answered. */}
          {candidates.length > 0 &&
            <div className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-4" data-testid="container-candidates">
              <h2 className="text-sm font-semibold text-zinc-100">Is this a series of yours?</h2>
              <p className="mt-1 text-xs text-zinc-400">
                These phrases recur across your titles. Confirming links the pieces as one body
                of work; nothing is linked until you say so.
              </p>
              <ul className="mt-3 space-y-3">
                {safeMap(candidates, (candidate) =>
                  <li key={candidate.normalized} className="rounded-md border border-zinc-800 bg-zinc-900/60 p-3">
                    <p className="text-sm text-zinc-100">{candidate.name}</p>
                    <p className="mt-0.5 text-xs text-zinc-500">
                      {candidate.drop_count} of {candidate.corpus_size} pieces ({candidate.share}%)
                    </p>
                    {/* The evidence, not just a percentage — the question needs the titles it
                        was drawn from far more than it needs a number. */}
                    <ul className="mt-2 space-y-0.5">
                      {safeMap(candidate.examples || [], (title) =>
                        <li key={title} className="truncate text-xs text-zinc-500">· {title}</li>)
                      }
                    </ul>
                    <div className="mt-2 flex gap-3">
                      <button
                        className="text-xs font-semibold text-emerald-400 hover:text-emerald-300 disabled:opacity-50"
                        disabled={busy}
                        onClick={() => decideContainer(candidate.name, true)}>
                        Yes, this is mine
                      </button>
                      <button
                        className="text-xs text-zinc-500 hover:text-zinc-300 disabled:opacity-50"
                        disabled={busy}
                        onClick={() => decideContainer(candidate.name, false)}>
                        Not a series
                      </button>
                    </div>
                  </li>)
                }
              </ul>
            </div>
          }

          {containers.length > 0 &&
            <div className="rounded-lg border border-zinc-800 bg-zinc-900/40 p-4" data-testid="containers">
              <h2 className="text-sm font-semibold text-zinc-100">Your series</h2>
              <ul className="mt-3 space-y-3">
                {safeMap(containers, (container) =>
                  <li key={container.id} className="rounded-md border border-zinc-800 bg-zinc-900/60 p-3">
                    <p className="text-sm text-zinc-100">{container.name}</p>
                    <p className="mt-0.5 text-xs text-zinc-400">
                      {container.performance.drops} pieces · {container.performance.pings} echoes
                      · avg narrative {container.performance.avg_narrative}
                      {container.performance.cadence_days
                        ? ` · every ${container.performance.cadence_days} days`
                        : ""}
                    </p>
                    {/* An average says whether it was good; the halves say whether it is
                        working — and both are shown, because "+30" says nothing about whether
                        the series started at 3 or at 40. */}
                    {container.performance.trajectory?.available &&
                      <p className="mt-1 text-xs" data-testid="container-trajectory">
                        <span className="text-zinc-500">trajectory: </span>
                        <span className={container.performance.trajectory.change >= 0 ? "text-emerald-400" : "text-amber-400"}>
                          {container.performance.trajectory.early_avg} → {container.performance.trajectory.late_avg}
                        </span>
                      </p>
                    }
                  </li>)
                }
              </ul>
            </div>
          }

          <form onSubmit={handleNameSeries} className="rounded-lg border border-zinc-800 bg-zinc-900/40 p-4" data-testid="name-a-series">
            <h2 className="text-sm font-semibold text-zinc-100">Name a series</h2>
            <p className="mt-1 text-xs text-zinc-400">
              Type the phrase your titles share, as it appears in them. Every piece whose title
              carries it is linked as one body of work.
            </p>
            <div className="mt-3 flex gap-2">
              <input
                value={seriesName}
                onChange={(event) => setSeriesName(event.target.value)}
                placeholder="2026 Agents Case Study Series"
                aria-label="Series name"
                className="flex-1 rounded-md border border-zinc-700 bg-zinc-950 px-3 py-1.5 text-sm text-zinc-100"
              />
              <button
                type="submit"
                disabled={busy || !seriesName.trim()}
                className="rounded-md bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-50">
                Confirm series
              </button>
            </div>
          </form>

          <section className="border border-zinc-800 rounded-lg bg-zinc-950/70 p-4">
        <div className="flex items-center justify-between mb-3">
          <div>
            <h2 className="text-sm font-semibold text-zinc-100">Sources</h2>
            <p className="text-xs text-zinc-500">Feeds polled hourly for new posts</p>
          </div>
          <button
            type="button"
            onClick={load}
            disabled={loading}
            className="text-xs text-blue-400 hover:text-blue-300"
          >
            {loading ? "Refreshing..." : "Refresh"}
          </button>
        </div>

        {!loading && sources.length === 0 && (
          <div className="text-xs text-zinc-500">
            No feeds yet. Add one above and everything you publish there gets tracked on its own.
          </div>
        )}

        <div className="space-y-2">
          {safeMap(sources, (source) => (
            <div
              key={source.id}
              className="border border-zinc-800 rounded-md p-3 bg-zinc-900/70"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="text-sm text-zinc-100 truncate">
                    {source.title || source.feed_url}
                  </div>
                  <div className="text-[11px] text-zinc-500 mt-1 break-all">
                    {source.platform || "unknown"} · {source.feed_url}
                  </div>
                  <div className="text-[11px] mt-1">
                    <span className={STATUS_STYLES[source.last_status] || "text-zinc-500"}>
                      {source.last_status || "not checked yet"}
                    </span>
                    <span className="text-zinc-600">
                      {" "}
                      · last checked {formatWhen(source.last_polled_at)} ·{" "}
                      {source.ingested_count || 0} tracked
                      {source.active ? "" : " · paused"}
                    </span>
                  </div>
                  {source.last_error && (
                    <div
                      className={`text-[11px] mt-1 ${
                        source.last_status === "unavailable" ? "text-amber-300" : "text-red-400"
                      }`}
                    >
                      {source.last_error}
                    </div>
                  )}
                </div>
                <div className="flex shrink-0 gap-3 text-xs">
                  <button
                    type="button"
                    onClick={() => handlePoll(source.id)}
                    disabled={busy}
                    className="text-blue-400 hover:text-blue-300 disabled:opacity-40"
                  >
                    Check now
                  </button>
                  <button
                    type="button"
                    onClick={() => handleToggle(source)}
                    disabled={busy}
                    className="text-zinc-400 hover:text-zinc-200 disabled:opacity-40"
                  >
                    {source.active ? "Pause" : "Resume"}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(source.id)}
                    disabled={busy}
                    className="text-red-400 hover:text-red-300 disabled:opacity-40"
                  >
                    Remove
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="border border-zinc-800 rounded-lg bg-zinc-950/70 p-4">
        <div className="flex items-start justify-between gap-3 mb-3">
          <div>
            <h2 className="text-sm font-semibold text-zinc-100">Tracked content</h2>
            <p className="text-xs text-zinc-500">
              Ripples are references to these elsewhere. Your own pages don't count, so scores
              stay at zero until someone else picks it up. Found one? Record it on the piece and
              it will be checked before it counts.
            </p>
          </div>
          <button
            type="button"
            onClick={() => handleDetect(null)}
            disabled={busy || dropPoints.length === 0}
            className="shrink-0 rounded-md border border-zinc-700 px-3 py-1.5 text-xs text-zinc-200 hover:border-zinc-500 disabled:opacity-40"
          >
            Check for ripples
          </button>
        </div>

        {!loading && dropPoints.length === 0 && (
          <div className="text-xs text-zinc-500">Nothing tracked yet.</div>
        )}

        {proposals.length > 0 && (
          <p data-testid="ripple-proposals-count" className="mb-2 text-xs text-sky-300">
            The agent proposes {proposals.length === 1 ? "a change" : `${proposals.length} changes`}, shown beside{" "}
            {proposals.length === 1 ? "its piece" : "each piece"}:{" "}
            {safeMap(proposals, (p) => dropPoints.find((d) => d.id === p.drop_point_id)?.title || p.change?.title
              || p.change?.from_title).join("; ")}
          </p>
        )}

        <div className="space-y-2">
          {safeMap(dropPoints, (point) => (
            <div key={point.id} className="border border-zinc-800 rounded-md p-3 bg-zinc-900/70">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="text-sm text-zinc-100">{point.title}</div>
                  <div className="text-[11px] text-zinc-500 mt-1 break-all">
                    {point.platform || "unknown"} ·{" "}
                    {point.date_dropped ? formatWhen(point.date_dropped) : "date unknown"}
                    {point.url ? ` · ${point.url}` : ""}
                  </div>
                  <div className="text-[11px] text-zinc-600 mt-1">
                    narrative {Number(point.narrative_score || 0).toFixed(2)} · velocity{" "}
                    {Number(point.velocity_score || 0).toFixed(2)} · spread{" "}
                    {Number(point.spread_score || 0).toFixed(0)}
                  </div>
                  {shareStatus(point) && (
                    <div className="text-[11px] text-zinc-500 mt-1" data-testid={`share-status-${point.id}`}>
                      {shareStatus(point)}
                    </div>
                  )}
                </div>
                <div className="shrink-0 flex items-center gap-3">
                  <button
                    type="button"
                    onClick={() => {
                      setCitingFor(citingFor === point.id ? null : point.id);
                      setCitationUrl("");
                    }}
                    disabled={busy}
                    className="text-xs text-emerald-400 hover:text-emerald-300 disabled:opacity-40"
                  >
                    I found a citation
                  </button>
                  {/* New pieces get share drafts on their own; this is for older ones, or again.
                      A copy of a cross-post has none of its own (the earliest copy has them). */}
                  {point.share_drafts !== "cross_post" && point.share_drafts !== null && point.share_drafts !== undefined && (
                    <button
                      type="button"
                      onClick={() => handleShareDrafts(point.id)}
                      disabled={busy}
                      className="text-xs text-amber-400 hover:text-amber-300 disabled:opacity-40"
                    >
                      {point.share_drafts === "made" ? "Share drafts again" : "Make share drafts"}
                    </button>
                  )}
                  {shareNote?.id === point.id && (
                    <span
                      data-testid="share-note"
                      className={`text-xs ${shareNote.failed ? "text-red-400" : "text-emerald-400"}`}
                    >
                      {shareNote.text}
                    </span>
                  )}
                  <button
                    type="button"
                    onClick={() => toggleDetail(point.id)}
                    className="text-xs text-cyan-400 hover:text-cyan-300"
                    data-testid={`detail-toggle-${point.id}`}
                  >
                    {detailFor === point.id ? "Hide" : "Answers & links"}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDetect(point.id)}
                    disabled={busy}
                    className="text-xs text-blue-400 hover:text-blue-300 disabled:opacity-40"
                  >
                    Check
                  </button>
                </div>
              </div>
              <RippleProposals proposals={proposals.filter((p) => p.drop_point_id === point.id)}
                onAnswered={answeredProposal(point.id)} />
              {proposalNotes[point.id] && (
                <p data-testid={`ripple-proposal-note-${point.id}`} className="mt-1 text-[11px] text-emerald-400">
                  {proposalNotes[point.id]}
                </p>
              )}
              {detailFor === point.id && detail && (
                <div className="mt-3 border-t border-zinc-800 pt-3 text-xs" data-testid={`piece-detail-${point.id}`}>
                  {detail.loading && <div className="text-zinc-500">Loading…</div>}
                  {detail.failed && <div className="text-red-400">Could not load this piece's answers or links.</div>}
                  {detail.answers && (
                    <div data-testid="piece-answers">
                      <div className="font-semibold text-zinc-200">What it answers</div>
                      {detail.answers.answers?.length ? (
                        <>
                          <div className="text-zinc-500 mt-1">
                            {detail.answers.answers.length} answered · {detail.answers.raised?.length || 0} raised, not answered
                            {detail.answers.stale ? " · read from an earlier version of the text" : ""}
                          </div>
                          <ul className="mt-1 space-y-1 text-zinc-300">
                            {safeMap(detail.answers.answers.slice(0, 8), (a, i) => (
                              <li key={`pa-${i}`}>{a.question}</li>
                            ))}
                          </ul>
                        </>
                      ) : (
                        <div className="text-zinc-500 mt-1">
                          {detail.answers.status === "failed" ? "Reading it failed. " : "Not read yet. "}
                          {detail.queued || answersWaiting(detail.answers) ? (
                            <span className="text-emerald-400">Queued: answers within about ten minutes.</span>
                          ) : (
                            <button
                              type="button"
                              onClick={() => handleQueueAnswers(point.id)}
                              disabled={busy}
                              className="text-cyan-400 hover:text-cyan-300 disabled:opacity-40"
                            >
                              Read what it answers
                            </button>
                          )}
                          {detail.queueError && <span className="text-red-400"> {detail.queueError}</span>}
                        </div>
                      )}
                    </div>
                  )}
                  {detail.links && (
                    <div className="mt-3" data-testid="piece-links">
                      <div className="font-semibold text-zinc-200">Links</div>
                      <div className="text-zinc-400 mt-1">
                        Links to {detail.links.links_to?.length || 0} of your pieces · linked from{" "}
                        {detail.links.linked_from?.length || 0} · {detail.links.other_links || 0} other links
                        {detail.links.unread_copies > 0 ? ` · links of ${detail.links.unread_copies} cop${detail.links.unread_copies === 1 ? "y" : "ies"} unknown` : ""}
                      </div>
                      {safeMap(detail.links.series, (s, i) => (
                        <div key={`ps-${i}`} className="mt-1 text-zinc-400" data-testid="piece-series">
                          {s.name}: {s.position} of {s.of}
                          {s.previous && (
                            <div>
                              ← {s.previous.title}: {s.previous.this_links_to_it ? "linked" : "not linked from here"}
                            </div>
                          )}
                          {s.next && (
                            <div>
                              → {s.next.title}: {s.next.this_links_to_it ? "linked" : "not linked from here"}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
              {citingFor === point.id && (
                <form
                  className="mt-2 flex items-center gap-2"
                  onSubmit={(event) => {
                    event.preventDefault();
                    handleRecordCitation(point.id);
                  }}
                >
                  <input
                    type="url"
                    value={citationUrl}
                    onChange={(event) => setCitationUrl(event.target.value)}
                    placeholder="https://… the page that cites this piece"
                    className="flex-1 rounded-md border border-zinc-700 bg-zinc-950 px-2 py-1 text-xs text-zinc-100 placeholder:text-zinc-600"
                    autoFocus
                  />
                  <button
                    type="submit"
                    disabled={busy || !citationUrl.trim()}
                    className="rounded-md border border-emerald-700 px-2 py-1 text-xs text-emerald-200 hover:border-emerald-500 disabled:opacity-40"
                  >
                    Verify & record
                  </button>
                </form>
              )}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
