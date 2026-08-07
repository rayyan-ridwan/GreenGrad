"""Command-line interface for GreenGrad."""

from __future__ import annotations

import argparse
import json
import sys

from . import (
    CombinedMetricsProvider,
    EnergyBudgetPolicy,
    ResourceTracker,
    ResourceSnapshot,
    SustainableTrainer,
    generate_markdown_report,
)
from .providers import MetricProvider


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="greengrad",
        description="Energy-aware training helper for ML projects",
    )
    parser.add_argument(
        "--version", action="version", version="%(prog)s 0.1.0"
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # run command
    run_parser = subparsers.add_parser("run", help="Run a training loop with monitoring")
    run_parser.add_argument("--steps", type=int, default=10, help="Number of training steps")
    run_parser.add_argument("--max-power", type=float, default=250.0, help="Max GPU power (watts)")
    run_parser.add_argument("--no-gpu", action="store_true", help="Disable GPU metrics")
    run_parser.add_argument(
        "--output", choices=["text", "json", "markdown"], default="text", help="Output format"
    )
    run_parser.add_argument(
        "--report-file", type=str, help="Write markdown report to file"
    )

    # report command
    report_parser = subparsers.add_parser("report", help="Generate report from saved snapshots")
    report_parser.add_argument("input_file", help="JSON file with snapshots and policy results")
    report_parser.add_argument(
        "--output", choices=["markdown", "json"], default="markdown", help="Output format"
    )

    return parser


def cmd_run(args: argparse.Namespace) -> int:
    """Run a training loop with resource monitoring."""
    # Create provider
    provider: MetricProvider
    try:
        provider = CombinedMetricsProvider(enable_gpu=not args.no_gpu)
    except Exception as e:
        print(f"Warning: Could not initialize metrics provider: {e}", file=sys.stderr)
        print("Falling back to stub provider (no real metrics).", file=sys.stderr)
        from .providers import _StubProvider
        provider = _StubProvider()

    tracker = ResourceTracker(metrics_provider=provider)
    policy = EnergyBudgetPolicy(max_power_watts=args.max_power)
    trainer = SustainableTrainer(tracker=tracker, policy=policy)

    def step_fn(step: int, snapshot: ResourceSnapshot) -> dict[str, float | int | None]:
        return {
            "step": step,
            "cpu_percent": snapshot.cpu_percent,
            "ram_percent": snapshot.ram_percent,
            "gpu_power_watts": snapshot.gpu_power_watts,
            "gpu_utilization_percent": snapshot.gpu_utilization_percent,
        }

    print(f"Running {args.steps} steps with power budget {args.max_power}W...")
    result = trainer.run(steps=args.steps, step_fn=step_fn)

    # Output
    if args.output == "json":
        print(json.dumps(result.to_dict(), indent=2, default=str))
    elif args.output == "markdown":
        report = generate_markdown_report(tracker.snapshots, result.policy_results)
        print(report)
    else:
        print(f"Steps: {result.steps}")
        print(f"Passed: {result.passed}")
        print(f"Critical violations: {result.has_critical_violations}")
        print(f"Warnings: {result.has_warnings}")
        if result.violations:
            print("Violations:")
            for v in result.violations:
                print(f"  Step {v['step']}: {v['message']}")

    # Save report if requested
    if args.report_file:
        report = generate_markdown_report(tracker.snapshots, result.policy_results)
        with open(args.report_file, "w") as f:
            f.write(report)
        print(f"\nReport written to {args.report_file}")

    return 0 if result.passed else 1


def cmd_report(args: argparse.Namespace) -> int:
    """Generate report from saved data."""
    try:
        with open(args.input_file) as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print(f"Error reading {args.input_file}: {e}", file=sys.stderr)
        return 1

    # Reconstruct snapshots
    from .tracker import ResourceSnapshot
    snapshots = [ResourceSnapshot(**s) for s in data.get("snapshots", [])]

    # Reconstruct policy results
    from .policy import PolicyResult, Severity, Violation
    policy_results = []
    for pr in data.get("policy_results", []):
        violations = [Violation(**v) for v in pr.get("violations", [])]
        policy_results.append(PolicyResult(passed=pr["passed"], violations=violations))

    report = generate_markdown_report(snapshots, policy_results)

    if args.output == "json":
        print(json.dumps({"report": report}, indent=2))
    else:
        print(report)

    return 0


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "run":
        return cmd_run(args)
    elif args.command == "report":
        return cmd_report(args)
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())