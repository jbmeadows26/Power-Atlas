#!/usr/bin/env python3
"""Build an allowlisted seed for a separate, public GitHub Pages repository."""
import argparse
import hashlib
import json
import pathlib
import subprocess
import zipfile

ASSETS = ("index.html", "style.css", "engine.mjs", "app.mjs", "catalog.html", "model-catalog.mjs", "catalog-app.mjs")
def build(ref, output):
    commit = subprocess.check_output(["git", "rev-parse", "--verify", ref + "^{commit}"], text=True).strip()
    def read(path):
        return subprocess.check_output(["git", "show", commit + ":" + path])
    files = {"site/fact-check/" + name: read("site/fact-check/" + name) for name in ASSETS}
    html = files["site/fact-check/index.html"]
    old = b'<a href="../">Eastern Axis</a>'
    if html.count(old) != 1:
        raise ValueError("Expected exactly one existing upstream navigation link")
    files["site/fact-check/index.html"] = html.replace(old, b'<a href="https://jbmeadows26.github.io/Power-Atlas/">Eastern Axis</a>', 1)
    files["tests/fact-check.test.mjs"] = read("tests/fact-check.test.mjs")
    files["tests/model-catalog.test.mjs"] = read("tests/model-catalog.test.mjs")
    files[".github/workflows/publish-pages.yml"] = read("templates/free-model-gateway/publish-pages.yml")
    files["README.md"] = read("templates/free-model-gateway/README.md")
    manifest = {
        "schema": "ea.standalone-gateway-release.v1",
        "upstream": "jbmeadows26/Power-Atlas",
        "sourceCommit": commit,
        "transformation": "Only the Eastern Axis navigation link becomes absolute.",
        "assets": {name: hashlib.sha256(files["site/fact-check/" + name]).hexdigest() for name in ASSETS},
    }
    files["upstream-release.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            archive.writestr(name, data)
    return manifest

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.ref, args.output), indent=2))
