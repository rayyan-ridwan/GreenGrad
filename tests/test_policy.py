import unittest

from greengrad import (
    CompositePolicy,
    EnergyBudgetPolicy,
    PolicyResult,
    ResourceSnapshot,
    Severity,
    ThresholdPolicy,
    Violation,
)


class TestEnergyBudgetPolicy(unittest.TestCase):
    def test_is_within_budget_true(self):
        policy = EnergyBudgetPolicy(max_power_watts=200)
        snapshot = ResourceSnapshot(step=1, cpu_percent=30, ram_percent=40, gpu_power_watts=180)
        self.assertTrue(policy.is_within_budget(snapshot))

    def test_is_within_budget_false(self):
        policy = EnergyBudgetPolicy(max_power_watts=150)
        snapshot = ResourceSnapshot(step=1, cpu_percent=30, ram_percent=40, gpu_power_watts=180)
        self.assertFalse(policy.is_within_budget(snapshot))

    def test_check_passes_when_within_budget(self):
        policy = EnergyBudgetPolicy(max_power_watts=200)
        snapshot = ResourceSnapshot(step=1, cpu_percent=30, ram_percent=40, gpu_power_watts=180)
        result = policy.check(snapshot)
        self.assertTrue(result.passed)
        self.assertEqual(len(result.violations), 0)

    def test_check_fails_when_exceeds_budget(self):
        policy = EnergyBudgetPolicy(max_power_watts=150)
        snapshot = ResourceSnapshot(step=1, cpu_percent=30, ram_percent=40, gpu_power_watts=180)
        result = policy.check(snapshot)
        self.assertFalse(result.passed)
        self.assertEqual(len(result.violations), 1)
        self.assertEqual(result.violations[0].severity, Severity.CRITICAL)

    def test_check_passes_when_gpu_power_is_none(self):
        policy = EnergyBudgetPolicy(max_power_watts=100)
        snapshot = ResourceSnapshot(step=1, cpu_percent=30, ram_percent=40)
        result = policy.check(snapshot)
        self.assertTrue(result.passed)


class TestThresholdPolicy(unittest.TestCase):
    def test_within_threshold(self):
        policy = ThresholdPolicy(
            name="cpu",
            metric="cpu_percent",
            max_value=80.0,
            severity=Severity.WARNING,
        )
        snapshot = ResourceSnapshot(step=1, cpu_percent=50.0, ram_percent=40.0)
        result = policy.check(snapshot)
        self.assertTrue(result.passed)
        self.assertEqual(len(result.violations), 0)

    def test_exceeds_threshold(self):
        policy = ThresholdPolicy(
            name="ram",
            metric="ram_percent",
            max_value=80.0,
            severity=Severity.CRITICAL,
        )
        snapshot = ResourceSnapshot(step=1, cpu_percent=30.0, ram_percent=95.0)
        result = policy.check(snapshot)
        self.assertFalse(result.passed)
        self.assertEqual(len(result.violations), 1)
        v = result.violations[0]
        self.assertEqual(v.policy_name, "ram")
        self.assertEqual(v.metric_name, "ram_percent")
        self.assertEqual(v.threshold, 80.0)
        self.assertEqual(v.actual_value, 95.0)
        self.assertEqual(v.severity, Severity.CRITICAL)

    def test_missing_metric_passes(self):
        policy = ThresholdPolicy(
            name="gpu_power",
            metric="gpu_power_watts",
            max_value=250.0,
        )
        snapshot = ResourceSnapshot(step=1, cpu_percent=30.0, ram_percent=40.0)
        result = policy.check(snapshot)
        self.assertTrue(result.passed)


class TestCompositePolicy(unittest.TestCase):
    def _make_policies(self):
        return [
            ThresholdPolicy(name="cpu", metric="cpu_percent", max_value=80.0),
            ThresholdPolicy(name="ram", metric="ram_percent", max_value=80.0),
        ]

    def test_all_pass_with_and_logic(self):
        policy = CompositePolicy(name="combined", policies=self._make_policies(), require_all=True)
        snapshot = ResourceSnapshot(step=1, cpu_percent=50.0, ram_percent=50.0)
        result = policy.check(snapshot)
        self.assertTrue(result.passed)
        self.assertEqual(len(result.violations), 0)

    def test_one_fails_with_and_logic(self):
        policy = CompositePolicy(name="combined", policies=self._make_policies(), require_all=True)
        snapshot = ResourceSnapshot(step=1, cpu_percent=50.0, ram_percent=90.0)
        result = policy.check(snapshot)
        self.assertFalse(result.passed)
        self.assertEqual(len(result.violations), 1)

    def test_or_logic_passes_when_any_passes(self):
        policy = CompositePolicy(name="combined", policies=self._make_policies(), require_all=False)
        snapshot = ResourceSnapshot(step=1, cpu_percent=50.0, ram_percent=90.0)
        result = policy.check(snapshot)
        self.assertTrue(result.passed)
        self.assertEqual(len(result.violations), 1)


class TestPolicyResult(unittest.TestCase):
    def test_has_critical(self):
        v = Violation(
            policy_name="test",
            metric_name="cpu_percent",
            threshold=80.0,
            actual_value=95.0,
            severity=Severity.CRITICAL,
            message="too high",
        )
        result = PolicyResult(passed=False, violations=[v])
        self.assertTrue(result.has_critical)
        self.assertFalse(result.has_warnings)

    def test_has_warnings(self):
        v = Violation(
            policy_name="test",
            metric_name="ram_percent",
            threshold=80.0,
            actual_value=85.0,
            severity=Severity.WARNING,
            message="getting high",
        )
        result = PolicyResult(passed=True, violations=[v])
        self.assertFalse(result.has_critical)
        self.assertTrue(result.has_warnings)

    def test_empty_violations(self):
        result = PolicyResult(passed=True, violations=[])
        self.assertFalse(result.has_critical)
        self.assertFalse(result.has_warnings)


if __name__ == "__main__":
    unittest.main()
