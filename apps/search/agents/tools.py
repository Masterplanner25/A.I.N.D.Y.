"""Search and research agent tool implementations."""

from __future__ import annotations

from AINDY.agents.tool_registry import register_tool

from apps._shared.tool_results import TOOL_RESULTS
from AINDY.agents.tool_syscalls import invoke_tool_syscall


def _dispatch_tool_syscall(syscall_name: str, args: dict, user_id: str, *, capability: str) -> dict:
    return invoke_tool_syscall(
        syscall_name,
        args,
        user_id=user_id,
        capability=capability,
    )


def register() -> None:
    _register_seo_tools()
    register_tool(
        "search.query",
        result_schema=TOOL_RESULTS["search.query"],  # FR-48 (2.25.0): apps/_shared/tool_results.py
        risk="medium",
        description=(
            "Unified search over leadgen, research and memory surfaces. "
            "Returns {query, search_type, results[], search_score, memory}, a ranked SearchResponse; "
            "each result has title, snippet and url."
        ),
        # FR-33 (runtime 2.20.0): the argument contract — see apps/arm/agents/tools.py.
        args_schema={
            "required": ["query"],
            "properties": {
                "query": {"type": "string"},
                "search_type": {
                    "type": "string",
                    "description": "research | leadgen | memory (default research)",
                },
                "limit": {"type": "integer"},
            },
        },
        capability="tool:search.query",
        required_capability="external_api_call",
        category="search",
        egress_scope="external_web",
    )(search_query)
    register_tool(
        "leadgen.search",
        result_schema=TOOL_RESULTS["leadgen.search"],  # FR-48 (2.25.0): apps/_shared/tool_results.py
        risk="medium",
        description=(
            "Find BUYERS inside one of the user's confirmed market segments (name it in `segment`; "
            "the segments are in your context). It searches where that buyer shows up (job boards "
            "hiring for the problem by default; where='channels' for the segment's confirmed "
            "channels), judges each result, saves the buyers as leads leadgen.act can draft "
            "outreach for, and proposes the rest (competitors, analysts) as market entries. "
            "Without a segment it is a plain web search that saves nothing. Market questions "
            "(who the buyer is, competitors) belong to research.query + market.propose. Does not "
            "contact anyone. Returns {leads[], count, saved, segment, proposed[]}."
        ),
        args_schema={
            "required": [],
            "properties": {
                "segment": {"type": "string", "description": "a confirmed segment's name"},
                "where": {"type": "string", "description": "hiring (default) | channels | web"},
                "query": {"type": "string", "description": "only without a segment: a plain web search"},
            },
        },
        capability="tool:leadgen.search",
        required_capability="external_api_call",
        category="leadgen",
        egress_scope="external_web",
    )(leadgen_search)
    register_tool(
        "research.query",
        result_schema=TOOL_RESULTS["research.query"],  # FR-48 (2.25.0): apps/_shared/tool_results.py
        risk="low",
        description=(
            "Query external sources for research on a topic. Returns {raw_result}: the "
            "research as one text string (reference it with path \"raw_result\")."
        ),
        args_schema={"required": ["query"], "properties": {"query": {"type": "string"}}},
        capability="tool:research.query",
        required_capability="external_api_call",
        category="research",
        egress_scope="external_web",
    )(research_query)
    register_tool(
        "leadgen.act",
        result_schema=TOOL_RESULTS["leadgen.act"],  # FR-48 (2.25.0): apps/_shared/tool_results.py
        risk="medium",
        description=(
            "Act on scored leads — draft outreach for qualified leads, behind a safety gate. "
            "Dry run unless apply=true; with channel='email' and AINDY_SEARCH_OUTREACH_SEND on it "
            "REALLY sends to a hand-entered contact. Every action is tracked and revertible. If "
            "this step is refused for lack of authority the run parks for an operator decision "
            "(skip/abort) rather than failing. Returns {status, actions[], skipped[], count, "
            "dry_run, would_act}."
        ),
        args_schema={
            "required": [],
            "properties": {
                "apply": {"type": "boolean", "description": "default false (dry run)"},
                "channel": {"type": "string", "description": "draft | email | handoff (default draft)"},
            },
        },
        capability="tool:leadgen.act",
        required_capability="external_api_call",
        category="leadgen",
        egress_scope="external_llm",
        # AUTHORITY-NEGOTIATION-1 phase 3 evidence (runtime 2.17.0 handoff §3.3, taken
        # 2026-09-16): the one tool of ours whose denial we would rather have PARKED than
        # failed. It is the tool that can email a real person (#369) — and a denial here
        # most plausibly means the run's token expired (24 h TTL) while it sat parked on an
        # approval, or a delegated run's ceiling excludes egress. Failing it would discard
        # the `leadgen.search` work the run already did; parking keeps that work and hands a
        # human the call (`skip` records the step skipped and continues, `abort` fails the
        # run with the reason; there is no `grant` — the gate cannot widen authority).
        # Inert until AINDY_AUTHORITY_NEGOTIATION is on (default off; on in the local
        # profile only, via docker-compose.prod.yml + .env). Resume with
        #   POST /platform/flows/runs/{wait_state.flow_run_id}/resume
        #   {"event_type": "agent.authority.decision", "payload": {"decision": "skip"|"abort"}}
        on_denial="wait",
    )(leadgen_act)


