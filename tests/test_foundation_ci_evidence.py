import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "foundation_evidence", ROOT / "scripts/build_foundation_ci_evidence.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FoundationEvidenceTests(unittest.TestCase):
    def test_business_evidence_is_ci_partial_and_never_production(self):
        evidence = MODULE.build(
            "business",
            "a" * 40,
            "https://github.com/jbmeadows26/Power-Atlas/actions/runs/123",
            "2026-11-29T12:00:00Z",
        )
        self.assertEqual(evidence["stage"], "ci")
        self.assertEqual({x["maximumState"] for x in evidence["candidateAssessments"]}, {"Partial"})
        self.assertEqual(
            {x["requirementId"] for x in evidence["candidateAssessments"]},
            {"EA-004", "EA-006", "EA-007", "EA-008"},
        )
        self.assertNotIn("EA-005", {x["requirementId"] for x in evidence["candidateAssessments"]})
        self.assertIn("never edits", evidence["promotionPolicy"])

    def test_vault_profile_is_narrow_and_validated(self):
        evidence = MODULE.build(
            "vault",
            "b" * 40,
            "https://github.com/example/repo/actions/runs/9",
            "2026-11-29T12:00:00+00:00",
        )
        self.assertEqual([x["requirementId"] for x in evidence["candidateAssessments"]], ["EA-005"])
        for bad in ("short", "A" * 40, "g" * 40):
            with self.assertRaises(ValueError):
                MODULE.build("vault", bad, evidence["artifact"], evidence["executedAt"])
        with self.assertRaises(ValueError):
            MODULE.build("vault", "b" * 40, "https://example.test/run/9", evidence["executedAt"])
        with self.assertRaises(ValueError):
            MODULE.build("vault", "b" * 40, evidence["artifact"], "2026-11-29T12:00:00")

    def test_workflows_use_pull_request_head_not_synthetic_merge_sha(self):
        for name in ("business-intelligence-ci.yml", "private-vault-ci.yml"):
            workflow = (ROOT / ".github/workflows" / name).read_text()
            self.assertIn("github.event.pull_request.head.sha || github.sha", workflow)
            self.assertIn('--commit "$EVIDENCE_SHA"', workflow)
            self.assertNotIn('--commit "$GITHUB_SHA"', workflow)


if __name__ == "__main__":
    unittest.main()
