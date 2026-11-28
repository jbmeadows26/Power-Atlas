import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from scripts.neon_release_recovery import probe


class RecoveryProbeTests(unittest.TestCase):
    def test_no_request_occurs_before_expected_reset(self):
        with patch("urllib.request.urlopen") as request:
            report = probe("https://example.neon.tech", "2026-11-30T23:59:59Z", "2026-12-01T00:00:00Z")
        request.assert_not_called()
        self.assertEqual(report["status"], "blocked")

    def test_reset_time_alone_never_establishes_recovery(self):
        failure = HTTPError("https://example.neon.tech", 503, "unavailable", {}, None)
        failure.read = lambda _limit: b'{"error":"unavailable"}'
        with patch("urllib.request.urlopen", side_effect=failure):
            report = probe("https://example.neon.tech", "2026-12-01T00:00:01Z", "2026-12-01T00:00:00Z")
        self.assertEqual(report["status"], "unavailable")
        self.assertTrue(all(item["status"] == 503 for item in report["routes"]))
