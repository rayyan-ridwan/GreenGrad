"""Trainer orchestration for sustainability-aware runs."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from .policy import BasePolicy, EnergyBudgetPolicy, PolicyResult
from .tracker import ResourceSnapshot, ResourceTracker


@dataclass(slots=True)
class TrainingResult:
    """Structured result of a training run."""

    steps: int
    outputs: list[Any]
    snapshots: list[ResourceSnapshot]
    policy_results: list[PolicyResult]
    violations: list[dict[str, Any]] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(r.passed for r in self.policy_results)

    @property
    def has_critical_violations(self) -> bool:
        return any(r.has_critical for r in self.policy_results)

    @property
    def has_warnings(self) -> bool:
        return any(r.has_warnings for r in self.policy_results)

    def to_dict(self) -> dict[str, Any]:
        return {
            "steps": self.steps,
            "outputs": self.outputs,
            "snapshots": [s.to_dict() for s in self.snapshots],
            "policy_results": [p.to_dict() for p in self.policy_results],
            "violations": self.violations,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TrainingResult":
        from .policy import PolicyResult
        
        # enforce required fields
        if "steps" not in data or "outputs" not in data or "snapshots" not in data:
            raise ValueError("Missing required fields in TrainingResult")
            
        return cls(
            steps=data["steps"],
            outputs=data["outputs"],
            snapshots=[ResourceSnapshot.from_dict(s) for s in data["snapshots"]],
            policy_results=[PolicyResult.from_dict(p) for p in data.get("policy_results", [])],
            violations=data.get("violations", [])
        )


class SustainableTrainer:
    """Runs a training loop with optional policy checks."""

    def __init__(
        self,
        tracker: ResourceTracker,
        policy: BasePolicy | EnergyBudgetPolicy | None = None,
    ):
        self._tracker = tracker
        self._policy = policy

    def run(
        self,
        steps: int,
        step_fn: Callable[[int, ResourceSnapshot], Any],
        on_violation: Callable[[int, ResourceSnapshot, PolicyResult], None] | None = None,
    ) -> TrainingResult:
        if steps <= 0:
            raise ValueError("steps must be greater than zero")

        if self._policy is not None and hasattr(self._policy, "reset"):
            self._policy.reset()

        outputs: list[Any] = []
        policy_results: list[PolicyResult] = []
        violations: list[dict[str, Any]] = []

        for step in range(1, steps + 1):
            snapshot = self._tracker.record(step=step)
            outputs.append(step_fn(step, snapshot))

            if self._policy is not None:
                result = self._policy.check(snapshot)
                policy_results.append(result)

                if not result.passed and on_violation:
                    on_violation(step, snapshot, result)

                # Collect violation details for summary
                for v in result.violations:
                    violations.append({
                        "step": step,
                        "policy": v.policy_name,
                        "metric": v.metric_name,
                        "threshold": v.threshold,
                        "actual": v.actual_value,
                        "severity": v.severity.value,
                        "message": v.message,
                    })

        return TrainingResult(
            steps=steps,
            outputs=outputs,
            snapshots=list(self._tracker.snapshots),
            policy_results=policy_results,
            violations=violations,
        )
