"""Resource tracking primitives."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from statistics import mean
from typing import Callable, Any


@dataclass(slots=True)
class ResourceSnapshot:
    """Single training resource snapshot."""

    step: int
    cpu_percent: float
    ram_percent: float
    gpu_power_watts: float | None = None
    gpu_utilization_percent: float | None = None
    energy_joules: float | None = None
    power_is_estimated: bool = False
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict[str, Any]:
        return {
            "step": self.step,
            "cpu_percent": self.cpu_percent,
            "ram_percent": self.ram_percent,
            "gpu_power_watts": self.gpu_power_watts,
            "gpu_utilization_percent": self.gpu_utilization_percent,
            "energy_joules": self.energy_joules,
            "power_is_estimated": self.power_is_estimated,
            "timestamp": self.timestamp.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ResourceSnapshot":
        kwargs = dict(data)
        if "timestamp" in kwargs and isinstance(kwargs["timestamp"], str):
            kwargs["timestamp"] = datetime.fromisoformat(kwargs["timestamp"])
        return cls(**kwargs)


class ResourceTracker:
    """Collects and stores resource snapshots."""

    def __init__(self, metrics_provider: Callable[[], dict[str, float | None]]):
        self._metrics_provider = metrics_provider
        self._snapshots: list[ResourceSnapshot] = []

    @property
    def snapshots(self) -> list[ResourceSnapshot]:
        return list(self._snapshots)

    def record(self, step: int) -> ResourceSnapshot:
        metrics = self._metrics_provider()
        now = datetime.now(timezone.utc)
        
        gpu_power = self._optional_float(metrics.get("gpu_power_watts"))
        power_is_est = bool(metrics.get("power_is_estimated", False))
        
        energy = None
        if gpu_power is not None and self._snapshots:
            last_snap = self._snapshots[-1]
            if last_snap.gpu_power_watts is not None:
                avg_power = (gpu_power + last_snap.gpu_power_watts) / 2.0
                dt = (now - last_snap.timestamp).total_seconds()
                if dt > 0:
                    energy = avg_power * dt

        snapshot = ResourceSnapshot(
            step=step,
            cpu_percent=self._required_float(metrics["cpu_percent"], "cpu_percent"),
            ram_percent=self._required_float(metrics["ram_percent"], "ram_percent"),
            gpu_power_watts=gpu_power,
            gpu_utilization_percent=self._optional_float(
                metrics.get("gpu_utilization_percent")
            ),
            energy_joules=energy,
            power_is_estimated=power_is_est,
            timestamp=now
        )
        self._snapshots.append(snapshot)
        return snapshot

    def rolling_average(self, field_name: str, last_n: int = 5) -> float | None:
        if last_n <= 0:
            raise ValueError("last_n must be greater than zero")

        values = [
            value
            for value in (
                getattr(snapshot, field_name) for snapshot in self._snapshots[-last_n:]
            )
            if value is not None
        ]

        if not values:
            return None

        return float(mean(values))

    @staticmethod
    def _optional_float(value: float | None) -> float | None:
        if value is None:
            return None
        return float(value)

    @staticmethod
    def _required_float(value: float | None, field_name: str) -> float:
        if value is None:
            raise ValueError(f"{field_name} cannot be None")
        return float(value)
