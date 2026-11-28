import unittest

from scripts.neon_quota_monitor import build, thresholds


PROJECT = {
    "id": "project-test", "name": "Test",
    "data_transfer_bytes": 850,
    "settings": {"quota": {"data_transfer_bytes": 1000}},
    "quota_reset_at": "2026-12-01T00:00:00Z",
}


class QuotaMonitorTests(unittest.TestCase):
    def test_thresholds_and_remaining_capacity_are_exact(self):
        report = build(PROJECT, "2026-11-28T00:00:00Z")
        self.assertEqual(report["quota"]["state"], "elevated")
        self.assertEqual(report["quota"]["remainingBytes"], 150)
        self.assertFalse(report["quota"]["resetVerified"])

    def test_growth_requires_observations_and_never_uses_missing_as_zero(self):
        first = build({**PROJECT, "data_transfer_bytes": 700}, "2026-11-27T00:00:00Z")
        second = build(PROJECT, "2026-11-28T00:00:00Z", first)
        self.assertEqual(second["growth"]["dailyBytes"], 150)
        self.assertEqual(second["growth"]["expectedExhaustionAt"], "2026-11-29T00:00:00Z")

    def test_exhaustion_is_unavailable_not_a_successful_reset(self):
        report = build({**PROJECT, "data_transfer_bytes": 1001}, "2026-12-01T01:00:00Z")
        self.assertEqual(report["quota"]["state"], "exhausted")
        self.assertEqual(report["availability"]["status"], "unavailable")
        self.assertFalse(report["quota"]["resetVerified"])

    def test_counter_drop_after_reported_time_verifies_new_period_without_cross_reset_growth(self):
        exhausted = build({**PROJECT, "data_transfer_bytes": 1001}, "2026-11-28T00:00:00Z")
        recovered = build({**PROJECT, "data_transfer_bytes": 12}, "2026-12-01T00:10:00Z", exhausted)
        self.assertTrue(recovered["quota"]["resetVerified"])
        self.assertEqual(recovered["observations"], [{"observedAt": "2026-12-01T00:10:00Z", "usedBytes": 12}])
        self.assertIsNone(recovered["growth"]["dailyBytes"])

    def test_malformed_threshold_policy_is_rejected(self):
        for value in ("85,70,95,100", "70,85,95", "70,85,95,99"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                thresholds(value)
