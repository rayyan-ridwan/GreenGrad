import unittest
from datetime import datetime, timezone, timedelta
from greengrad.policy import RollingAveragePolicy, Severity, PolicyResult
from greengrad.tracker import ResourceSnapshot, ResourceTracker
from greengrad.trainer import TrainingResult

class TestNewFeatures(unittest.TestCase):
    def test_rolling_average_policy(self):
        policy = RollingAveragePolicy(name="roll", metric="cpu_percent", max_value=50.0, window_size=3)
        
        # 1. 10.0
        r1 = policy.check(ResourceSnapshot(step=1, cpu_percent=10.0, ram_percent=10.0))
        self.assertTrue(r1.passed) # not full window
        
        # 2. 20.0
        r2 = policy.check(ResourceSnapshot(step=2, cpu_percent=20.0, ram_percent=10.0))
        self.assertTrue(r2.passed) # not full window
        
        # 3. 100.0
        r3 = policy.check(ResourceSnapshot(step=3, cpu_percent=100.0, ram_percent=10.0))
        # avg = 130 / 3 = 43.33 < 50
        self.assertTrue(r3.passed)
        
        # 4. 100.0
        r4 = policy.check(ResourceSnapshot(step=4, cpu_percent=100.0, ram_percent=10.0))
        # avg = 220 / 3 = 73.33 > 50
        self.assertFalse(r4.passed)
        self.assertEqual(len(r4.violations), 1)

    def test_energy_integration(self):
        def mock_provider():
            return {"cpu_percent": 10.0, "ram_percent": 10.0, "gpu_power_watts": 100.0}
            
        tracker = ResourceTracker(mock_provider)
        
        # First record
        s1 = tracker.record(1)
        self.assertIsNone(s1.energy_joules)
        
        # Let's advance time of the snapshot for testing
        s1.timestamp = datetime.now(timezone.utc) - timedelta(seconds=2)
        
        # Second record
        s2 = tracker.record(2)
        self.assertIsNotNone(s2.energy_joules)
        self.assertTrue(s2.energy_joules > 0)
        
    def test_training_result_roundtrip(self):
        s1 = ResourceSnapshot(step=1, cpu_percent=10.0, ram_percent=10.0, gpu_power_watts=100.0, energy_joules=1.5, power_is_estimated=True)
        res = TrainingResult(
            steps=1,
            outputs=["test"],
            snapshots=[s1],
            policy_results=[],
            violations=[]
        )
        data = res.to_dict()
        res2 = TrainingResult.from_dict(data)
        
        self.assertEqual(res2.steps, 1)
        self.assertEqual(res2.outputs, ["test"])
        self.assertEqual(len(res2.snapshots), 1)
        self.assertEqual(res2.snapshots[0].energy_joules, 1.5)
        self.assertTrue(res2.snapshots[0].power_is_estimated)
