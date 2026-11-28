#!/usr/bin/env python3
"""Build deterministic, self-contained DeepSeek source handoff attachments."""
from __future__ import annotations

import hashlib
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "handoffs" / "deepseek"


PACKAGES = {
    "Eastern_Axis_DS002B_Source_Package.txt": {
        "title": "EASTERN AXIS — DS-002B NEON TRANSFER EFFICIENCY ENGINEERING",
        "assignment": """Perform initial engineering review of the zero-cost Neon transfer-control implementation. Verify query filtering semantics, cache correctness, freshness labelling, quota calculations, recovery gating, concurrency, and failure preservation. Identify any path that can report stale data as current, retry an explicit quota failure, dispatch deployment without measured headroom, or lose historical observations. Propose corrected unified diffs and executable regression tests. Distinguish measured client bytes, source-level row bounds, and unavailable provider query attribution. Do not deploy, alter infrastructure, disable gates, or claim tests were executed.""",
        "ownership": "Own only infrastructure efficiency, public API adapter/client, quota telemetry, recovery workflows and their tests. Exclude Business Digital Twin, private documents, vault, exposure/decision logic and acceptance-state promotion.",
        "files": [
            ".github/workflows/deploy-pages.yml",
            ".github/workflows/eastern-axis-infrastructure-monitor.yml",
            ".github/workflows/eastern-axis-release-recovery.yml",
            "eastern-axis/backend/runtime-sdk.ts",
            "eastern-axis/backend/collector.ts",
            "eastern-axis/backend/evidence.ts",
            "eastern-axis/backend/militaryMonitor.ts",
            "eastern-axis/backend/energySupply.ts",
            "eastern-axis/backend/internationalCoverage.ts",
            "eastern-axis/server/neon-function.ts",
            "eastern-axis/src/lib/api.ts",
            "eastern-axis/scripts/neon_api_audit.py",
            "scripts/neon_quota_monitor.py",
            "scripts/neon_release_recovery.py",
            "site/development-control/infrastructure-health.json",
            "site/development-control/evidence/neon-api-quota-01be7249.json",
            "governance/eastern-axis/NEON-TRANSFER-BUDGET.md",
            "tests/test_neon_quota_monitor.py",
            "tests/test_neon_release_recovery.py",
            "tests/test_neon_transfer_efficiency.py",
        ],
    },
    "Eastern_Axis_DS003_Source_Package.txt": {
        "title": "EASTERN AXIS — DS-003 PRIVATE TWIN AND EXPOSURE ENGINEERING",
        "assignment": """Perform initial engineering for EA-003, EA-006, EA-007 and EA-008. Independently inspect the persistent relational Business Digital Twin, progressive profiling, approved document-to-entity projection, relationship-aware exposure traversal, evidence classifications, information gaps and decision traceability. Identify defects that can invent relationships, overwrite approved facts, collapse missing values to zero, lose encrypted-migration provenance, or imply business relevance without an approved path. Propose focused unified diffs and regression tests that advance a real document → approved fact → relational dependency → evidence-supported finding workflow. Preserve local-only processing and existing functionality. Do not alter infrastructure workflows, Neon adapters, public collector schedules, acceptance states or production deployment.""",
        "ownership": "Own only private Business Intelligence twin, progressive profile, document projection, exposure/evidence/decision modules and their tests. Exclude all DS-002B infrastructure files, public API deployment, quota monitoring, analyst publication and acceptance registry status changes.",
        "files": [
            "site/business-intelligence/app.mjs",
            "site/business-intelligence/twin.mjs",
            "site/business-intelligence/twin-ui.mjs",
            "site/business-intelligence/documents.mjs",
            "site/business-intelligence/document-entities.mjs",
            "site/business-intelligence/engine.mjs",
            "site/business-intelligence/command.mjs",
            "site/business-intelligence/decision-ui.mjs",
            "site/business-intelligence/decisions.mjs",
            "site/private-workspace/vault-core.mjs",
            "site/private-workspace/vault-ui.mjs",
            "governance/eastern-axis/README.md",
            "site/development-control/acceptance.json",
            "site/development-control/evidence/production-browser-8f9a2261.json",
            "site/development-control/evidence/production-browser-df1e1a5b.json",
            "site/development-control/evidence/production-decision-failure-df1e1a5b.json",
            "tests/business-intelligence-twin.test.mjs",
            "tests/business-twin-editing-browser.cjs",
            "tests/business-document-twin-browser.cjs",
            "tests/business-exposure-assessment.test.mjs",
            "tests/business-relationship-evidence.test.mjs",
            "tests/business-conditional-implications.test.mjs",
            "tests/business-intelligence-decisions.test.mjs",
            "tests/business-command-browser.cjs",
            "tests/private-vault.test.mjs",
        ],
    },
}


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def main() -> None:
    baseline = git("rev-parse", "HEAD").decode().strip()
    OUT.mkdir(parents=True, exist_ok=True)
    for filename, package in PACKAGES.items():
        records = []
        blocks = []
        for relative in package["files"]:
            path = ROOT / relative
            data = path.read_bytes()
            committed = git("show", f"{baseline}:{relative}")
            if data != committed:
                raise SystemExit(f"{relative} does not match baseline {baseline}")
            digest = hashlib.sha256(data).hexdigest()
            records.append((relative, len(data), digest))
            text = data.decode("utf-8")
            blocks.append(f"BEGIN SOURCE FILE: {relative}\n{text}{'' if text.endswith(chr(10)) else chr(10)}END SOURCE FILE: {relative}\n")
        manifest = "\n".join(f"{digest}  {size}  {path}" for path, size, digest in records)
        output = f"""{package['title']}

BASELINE COMMIT: {baseline}

ENGINEERING ASSIGNMENT
{package['assignment']}

FILE OWNERSHIP EXCLUSIONS
{package['ownership']}

REQUIRED HANDOFF FORMAT
Return numbered findings with severity and exact source locations; proposed unified diffs labelled D1, D2, and so on; corrected or new regression tests; expected behavior; unresolved evidence needs; and a complete statement of commands actually executed. Do not claim repository writes, test execution, CI, merge, deployment or production verification unless actually performed. Codex owns final engineering and may modify or reject every proposal.

SOURCE INTEGRITY MANIFEST
Algorithm: SHA-256. Each line is digest, byte length, repository-relative path. Every source was verified byte-for-byte against the baseline commit. If a source lacks a trailing newline, the single newline immediately before its END SOURCE FILE delimiter is structural and excluded from the recorded byte length and digest.
{manifest}

""" + "\n".join(blocks) + "\nEND OF PACKAGE\n"
        (OUT / filename).write_text(output, encoding="utf-8")
        print(filename, len(output.encode("utf-8")), hashlib.sha256(output.encode("utf-8")).hexdigest())


if __name__ == "__main__":
    main()
