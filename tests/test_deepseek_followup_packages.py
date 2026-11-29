import hashlib
import importlib.util
import json
import pathlib
import re
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "followup_packages", ROOT / "scripts/build_deepseek_followup_packages.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FollowupPackageTests(unittest.TestCase):
    def test_packages_are_complete_and_match_pinned_git_objects(self):
        for name, spec in MODULE.PACKAGES.items():
            path = ROOT / "handoffs" / "deepseek" / name
            payload = path.read_bytes()
            text = payload.decode("utf-8")
            self.assertIn(f"BASELINE COMMIT: {spec['baseline']}", text)
            self.assertTrue(text.endswith("END OF PACKAGE\n"))
            manifest_text = text.split("SOURCE INTEGRITY MANIFEST\n", 1)[1].split("\n\nBEGIN SOURCE FILE:", 1)[0]
            manifest = json.loads(manifest_text)
            self.assertEqual([item["path"] for item in manifest], spec["files"])
            for item in manifest:
                marker = f"BEGIN SOURCE FILE: {item['path']}\n"
                end = f"END SOURCE FILE: {item['path']}\n"
                self.assertEqual(text.count(marker), 1)
                self.assertEqual(text.count(end), 1)
                body = text.split(marker, 1)[1].split(end, 1)[0].encode()
                expected = subprocess.check_output(
                    ["git", "show", f"{spec['baseline']}:{item['path']}"], cwd=ROOT
                )
                self.assertEqual(body, expected)
                self.assertEqual(item["bytes"], len(expected))
                self.assertEqual(item["sha256"], hashlib.sha256(expected).hexdigest())
                blob = subprocess.check_output(
                    ["git", "rev-parse", f"{spec['baseline']}:{item['path']}"], cwd=ROOT, text=True
                ).strip()
                self.assertEqual(item["gitBlobSha1"], blob)
                self.assertRegex(blob, r"^[0-9a-f]{40}$")

    def test_packages_are_bounded_and_contain_no_url_only_sources(self):
        for name in MODULE.PACKAGES:
            payload = (ROOT / "handoffs" / "deepseek" / name).read_bytes()
            self.assertLess(len(payload), 40_000, name)
            self.assertNotIn(b"SOURCE FILE URL:", payload)
            self.assertIsNone(re.search(rb"BEGIN SOURCE FILE:[^\n]+\nEND SOURCE FILE:", payload))


if __name__ == "__main__":
    unittest.main()
