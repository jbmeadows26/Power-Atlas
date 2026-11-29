import unittest

from scripts.neon_quota_monitor import build, thresholds

PROJECT = {"id": "project-test", "name": "Test", "data_transfer_bytes": 850,
           "settings": {"quota": {"data_transfer_bytes": 1000}},
           "quota_reset_at": "2026-12-01T00:00:00Z"}


class QuotaMonitorTests(unittest.TestCase):
    def test_thresholds_and_remaining_capacity_are_exact(self):
        report = build(PROJECT, "2026-11-28T00:00:00Z", expected_project_id="project-test")
        self.assertEqual(report["quota"]["state"], "elevated")
        self.assertEqual(report["quota"]["remainingBytes"], 150)
        self.assertFalse(report["quota"]["resetVerified"])

    def test_growth_distinguishes_measured_zero_from_unavailable(self):
        first = build({**PROJECT, "data_transfer_bytes": 700}, "2026-11-27T00:00:00Z")
        second = build({**PROJECT, "data_transfer_bytes": 700}, "2026-11-28T00:00:00Z", first)
        self.assertEqual(second["growth"]["dailyBytes"], 0)
        self.assertEqual(second["growth"]["state"], "measured-zero")
        self.assertIsNone(first["growth"]["dailyBytes"])
        self.assertEqual(first["growth"]["state"], "unavailable")

    def test_growth_and_expected_exhaustion_use_one_period(self):
        first = build({**PROJECT, "data_transfer_bytes": 700}, "2026-11-27T00:00:00Z")
        second = build(PROJECT, "2026-11-28T00:00:00Z", first)
        self.assertEqual(second["growth"]["dailyBytes"], 150)
        self.assertEqual(second["growth"]["expectedExhaustionAt"], "2026-11-29T00:00:00Z")

    def test_exhaustion_is_unavailable_not_a_successful_reset(self):
        report = build({**PROJECT, "data_transfer_bytes": 1001}, "2026-12-01T01:00:00Z")
        self.assertEqual(report["quota"]["state"], "exhausted")
        self.assertEqual(report["availability"]["status"], "unavailable")
        self.assertFalse(report["quota"]["resetVerified"])

    def test_reset_starts_active_window_and_preserves_closed_period(self):
        exhausted = build({**PROJECT, "data_transfer_bytes": 1001}, "2026-11-28T00:00:00Z")
        recovered = build({**PROJECT, "data_transfer_bytes": 12}, "2026-12-01T00:10:00Z", exhausted)
        self.assertTrue(recovered["quota"]["resetVerified"])
        self.assertEqual(recovered["observations"], [{"observedAt": "2026-12-01T00:10:00Z", "usedBytes": 12}])
        self.assertIsNone(recovered["growth"]["dailyBytes"])
        self.assertEqual(recovered["periodHistory"][-1]["closedReason"], "confirmed-quota-reset")

    def test_reset_is_verified_when_provider_advances_the_next_reset_date(self):
        exhausted = build({**PROJECT, "data_transfer_bytes": 1001}, "2026-11-28T00:00:00Z")
        recovered = build({**PROJECT, "data_transfer_bytes": 12, "quota_reset_at": "2027-01-01T00:00:00Z"},
                          "2026-12-01T00:10:00Z", exhausted)
        self.assertTrue(recovered["quota"]["resetVerified"])
        self.assertEqual(recovered["observationAssessment"]["identityEvent"], "changed-quota-period")
        self.assertEqual(recovered["observationAssessment"]["counterEvent"], "confirmed-quota-reset")
        self.assertEqual(recovered["periodHistory"][-1]["closedReason"], "confirmed-quota-reset")

    def test_project_quota_and_period_changes_are_recorded_not_bridged(self):
        prior = build({**PROJECT, "data_transfer_bytes": 700}, "2026-11-27T00:00:00Z")
        changed = build({**PROJECT, "id": "replacement", "data_transfer_bytes": 5}, "2026-11-28T00:00:00Z", prior)
        self.assertEqual(changed["observationAssessment"]["identityEvent"], "changed-project")
        self.assertEqual(changed["periodHistory"][-1]["closedReason"], "changed-project")
        self.assertIsNone(changed["growth"]["dailyBytes"])
        prior = build({**PROJECT, "data_transfer_bytes": 700}, "2026-11-27T00:00:00Z")
        changed = build({**PROJECT, "settings": {"quota": {"data_transfer_bytes": 2000}}}, "2026-11-28T00:00:00Z", prior)
        self.assertEqual(changed["observationAssessment"]["identityEvent"], "changed-quota")
        same_quota = build(PROJECT, "2026-11-28T00:00:00Z")
        changed = build({**PROJECT, "quota_reset_at": "2027-01-01T00:00:00Z"}, "2026-11-29T00:00:00Z", same_quota)
        self.assertEqual(changed["observationAssessment"]["identityEvent"], "changed-quota-period")

    def test_expected_project_and_integer_counter_are_enforced(self):
        with self.assertRaisesRegex(ValueError, "expected project"): build(PROJECT, "2026-11-28T00:00:00Z", expected_project_id="other")
        for value in (True, -1, 1.5):
            with self.subTest(value=value), self.assertRaises(ValueError): build({**PROJECT, "data_transfer_bytes": value}, "2026-11-28T00:00:00Z")

    def test_duplicate_observation_is_idempotent_and_conflict_is_rejected(self):
        first = build(PROJECT, "2026-11-28T00:00:00Z")
        duplicate = build(PROJECT, "2026-11-28T00:00:00Z", first)
        self.assertEqual(duplicate["observations"], first["observations"])
        self.assertEqual(duplicate["observationAssessment"]["counterEvent"], "duplicate-observation")
        with self.assertRaisesRegex(ValueError, "conflicting counters"): build({**PROJECT, "data_transfer_bytes": 851}, "2026-11-28T00:00:00Z", first)

    def test_backdated_and_invalid_history_are_rejected(self):
        prior = build(PROJECT, "2026-11-28T00:00:00Z")
        with self.assertRaisesRegex(ValueError, "precedes"): build(PROJECT, "2026-11-27T23:59:59Z", prior)
        bad_values = ([], {"schema": "wrong"}, {**prior, "observations": [{"observedAt": "bad", "usedBytes": 1}]},
                      {**prior, "observations": [{"observedAt": "2026-11-28T00:00:00Z", "usedBytes": True}]})
        for bad in bad_values:
            with self.subTest(bad=bad), self.assertRaises(ValueError): build(PROJECT, "2026-11-29T00:00:00Z", bad)

    def test_counter_correction_is_not_zero_growth(self):
        prior = build(PROJECT, "2026-11-27T00:00:00Z")
        corrected = build({**PROJECT, "data_transfer_bytes": 800}, "2026-11-28T00:00:00Z", prior)
        self.assertEqual(corrected["observationAssessment"]["counterEvent"], "counter-correction")
        self.assertTrue(corrected["observationAssessment"]["counterDecreased"])
        self.assertIsNone(corrected["growth"]["dailyBytes"])

    def test_threshold_policy_is_strict_and_finite(self):
        for value in ("85,70,95,100", "70,85,95", "70,85,95,99", "70,70,95,100", "70,85,nan,100", "70,85,inf,100"):
            with self.subTest(value=value), self.assertRaises(ValueError): thresholds(value)


if __name__ == "__main__": unittest.main()
