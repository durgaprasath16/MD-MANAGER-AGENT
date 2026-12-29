"""Command-line interface for MD-MANAGER-AGENT."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from md_manager import __version__
from md_manager.checker import (
    DEFAULT_MAX_CYCLES,
    DEFAULT_THRESHOLD,
    Defect,
    GateVerdict,
    RubricScores,
    evaluate_dual_gate,
)
from md_manager.registry import default_registry_path, load_registry, route_task


def _parse_kv_scores(items: list[str]) -> dict[str, float]:
    parsed: dict[str, float] = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"Expected 'Dimension=Score' format, got {item!r}.")
        key, raw_val = item.split("=", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"Empty dimension name in {item!r}.")
        parsed[key] = float(raw_val.strip())
    return parsed


def _parse_defects(items: list[str] | None) -> list[Defect]:
    if not items:
        return []
    defects: list[Defect] = []
    for raw in items:
        parts = [p.strip() for p in raw.split("|")]
        if len(parts) != 5:
            raise ValueError(
                "Expected --defect in 'Owner|Severity|Location|RootCause|Fix' format "
                f"(5 pipe-separated fields), got {raw!r}."
            )
        owner, severity, location, root_cause, required_fix = parts
        defects.append(
            Defect(
                owner=owner,
                severity=severity,
                location=location,
                root_cause=root_cause,
                required_fix=required_fix,
            )
        )
    return defects


def _cmd_list_agents(args: argparse.Namespace) -> int:
    reg = load_registry(Path(args.registry) if args.registry else None)
    if args.json:
        payload = {
            "version": reg.version,
            "lead": reg.lead,
            "quality_gate_threshold": reg.quality_gate_threshold,
            "counts": reg.count_summary(),
            "inside_agents": [
                {"name": a["name"], "role": a["role"], "daily_awareness": a.get("daily_awareness", False)}
                for a in reg.inside_agents
            ],
            "builtin_agents": [{"name": a["name"], "role": a["role"]} for a in reg.builtin_agents],
            "plugin_agents": [
                {"name": a["name"], "role": a["role"], "skills": a.get("skills", [])}
                for a in reg.plugin_agents
            ],
        }
        print(json.dumps(payload, indent=2))
        return 0

    counts = reg.count_summary()
    print(
        f"MD-MANAGER-AGENT v{reg.version} — Lead: {reg.lead} | "
        f"Gate: >= {reg.quality_gate_threshold}/10 | Total Agents: {counts['total']} "
        f"({counts['inside']} Inside + {counts['builtin']} Built-in + {counts['plugins']} Plugins)"
    )
    print("\n[3 Daily-Updated Signature Inside Agents]")
    for agent in reg.inside_agents:
        print(f"  - {agent['name']}: {agent['role']}")
    print("\n[3 Core Platform Primitives]")
    for agent in reg.builtin_agents:
        print(f"  - {agent['name']}: {agent['role']}")
    print(f"\n[{counts['plugins']} Connected Specialist Plugin Agents]")
    for agent in reg.plugin_agents:
        skills_str = ", ".join(agent.get("skills", [])) or "custom"
        print(f"  - {agent['name']}: {agent['role']} (skills: {skills_str})")
    return 0


def _cmd_route(args: argparse.Namespace) -> int:
    reg = load_registry(Path(args.registry) if args.registry else None)
    decision = route_task(args.task, registry=reg)
    if args.json:
        print(json.dumps(decision.to_dict(), indent=2))
        return 0

    print(f"Task: {decision.task}")
    print(f"Pipeline: {decision.pipeline}")
    print(f"Daily Live Awareness Required: {'YES' if decision.requires_daily_awareness else 'Optional'}")
    print(f"Selected Skills: {', '.join(decision.selected_skills)}")
    print(f"Inside Agents: {', '.join(decision.inside_agents)}")
    print(f"Plugin Agents: {', '.join(decision.plugin_agents) or 'None'}")
    if decision.builtin_agents:
        print(f"Built-in Primitives: {', '.join(decision.builtin_agents)}")
    print(f"Compulsory Gate: {decision.mandatory_checker} (>= {decision.quality_gate_threshold:.1f}/10)")
    print("Rationale:")
    for line in decision.rationale:
        print(f"  - {line}")
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    reg_path = Path(args.registry) if args.registry else default_registry_path()
    reg = load_registry(reg_path)
    errors = reg.validate()
    if errors:
        print(f"INVALID registry ({reg_path}):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    counts = reg.count_summary()
    print(
        f"VALID registry ({reg_path}): v{reg.version}, "
        f"{counts['inside']} inside + {counts['builtin']} built-in + {counts['plugins']} plugins "
        f"= {counts['total']} agents, compulsory gate >= {reg.quality_gate_threshold:.1f}/10."
    )
    return 0


def _cmd_evaluate(args: argparse.Namespace) -> int:
    md_dims = _parse_kv_scores(args.md_score)
    sub_dims = _parse_kv_scores(args.subagent_score)
    defects = _parse_defects(args.defect)
    card = evaluate_dual_gate(
        process_name=args.process,
        subagent_name=args.subagent,
        cycle=args.cycle,
        evidence_verified=args.evidence,
        md_scores=RubricScores(dimensions=md_dims),
        subagent_scores=RubricScores(dimensions=sub_dims),
        defects=defects,
        threshold=args.threshold,
        max_cycles=args.max_cycles,
        external_blocker=args.blocked,
    )
    if args.json:
        print(json.dumps(card.to_dict(), indent=2))
    else:
        print(card.to_markdown())

    if card.verdict == GateVerdict.PASS:
        return 0
    if card.verdict == GateVerdict.REDO_REQUIRED:
        return 1
    return 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="md-manager",
        description="MD-MANAGER-AGENT CLI — Registry, Skill Router & Compulsory >= 9.8/10 Dual Gate",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--registry", help="Optional path to custom agent_plugins.json")

    subparsers = parser.add_subparsers(dest="command", required=True)

    p_list = subparsers.add_parser("list-agents", help="List MD's inside, built-in, and plugin agents")
    p_list.add_argument(
        "--registry",
        default=argparse.SUPPRESS,
        help="Optional path to custom agent_plugins.json",
    )
    p_list.add_argument("--json", action="store_true", help="Emit JSON output")
    p_list.set_defaults(func=_cmd_list_agents)

    p_route = subparsers.add_parser("route", help="Route a task to optimal skills & MD subagents")
    p_route.add_argument("task", help="Task or project description")
    p_route.add_argument(
        "--registry",
        default=argparse.SUPPRESS,
        help="Optional path to custom agent_plugins.json",
    )
    p_route.add_argument("--json", action="store_true", help="Emit JSON output")
    p_route.set_defaults(func=_cmd_route)

    p_val = subparsers.add_parser("validate", help="Validate the agent plugin registry schema & rules")
    p_val.add_argument(
        "--registry",
        default=argparse.SUPPRESS,
        help="Optional path to custom agent_plugins.json",
    )
    p_val.set_defaults(func=_cmd_validate)

    p_eval = subparsers.add_parser("evaluate", help="Run Compulsory >= 9.8/10 Dual Scorecard evaluation")
    p_eval.add_argument("--process", required=True, help="Process name being audited")
    p_eval.add_argument("--subagent", required=True, help="Audited subagent name")
    p_eval.add_argument("--cycle", type=int, default=1, help="Audit cycle number (>= 1)")
    p_eval.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD, help="Minimum pass score")
    p_eval.add_argument("--max-cycles", type=int, default=DEFAULT_MAX_CYCLES, help="Circuit breaker limit")
    p_eval.add_argument("--evidence", action="append", required=True, help="Concrete verification evidence")
    p_eval.add_argument(
        "--md-score",
        action="append",
        required=True,
        help="MD dimension score as 'Name=Score' (repeatable)",
    )
    p_eval.add_argument(
        "--subagent-score",
        action="append",
        required=True,
        help="Subagent dimension score as 'Name=Score' (repeatable)",
    )
    p_eval.add_argument(
        "--defect",
        action="append",
        help="Optional defect as 'Owner|Severity|Location|RootCause|Fix' (repeatable)",
    )
    p_eval.add_argument("--blocked", action="store_true", help="Mark external hard blocker")
    p_eval.add_argument("--json", action="store_true", help="Emit JSON output")
    p_eval.set_defaults(func=_cmd_evaluate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ValueError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
