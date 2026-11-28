#!/usr/bin/env python3
"""Derive a low-overhead, evidence-labelled Neon transfer budget snapshot.

The script consumes Neon control-plane project metadata. It never estimates a
successful reset from the calendar and never queries customer data.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path


DEFAULT_THRESHOLDS = (70.0, 85.0, 95.0, 100.0)
SERVICES = ["allied-sanctions", "energy-supply", "source-monitor"]


def utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError("timestamp must identify UTC")
    return parsed


def thresholds(value: str | None) -> tuple[float, float, float, float]:
    result = tuple(float(item) for item in (value.split(",") if value else DEFAULT_THRESHOLDS))
    if len(result) != 4 or tuple(sorted(result)) != result or result[0] <= 0 or result[-1] != 100:
        raise ValueError("thresholds must be four increasing percentages ending at 100")
    return result


def state(percent: float, levels: tuple[float, float, float, float]) -> str:
    if percent >= levels[3]: return "exhausted"
    if percent >= levels[2]: return "critical"
    if percent >= levels[1]: return "elevated"
    if percent >= levels[0]: return "advisory"
    return "normal"


def project_record(raw: dict) -> dict:
    value = raw.get("project", raw)
    if not isinstance(value, dict):
        raise ValueError("project metadata must be an object")
    return value


def build(project: dict, observed_at: str, previous: dict | None = None,
          levels: tuple[float, float, float, float] = DEFAULT_THRESHOLDS) -> dict:
    observed = utc(observed_at)
    used = project.get("data_transfer_bytes")
    limit = project.get("settings", {}).get("quota", {}).get("data_transfer_bytes")
    reset_at = project.get("quota_reset_at")
    if not isinstance(used, int) or used < 0 or not isinstance(limit, int) or limit <= 0:
        raise ValueError("project metadata lacks a valid transfer counter or quota")
    utc(reset_at)
    percent = used * 100 / limit
    observations = []
    reset_verified = False
    if isinstance(previous, dict):
        for item in previous.get("observations", []):
            if isinstance(item, dict) and isinstance(item.get("observedAt"), str) and isinstance(item.get("usedBytes"), int):
                observations.append({"observedAt": item["observedAt"], "usedBytes": item["usedBytes"]})
        prior_reset = previous.get("quota", {}).get("reportedResetAt")
        if observations and used < observations[-1]["usedBytes"] and isinstance(prior_reset, str) and observed >= utc(prior_reset):
            reset_verified = True
            observations = []
    current = {"observedAt": observed_at, "usedBytes": used}
    if not observations or observations[-1] != current:
        observations.append(current)
    observations = observations[-31:]
    daily_growth = None
    exhaustion = None
    if len(observations) >= 2:
        first, last = observations[0], observations[-1]
        days = (utc(last["observedAt"]) - utc(first["observedAt"])).total_seconds() / 86400
        if days > 0:
            daily_growth = max(0.0, (last["usedBytes"] - first["usedBytes"]) / days)
            if 0 < daily_growth and used < limit:
                exhaustion = datetime.fromtimestamp(observed.timestamp() + (limit-used)/daily_growth*86400, timezone.utc).isoformat().replace("+00:00", "Z")
    return {
        "schema": "eastern-axis.infrastructure-health.v1",
        "observedAt": observed_at,
        "source": "Authenticated Neon control-plane project metadata; no customer database query.",
        "project": {"id": project.get("id"), "name": project.get("name")},
        "quota": {
            "usedBytes": used, "limitBytes": limit, "remainingBytes": max(0, limit-used),
            "percentUsed": round(percent, 3), "state": state(percent, levels),
            "reportedResetAt": reset_at, "resetVerified": reset_verified,
        },
        "thresholds": {"advisory": levels[0], "elevated": levels[1], "critical": levels[2], "exhausted": levels[3]},
        "growth": {"dailyBytes": round(daily_growth, 2) if daily_growth is not None else None,
                   "expectedExhaustionAt": exhaustion,
                   "basis": "Requires at least two control-plane observations; unavailable values are not zero."},
        "availability": {"status": "unavailable" if used >= limit else "not-probed",
                         "affectedServices": SERVICES if used >= limit else [],
                         "reason": "Transfer quota exhausted" if used >= limit else "Endpoint availability requires a separate bounded probe."},
        "observations": observations,
        "limitations": [
            "The free plan does not expose daily branch-consumption telemetry; per-query byte attribution is unavailable.",
            "The reported reset timestamp is an expectation until a later control-plane observation confirms restored capacity.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-json", type=Path, required=True)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--observed-at", required=True)
    parser.add_argument("--thresholds")
    args = parser.parse_args()
    raw = json.loads(args.project_json.read_text())
    previous = json.loads(args.previous.read_text()) if args.previous and args.previous.exists() else None
    report = build(project_record(raw), args.observed_at, previous, thresholds(args.thresholds))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["quota"], sort_keys=True))


if __name__ == "__main__":
    main()
