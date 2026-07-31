# 🌱 GreenGrad

[![PyPI version](https://img.shields.io/pypi/v/greengrad.svg)](https://pypi.org/project/greengrad/)
[![Python Versions](https://img.shields.io/pypi/pyversions/greengrad.svg)](https://pypi.org/project/greengrad/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests](https://img.shields.io/badge/tests-40+-brightgreen.svg)]()

**An energy-aware training helper for machine learning projects.**

GreenGrad helps you monitor training resource usage, apply sustainability policies, and generate simple reports so teams can reduce energy waste while iterating.

## Why GreenGrad?

Modern model training is highly resource-intensive. GreenGrad provides a lightweight, zero-dependency foundation to track metrics, enforce budgets, and report on sustainability without slowing down your training loop.

## Key Features

* **Resource Tracking**: `ResourceTracker` collects typed `ResourceSnapshot` objects per step with rolling averages.
* **Built-in Providers**: Includes `SystemMetricsProvider` (psutil), `GPUMetricsProvider` (pynvml), `CombinedMetricsProvider`, and `create_default_provider()` for auto-detection.
* **Policy System**: `ThresholdPolicy` for single metrics, `CompositePolicy` for AND/OR composition, severity levels (INFO/WARNING/CRITICAL), and structured `Violation` objects.
* **Reporting**: `generate_markdown_report()` creates readable summaries, violation breakdowns, and smart recommendations.
* **Trainer**: `SustainableTrainer` runs loops, checks policies each step, supports violation callbacks, and returns structured `TrainingResult` objects.
* **CLI**: Run quick experiments directly from the terminal (e.g., `greengrad run --steps 10 --max-power 250`).
* **Zero Required Dependencies**: The core uses only the standard library. `psutil` and `pynvml` are optional extras.

## Installation

```bash
# Core only (stdlib, mock providers)
pip install greengrad

# With CPU/RAM monitoring
pip install greengrad[system]

# With NVIDIA GPU monitoring
pip install greengrad[gpu]

# Everything
pip install greengrad[all]

# Development
pip install -e ".[dev,all]"
```

*Requires Python 3.10+.*

## Quick Start

```python
from greengrad import (
    ResourceTracker,
    EnergyBudgetPolicy,
    SustainableTrainer,
    generate_markdown_report,
    create_default_provider,
)

# Use auto-detected provider (psutil + pynvml if available)
provider = create_default_provider()

tracker = ResourceTracker(metrics_provider=provider)
policy = EnergyBudgetPolicy(max_power_watts=250.0)
trainer = SustainableTrainer(tracker=tracker, policy=policy)

def train_step(step, snapshot):
    # Your actual training logic here
    return {"step": step, "loss": 1.0}

result = trainer.run(steps=5, step_fn=train_step)

print(f"Passed: {result.passed}")
print(f"Violations: {len(result.violations)}")

# Generate a markdown report
report = generate_markdown_report(tracker.snapshots, result.policy_results)
print(report)
```

## Using Built-in Providers

```python
from greengrad import SystemMetricsProvider, GPUMetricsProvider, CombinedMetricsProvider

# CPU + RAM only
provider = SystemMetricsProvider(interval=0.1)

# GPU only (NVIDIA)
provider = GPUMetricsProvider(device_index=0)

# Both, with graceful fallback
provider = CombinedMetricsProvider(enable_gpu=True)
```

## Advanced Policies

```python
from greengrad import (
    ThresholdPolicy,
    CompositePolicy,
    Severity,
    EnergyBudgetPolicy,
)

# Individual thresholds
cpu_policy = ThresholdPolicy(
    name="cpu",
    metric="cpu_percent",
    max_value=90.0,
    severity=Severity.WARNING,
)

ram_policy = ThresholdPolicy(
    name="ram",
    metric="ram_percent",
    max_value=85.0,
    severity=Severity.CRITICAL,
)

# Combine with AND logic (all must pass)
policy = CompositePolicy(
    name="resource_budget",
    policies=[cpu_policy, ram_policy, EnergyBudgetPolicy(max_power_watts=300)],
    require_all=True,
)
```

## CLI Usage

```bash
# Run 10 steps with 250W power budget, output markdown report
greengrad run --steps 10 --max-power 250 --output markdown

# Save report to file
greengrad run --steps 20 --report-file report.md

# Generate report from saved JSON
greengrad report run_data.json --output markdown
```

## Repository Structure

```text
GreenGrad/
├── greengrad/
│   ├── __init__.py       # Public API
│   ├── cli.py            # Command-line interface
│   ├── policy.py         # Policy system
│   ├── providers.py      # Metric providers
│   ├── report.py         # Markdown reports
│   ├── tracker.py        # ResourceTracker, ResourceSnapshot
│   └── trainer.py        # SustainableTrainer, TrainingResult
├── tests/
│   └── test_*.py         # 40+ unit tests (mocked providers)
├── examples/
│   └── basic_example.py  # Runnable example
├── .github/workflows/    # CI (pytest, ruff, black, mypy, build)
├── CONTRIBUTING.md       # Contributor guide
├── CHANGELOG.md          # Version history
├── LICENSE               # MIT
├── pyproject.toml        # Packaging & tool config
└── README.md
```

## Running Tests

```bash
# All tests
python -m pytest tests/ -v

# Or with unittest
python -m unittest discover -s tests -p "test*.py"
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on:
* Development setup
* Code style (ruff, black, mypy)
* Adding providers or policies
* Testing practices

## Roadmap

- [x] Core tracking, policy, reporting, trainer
- [x] Built-in providers (psutil, pynvml)
- [x] CLI with run/report commands
- [x] Full test suite + CI
- [ ] PyTorch/TensorFlow integration helpers
- [ ] Experiment comparison & visualization
- [ ] Config-driven runs (YAML/JSON)
- [ ] Prometheus/Grafana exporters

## License

MIT. See [LICENSE](LICENSE) for details.
