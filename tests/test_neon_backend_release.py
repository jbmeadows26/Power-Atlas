import hashlib
import json
import pathlib
import re
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class NeonBackendReleaseTests(unittest.TestCase):
    def test_runtime_identity_is_compiled_not_manually_configured(self):
        adapter = (ROOT / "eastern-axis/server/neon-function.ts").read_text()
        builder = (ROOT / "eastern-axis/scripts/build-neon.mjs").read_text()
        self.assertIn("__EA_BACKEND_SOURCE_COMMIT__", adapter)
        self.assertIn("/api/_runtime-identity", adapter)
        self.assertIn("eastern-axis.neon-runtime-identity.v1", adapter)
        self.assertIn("EA_BACKEND_SOURCE_COMMIT", builder)
        self.assertIn("Backend source tree is not clean", builder)
        self.assertIn("sourceCommit !== headCommit", builder)
        self.assertIn("eastern-axis.neon-backend-release.v1", builder)

    def test_audit_requires_runtime_identity_contract(self):
        audit = (ROOT / "eastern-axis/scripts/neon_api_audit.py").read_text()
        self.assertIn('(\"/api/_runtime-identity\", (\"schema\", \"sourceCommit\", \"scope\"))', audit)
        self.assertIn('payload.get(\"schema\") != \"eastern-axis.neon-runtime-identity.v1\"', audit)
        self.assertIn('invalid source commit', audit)

    def test_workflow_is_manual_guarded_and_does_not_log_raw_project_metadata(self):
        workflow = (ROOT / ".github/workflows/eastern-axis-neon-backend-release.yml").read_text()
        self.assertIn("workflow_dispatch:", workflow)
        self.assertNotRegex(workflow, r"(?m)^\s+push:")
        self.assertIn("environment: neon-production", workflow)
        self.assertIn("git merge-base --is-ancestor HEAD origin/main", workflow)
        self.assertIn("Active deployment changed or was not explicitly confirmed", workflow)
        self.assertIn("if: always() && inputs.mode == 'deploy'", workflow)
        self.assertIn("pages", (ROOT / "governance/eastern-axis/NEON-BACKEND-RELEASE.md").read_text().lower())
        self.assertNotIn("audit-output/project-before.json", workflow)
        self.assertNotIn("audit-output/project-after.json", workflow)
        self.assertIn("if-no-files-found: error", workflow)

    def test_neon_cli_is_exactly_locked(self):
        package = json.loads((ROOT / "tools/neon-release/package.json").read_text())
        lock = json.loads((ROOT / "tools/neon-release/package-lock.json").read_text())
        self.assertEqual(package["dependencies"]["neon"], "9.10.0")
        self.assertEqual(lock["packages"][""]["dependencies"]["neon"], "9.10.0")
        resolved = lock["packages"]["node_modules/neon"]
        self.assertEqual(resolved["version"], "9.10.0")
        self.assertRegex(resolved["integrity"], r"^sha512-[A-Za-z0-9+/]+=*$")

    def test_historical_deployment_three_bundle_is_pinned(self):
        policy = (ROOT / "governance/eastern-axis/NEON-BACKEND-RELEASE.md").read_text()
        self.assertIn("c2f3a46b272378a22aa108e7f42028219878fa0f", policy)
        self.assertIn("329d5805fffa1e8341863207959c9b81dacd9c70aa44d3884ecfcf463611ce72", policy)
        self.assertIn("995161a21fe8c6ee3245c4a3639a988dca817626917ad2862ee617ceb8147cdd", policy)

    def test_generated_manifest_if_present_matches_bundle(self):
        manifest = ROOT / "eastern-axis/neon-release/release-manifest.json"
        bundle = ROOT / "eastern-axis/neon-release/index.mjs"
        if not manifest.exists() or not bundle.exists():
            self.skipTest("backend bundle is generated, not committed")
        data = json.loads(manifest.read_text())
        raw = bundle.read_bytes()
        self.assertEqual(data["bundle"]["bytes"], len(raw))
        self.assertEqual(data["bundle"]["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertRegex(data["sourceCommit"], r"^[0-9a-f]{40}$")


if __name__ == "__main__":
    unittest.main()
