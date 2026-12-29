"""Compulsory >= 9.8/10 Dual-Rating Quality Gate engine for `master-checker-98`."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

DEFAULT_THRESHOLD: float = 9.8
DEFAULT_MAX_CYCLES: int = 5


class GateVerdict(str, Enum):
    PASS = "PASS"
    REDO_REQUIRED = "REDO_REQUIRED"
    BLOCKED_BELOW_9_8 = "BLOCKED_BELOW_9.8"


@dataclass(frozen=True)
class Defect:
    """Actionable defect emitted by `master-checker-98` during an audit."""

    owner: str
    severity: str
    location: str
    root_cause: str
    required_fix: str

    def __post_init__(self) -> None:
        valid_severities = {"Critical", "Major", "Minor"}
        if self.severity not in valid_severities:
            raise ValueError(
                f"Invalid defect severity {self.severity!r}. Must be one of {sorted(valid_severities)}."
            )
        for field_name in ("owner", "location", "root_cause", "required_fix"):
            if not getattr(self, field_name).strip():
                raise ValueError(f"Defect.{field_name} must be non-empty.")

    def to_dict(self) -> dict[str, str]:
        return {
            "owner": self.owner,
            "severity": self.severity,
            "location": self.location,
            "root_cause": self.root_cause,
            "required_fix": self.required_fix,
        }


@dataclass(frozen=True)
class RubricScores:
    """Named rubric sub-scores (each validated strictly in [0.0, 10.0])."""

    dimensions: dict[str, float]
    weights: dict[str, float] | None = None

    def __post_init__(self) -> None:
        if not self.dimensions:
            raise ValueError("RubricScores.dimensions must contain at least one dimension.")
        for key, value in self.dimensions.items():
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValueError(f"Score for {key!r} must be numeric, got {value!r}.")
            if math.isnan(value) or math.isinf(value) or not (0.0 <= float(value) <= 10.0):
                raise ValueError(f"Score for {key!r} must be between 0.0 and 10.0, got {value!r}.")
        if self.weights is not None:
            if set(self.weights.keys()) != set(self.dimensions.keys()):
                raise ValueError("RubricScores.weights keys must exactly match dimensions keys.")
            for w_key, w_val in self.weights.items():
                if not isinstance(w_val, (int, float)) or isinstance(w_val, bool):
                    raise ValueError(f"Weight for {w_key!r} must be numeric, got {w_val!r}.")
                if math.isnan(w_val) or math.isinf(w_val) or float(w_val) < 0.0:
                    raise ValueError(
                        f"Weight for {w_key!r} must be finite and non-negative, got {w_val!r}."
                    )
            total_weight = sum(float(w) for w in self.weights.values())
            if math.isnan(total_weight) or math.isinf(total_weight) or total_weight <= 0.0:
                raise ValueError("RubricScores.weights must have a finite positive sum.")

    @property
    def weighted_score(self) -> float:
        if self.weights is None:
            raw = sum(self.dimensions.values()) / len(self.dimensions)
        else:
            total_weight = sum(self.weights.values())
            raw = sum(self.dimensions[k] * self.weights[k] for k in self.dimensions) / total_weight
        return round(raw, 2)


@dataclass(frozen=True)
class AuditScorecard:
    """Dual Scorecard rating BOTH MD and the audited Subagent out of 10.0."""

    process_name: str
    subagent_name: str
    cycle: int
    evidence_verified: tuple[str, ...]
    md_scores: RubricScores
    subagent_scores: RubricScores
    verdict: GateVerdict
    threshold: float = DEFAULT_THRESHOLD
    max_cycles: int = DEFAULT_MAX_CYCLES
    defects: tuple[Defect, ...] = field(default_factory=tuple)

    @property
    def md_overall(self) -> float:
        return self.md_scores.weighted_score

    @property
    def subagent_overall(self) -> float:
        return self.subagent_scores.weighted_score

    @property
    def passed(self) -> bool:
        return self.verdict == GateVerdict.PASS

    def to_markdown(self) -> str:
        lines = [
            f"### Master Checker Compulsory Audit — {self.process_name} (Cycle #{self.cycle})",
            "",
            "- **Evidence Verified:**",
            *[f"  - {item}" for item in self.evidence_verified],
            f"- **1. MD (Master Director) Rating — `{self.md_overall:.2f} / 10.0`**",
            *[f"  - {k}: `{v:.1f} / 10.0`" for k, v in self.md_scores.dimensions.items()],
            f"- **2. Subagent Rating (`{self.subagent_name}`) — `{self.subagent_overall:.2f} / 10.0`**",
            *[f"  - {k}: `{v:.1f} / 10.0`" for k, v in self.subagent_scores.dimensions.items()],
            f"- **Compulsory Gate Verdict (Threshold >= {self.threshold:.1f}):** **`{self.verdict.value}`**",
        ]
        if self.defects:
            lines.append("- **Defects & Mandatory Redo Actions:**")
            for idx, defect in enumerate(self.defects, start=1):
                lines.append(
                    f"  {idx}. `[Owner: {defect.owner}] [Severity: {defect.severity}]` "
                    f"{defect.location} — {defect.root_cause} -> **Fix:** {defect.required_fix}"
                )
        return "\n".join(lines)

    def to_dict(self) -> dict[str, Any]:
        return {
            "process_name": self.process_name,
            "subagent_name": self.subagent_name,
            "cycle": self.cycle,
            "threshold": self.threshold,
            "max_cycles": self.max_cycles,
            "evidence_verified": list(self.evidence_verified),
            "md_score": self.md_overall,
            "md_dimensions": dict(self.md_scores.dimensions),
            "subagent_score": self.subagent_overall,
            "subagent_dimensions": dict(self.subagent_scores.dimensions),
            "verdict": self.verdict.value,
            "passed": self.passed,
            "defects": [d.to_dict() for d in self.defects],
        }


def evaluate_dual_gate(
    *,
    process_name: str,
    subagent_name: str,
    cycle: int,
    evidence_verified: list[str] | tuple[str, ...],
    md_scores: RubricScores,
    subagent_scores: RubricScores,
    defects: list[Defect] | tuple[Defect, ...] = (),
    threshold: float = DEFAULT_THRESHOLD,
    max_cycles: int = DEFAULT_MAX_CYCLES,
    external_blocker: bool = False,
) -> AuditScorecard:
    """Evaluate BOTH MD and Subagent against the compulsory >= 9.8/10 quality gate.

    Rules enforced strictly:
    - Non-empty process_name and subagent_name, valid cycle >= 1 and max_cycles >= 1.
    - Objective evidence must be non-empty (anti-inflation rule).
    - Critical defects automatically block PASS regardless of numeric average.
    - Both `md_scores.weighted_score >= threshold` AND `subagent_scores.weighted_score >= threshold`
      are required to emit `PASS`.
    - Reaching `max_cycles` or setting `external_blocker=True` when below threshold emits
      `BLOCKED_BELOW_9.8` rather than looping infinitely or faking a pass.
    """
    if not isinstance(process_name, str) or not process_name.strip():
        raise ValueError("process_name must be a non-empty string.")
    if not isinstance(subagent_name, str) or not subagent_name.strip():
        raise ValueError("subagent_name must be a non-empty string.")
    if isinstance(cycle, bool) or not isinstance(cycle, int) or cycle < 1:
        raise ValueError(f"cycle must be an integer >= 1, got {cycle!r}.")
    if isinstance(max_cycles, bool) or not isinstance(max_cycles, int) or max_cycles < 1:
        raise ValueError(f"max_cycles must be an integer >= 1, got {max_cycles!r}.")
    if not evidence_verified or not all(isinstance(e, str) and e.strip() for e in evidence_verified):
        raise ValueError("evidence_verified must include at least one concrete verification check.")
    if (
        isinstance(threshold, bool)
        or not isinstance(threshold, (int, float))
        or math.isnan(threshold)
        or math.isinf(threshold)
        or not (0.0 < float(threshold) <= 10.0)
    ):
        raise ValueError(f"threshold must be a finite number in (0, 10], got {threshold!r}.")

    defect_tuple = tuple(defects)
    has_critical = any(d.severity == "Critical" for d in defect_tuple)

    meets_scores = (
        md_scores.weighted_score >= threshold
        and subagent_scores.weighted_score >= threshold
        and not has_critical
    )

    if meets_scores:
        verdict = GateVerdict.PASS
    elif external_blocker or cycle >= max_cycles:
        verdict = GateVerdict.BLOCKED_BELOW_9_8
    else:
        verdict = GateVerdict.REDO_REQUIRED

    return AuditScorecard(
        process_name=process_name.strip(),
        subagent_name=subagent_name.strip(),
        cycle=cycle,
        evidence_verified=tuple(e.strip() for e in evidence_verified),
        md_scores=md_scores,
        subagent_scores=subagent_scores,
        verdict=verdict,
        threshold=threshold,
        max_cycles=max_cycles,
        defects=defect_tuple,
    )
