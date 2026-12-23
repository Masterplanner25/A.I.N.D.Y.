"""Search capability definitions."""

from __future__ import annotations


def register() -> None:
    from AINDY.platform_layer.registry import register_capability_definition, register_tool_capabilities

    register_capability_definition(
        "external_api_call",
        {
            "description": "Call an external LLM or web-backed integration.",
            "risk_level": "medium",
        },
    )
    register_tool_capabilities("search.query", ["external_api_call"])
    register_tool_capabilities("leadgen.search", ["external_api_call"])
    register_tool_capabilities("research.query", ["external_api_call"])
    register_tool_capabilities("leadgen.act", ["external_api_call"])
    # AGENT_DOMAIN_ACCESS_SPEC §11.1: reading a stored draft and proposing an edit change nothing the owner has not
    # accepted, the same authority as market.propose.
    register_tool_capabilities("seo.read_draft", ["write_memory"])
    register_tool_capabilities("seo.propose", ["write_memory"])
    # §4.2: an analysis can make a paid model call (answers, claims), so it carries the external-call authority.
    register_tool_capabilities("seo.analyze", ["external_api_call"])
