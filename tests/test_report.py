import unittest

from greengrad import (
    PolicyResult,
    ResourceSnapshot,
    Severity,
    Violation,
    generate_markdown_report,
)


class TestReport(unittest.TestCase):
    def test_generate_markdown_report(self):
        snapshots = [
            ResourceSnapshot(step=1, cpu_percent=30, ram_percent=40, gpu_power_watts=100),
            ResourceSnapshot(step=2, cpu_percent=50, ram_percent=60, gpu_power_watts=140),
        ]

        report = generate_markdown_report(snapshots)

        self.assertIn("Steps recorded: **2**", report)
        self.assertIn("Average CPU usage: **40.00%**", report)
        self.assertIn("Average RAM usage: **50.00%**", report)
        self.assertIn("Average GPU power: **120.00 W**", report)

    def test_generate_empty_report(self):
        report = generate_markdown_report([])
        self.assertIn("No snapshots recorded.", report)

    def test_report_includes_recommendations(self):
        snapshots = [
            ResourceSnapshot(step=1, cpu_percent=30, ram_percent=40, gpu_power_watts=100),
        ]
        report = generate_markdown_report(snapshots)
        self.assertIn("## Recommendations", report)

    def test_report_includes_policy_violations(self):
        snapshots = [
            ResourceSnapshot(step=1, cpu_percent=30, ram_percent=40, gpu_power_watts=100),
        ]
        policy_results = [
            PolicyResult(
                passed=False,
                violations=[
                    Violation(
                        policy_name="energy_budget",
                        metric_name="gpu_power_watts",
                        threshold=100,
                        actual_value=140,
                        severity=Severity.CRITICAL,
                        message="GPU power exceeds budget",
                    )
                ],
            ),
        ]
        report = generate_markdown_report(snapshots, policy_results)
        self.assertIn("## Policy Violations", report)
        self.assertIn("GPU power exceeds budget", report)

    def test_report_no_violations(self):
        snapshots = [
            ResourceSnapshot(step=1, cpu_percent=30, ram_percent=40, gpu_power_watts=100),
        ]
        policy_results = [PolicyResult(passed=True, violations=[])]
        report = generate_markdown_report(snapshots, policy_results)
        self.assertIn("No policy violations detected.", report)

    def test_report_no_gpu_data(self):
        snapshots = [ResourceSnapshot(step=1, cpu_percent=30, ram_percent=40)]
        report = generate_markdown_report(snapshots)
        self.assertIn("N/A", report)

    def test_report_high_cpu_recommendation(self):
        snapshots = [ResourceSnapshot(step=1, cpu_percent=95.0, ram_percent=40)]
        report = generate_markdown_report(snapshots)
        self.assertIn("CPU usage is very high", report)

    def test_report_low_gpu_util_recommendation(self):
        snapshots = [
            ResourceSnapshot(step=1, cpu_percent=30, ram_percent=40, gpu_utilization_percent=30)
        ]
        report = generate_markdown_report(snapshots)
        self.assertIn("GPU utilization is low", report)

    def test_report_high_gpu_power_recommendation(self):
        snapshots = [
            ResourceSnapshot(step=1, cpu_percent=30, ram_percent=40, gpu_power_watts=350)
        ]
        report = generate_markdown_report(snapshots)
        self.assertIn("Peak GPU power", report)

    def test_report_healthy_recommendation(self):
        snapshots = [
            ResourceSnapshot(step=1, cpu_percent=50, ram_percent=50, gpu_power_watts=150, gpu_utilization_percent=70)
        ]
        report = generate_markdown_report(snapshots)
        self.assertIn("Training looks healthy", report)


if __name__ == "__main__":
    unittest.main()
