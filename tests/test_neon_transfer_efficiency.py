from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class TransferEfficiencyTests(unittest.TestCase):
    def test_public_client_reuses_completed_gets_and_does_not_retry_503(self):
        source = (ROOT / "eastern-axis/src/lib/api.ts").read_text()
        self.assertIn("const completed=new Map", source)
        self.assertIn("![502,504].includes(error.status)", source)
        self.assertIn("completed.set(path", source)

    def test_neon_adapter_has_bounded_success_only_cache(self):
        source = (ROOT / "eastern-axis/server/neon-function.ts").read_text()
        self.assertIn("request.method==='GET'&&result.status===200", source)
        self.assertIn("while(publicGetCache.size>128)", source)
        self.assertIn("'Cache-Control':`public, max-age=", source)
        self.assertIn("headers.set('Cache-Control','no-store')", source)

    def test_database_reads_are_filtered_and_bounded_before_transfer(self):
        runtime = (ROOT / "eastern-axis/backend/runtime-sdk.ts").read_text()
        self.assertIn("payload->>", runtime)
        self.assertIn("SAFE_JSON_FIELD", runtime)
        expectations = {
            "eastern-axis/backend/collector.ts": "limit:60,where:",
            "eastern-axis/backend/evidence.ts": "limit:120,where:",
            "eastern-axis/backend/militaryMonitor.ts": "limit:48,where:",
        }
        for path, phrase in expectations.items():
            with self.subTest(path=path):
                self.assertIn(phrase, (ROOT / path).read_text())

    def test_recovery_requires_control_plane_headroom_and_preserves_attempts(self):
        workflow = (ROOT / ".github/workflows/eastern-axis-release-recovery.yml").read_text()
        self.assertIn("NEON_API_KEY is required for actual capacity verification", workflow)
        self.assertIn("quota['percentUsed'] >= report['thresholds']['advisory']", workflow)
        self.assertIn('pages_release_identity.py verify --commit "$GITHUB_SHA"', workflow)
        self.assertIn("steps.gate.outputs.eligible == 'true'", workflow)
        self.assertIn('gh run list --workflow "$RELEASE_WORKFLOW"', workflow)
        self.assertIn('if-no-files-found: error', workflow)
        self.assertIn("retention-days: 30", workflow)
        self.assertNotIn("continue-on-error", workflow)

    def test_monitor_reuses_prior_artifact_without_uploading_raw_project_metadata(self):
        workflow = (ROOT / ".github/workflows/eastern-axis-infrastructure-monitor.yml").read_text()
        self.assertIn("Restore the latest valid scheduled observation artifact", workflow)
        self.assertIn("previous-monitor/infrastructure-health.json", workflow)
        self.assertIn('--expected-project-id "$NEON_PROJECT_ID"', workflow)
        self.assertIn('-o "$RUNNER_TEMP/neon-project.json"', workflow)
        self.assertNotIn("audit-output/neon-project.json", workflow)
        self.assertIn("if-no-files-found: error", workflow)