def seo_read_draft(args: dict, user_id: str, db) -> dict:
    data = _dispatch_tool_syscall("sys.v1.seo.read_draft", args, user_id, capability="seo.read")
    return {"found": data.get("found", False), "draft": data.get("draft")}


def seo_analyze(args: dict, user_id: str, db) -> dict:
    data = _dispatch_tool_syscall("sys.v1.seo.analyze", args, user_id, capability="seo.analyze")
    return {"found": bool(data.get("found")), "draft": data.get("draft"), "structure": data.get("structure"),
            "own_links": data.get("own_links"), "answers": data.get("answers"), "claims": data.get("claims"),
            "refused": data.get("refused") or []}


def seo_propose(args: dict, user_id: str, db) -> dict:
    data = _dispatch_tool_syscall("sys.v1.seo.propose", args, user_id, capability="seo.propose")
    return {"proposed": data.get("proposed", False), "proposal_id": data.get("proposal_id"),
            "reason": data.get("reason")}


def search_query(args: dict, user_id: str, db) -> dict:
    # AGENT_DOMAIN_ACCESS_SPEC decision 5 (2026-12-12): not for the agent. The mode analyses the `query` string as if
    # it were an article, so an agent got keyword statistics about its own search phrase. The page's route keeps it.
    if str((args or {}).get("search_type") or "").strip() == "seo_analysis":
        raise ValueError("search.query does not analyse SEO for the agent; the user's SEO drafts are in the context")
    return _dispatch_tool_syscall(
        "sys.v1.search.query", args, user_id, capability="search.query"
    )


def leadgen_search(args: dict, user_id: str, db) -> dict:
    # Inside a segment (MARKET_MODEL_SPEC §5): judged, and only buyers saved. Outside one, a plain
    # web search that saves nothing (§9 decision 4). History: until 2026-09-28 this was the raw
    # search, unscored and unsaved (run 8cdb97ef); then the scored search, which saved a
    # competitor's listicle, an analyst's article and a trade story as leads (run 8b75d75d),
    # because it searched the open web for a topic.
    segment = str(args.get("segment") or "").strip()
    if segment:
        data = _dispatch_tool_syscall(
            "sys.v1.leadgen.search_segment", {"segment": segment, "where": args.get("where") or "hiring"},
            user_id, capability="leadgen.search",
        )
        return {"leads": data.get("leads", []), "count": data.get("count", 0), "saved": True,
                "segment": data.get("segment"), "proposed": data.get("proposed", [])}
    query = str(args.get("query") or "").strip()
    if not query:
        raise ValueError("leadgen.search needs a segment (or, for a plain web search, a query)")
    data = _dispatch_tool_syscall("sys.v1.leadgen.search_ai", {"query": query}, user_id, capability="leadgen.search_ai")
    leads = data.get("leads", [])
    return {"leads": leads, "count": len(leads), "saved": False, "segment": None, "proposed": []}


def research_query(args: dict, user_id: str, db) -> dict:
    return _dispatch_tool_syscall("sys.v1.research.query", args, user_id, capability="research.query")


