"""Rippletrace domain bootstrap."""
from __future__ import annotations

BOOTSTRAP_DEPENDS_ON: list[str] = ["analytics", "automation"]
APP_DEPENDS_ON: list[str] = ["analytics", "automation"]


def register() -> None:
    _register_models()
    _register_routers()
    _register_response_adapters()
    _register_syscalls()
    _register_agent_tools()
    _register_jobs()
    _register_flow_strategy()
    _register_flow_results()
    _register_required_flow_nodes()
    _register_health_check()
    _register_scheduled_jobs()
    _register_nodus_workflows()


def _register_nodus_workflows() -> None:
    """Register ``apps/rippletrace/nodus/*.nd``: archiving published work, share drafts, piece answers."""
    from apps._shared.nodus import register_domain_nodus_workflows

    register_domain_nodus_workflows(__file__, "rippletrace")


def _register_models() -> None:
    from AINDY.db.database import Base
    from AINDY.db.model_registry import register_models
    from AINDY.platform_layer.registry import register_symbols
    import apps.rippletrace.models as rippletrace_models

    register_models(rippletrace_models.register_models)
    register_symbols(
        {
            name: value
            for name, value in vars(rippletrace_models).items()
            if isinstance(value, type) and getattr(value, "metadata", None) is Base.metadata
        }
    )


def _register_routers() -> None:
    from AINDY.platform_layer.registry import register_router
    from apps.rippletrace.routes.rippletrace_router import router as rippletrace_router
    from AINDY.routes.db_verify_router import router as db_verify_router

    # The legacy surface (24 root-level routes behind the shared key) was retired 2026-11-07. It
    # acted as no user, so it read and changed every user's RippleTrace data, and the client had
    # already moved to /apps/rippletrace/*; a browser cannot hold the shared key anyway.
    register_router(rippletrace_router)
    register_router(db_verify_router, legacy_root=True)


def _register_response_adapters() -> None:
    from AINDY.platform_layer.registry import register_response_adapter
    from AINDY.platform_layer.response_adapters import raw_json_adapter

    for prefix in ("rippletrace", "observability", "db", "flow"):
        register_response_adapter(prefix, raw_json_adapter)


def _register_health_check() -> None:
    from AINDY.platform_layer.registry import register_health_check

    register_health_check("rippletrace", _check_rippletrace_health)


def _check_rippletrace_health() -> dict:
    from apps.rippletrace.services.engine_registry import get_engine_breaker

    engines = [
        "delta_engine",
        "learning_engine",
        "narrative_engine",
        "prediction_engine",
        "recommendation_engine",
    ]
    engine_health: dict[str, dict] = {}
    for engine in engines:
        try:
            breaker = get_engine_breaker(engine)
            engine_health[engine] = {
                "circuit_state": breaker.state.value,
                "failure_count": breaker.failure_count,
            }
        except Exception as exc:
            engine_health[engine] = {"error": str(exc)}
    return {
        "status": (
            "ok"
            if all(
                info.get("circuit_state") != "open"
                for info in engine_health.values()
            )
            else "degraded"
        ),
        "engines": engine_health,
    }


