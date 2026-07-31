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
            "snapshots_count": len(self.snapshots),
            "passed": self.passed,
            "has_critical_violations": self.has_critical_violations,
            "has_warnings": self.has_warnings,
            "violations": self.violations,
        }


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

        outputs: list[Any] = []
        policy_results: list[PolicyResult] = []
        violations: list[dict[str, Any]] = []

        for step in range(1, steps + 1):
            snapshot = self._tracker.record(step=step)
            outputs.append(step_fn(step, snapshot))

            if self._policy is not None:
                # Support both new Policy interface and legacy EnergyBudgetPolicy
                if hasattr(self._policy, "check"):
                    result = self._policy.check(snapshot)
                else:
                    # Legacy EnergyBudgetPolicy
                    result = self._policy.check(snapshot) if hasattr(self._policy, "check") else None
                    if result is None:
                        within = self._policy.is_within_budget(snapshot)
                        from .policy import PolicyResult, Severity, Violation
                        if not within:
                            result = PolicyResult(
                                passed=False,
                                violations=[
                                    Violation(
                                        policy_name="energy_budget",
                                        metric_name="gpu_power_watts",
                                        threshold=self._policy.max_power_watts,
                                        actual_value=snapshot.gpu_power_watts or 0,
                                        severity=Severity.CRITICAL,
                                        message=f"GPU power ({snapshot.gpu_power_watts:.1f}W) exceeds budget ({self._policy.max_power_watts:.1f}W)",
                                    )
                                ],
                            )
                        else:
                            result = PolicyResult(passed=True, violations=[])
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
