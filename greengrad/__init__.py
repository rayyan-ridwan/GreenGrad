"""GreenGrad core package."""

from typing import Callable

from .policy import (
    BasePolicy,
    CompositePolicy,
    EnergyBudgetPolicy,
    PolicyResult,
    Severity,
    ThresholdPolicy,
    RollingAveragePolicy,
    Violation,
)
from .providers import (
    CombinedMetricsProvider,
    GPUMetricsProvider,
    SystemMetricsProvider,
    create_default_provider,
    get_gpu_count,
    is_gpu_available,
)
from .report import generate_markdown_report
from .tracker import ResourceSnapshot, ResourceTracker
from .trainer import SustainableTrainer, TrainingResult

__version__ = "0.1.0"

__all__ = [
    "BasePolicy",
    "CombinedMetricsProvider",
    "CompositePolicy",
    "EnergyBudgetPolicy",
    "GPUMetricsProvider",
    "PolicyResult",
    "Severity",
    "SystemMetricsProvider",
    "ThresholdPolicy",
    "RollingAveragePolicy",
    "TrainingResult",
    "Violation",
    "create_default_provider",
    "generate_markdown_report",
    "get_gpu_count",
    "is_gpu_available",
    "ResourceSnapshot",
    "ResourceTracker",
    "SustainableTrainer",
    "__version__",
]

# Optional: expose CLI main for programmatic use
cli_main: Callable[[], int] | None
try:
    from .cli import main as cli_main
except ImportError:
    cli_main = None
