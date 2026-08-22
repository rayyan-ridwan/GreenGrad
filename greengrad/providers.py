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

    def __init__(self, interval: Optional[float] = None, tdp_watts: Optional[float] = None) -> None:
        self.tdp_watts = tdp_watts
        self._interval = interval
        self._psutil = self._import_psutil()
        if self._interval is None:
            self._psutil.cpu_percent(interval=None)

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
        power = None
        estimated = False
        if self.tdp_watts is not None:
            power = self.tdp_watts * (0.2 + 0.8 * (float(cpu) / 100.0))
            estimated = True
            
        return {
            "cpu_percent": float(cpu),
            "ram_percent": float(mem.percent),
            "gpu_power_watts": power,
            "gpu_utilization_percent": None,
            "power_is_estimated": estimated,
        }


class GPUMetricsProvider:
    """
    Collects GPU metrics using pynvml (NVIDIA Management Library).

    Requires the 'gpu' extra: `pip install greengrad[gpu]`
    Only works on systems with NVIDIA GPUs and NVML installed.
    """

    def __init__(self, device_index: int | list[int] | None = None) -> None:
        self._device_index = device_index
        self._pynvml = self._import_pynvml()
        self._handles = []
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
        try:
            self._pynvml.nvmlInit()
            count = int(self._pynvml.nvmlDeviceGetCount())
            
            indices = []
            if self._device_index is None:
                indices = list(range(count))
            elif isinstance(self._device_index, int):
                indices = [self._device_index]
            else:
                indices = self._device_index
                
            for idx in indices:
                if idx < count:
                    self._handles.append(self._pynvml.nvmlDeviceGetHandleByIndex(idx))
        except Exception:
            self._handles = []

    def __call__(self) -> dict[str, Optional[float]]:
        if not self._handles:
            return {"gpu_power_watts": None, "gpu_utilization_percent": None}

        total_power = 0.0
        total_util = 0.0
        valid_power_count = 0
        valid_util_count = 0

        for handle in self._handles:
            try:
                power_mw = self._pynvml.nvmlDeviceGetPowerUsage(handle)
                total_power += float(power_mw) / 1000.0
                valid_power_count += 1
            except Exception:
                pass
                
            try:
                util = self._pynvml.nvmlDeviceGetUtilizationRates(handle)
                total_util += float(util.gpu)
                valid_util_count += 1
            except Exception:
                pass

        return {
            "gpu_power_watts": total_power if valid_power_count > 0 else None,
            "gpu_utilization_percent": (total_util / valid_util_count) if valid_util_count > 0 else None,
        }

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
        system_interval: Optional[float] = None,
        gpu_device_index: int | list[int] | None = None,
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