def leadgen_act(args: dict, user_id: str, db) -> dict:
    data = _dispatch_tool_syscall("sys.v1.leadgen.act", args, user_id, capability="leadgen.act")
    return {
        "status": data.get("status"),
        "actions": data.get("actions", []),
        "skipped": data.get("skipped", []),
        "count": data.get("count", 0),
        "dry_run": data.get("dry_run", False),
        "would_act": data.get("would_act"),
    }


def _register_seo_tools() -> None:
    """AGENT_DOMAIN_ACCESS_SPEC §11.1: read a saved draft, and propose an edit the owner answers beside it."""
    register_tool(
        "seo.read_draft",
        result_schema=TOOL_RESULTS["seo.read_draft"],
        risk="low",
        description=(
            "READ one of the user's saved SEO drafts (unpublished writing), named by its name from the SEO drafts "
            "list above or its id: its title, text, target keywords, the findings of its latest stored analysis, and "
            "which of the user's own published pieces it already links to. Stored readings only. Use it before "
            "seo.propose. Returns {found, draft}."
        ),
        args_schema={"required": ["draft"], "properties": {"draft": {"type": "string", "description": "name or id"}}},
        capability="tool:seo.read_draft",
        required_capability="write_memory",
        category="writing",
        egress_scope="internal",
    )(seo_read_draft)
    # AGENT_DOMAIN_ACCESS_SPEC §4.2 (phase B): the page's own analysis services, on a draft or any text the run has.
    register_tool(
        "seo.analyze",
        result_schema=TOOL_RESULTS["seo.analyze"],
        risk="medium",
        description=(
            "ANALYSE a text the way the user's AI SEO page does: one of their saved drafts (draft: name or id) or any "
            "text (text, with title). parts, comma-separated: structure (its skeleton, repeated openings, its series' "
            "shape; free) and own_links (which of the user's OWN published pieces it links to, and relevant ones it "
            "does not; one embedding) run by default. answers (the questions it answers and raises) or claims (what "
            "it claims and what each leans on) are a paid model call of up to 50 s: ask for at most ONE per call, "
            "only when the step needs it. Stores nothing. Returns {found, draft, structure, own_links, answers, "
            "claims, refused[]}: a part not run says why in refused."
        ),
        args_schema={
            "required": [],
            "properties": {
                "draft": {"type": "string", "description": "a saved draft's name or id"},
                "text": {"type": "string", "description": "instead of draft: the text to analyse"},
                "title": {"type": "string", "description": "with text: its title"},
                "parts": {"type": "string",
                          "description": "comma-separated: structure, own_links (default both); answers | claims"},
                "series": {"type": "string", "description": "structure: the series to compare with (default: guessed)"},
            },
        },
        capability="tool:seo.analyze",
        required_capability="external_api_call",
        category="writing",
        egress_scope="external_llm",
    )(seo_analyze)
    register_tool(
        "seo.propose",
        result_schema=TOOL_RESULTS["seo.propose"],
        risk="low",
        description=(
            "PROPOSE one edit to a saved SEO draft for the user to accept or dismiss beside it; it changes nothing "
            "until they accept. kind=title: a new title (title). kind=own_link: a phrase that appears exactly once in "
            "the draft (phrase, copied exactly from seo.read_draft's text) to link to one of the user's OWN published "
            "pieces (piece: its title or address; find related pieces with memory.recall). Authority is links to the "
            "user's own relevant pieces, never external ones. Always say why. At most 3 wait per draft; one the user "
            "dismissed is not proposed again. Returns {proposed, proposal_id, reason}."
        ),
        args_schema={
            "required": ["draft", "kind", "why"],
            "properties": {
                "draft": {"type": "string", "description": "the draft's name or id"},
                "kind": {"type": "string", "description": "title | own_link"},
                "why": {"type": "string", "description": "why, one or two sentences the user decides from"},
                "title": {"type": "string", "description": "kind=title: the new title"},
                "phrase": {"type": "string", "description": "kind=own_link: the exact phrase to link"},
                "piece": {"type": "string", "description": "kind=own_link: the user's piece, by title or address"},
            },
        },
        capability="tool:seo.propose",
        required_capability="write_memory",
        category="writing",
        egress_scope="internal",
    )(seo_propose)
