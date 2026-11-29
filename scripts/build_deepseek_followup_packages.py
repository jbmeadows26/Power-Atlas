#!/usr/bin/env python3
"""Build small, source-complete DeepSeek follow-up engineering packages."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "handoffs" / "deepseek"
MAIN_BASELINE = "9bb71221e2be57336d5a92d3ca5a75a178484712"
INFRA_BASELINE = "837b81c2a355a2edb8df21969d840cfbc6931428"

PACKAGES = {
    "Eastern_Axis_DS002B2_Source_Package.txt": {
        "id": "DS-002B.2",
        "title": "Backend API efficiency and data integrity",
        "baseline": INFRA_BASELINE,
        "assignment": (
            "Review the bounded Neon query adapter and public-function cache for transfer, "
            "freshness, provenance, cache isolation, conditional-response, pagination and "
            "failure-mode defects. Propose focused patches and executable tests. Do not deploy, "
            "change infrastructure plans, weaken API acceptance, or claim measured Neon byte savings."
        ),
        "ownership": (
            "Own only the supplied runtime query adapter, public Neon function cache and transfer-"
            "efficiency regression test. Exclude quota credentials, Pages deployment, Digital Twin, "
            "acceptance states and paid infrastructure."
        ),
        "files": [
            "eastern-axis/backend/runtime-sdk.ts",
            "eastern-axis/server/neon-function.ts",
            "tests/test_neon_transfer_efficiency.py",
        ],
    },
    "Eastern_Axis_DS0032_Source_Package.txt": {
        "id": "DS-003.2",
        "title": "Document approval transitions and encrypted persistence",
        "baseline": MAIN_BASELINE,
        "assignment": (
            "Review the complete Digital Twin implementation with emphasis on document provenance "
            "validation, explicit local approval authority, legacy preservation, stale revision "
            "rejection, withdrawal, audit history and encrypted round-trip compatibility. Propose "
            "minimal patches and tests; never promote unreviewed facts or erase historical evidence."
        ),
        "ownership": (
            "Own only the supplied Digital Twin module and vault regression contract. Exclude public "
            "API infrastructure, shared acceptance states, billing and cloud document processing."
        ),
        "files": [
            "site/business-intelligence/twin.mjs",
            "tests/private-vault.test.mjs",
        ],
    },
    "Eastern_Axis_DS0033_Source_Package.txt": {
        "id": "DS-003.3",
        "title": "Exposure matching and decision traceability",
        "baseline": MAIN_BASELINE,
        "assignment": (
            "Review deterministic exposure matching and private decision snapshots. Verify root and "
            "relationship derivation, evidence freshness, uncertainty, unsupported conclusions, "
            "opportunity independence, missing-versus-zero handling and decision traceability. "
            "Propose focused patches and tests without inventing relationships, impacts or forecasts."
        ),
        "ownership": (
            "Own only the supplied exposure engine, local decision journal and relationship regression "
            "test. Exclude document parsing, Neon services, UI redesign and acceptance promotion."
        ),
        "files": [
            "site/business-intelligence/engine.mjs",
            "site/business-intelligence/decisions.mjs",
            "tests/business-relationship-evidence.test.mjs",
        ],
    },
    "Eastern_Axis_DS004_Source_Package.txt": {
        "id": "DS-004",
        "title": "Forecast performance and predictive intelligence",
        "baseline": MAIN_BASELINE,
        "assignment": (
            "Review the Brent walk-forward forecast and forecast-governance rules. Verify chronological "
            "evaluation, baseline comparison, uncertainty, append-only accountability, failed-result "
            "retention, decision-grade withholding and look-ahead prevention. Propose patches and tests; "
            "do not improve reported performance by rewriting historical results."
        ),
        "ownership": (
            "Own only the supplied forecast builder, governance validator and their tests. Exclude "
            "customer-specific cost claims, model inference services and acceptance promotion."
        ),
        "files": [
            "eastern-axis/scripts/forecast_brent.py",
            "eastern-axis/scripts/forecast_governance.py",
            "tests/test_brent_forecast.py",
            "tests/test_forecast_governance.py",
        ],
    },
}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=ROOT)


def source(commit: str, path: str) -> bytes:
    return git("show", f"{commit}:{path}")


def build(name: str, spec: dict) -> bytes:
    records = []
    bodies = []
    for path in spec["files"]:
        data = source(spec["baseline"], path)
        records.append({
            "path": path,
            "bytes": len(data),
            "gitBlobSha1": git("rev-parse", f"{spec['baseline']}:{path}").decode().strip(),
            "sha256": hashlib.sha256(data).hexdigest(),
        })
        text = data.decode("utf-8")
        bodies.append(f"BEGIN SOURCE FILE: {path}\n{text}{'' if text.endswith(chr(10)) else chr(10)}END SOURCE FILE: {path}\n")
    header = f"""EASTERN AXIS — {spec['id']} DEEPSEEK SOURCE PACKAGE
TITLE: {spec['title']}
BASELINE COMMIT: {spec['baseline']}

ASSIGNMENT
{spec['assignment']}

FILE OWNERSHIP EXCLUSIONS
{spec['ownership']}

REQUIRED HANDOFF
Return numbered findings with severity and exact source locations; accepted, modified, rejected or deferred observations; proposed unified diffs; corrected or new executable tests; expected behavior; unresolved evidence needs; and every command actually executed. Do not claim repository writes, test execution, CI, merge, deployment or production verification unless performed. Codex retains final engineering, integration, testing and release authority.

SOURCE INTEGRITY MANIFEST
{json.dumps(records, indent=2)}

"""
    return (header + "\n".join(bodies) + "END OF PACKAGE\n").encode("utf-8")


def main() -> None:
    for commit in {spec["baseline"] for spec in PACKAGES.values()}:
        if git("rev-parse", commit).decode().strip() != commit:
            raise SystemExit(f"baseline not available: {commit}")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, spec in PACKAGES.items():
        payload = build(name, spec)
        (OUTPUT / name).write_bytes(payload)
        print(name, len(payload), hashlib.sha256(payload).hexdigest())


if __name__ == "__main__":
    main()