def _register_scheduled_jobs() -> None:
    """Poll registered content feeds so published work becomes drop points on its own.

    The runtime adds app scheduled jobs to APScheduler without coalesce/max_instances,
    so the handler carries its own non-blocking re-entrancy guard rather than relying
    on the scheduler to prevent overlap.
    """
    from apps._shared.environment import schedule_job
    from apps.rippletrace.services.content_ingest import (
        POLL_JOB_INTERVAL_MINUTES,
        poll_due_sources,
    )

    from apps.rippletrace.services.ripple_detection import (
        DETECTION_JOB_INTERVAL_MINUTES,
        detect_due_mentions,
    )

    schedule_job(
        "rippletrace_poll_content_sources",
        poll_due_sources,
        outward=True,
        name="Poll rippletrace content sources",
        trigger="interval",
        trigger_kwargs={"minutes": POLL_JOB_INTERVAL_MINUTES},
    )
    # Registered unconditionally; the handler itself no-ops unless
    # AINDY_RIPPLE_MENTION_DETECTION is set, so the flag can be flipped without a
    # redeploy and the job shows up in the registry either way.
    # WORK_MODEL_SPEC §5: fetch the text of published pieces and write it into memory, a batch
    # per run until the catalogue is done, then only what is new. Guarded like the feed poll.
    from apps.rippletrace.services.content_archive import JOB_INTERVAL_MINUTES, archive_published_work

    schedule_job(
        "rippletrace_archive_published_work",
        archive_published_work,
        outward=True,
        name="Store and remember published writing",
        trigger="interval",
        trigger_kwargs={"minutes": JOB_INTERVAL_MINUTES},
    )
    # Share drafts for each newly published piece (owner, 2026-10-25), one piece per owner a run.
    from apps.rippletrace.services.share_nodus import JOB_INTERVAL_MINUTES as SHARE_INTERVAL, write_share_drafts

    schedule_job(
        "rippletrace_share_drafts",
        write_share_drafts,
        outward=True,
        name="Write share drafts for new pieces",
        trigger="interval",
        trigger_kwargs={"minutes": SHARE_INTERVAL},
    )
    # What each newly published piece answers (ARTICLE_ANSWERS_SPEC B2, owner 2026-11-08), one per owner a run.
    from apps.rippletrace.services.answers_nodus import JOB_INTERVAL_MINUTES as ANSWERS_INTERVAL, write_piece_answers

    schedule_job(
        "rippletrace_piece_answers",
        write_piece_answers,
        outward=True,
        name="Store what each new piece answers",
        trigger="interval",
        trigger_kwargs={"minutes": ANSWERS_INTERVAL},
    )
    schedule_job(
        "rippletrace_detect_mentions",
        detect_due_mentions,
        outward=True,
        name="Detect rippletrace content mentions",
        trigger="interval",
        trigger_kwargs={"minutes": DETECTION_JOB_INTERVAL_MINUTES},
    )


def _register_jobs() -> None:
    """Read by masterplan's Work proposals (`WORK_MODEL_SPEC` §4.1): the owner's confirmed series
    become proposed Works. Through the job registry, so masterplan imports nothing of ours."""
    from AINDY.platform_layer.registry import register_job

    register_job("rippletrace.confirmed_containers", _confirmed_containers)
    # Read by the agent's planner context (AGENT_DOMAIN_ACCESS_SPEC §5.1): the pieces, summarised.
    register_job("rippletrace.planning_context", _planning_context)


def _planning_context(*, user_id, db):
    from apps.rippletrace.services.agent_context import planning_summary

    return planning_summary(user_id=user_id, db=db)


def _confirmed_containers(*, user_id, db):
    from apps.rippletrace.services.container_service import list_containers

    return [c for c in list_containers(db, user_id) if c.get("status") == "confirmed"]


def _register_agent_tools() -> None:
    """The agent's RippleTrace tools (AGENT_DOMAIN_ACCESS_SPEC §11.2)."""
    from apps.rippletrace.agents.capabilities import register as register_capabilities
    from apps.rippletrace.agents.tools import register as register_tools

    register_tools()
    register_capabilities()


def _register_syscalls() -> None:
    from apps.rippletrace.syscalls import register_rippletrace_syscall_handlers

    register_rippletrace_syscall_handlers()


def _register_flow_strategy() -> None:
    from AINDY.platform_layer.registry import register_flow_strategy
    from apps.rippletrace.flow_strategy import register
    register(register_flow_strategy)


def _register_flow_results() -> None:
    from AINDY.platform_layer.registry import register_flow_result

    result_keys = {
        "flow_runs_list": "flow_runs_list_result",
        "flow_run_get": "flow_run_get_result",
        "flow_run_history": "flow_run_history_result",
        "flow_run_resume": "flow_run_resume_result",
        "flow_registry_get": "flow_registry_get_result",
        "observability_execution_graph": "observability_rippletrace_result",
        "observability_rippletrace": "observability_rippletrace_result",
    }
    for flow_name, result_key in result_keys.items():
        register_flow_result(flow_name, result_key=result_key)


def _register_required_flow_nodes() -> None:
    from AINDY.platform_layer.registry import register_symbols
    from apps.rippletrace.services.rippletrace_service import (
        build_trace_graph,
        calculate_ripple_span,
        detect_root_event,
        detect_terminal_events,
        generate_trace_insights,
    )

    register_symbols(
        {
            "rippletrace_build_trace_graph": build_trace_graph,
            "rippletrace_calculate_ripple_span": calculate_ripple_span,
            "rippletrace_detect_root_event": detect_root_event,
            "rippletrace_detect_terminal_events": detect_terminal_events,
            "rippletrace_generate_trace_insights": generate_trace_insights,
        }
    )
