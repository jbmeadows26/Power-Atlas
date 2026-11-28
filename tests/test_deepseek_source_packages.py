import hashlib
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = ROOT / "handoffs" / "deepseek"


class DeepSeekPackageTests(unittest.TestCase):
    def test_packages_are_complete_and_manifest_matches_embedded_sources(self):
        expected = {"Eastern_Axis_DS002B_Source_Package.txt", "Eastern_Axis_DS003_Source_Package.txt"}
        self.assertEqual({path.name for path in PACKAGE_DIR.glob("*.txt")}, expected)
        for path in PACKAGE_DIR.glob("*.txt"):
            with self.subTest(package=path.name):
                text = path.read_text()
                self.assertRegex(text, r"BASELINE COMMIT: [0-9a-f]{40}")
                self.assertTrue(text.endswith("END OF PACKAGE\n"))
                self.assertIn("FILE OWNERSHIP EXCLUSIONS", text)
                manifest_text = text.split("SOURCE INTEGRITY MANIFEST\n", 1)[1].split("\n\nBEGIN SOURCE FILE:", 1)[0]
                manifest = {}
                for line in manifest_text.splitlines()[1:]:
                    match = re.fullmatch(r"([0-9a-f]{64})  (\d+)  (.+)", line)
                    if match: manifest[match.group(3)] = (match.group(1), int(match.group(2)))
                blocks = re.findall(r"BEGIN SOURCE FILE: ([^\n]+)\n(.*?)END SOURCE FILE: \1\n", text, re.S)
                self.assertEqual({name for name, _ in blocks}, set(manifest))
                for name, source in blocks:
                    raw = source.encode()
                    digest, size = manifest[name]
                    if len(raw) == size + 1 and raw.endswith(b"\n"):
                        raw = raw[:-1]
                    self.assertEqual(len(raw), size)
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)


if __name__ == "__main__":
    unittest.main()
