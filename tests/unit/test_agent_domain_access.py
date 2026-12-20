"""AGENT_DOMAIN_ACCESS_SPEC phase A (2026-12-12): the planner sees the MasterPlan, the SEO drafts and RippleTrace.

What the agent decides with must be in its prompt before the plan is written (§2). Each domain's block is capped
(decision 1), and `search.query` no longer offers the agent `seo_analysis` (decision 5).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from apps._shared.context_block import clip, fit_lines
from apps.agent.agents import runtime_extensions as rx

pytestmark = pytest.mark.app_profile


# ── the cap ───────────────────────────────────────────────────────────────────────────


def test_fit_lines_keeps_the_head_skips_what_does_not_fit_and_says_so():
    block = fit_lines(["head", "a" * 50, "b" * 500, "c" * 10], 120)
    assert block.splitlines() == ["head", "a" * 50, "c" * 10, "(1 more not shown)"]
    assert fit_lines([], 100) == ""


def test_clip():
    assert clip("  a   b ", 10) == "a b"
    assert clip("abcdefghij", 5) == "abcd…"


# ── the MasterPlan (§3.1) ───────────────────────────────────────────────────────────────

_PLAN = {
    "masterplan_id": 10,
    "current_phase": {"id": "ph-1", "name": "Foundation Building"},
    "strategies": [{"id": "st-1", "name": "Establish Authority", "status": "active", "objective": "Platform Enablement",
                    "phase": "Foundation Building", "tasks_total": 12, "tasks_completed": 1}],
    "goals": [{"name": "Financial Freedom", "measure": "anchor", "progress": None, "target_value": 1000000,
               "unit": "USD", "target_date": "2030-12-31", "objectives": []}],
    "plan": {"version": "V1", "posture": "Stable", "target_date": "2031-09-04", "vision": "An AI-native ecosystem.",
             "mechanism": "Publish, build, partner.", "success": "Platforms live; partners signed",
             "goal_value": 1000000.0, "goal_unit": "USD", "goal_description": "Financial Freedom", "eta": None,
             "eta_confidence": "insufficient_data", "days_ahead_behind": None},
    "objectives": [{"id": "ob-1", "name": "Platform Enablement", "intent": "Ship the enabling platforms."}],
    "phases": [{"id": "ph-1", "name": "Foundation Building", "status": "pending", "duration_months": 12,
                "description": "Ethics and first partners.", "current": True},
               {"id": "ph-2", "name": "Platform Development", "status": "pending", "duration_months": 12,
                "description": "", "current": False}],
    "finished_strategies": [{"name": "Cold outreach", "status": "concluded", "outcome": "failed",
                             "note": "No replies in 6 weeks.", "objective": None, "phase": None}],
}


def _plan_job(monkeypatch, plan):
    import AINDY.platform_layer.registry as registry

    monkeypatch.setattr(registry, "get_job",
                        lambda name: (lambda **kw: plan) if name == "masterplan.planning_context" else None)


def test_the_plan_itself_reaches_the_planner(monkeypatch):
    _plan_job(monkeypatch, _PLAN)
    block = rx._build_plan_context_block("u", None)
    for expected in (
        "masterplan_id: 10; version V1, Stable; target date 2031-09-04",
        "Vision: An AI-native ecosystem.",
        "How it works: Publish, build, partner.",
        "Target: 1,000,000 USD (Financial Freedom); ETA: not enough completed work to project",
        "- Platform Enablement (objective_id: ob-1): Ship the enabling platforms.",
        "1. Foundation Building (pending; 12 months): Ethics and first partners. <- current",
        "2. Platform Development (pending; 12 months)",
        "Current phase: Foundation Building (phase_id: ph-1)",
        "- Establish Authority (strategy_id: st-1, serves Platform Enablement; 1/12 tasks done)",
        "Strategies that ended (do not propose them again as new):",
        "- Cold outreach (failed): No replies in 6 weeks.",
        "- Financial Freedom (target 1,000,000 USD by 2030-12-31; no measurement yet)",
    ):
        assert expected in block, expected
    assert "Not shown" not in block
    assert len(block) <= rx.PLAN_BLOCK_CAP


def test_over_the_cap_the_ids_and_open_strategies_stay_and_the_cut_is_named(monkeypatch):
    big = dict(_PLAN, objectives=[{"id": f"ob-{n}", "name": f"Objective {n}", "intent": "x" * 140} for n in range(40)],
               finished_strategies=[{"name": f"Old {n}", "outcome": "failed", "note": "y" * 120} for n in range(40)])
    _plan_job(monkeypatch, big)
    block = rx._build_plan_context_block("u", None)
    assert len(block) <= rx.PLAN_BLOCK_CAP
    assert "masterplan_id: 10" in block and "strategy_id: st-1" in block and "Financial Freedom" in block
    assert "Vision:" in block and "1. Foundation Building" in block  # higher priority than what was cut
    assert "(Not shown, for space: objectives, finished.)" in block


def test_genesis_message_says_its_session_id_comes_only_from_the_objective():
    """Run b9036ed0 (2026-12-20): asked to add three series and three books to the plan, the planner sent them to
    genesis.message with a session_id taken from a memory.recall step. No tool returns one, so the run failed; and
    no message changes a locked plan's key assets. The description says both, and names Works as where they go.
    In the tool description, not the plan block: the block's cap (3,200, the owner's) had no room left."""
    from AINDY.agents.tool_registry import TOOL_REGISTRY
    from apps.masterplan.agents import tools

    if "genesis.message" not in TOOL_REGISTRY:
        tools.register()
    description = TOOL_REGISTRY["genesis.message"]["description"]
    assert "never take it from a step reference" in description and "memory.recall does not" in description
    assert "which no tool does" in description and "is a Work" in description


def test_a_plan_without_the_new_keys_still_renders(monkeypatch):
    old = {k: _PLAN[k] for k in ("masterplan_id", "current_phase", "strategies", "goals")}
    _plan_job(monkeypatch, old)
    block = rx._build_plan_context_block("u", None)
    assert "Current phase: Foundation Building (phase_id: ph-1)" in block and "Vision" not in block


# ── domain blocks through their jobs ───────────────────────────────────────────────────


def test_a_domain_block_is_read_through_its_job_and_backstopped(monkeypatch):
    import AINDY.platform_layer.registry as registry

    monkeypatch.setattr(registry, "get_job", lambda name: (lambda **kw: {"block": "## X\n" + "z" * 5000}))
    block = rx._build_domain_block("rippletrace.planning_context", "u", None)
    assert block.startswith("\n## X") and len(block) <= rx.DOMAIN_BLOCK_BACKSTOP + 2
    monkeypatch.setattr(registry, "get_job", lambda name: None)
    assert rx._build_domain_block("rippletrace.planning_context", "u", None) == ""

    def broken(**kw):
        raise RuntimeError("down")

    monkeypatch.setattr(registry, "get_job", lambda name: broken)
    assert rx._build_domain_block("search.seo_planning_context", "u", None) == ""


# ── RippleTrace (§5.1) ────────────────────────────────────────────────────────────────


def test_rippletrace_summary_names_the_authority_gaps(db_session):
    from apps.rippletrace.container import ContainerDB
    from apps.rippletrace.models import DropPointDB
    from apps.rippletrace.services.agent_context import BLOCK_CAP, planning_summary

    owner = uuid.uuid4()
    db_session.add(ContainerDB(user_id=owner, name="Agents Series", normalized="agents series", status="confirmed"))

    def piece(slug, title, when, links, platform="DEV"):
        row = DropPointDB(id=f"dp-{slug}-{uuid.uuid4().hex[:6]}", title=title, platform=platform,
                          url=f"https://{platform.lower()}.example/{slug}", date_dropped=when, user_id=owner,
                          core_themes="", tagged_entities="Agents Series", intent="published", content_links=links)
        db_session.add(row)
        return row

    piece("one", "Part One", datetime(2026, 9, 1), [])
    piece("two", "Part Two", datetime(2026, 9, 8), ["https://dev.example/one"])  # links back, not forward
    piece("two-m", "Part Two", datetime(2026, 9, 9), None, platform="Medium")  # a copy whose links are unknown
    piece("three", "Part Three", datetime(2026, 9, 15), ["https://dev.example/two"])
    other = uuid.uuid4()
    db_session.add(DropPointDB(id="dp-theirs", title="Theirs", platform="DEV", url="https://dev.example/theirs",
                               date_dropped=datetime(2026, 9, 2), user_id=other, core_themes="", tagged_entities="",
                               intent="published", content_links=["https://dev.example/three"]))
    db_session.commit()

    summary = planning_summary(user_id=owner, db=db_session)
    assert summary["pieces"] == 3 and summary["latest"]["title"] == "Part Three"
    # Another user's link to Part Three does not count for the owner.
    assert summary["orphans"] == 1 and summary["orphan_titles"] == ["Part Three"]
    assert summary["series"] == [{"name": "Agents Series", "pieces": 3, "latest": "2026-09-15",
                                  "links_previous": 2, "next_not_linked": 2, "works": []}]
    assert summary["links_unknown"] == 1
    block = summary["block"]
    assert "3 pieces, 2026-09-01 to 2026-09-15; latest: Part Three" in block
    assert "1 pieces have no link from any other piece of theirs (authority gap). Most recent: Part Three" in block
    assert "Agents Series 2 / 0 of 2" in block  # each links the one before; neither earlier piece links forward
    assert len(block) <= BLOCK_CAP
    assert planning_summary(user_id=uuid.uuid4(), db=db_session) is None


# ── SEO drafts (§4.1) ────────────────────────────────────────────────────────────────


def test_seo_summary_lists_recent_drafts_with_the_finding_that_most_needs_work(db_session):
    from apps.search.models.seo_draft import SeoDraft, SeoDraftAnalysis
    from apps.search.services.agent_context import BLOCK_CAP, planning_summary

    owner = uuid.uuid4()
    now = datetime.now(timezone.utc)
    analysed = SeoDraft(id="d1", user_id=owner, name="Nodus launch", title="Why Nodus", content="word " * 900,
                        updated_at=now + timedelta(hours=1))
    fresh = SeoDraft(id="d2", user_id=owner, name="Untouched", content="a few words here", updated_at=now)
    db_session.add_all([analysed, fresh])
    db_session.add(SeoDraftAnalysis(id="a1", draft_id="d1", user_id=owner, word_count=900, created_at=now,
                                    result={"suggestions": [
                                        {"metric": "title", "issue": "Title is short.", "severity": "info"},
                                        {"metric": "readability", "issue": "Very hard to read (Flesch 20).",
                                         "severity": "warn"}]}))
    db_session.commit()

    summary = planning_summary(user_id=owner, db=db_session)
    assert summary["total"] == 2
    first, second = summary["drafts"]
    assert first["name"] == "Nodus launch" and first["changed_since"] is True
    assert first["finding"] == "Very hard to read (Flesch 20)."  # the warn, not the first item
    assert second["analysed"] is None and second["finding"] is None
    block = summary["block"]
    assert "- Nodus launch (title: Why Nodus): draft, 900 words, analysed" in block
    assert ", edited since; needs: Very hard to read (Flesch 20)." in block
    assert "- Untouched: draft, 4 words, never analysed" in block
    assert len(block) <= BLOCK_CAP
    assert planning_summary(user_id=uuid.uuid4(), db=db_session) is None


# ── decision 5 ────────────────────────────────────────────────────────────────────────


def test_search_query_refuses_seo_analysis_for_the_agent():
    from apps.search.agents.tools import search_query

    with pytest.raises(ValueError, match="does not analyse SEO"):
        search_query({"query": "my article text", "search_type": "seo_analysis"}, "u", None)
