#!/usr/bin/env python3
"""Emit bounded CI evidence after an entire foundation workflow succeeds.

The artifact is deliberately not an acceptance-registry mutation.  It records
what an exact candidate execution established and the production/customer
evidence it did not establish.  GitHub Actions invokes this only after every
listed suite in the selected profile has completed successfully.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re

SCHEMA = "eastern-axis.foundation-ci-evidence.v1"
PROFILES = {
    "business": {
        "requirements": ["EA-004", "EA-006", "EA-007", "EA-008"],
        "suites": [
            "business unit and integration tests",
            "TXT/CSV/PDF/XLSX local document browser workflows",
            "individual fact review and entity approval workflows",
            "relational twin edit, relationship and encrypted document-to-twin workflows",
            "decision draft, Command Center and public-case browser regressions",
            "Chromium and WebKit at 320, 390 and 1280 CSS pixels",
        ],
        "gates": ["G02", "G05", "G06", "G07", "G08", "G10"],
        "limitations": (
            "CI uses isolated fixtures and a local candidate server. It does not establish "
            "current production behavior, an actual customer document, real pilot participation, "
            "commercial value, or universal network isolation."
        ),
    },
    "vault": {
        "requirements": ["EA-005"],
        "suites": [
            "authenticated vault envelope unit tests",
            "business encrypted save, reload, export, import, incorrect-passphrase and deletion workflows",
            "personal encrypted storage workflow",
            "private model policy and network-isolation workflow",
            "Chromium and WebKit browser execution",
        ],
        "gates": ["G02", "G05", "G06", "G07", "G08", "G10"],
        "limitations": (
            "CI uses isolated fixtures and local browser storage. It does not establish current "
            "production behavior, recovery on every browser/device, commercial readiness or an "
            "absolute security guarantee."
        ),
    },
}


def build(profile: str, commit: str, run_url: str, executed_at: str) -> dict:
    if profile not in PROFILES:
        raise ValueError("unknown evidence profile")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("commit must be a full lowercase Git SHA")
    if not re.fullmatch(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/actions/runs/[0-9]+", run_url):
        raise ValueError("run URL must identify one GitHub Actions execution")
    try:
        parsed = datetime.fromisoformat(executed_at.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError("executed-at must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError("executed-at must identify UTC")
    policy = PROFILES[profile]
    return {
        "schema": SCHEMA,
        "stage": "ci",
        "result": "passed",
        "profile": profile,
        "commit": commit,
        "executedAt": executed_at,
        "artifact": run_url,
        "suites": policy["suites"],
        "candidateAssessments": [
            {
                "requirementId": requirement,
                "gateIds": policy["gates"],
                "maximumState": "Partial",
                "reason": "Exact candidate CI execution completed; production and real-customer evidence remain separate.",
            }
            for requirement in policy["requirements"]
        ],
        "limitations": policy["limitations"],
        "promotionPolicy": (
            "This artifact is evidence input only. It never edits the canonical registry and cannot "
            "establish deployed, production or commercial verification."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=sorted(PROFILES), required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--run-url", required=True)
    parser.add_argument("--executed-at", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    evidence = build(args.profile, args.commit, args.run_url, args.executed_at)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"profile": args.profile, "commit": args.commit, "result": "passed"}))


if __name__ == "__main__":
    main()
