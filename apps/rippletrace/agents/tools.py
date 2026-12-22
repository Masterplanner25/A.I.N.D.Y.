"""RippleTrace agent tools (AGENT_DOMAIN_ACCESS_SPEC §11.2): read a piece, find pieces, propose a change."""

from __future__ import annotations

from AINDY.agents.tool_registry import register_tool
from AINDY.agents.tool_syscalls import invoke_tool_syscall

from apps._shared.tool_results import TOOL_RESULTS


def _dispatch_tool_syscall(syscall_name: str, args: dict, user_id: str, *, capability: str) -> dict:
    return invoke_tool_syscall(syscall_name, args, user_id=user_id, capability=capability)


def rippletrace_read_piece(args: dict, user_id: str, db) -> dict:
    data = _dispatch_tool_syscall("sys.v1.rippletrace.read_piece", args, user_id, capability="rippletrace.read")
    return {"found": data.get("found", False), "piece": data.get("piece")}


def rippletrace_find_pieces(args: dict, user_id: str, db) -> dict:
    data = _dispatch_tool_syscall("sys.v1.rippletrace.find_pieces", args, user_id, capability="rippletrace.read")
    return {"total": data.get("total", 0), "pieces": data.get("pieces", [])}


def rippletrace_propose(args: dict, user_id: str, db) -> dict:
    data = _dispatch_tool_syscall("sys.v1.rippletrace.propose", args, user_id, capability="rippletrace.propose")
    return {"proposed": data.get("proposed", False), "proposal_id": data.get("proposal_id"),
            "reason": data.get("reason")}


def register() -> None:
    register_tool(
        "rippletrace.read_piece",
        result_schema=TOOL_RESULTS["rippletrace.read_piece"],
        risk="low",
        description=(
            "READ one of the user's published pieces as stored, named by its id, title or address: its text, the "
            "questions it answers, which of their other pieces it links to and is linked from, its place in a series "
            "and whether the neighbours link, its recorded citations and its share-draft status. Stored data only. "
            "Returns {found, piece}."
        ),
        args_schema={"required": ["piece"], "properties": {"piece": {"type": "string", "description": "id, title or address"}}},
        capability="tool:rippletrace.read_piece",
        required_capability="write_memory",
        category="analysis",
        egress_scope="internal",
    )(rippletrace_read_piece)
    register_tool(
        "rippletrace.find_pieces",
        result_schema=TOOL_RESULTS["rippletrace.find_pieces"],
        risk="low",
        description=(
            "FIND the user's published pieces, newest first, by any of: series (a series name), work (a Work's name), "
            "text (words in the title or themes), orphans=true (pieces no other piece of theirs links to). Stored "
            "data only. Returns {total, pieces[]}, each {id, title, published, url, series}."
        ),
        args_schema={"required": [], "properties": {
            "series": {"type": "string"}, "work": {"type": "string"}, "text": {"type": "string"},
            "orphans": {"type": "boolean"}, "limit": {"description": "at most 20"},
        }},
        capability="tool:rippletrace.find_pieces",
        required_capability="write_memory",
        category="analysis",
        egress_scope="internal",
    )(rippletrace_find_pieces)
    register_tool(
        "rippletrace.propose",
        result_schema=TOOL_RESULTS["rippletrace.propose"],
        risk="low",
        description=(
            "PROPOSE one change about the user's published pieces for them to answer beside the piece; it changes "
            "nothing until they accept. kind=link: piece (the one to edit) should link to `to` (a missing series "
            "neighbour, an orphan); accepting adds a task, since the user edits the piece on its platform. "
            "kind=share_drafts: an older piece with no share drafts (piece). kind=citation: a page (url) you came "
            "across IN THIS RUN that seems to cite the piece; never search for citations; accepting checks the page. "
            "Name pieces by id, title or address. Always say why. At most 5 wait; one the user dismissed is not "
            "proposed again. Returns {proposed, proposal_id, reason}."
        ),
        args_schema={
            "required": ["kind", "piece", "why"],
            "properties": {
                "kind": {"type": "string", "description": "link | share_drafts | citation"},
                "piece": {"type": "string", "description": "the piece, by id, title or address"},
                "why": {"type": "string", "description": "why, one or two sentences the user decides from"},
                "to": {"type": "string", "description": "kind=link: the piece to link to"},
                "url": {"type": "string", "description": "kind=citation: the page that seems to cite it"},
            },
        },
        capability="tool:rippletrace.propose",
        required_capability="write_memory",
        category="analysis",
        egress_scope="internal",
    )(rippletrace_propose)
