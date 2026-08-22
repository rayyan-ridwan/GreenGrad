"""Reporting helpers."""

from __future__ import annotations

from .policy import PolicyResult, Severity, Violation
from .tracker import ResourceSnapshot


def generate_markdown_report(
    snapshots: list[ResourceSnapshot],
    policy_results: list[PolicyResult] | None = None,
) -> str:
    """
    Generate a markdown report for a training run.

    Args:
        snapshots: Resource snapshots collected during training.
        policy_results: Optional policy check results for each step.

    Returns:
        Markdown-formatted report string.
    """
    if not snapshots:
        return "# GreenGrad Report\n\nNo snapshots recorded."

    avg_cpu = sum(snapshot.cpu_percent for snapshot in snapshots) / len(snapshots)
    avg_ram = sum(snapshot.ram_percent for snapshot in snapshots) / len(snapshots)

    gpu_values = [
        snapshot.gpu_power_watts
        for snapshot in snapshots
        if snapshot.gpu_power_watts is not None
    ]
    avg_gpu_power = sum(gpu_values) / len(gpu_values) if gpu_values else None

    gpu_util_values = [
        snapshot.gpu_utilization_percent
        for snapshot in snapshots
        if snapshot.gpu_utilization_percent is not None
    ]
    avg_gpu_util = sum(gpu_util_values) / len(gpu_util_values) if gpu_util_values else None

    lines = [
        "# GreenGrad Training Report",
        "",
        "## Summary",
        "",
        f"- Steps recorded: **{len(snapshots)}**",
        f"- Average CPU usage: **{avg_cpu:.2f}%**",
        f"- Average RAM usage: **{avg_ram:.2f}%**",
    ]

    if avg_gpu_power is None:
        lines.append("- Average GPU power: **N/A**")
    else:
        lines.append(f"- Average GPU power: **{avg_gpu_power:.2f} W**")

    if avg_gpu_util is None:
        lines.append("- Average GPU utilization: **N/A**")
    else:
        lines.append(f"- Average GPU utilization: **{avg_gpu_util:.2f}%**")

    total_energy_joules = sum(s.energy_joules for s in snapshots if getattr(s, 'energy_joules', None) is not None)
    total_energy_wh = total_energy_joules / 3600.0 if total_energy_joules > 0 else 0.0
    
    provenance = "unavailable"
    if any(s.gpu_power_watts is not None for s in snapshots):
        if any(getattr(s, 'power_is_estimated', False) for s in snapshots):
            provenance = "estimated"
        else:
            provenance = "measured"

    lines.append("")
    lines.append("## Energy")
    lines.append(f"- Power provenance: **{provenance}**")
    if total_energy_joules > 0:
        lines.append(f"- Total Energy: **{total_energy_joules:.2f} J** ({total_energy_wh:.4f} Wh)")
    else:
        lines.append("- Total Energy: **N/A**")

    # Policy violations section
    if policy_results:
        lines.extend(_format_violations_section(policy_results))

    # Recommendations
    lines.extend(_generate_recommendations(snapshots, policy_results))

    return "\n".join(lines)


def _format_violations_section(policy_results: list[PolicyResult]) -> list[str]:
    """Format policy violations into markdown."""
    lines = ["", "## Policy Violations", ""]

    all_violations: list[Violation] = []
    for result in policy_results:
        all_violations.extend(result.violations)

    if not all_violations:
        lines.append("✅ No policy violations detected.")
        return lines

    # Group by severity
    critical = [v for v in all_violations if v.severity == Severity.CRITICAL]
    warnings = [v for v in all_violations if v.severity == Severity.WARNING]
    info = [v for v in all_violations if v.severity == Severity.INFO]

    if critical:
        lines.append("### 🔴 Critical")
        for v in critical:
            lines.append(f"- **{v.metric_name}**: {v.message}")

    if warnings:
        lines.append("")
        lines.append("### 🟡 Warnings")
        for v in warnings:
            lines.append(f"- **{v.metric_name}**: {v.message}")

    if info:
        lines.append("")
        lines.append("### ℹ️ Info")
        for v in info:
            lines.append(f"- **{v.metric_name}**: {v.message}")

    return lines


def _generate_recommendations(
    snapshots: list[ResourceSnapshot],
    policy_results: list[PolicyResult] | None,
) -> list[str]:
    """Generate actionable recommendations based on metrics and violations."""
    lines = ["", "## Recommendations", ""]

    if not snapshots:
        lines.append("No data available for recommendations.")
        return lines

    avg_cpu = sum(s.cpu_percent for s in snapshots) / len(snapshots)
    avg_ram = sum(s.ram_percent for s in snapshots) / len(snapshots)

    recommendations = []

    if avg_cpu > 90:
        recommendations.append(
            "⚠️ CPU usage is very high. Consider reducing batch size, "
            "using fewer data loader workers, or optimizing preprocessing."
        )
    elif avg_cpu < 20:
        recommendations.append(
            "💡 CPU usage is low. You may be bottlenecked on data loading or GPU. "
            "Consider increasing batch size or adding data augmentation."
        )

    if avg_ram > 90:
        recommendations.append(
            "⚠️ RAM usage is very high. Risk of OOM or swapping. "
            "Reduce batch size, use gradient accumulation, or enable gradient checkpointing."
        )

    gpu_powers = [s.gpu_power_watts for s in snapshots if s.gpu_power_watts is not None]
    if gpu_powers:
        avg_gpu_power = sum(gpu_powers) / len(gpu_powers)
        max_gpu_power = max(gpu_powers)
        if max_gpu_power > 300:
            recommendations.append(
                f"⚠️ Peak GPU power ({max_gpu_power:.0f}W) is very high. "
                "Consider power limiting with `nvidia-smi -pl <watts>` or reducing clock speeds."
            )

    gpu_utils = [s.gpu_utilization_percent for s in snapshots if s.gpu_utilization_percent is not None]
    if gpu_utils:
        avg_gpu_util = sum(gpu_utils) / len(gpu_utils)
        if avg_gpu_util < 50:
            recommendations.append(
                "💡 GPU utilization is low. Training may be CPU-bound. "
                "Profile with PyTorch Profiler or TensorBoard to identify bottlenecks."
            )

    if policy_results:
        critical_count = sum(1 for r in policy_results for v in r.violations if v.severity == Severity.CRITICAL)
        if critical_count > 0:
            recommendations.append(
                f"🔴 {critical_count} critical policy violation(s) detected. "
                "Review thresholds or optimize training configuration."
            )

    if not recommendations:
        recommendations.append("✅ Training looks healthy. No specific recommendations.")

    for i, rec in enumerate(recommendations, 1):
        lines.append(f"{i}. {rec}")

    return lines
