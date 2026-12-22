"""RippleTrace capability definitions for the agent's tools (AGENT_DOMAIN_ACCESS_SPEC §11.2)."""

from __future__ import annotations


def register() -> None:
    from AINDY.platform_layer.registry import register_tool_capabilities

    # Reading stored pieces and proposing a change alter nothing the owner has not accepted: the same authority as
    # market.propose and seo.propose.
    for tool in ("rippletrace.read_piece", "rippletrace.find_pieces", "rippletrace.propose"):
        register_tool_capabilities(tool, ["write_memory"])
