"""Sustainability policy checks."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Protocol

from .tracker import ResourceSnapshot


class Policy(Protocol):
    """Protocol for sustainability policies."""

    def check(self, snapshot: ResourceSnapshot) -> PolicyResult:
        ...


class Severity(Enum):
    """Violation severity levels."""

    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass(slots=True)
class Violation:
    """Represents a policy violation."""

    policy_name: str
    metric_name: str
    threshold: float
    actual_value: float
    severity: Severity
    message: str

    def to_dict(self) -> dict:
        return {
            "policy_name": self.policy_name,
            "metric_name": self.metric_name,
            "threshold": self.threshold,
            "actual_value": self.actual_value,
            "severity": self.severity.value,
            "message": self.message,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Violation":
        try:
            sev = Severity(data["severity"])
        except ValueError:
            sev = Severity.CRITICAL
        return cls(
            policy_name=data["policy_name"],
            metric_name=data["metric_name"],
            threshold=data["threshold"],
            actual_value=data["actual_value"],
            severity=sev,
            message=data["message"],
        )


@dataclass(slots=True)
class PolicyResult:
    """Result of a policy check."""

    passed: bool
    violations: list[Violation]

    @property
    def has_critical(self) -> bool:
        return any(v.severity == Severity.CRITICAL for v in self.violations)

    @property
    def has_warnings(self) -> bool:
        return any(v.severity == Severity.WARNING for v in self.violations)

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "violations": [v.to_dict() for v in self.violations],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PolicyResult":
        return cls(
            passed=data["passed"],
            violations=[Violation.from_dict(v) for v in data.get("violations", [])]
        )


class BasePolicy(ABC):
    """Base class for threshold-based policies."""

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def check(self, snapshot: ResourceSnapshot) -> PolicyResult:
        pass

    def reset(self) -> None:
        pass


@dataclass(slots=True)
class ThresholdPolicy(BasePolicy):
    """
    Policy that checks a single metric against a threshold.

    Example:
        policy = ThresholdPolicy(
            name="gpu_power",
            metric="gpu_power_watts",
            max_value=250.0,
            severity=Severity.CRITICAL,
        )
    """

    name: str
    metric: str  # Attribute name on ResourceSnapshot
    max_value: float
    severity: Severity = Severity.CRITICAL

    def check(self, snapshot: ResourceSnapshot) -> PolicyResult:
        value = getattr(snapshot, self.metric, None)
        if value is None:
            return PolicyResult(passed=True, violations=[])

        if value > self.max_value:
            violation = Violation(
                policy_name=self.name,
                metric_name=self.metric,
                threshold=self.max_value,
                actual_value=value,
                severity=self.severity,
                message=f"{self.metric} ({value:.1f}) exceeds threshold ({self.max_value:.1f})",
            )
            return PolicyResult(passed=False, violations=[violation])

        return PolicyResult(passed=True, violations=[])


@dataclass(slots=True)
class CompositePolicy(BasePolicy):
    """
    Combines multiple policies with AND/OR logic.

    Example:
        policy = CompositePolicy(
            name="combined",
            policies=[power_policy, ram_policy],
            require_all=True,  # AND logic; False = OR logic
        )
    """

    name: str
    policies: list[BasePolicy]
    require_all: bool = True  # True = all must pass (AND), False = any must pass (OR)

    def check(self, snapshot: ResourceSnapshot) -> PolicyResult:
        all_violations: list[Violation] = []
        all_passed = True
        
        results = [policy.check(snapshot) for policy in self.policies]

        if self.require_all:
            # AND: all must pass
            for result in results:
                all_violations.extend(result.violations)
                if not result.passed:
                    all_passed = False
            passed = all_passed
        else:
            # OR: at least one must pass
            passed = any(r.passed for r in results)
            if not passed:
                # Only include violations if it failed overall
                for result in results:
                    all_violations.extend(result.violations)

        return PolicyResult(passed=passed, violations=all_violations)

    def reset(self) -> None:
        for policy in self.policies:
            if hasattr(policy, "reset"):
                policy.reset()


@dataclass(slots=True)
class EnergyBudgetPolicy:
    """Simple power-budget policy (legacy compatibility)."""

    max_power_watts: float

    def is_within_budget(self, snapshot: ResourceSnapshot) -> bool:
        if snapshot.gpu_power_watts is None:
            return True
        return snapshot.gpu_power_watts <= self.max_power_watts

    def check(self, snapshot: ResourceSnapshot) -> PolicyResult:
        """New interface for unified policy checking."""
        return ThresholdPolicy(
            name="energy_budget",
            metric="gpu_power_watts",
            max_value=self.max_power_watts,
            severity=Severity.CRITICAL,
        ).check(snapshot)


@dataclass(slots=False)
class RollingAveragePolicy(BasePolicy):
    name: str
    metric: str
    max_value: float
    window_size: int = 5
    severity: Severity = Severity.CRITICAL
    
    def __post_init__(self):
        self._history = []

    def check(self, snapshot: ResourceSnapshot) -> PolicyResult:
        val = getattr(snapshot, self.metric, None)
        if val is not None:
            self._history.append(val)
            if len(self._history) > self.window_size:
                self._history.pop(0)
                
        if len(self._history) < self.window_size or not self._history:
            return PolicyResult(passed=True, violations=[])
            
        avg = sum(self._history) / len(self._history)
        if avg > self.max_value:
            violation = Violation(
                policy_name=self.name,
                metric_name=self.metric,
                threshold=self.max_value,
                actual_value=avg,
                severity=self.severity,
                message=f"Rolling avg for {self.metric} ({avg:.1f}) exceeds {self.max_value:.1f}",
            )
            return PolicyResult(passed=False, violations=[violation])
        return PolicyResult(passed=True, violations=[])

    def reset(self) -> None:
        self._history.clear()
