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


class BasePolicy(ABC):
    """Base class for threshold-based policies."""

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def check(self, snapshot: ResourceSnapshot) -> PolicyResult:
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

        for policy in self.policies:
            result = policy.check(snapshot)
            all_violations.extend(result.violations)
            if not result.passed:
                all_passed = False

        if self.require_all:
            # AND: all must pass
            passed = all_passed
        else:
            # OR: at least one must pass
            passed = any(p.check(snapshot).passed for p in self.policies)

        return PolicyResult(passed=passed, violations=all_violations)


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
