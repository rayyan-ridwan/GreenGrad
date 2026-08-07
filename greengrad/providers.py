"""Built-in metric providers for system resource collection."""

from __future__ import annotations

import platform
from typing import Any, Optional, Protocol


class MetricProvider(Protocol):
    """Base protocol for metric providers."""

    def __call__(self) -> dict[str, Optional[float]]:
        raise NotImplementedError


class SystemMetricsProvider:
    """
    Collects CPU and RAM metrics using psutil.

    Requires the 'system' extra: `pip install greengrad[system]`
    """

    def __init__(self, interval: float = 0.1) -> None:
        self._interval = interval
        self._psutil = self._import_psutil()

    @staticmethod
    def _import_psutil() -> Any:
        try:
            import psutil
            return psutil
        except ImportError as e:
            raise ImportError(
                "psutil is required for SystemMetricsProvider. "
                "Install with: pip install greengrad[system]"
            ) from e

    def __call__(self) -> dict[str, Optional[float]]:
        cpu = self._psutil.cpu_percent(interval=self._interval)
        mem = self._psutil.virtual_memory()
        return {
            "cpu_percent": float(cpu),
            "ram_percent": float(mem.percent),
            "gpu_power_watts": None,
            "gpu_utilization_percent": None,
        }


class GPUMetricsProvider:
    """
    Collects GPU metrics using pynvml (NVIDIA Management Library).

    Requires the 'gpu' extra: `pip install greengrad[gpu]`
    Only works on systems with NVIDIA GPUs and NVML installed.
    """

    def __init__(self, device_index: int = 0) -> None:
        self._device_index = device_index
        self._pynvml = self._import_pynvml()
        self._handle = None
        self._init_nvml()

    @staticmethod
    def _import_pynvml() -> Any:
        try:
            import pynvml
            return pynvml
        except ImportError as e:
            raise ImportError(
                "pynvml is required for GPUMetricsProvider. "
                "Install with: pip install greengrad[gpu]"
            ) from e

    def _init_nvml(self) -> None:
        self._pynvml.nvmlInit()
        self._handle = self._pynvml.nvmlDeviceGetHandleByIndex(self._device_index)

    def __call__(self) -> dict[str, Optional[float]]:
        if self._handle is None:
            return {"gpu_power_watts": None, "gpu_utilization_percent": None}

        try:
            power_mw = self._pynvml.nvmlDeviceGetPowerUsage(self._handle)
            util = self._pynvml.nvmlDeviceGetUtilizationRates(self._handle)
            return {
                "gpu_power_watts": float(power_mw) / 1000.0,
                "gpu_utilization_percent": float(util.gpu),
            }
        except self._pynvml.NVMLError:
            return {"gpu_power_watts": None, "gpu_utilization_percent": None}

    def shutdown(self) -> None:
        try:
            self._pynvml.nvmlShutdown()
        except Exception:
            pass


class CombinedMetricsProvider:
    """
    Combines system and GPU metrics into a single provider.

    Usage:
        provider = CombinedMetricsProvider()
        tracker = ResourceTracker(metrics_provider=provider)
    """

    def __init__(
        self,
        system_interval: float = 0.1,
        gpu_device_index: int = 0,
        enable_gpu: bool = True,
    ) -> None:
        self._system = SystemMetricsProvider(interval=system_interval)
        self._gpu: Optional[GPUMetricsProvider] = None
        if enable_gpu:
            try:
                self._gpu = GPUMetricsProvider(device_index=gpu_device_index)
            except Exception:
                # GPU not available, continue with system metrics only
                self._gpu = None

    def __call__(self) -> dict[str, Optional[float]]:
        metrics = self._system()
        if self._gpu:
            gpu_metrics = self._gpu()
            metrics.update(gpu_metrics)
        return metrics

    def shutdown(self) -> None:
        if self._gpu:
            self._gpu.shutdown()


def create_default_provider() -> MetricProvider:
    """
    Create the best available metric provider for the current platform.

    Prefers CombinedMetricsProvider (system + GPU), falls back to SystemMetricsProvider,
    then to a minimal stub provider that returns zeros.
    """
    # Try combined (system + GPU)
    try:
        return CombinedMetricsProvider()
    except Exception:
        pass

    # Try system only
    try:
        return SystemMetricsProvider()
    except Exception:
        pass

    # Fallback: stub provider
    return _StubProvider()


class _StubProvider:
    """Fallback provider that returns zeros when no metrics libraries are available."""

    def __call__(self) -> dict[str, Optional[float]]:
        return {
            "cpu_percent": 0.0,
            "ram_percent": 0.0,
            "gpu_power_watts": None,
            "gpu_utilization_percent": None,
        }


def is_gpu_available() -> bool:
    """Check if NVIDIA GPU monitoring is available."""
    try:
        import pynvml
        pynvml.nvmlInit()
        count = int(pynvml.nvmlDeviceGetCount())
        pynvml.nvmlShutdown()
        return count > 0
    except Exception:
        return False


def get_gpu_count() -> int:
    """Get number of NVIDIA GPUs available."""
    try:
        import pynvml
        pynvml.nvmlInit()
        count = int(pynvml.nvmlDeviceGetCount())
        pynvml.nvmlShutdown()
        return count
    except Exception:
        return 0