# Changelog

All notable changes to GreenGrad will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2025-01-XX

### Added
- **ResourceSnapshot** - Typed dataclass for single training step metrics (CPU, RAM, GPU power, GPU utilization)
- **ResourceTracker** - Collects and stores snapshots with rolling averages
- **Built-in metric providers**:
  - `SystemMetricsProvider` - CPU/RAM via psutil (optional `system` extra)
  - `GPUMetricsProvider` - NVIDIA GPU power/utilization via pynvml (optional `gpu` extra)
  - `CombinedMetricsProvider` - Combines system + GPU with graceful fallback
  - `create_default_provider()` - Auto-detects best available provider
- **Policy system**:
  - `ThresholdPolicy` - Single metric threshold with configurable severity
  - `CompositePolicy` - AND/OR composition of multiple policies
  - `EnergyBudgetPolicy` - Legacy GPU power budget (backward compatible)
  - `PolicyResult` / `Violation` - Structured check results with severity levels (INFO, WARNING, CRITICAL)
- **Markdown reporting** - `generate_markdown_report()` with:
  - Summary statistics (averages, peaks)
  - Policy violation breakdown by severity
  - Actionable recommendations (high CPU, low GPU util, high power, etc.)
- **SustainableTrainer** - Training loop orchestration:
  - Configurable steps and step function
  - Policy checking per step
  - Violation callbacks
  - Returns structured `TrainingResult` with pass/fail, violations, snapshots
- **Full test suite** - 41 tests covering all modules with mocked providers
- **Packaging** - Modern `pyproject.toml` with optional dependencies (`system`, `gpu`, `all`, `dev`)
- **Developer tooling** - Ruff, Black, MyPy, pytest configs

### Changed
- N/A (initial release)

### Deprecated
- N/A

### Removed
- N/A

### Fixed
- N/A

### Security
- N/A