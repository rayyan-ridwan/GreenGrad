#!/usr/bin/env python3
"""
Basic GreenGrad example demonstrating energy-aware training.

Run with:
    pip install -e ".[system]"  # for CPU/RAM metrics
    python examples/basic_example.py

Or with GPU support:
    pip install -e ".[all]"
    python examples/basic_example.py
"""

from greengrad import (
    CombinedMetricsProvider,
    EnergyBudgetPolicy,
    ResourceTracker,
    SustainableTrainer,
    generate_markdown_report,
)


def train_step(step: int, snapshot) -> dict:
    """Simulate a training step."""
    # In real usage, this would be your actual training logic
    # e.g., model.train(), optimizer.step(), etc.
    return {
        "step": step,
        "loss": 2.5 - step * 0.3,  # pretend loss decreases
        "gpu_power": snapshot.gpu_power_watts,
    }


def main():
    # Create a metric provider (auto-detects best available)
    # For this example, we'll use a mock provider since we might not have psutil/pynvml
    def mock_provider():
        return {
            "cpu_percent": 45.0 + (step := getattr(mock_provider, "step", 0)) * 2,
            "ram_percent": 60.0,
            "gpu_power_watts": 180.0 + step * 10,
            "gpu_utilization_percent": 75.0,
        }
    mock_provider.step = 0

    # Or use the built-in combined provider (requires psutil/pynvml)
    # provider = CombinedMetricsProvider()

    provider = mock_provider

    # Tracker collects snapshots each step
    tracker = ResourceTracker(metrics_provider=provider)

    # Policy: GPU power must stay under 250W
    policy = EnergyBudgetPolicy(max_power_watts=250.0)

    # Trainer runs the loop
    trainer = SustainableTrainer(tracker=tracker, policy=policy)

    # Track violations for demo
    violations = []

    def on_violation(step, snapshot, policy_result):
        for v in policy_result.violations:
            violations.append(f"Step {step}: {v.message}")

    # Run training
    print("Starting training...")
    result = trainer.run(
        steps=5,
        step_fn=train_step,
        on_violation=on_violation,
    )

    # Print results
    print(f"\nTraining completed: {result.steps} steps")
    print(f"Policy passed: {result.passed}")
    print(f"Critical violations: {result.has_critical_violations}")
    print(f"Warnings: {result.has_warnings}")

    if violations:
        print("\nViolations:")
        for v in violations:
            print(f"  - {v}")

    # Generate markdown report
    report = generate_markdown_report(
        snapshots=tracker.snapshots,
        policy_results=result.policy_results,
    )
    print("\n" + "=" * 50)
    print("GREENGRAD REPORT")
    print("=" * 50)
    print(report)


if __name__ == "__main__":
    main()