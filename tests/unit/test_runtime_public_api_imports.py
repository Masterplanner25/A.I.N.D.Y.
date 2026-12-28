"""The app imports only runtime modules the runtime lists (API-CONTRACT-UNENFORCED-1).

The two lists below are copied from aindy-runtime's `docs/runtime/PUBLIC_API_CONTRACT.md`
("Public Runtime API Modules" and "Transitional App Imports To Remove Or Replace"), as of
runtime 2.48.0. That doc is the source and the runtime keeps it current; it is not shipped
in the package, so CI reads this copy.

A failure here means one of:
- a new import of an internal runtime module: use a public module instead;
- the runtime moved a module between its lists: copy the change from the doc in the
  adoption PR for that release.

A listed package does not cover its submodules (the doc's rule): `AINDY.utils` and
`AINDY.utils.sanitize_text` are separate entries.
"""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

import pytest

pytestmark = pytest.mark.app_profile

REPO_ROOT = Path(__file__).resolve().parents[2]
SCANNED = ("apps", "scripts", "alembic")

PUBLIC = {
    "AINDY.agents.runtime_api",
    "AINDY.agents.tool_registry",
    "AINDY.agents.tool_syscalls",
    "AINDY.config",
    "AINDY.db",
    "AINDY.db.database",
    "AINDY.db.model_registry",
    "AINDY.db.models",
    "AINDY.db.mongo_setup",
    "AINDY.kernel.circuit_breaker",
    "AINDY.kernel.errors",
    "AINDY.kernel.syscall_dispatcher",
    "AINDY.kernel.syscall_registry",
    "AINDY.platform_layer.app_runtime",
    "AINDY.platform_layer.async_job_service",
    "AINDY.platform_layer.bootstrap_contract",
    "AINDY.platform_layer.bootstrap_graph",
    "AINDY.platform_layer.connector_service",
    "AINDY.platform_layer.deepseek_client",
    "AINDY.platform_layer.deployment_contract",
    "AINDY.platform_layer.domain_health",
    "AINDY.platform_layer.email_channel",
    "AINDY.platform_layer.event_service",
    "AINDY.platform_layer.event_trace_service",
    "AINDY.platform_layer.external_call_service",
    "AINDY.platform_layer.llm_client",
    "AINDY.platform_layer.memory_runtime",
    "AINDY.platform_layer.metrics",
    "AINDY.platform_layer.openai_client",
    "AINDY.platform_layer.provider_keys",
    "AINDY.platform_layer.rate_limiter",
    "AINDY.platform_layer.registry",
    "AINDY.platform_layer.response_adapters",
    "AINDY.platform_layer.scheduler_service",
    "AINDY.platform_layer.system_state_service",
    "AINDY.platform_layer.trace_context",
    "AINDY.platform_layer.user_ids",
    "AINDY.platform_layer.watcher_contract",
    "AINDY.runtime.flow_engine",
    "AINDY.runtime.flow_helpers",
    "AINDY.runtime.memory",
    "AINDY.services.auth_service",
    "AINDY.utils",
    "AINDY.utils.uuid_utils",
}

TRANSITIONAL = {
    "AINDY.agents.agent_coordinator",
    "AINDY.agents.agent_runtime",
    "AINDY.agents.agent_tools",
    "AINDY.agents.autonomous_controller",
    "AINDY.agents.capability_service",
    "AINDY.agents.step_references",
    "AINDY.agents.stuck_run_service",
    "AINDY.core.agent_continuation",
    "AINDY.core.execution_dispatcher",
    "AINDY.core.execution_gate",
    "AINDY.core.execution_helper",
    "AINDY.core.execution_signal_helper",
    "AINDY.core.execution_unit_service",
    "AINDY.core.next_action",
    "AINDY.core.observability_events",
    "AINDY.core.resume_watchdog",
    "AINDY.core.system_event_service",
    "AINDY.core.system_event_types",
    "AINDY.db.base",
    "AINDY.db.dao.memory_node_dao",
    "AINDY.db.dao.memory_trace_dao",
    "AINDY.db.models.agent_event",
    "AINDY.db.models.agent_run",
    "AINDY.db.models.background_task_lease",
    "AINDY.db.models.flow_run",
    "AINDY.db.models.job_log",
    "AINDY.db.models.system_event",
    "AINDY.db.models.system_health_log",
    "AINDY.db.models.user",
    "AINDY.db.models.user_identity",
    "AINDY.db.models.waiting_flow_run",
    "AINDY.kernel",
    "AINDY.kernel.event_bus",
    "AINDY.kernel.scheduler_engine",
    "AINDY.main",
    "AINDY.memory",
    "AINDY.memory.bridge",
    "AINDY.memory.embedding_service",
    "AINDY.memory.memory_helpers",
    "AINDY.memory.memory_persistence",
    "AINDY.memory.memory_scoring_service",
    "AINDY.platform_layer",
    "AINDY.platform_layer.mcp_server",
    "AINDY.routes.db_verify_router",
    "AINDY.routes.watcher_router",
    "AINDY.runtime",
    "AINDY.runtime.execution_registry",
    "AINDY.runtime.flow_definitions_engine",
    "AINDY.runtime.flow_definitions_memory",
    "AINDY.runtime.flow_definitions_observability",
    "AINDY.runtime.memory.metrics_store",
    "AINDY.runtime.memory_loop",
    "AINDY.runtime.nodus_execution_service",
    "AINDY.runtime.nodus_workflow_registry",
    "AINDY.startup",
    "AINDY.utils.normalize_encoding",
    "AINDY.utils.sanitize_text",
}

ALLOWED = PUBLIC | TRANSITIONAL


def _is_module(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def _imported_modules(tree: ast.AST):
    """Yield (lineno, module) for every AINDY module a file imports.

    `from AINDY.x import y` counts as `AINDY.x.y` when y is a submodule, else as `AINDY.x`.
    """
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "AINDY" or alias.name.startswith("AINDY."):
                    yield node.lineno, alias.name
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            if not (node.module == "AINDY" or node.module.startswith("AINDY.")):
                continue
            for alias in node.names:
                candidate = f"{node.module}.{alias.name}"
                yield node.lineno, candidate if _is_module(candidate) else node.module


def _violations() -> list[str]:
    found = []
    for top in SCANNED:
        for path in sorted((REPO_ROOT / top).rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for lineno, module in _imported_modules(tree):
                if module not in ALLOWED:
                    found.append(f"{path.relative_to(REPO_ROOT).as_posix()}:{lineno} imports {module}")
    return found


def test_app_imports_only_listed_runtime_modules():
    violations = _violations()
    assert not violations, (
        "Runtime modules on neither list in PUBLIC_API_CONTRACT.md (API-CONTRACT-UNENFORCED-1):\n"
        + "\n".join(violations)
    )


def test_lists_do_not_overlap():
    assert not PUBLIC & TRANSITIONAL
