import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class ControlPlaneWorkflowTests(unittest.TestCase):
    def test_monitor_starts_without_a_repository_health_snapshot(self):
        workflow = (ROOT / ".github/workflows/eastern-axis-infrastructure-monitor.yml").read_text()
        self.assertIn("historical-artifact-unavailable", workflow)
        self.assertIn("fallback\":\"new-observation-period", workflow)
        self.assertIn('previous=(--previous previous-monitor/infrastructure-health.json)', workflow)
        self.assertIn('--expected-project-id "$NEON_PROJECT_ID"', workflow)
        self.assertIn('-o "$RUNNER_TEMP/neon-project.json"', workflow)
        self.assertNotIn("audit-output/neon-project.json", workflow)
        self.assertIn("if-no-files-found: error", workflow)

    def test_recovery_uses_existing_gates_and_idempotent_dispatch(self):
        workflow = (ROOT / ".github/workflows/eastern-axis-release-recovery.yml").read_text()
        self.assertIn('pages_release_identity.py verify --commit "$GITHUB_SHA"', workflow)
        self.assertIn("eastern-axis/scripts/neon_api_audit.py", workflow)
        self.assertIn("steps.gate.outputs.eligible == 'true'", workflow)
        self.assertIn('gh run list --workflow "$RELEASE_WORKFLOW"', workflow)
        self.assertIn("git ls-remote origin refs/heads/main", workflow)
        self.assertIn("if-no-files-found: error", workflow)
        self.assertNotIn("continue-on-error", workflow)


if __name__ == "__main__":
    unittest.main()
