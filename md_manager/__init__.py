"""MD-MANAGER-AGENT — Master Director & Multi-Agent Orchestration Toolkit."""

from md_manager.checker import (
    DEFAULT_MAX_CYCLES,
    DEFAULT_THRESHOLD,
    AuditScorecard,
    Defect,
    GateVerdict,
    RubricScores,
    evaluate_dual_gate,
)
from md_manager.registry import (
    AgentRegistry,
    RouteDecision,
    default_registry_path,
    load_registry,
    route_task,
)

__version__ = "4.0.0"

__all__ = [
    "__version__",
    "DEFAULT_THRESHOLD",
    "DEFAULT_MAX_CYCLES",
    "AuditScorecard",
    "Defect",
    "GateVerdict",
    "RubricScores",
    "evaluate_dual_gate",
    "AgentRegistry",
    "RouteDecision",
    "default_registry_path",
    "load_registry",
    "route_task",
]
