# Contributing to GreenGrad

Thanks for your interest in contributing! GreenGrad is a young project, and every contribution helps make energy-aware ML training more accessible.

## Quick Start

```bash
# Fork and clone
git clone https://github.com/your-username/greengrad
cd greengrad

# Create a virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install in development mode with all extras
pip install -e ".[dev,all]"

# Run tests
python -m pytest tests/ -v
```

## Development Workflow

1. **Open an issue first** for any significant change. This helps avoid duplicate work and lets us discuss the approach.
2. **Keep changes focused** - one logical change per PR.
3. **Add tests** for new functionality. We aim for high coverage on core logic.
4. **Run the test suite** before submitting: `python -m pytest tests/ -v`
5. **Run linting**: `ruff check greengrad tests` and `black --check greengrad tests`

## Code Style

- **Python 3.10+** (uses `dataclass(slots=True)`, union types, etc.)
- **Type hints** required on all public functions and methods
- **Dataclasses** for data containers
- **Docstrings** for public APIs (Google/NumPy style)
- **Line length**: 100 chars (enforced by Black)
- **Imports**: sorted by `ruff` (isort-compatible)

## Project Structure

```
greengrad/
├── __init__.py       # Public API exports
├── tracker.py        # ResourceSnapshot, ResourceTracker
├── providers.py      # SystemMetricsProvider, GPUMetricsProvider, etc.
├── policy.py         # Policy base classes, ThresholdPolicy, CompositePolicy
├── report.py         # Markdown report generation
├── trainer.py        # SustainableTrainer, TrainingResult
├── cli.py            # CLI entry point (coming)
tests/
├── test_*.py         # Unit tests (unittest + pytest)
examples/
├── basic_example.py  # Simple usage example
```

## Testing Guidelines

- Use `unittest` (stdlib) for core logic tests - no extra deps
- Use `pytest` for integration tests or when fixtures help
- Mock external dependencies (psutil, pynvml) in unit tests
- Deterministic tests preferred - avoid real system calls in unit tests
- Test both success and failure paths

## Adding a New Metric Provider

1. Create a class implementing `__call__() -> dict[str, float | None]`
2. Return keys matching `ResourceSnapshot` fields
3. Handle missing optional dependencies gracefully (raise `ImportError` with install hint)
4. Add to `providers.py` and export from `__init__.py`
5. Add tests in `test_providers.py`

## Adding a New Policy Type

1. Subclass `BasePolicy` and implement `check(snapshot) -> PolicyResult`
2. Return `PolicyResult(passed=bool, violations=list[Violation])`
3. Use existing `Severity` levels: `INFO`, `WARNING`, `CRITICAL`
4. Consider if it composes well with `CompositePolicy`
5. Add tests and update docs

## Release Process

Maintainers handle releases. Version follows semantic versioning (MAJOR.MINOR.PATCH).

## Code of Conduct

Be respectful, constructive, and inclusive. We follow the [Contributor Covenant](https://www.contributor-covenant.org/version/2/1/code_of_conduct/).

## Questions?

Open a GitHub issue with the "question" label. We're happy to help!