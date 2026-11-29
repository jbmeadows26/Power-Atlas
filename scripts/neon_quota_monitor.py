#!/usr/bin/env python3
"""Derive an evidence-labelled Neon transfer budget snapshot.

Consumes one authenticated Neon control-plane project record. It does not query
customer data and never infers a quota reset from the calendar alone.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path

DEFAULT_THRESHOLDS = (70.0, 85.0, 95.0, 100.0)
SERVICES = ["allied-sanctions", "energy-supply", "source-monitor"]
MAX_ACTIVE_OBSERVATIONS = 31
MAX_HISTORICAL_PERIODS = 12


def utc(value: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError("timestamp must be a string identifying UTC")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("timestamp must be valid ISO-8601 UTC") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError("timestamp must identify UTC")
    return parsed


def _integer(value: object, label: str, *, positive: bool = False) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < (1 if positive else 0):
        raise ValueError(f"{label} must be a {'positive' if positive else 'nonnegative'} integer")
    return value


def thresholds(value: str | None) -> tuple[float, float, float, float]:
    try:
        result = tuple(float(item) for item in (value.split(",") if value else DEFAULT_THRESHOLDS))
    except (TypeError, ValueError) as exc:
        raise ValueError("thresholds must be four increasing percentages ending at 100") from exc
    if (len(result) != 4 or not all(math.isfinite(item) for item in result)
            or not all(left < right for left, right in zip(result, result[1:]))
            or result[0] <= 0 or result[-1] != 100):
        raise ValueError("thresholds must be four strictly increasing finite percentages ending at 100")
    return result


def state(percent: float, levels: tuple[float, float, float, float]) -> str:
    if percent >= levels[3]: return "exhausted"
    if percent >= levels[2]: return "critical"
    if percent >= levels[1]: return "elevated"
    if percent >= levels[0]: return "advisory"
    return "normal"


def project_record(raw: dict) -> dict:
    value = raw.get("project", raw) if isinstance(raw, dict) else None
    if not isinstance(value, dict):
        raise ValueError("project metadata must be an object")
    return value


def _observation(item: object) -> dict:
    if not isinstance(item, dict) or set(item) != {"observedAt", "usedBytes"}:
        raise ValueError("invalid historical observation schema")
    stamp = item.get("observedAt")
    utc(stamp)
    used = _integer(item.get("usedBytes"), "historical usedBytes")
    return {"observedAt": stamp, "usedBytes": used}


def _observations(items: object) -> list[dict]:
    if not isinstance(items, list) or len(items) > MAX_ACTIVE_OBSERVATIONS:
        raise ValueError("invalid historical observation collection")
    result = [_observation(item) for item in items]
    for before, after in zip(result, result[1:]):
        if utc(after["observedAt"]) <= utc(before["observedAt"]):
            raise ValueError("historical observations must be strictly chronological")
    return result


def _period(item: object) -> dict:
    if not isinstance(item, dict):
        raise ValueError("invalid historical quota period")
    project_id, limit, reset_at = item.get("projectId"), item.get("limitBytes"), item.get("reportedResetAt")
    if not isinstance(project_id, str) or not project_id:
        raise ValueError("invalid historical project identity")
    _integer(limit, "historical limitBytes", positive=True)
    utc(reset_at)
    reason = item.get("closedReason")
    if reason not in {"confirmed-quota-reset", "changed-project", "changed-quota", "changed-quota-period", "counter-correction"}:
        raise ValueError("invalid historical quota-period disposition")
    return {"projectId": project_id, "limitBytes": limit, "reportedResetAt": reset_at,
            "closedReason": reason, "observations": _observations(item.get("observations"))}


def _previous(previous: dict | None) -> tuple[dict | None, list[dict]]:
    if previous is None:
        return None, []
    if not isinstance(previous, dict) or previous.get("schema") != "eastern-axis.infrastructure-health.v1":
        raise ValueError("invalid historical infrastructure-health input")
    project, quota = previous.get("project"), previous.get("quota")
    if not isinstance(project, dict) or not isinstance(project.get("id"), str) or not project["id"]:
        raise ValueError("invalid historical project identity")
    if not isinstance(quota, dict):
        raise ValueError("invalid historical quota identity")
    _integer(quota.get("limitBytes"), "historical limitBytes", positive=True)
    utc(quota.get("reportedResetAt"))
    active = {"projectId": project["id"], "limitBytes": quota["limitBytes"],
              "reportedResetAt": quota["reportedResetAt"],
              "observations": _observations(previous.get("observations"))}
    periods = previous.get("periodHistory", [])
    if not isinstance(periods, list) or len(periods) > MAX_HISTORICAL_PERIODS:
        raise ValueError("invalid historical quota-period ledger")
    return active, [_period(item) for item in periods]


def _close(periods: list[dict], active: dict, reason: str) -> list[dict]:
    if active["observations"]:
        periods.append({**active, "closedReason": reason})
    return periods[-MAX_HISTORICAL_PERIODS:]


def build(project: dict, observed_at: str, previous: dict | None = None,
          levels: tuple[float, float, float, float] = DEFAULT_THRESHOLDS,
          expected_project_id: str | None = None) -> dict:
    observed = utc(observed_at)
    project_id = project.get("id")
    if not isinstance(project_id, str) or not project_id:
        raise ValueError("project metadata lacks a project identity")
    if expected_project_id is not None and project_id != expected_project_id:
        raise ValueError("control-plane response does not match the expected project")
    used = _integer(project.get("data_transfer_bytes"), "data_transfer_bytes")
    limit = _integer(project.get("settings", {}).get("quota", {}).get("data_transfer_bytes"), "quota limit", positive=True)
    reset_at = project.get("quota_reset_at")
    utc(reset_at)
    levels = thresholds(",".join(str(item) for item in levels))
    active, periods = _previous(previous)
    identity_event = None
    counter_event = "initial-observation"
    reset_verified = False

    if active:
        if active["projectId"] != project_id: identity_event = "changed-project"
        elif active["limitBytes"] != limit: identity_event = "changed-quota"
        elif active["reportedResetAt"] != reset_at:
            identity_event = "changed-quota-period"
            if (active["observations"] and used < active["observations"][-1]["usedBytes"]
                    and observed >= utc(active["reportedResetAt"])):
                reset_verified = True
                counter_event = "confirmed-quota-reset"
        if identity_event:
            periods = _close(periods, active, counter_event if reset_verified else identity_event)
            active = None

    observations = list(active["observations"] if active else [])
    if observations:
        last = observations[-1]
        last_at = utc(last["observedAt"])
        if observed < last_at:
            raise ValueError("observed_at precedes the latest historical observation")
        if observed == last_at:
            if used != last["usedBytes"]:
                raise ValueError("conflicting counters share the same observation timestamp")
            counter_event = "duplicate-observation"
        elif used < last["usedBytes"]:
            reset_verified = observed >= utc(active["reportedResetAt"])
            counter_event = "confirmed-quota-reset" if reset_verified else "counter-correction"
            periods = _close(periods, active, counter_event)
            observations = []
        elif used == last["usedBytes"]:
            counter_event = "measured-zero-growth"
        else:
            counter_event = "counter-increase"

    current = {"observedAt": observed_at, "usedBytes": used}
    if not observations or observations[-1] != current:
        observations.append(current)
    observations = observations[-MAX_ACTIVE_OBSERVATIONS:]

    daily_growth = None
    growth_state = "unavailable"
    exhaustion = None
    if len(observations) >= 2:
        first, last = observations[0], observations[-1]
        days = (utc(last["observedAt"]) - utc(first["observedAt"])).total_seconds() / 86400
        delta = last["usedBytes"] - first["usedBytes"]
        if days > 0 and delta >= 0:
            daily_growth = delta / days
            growth_state = "measured-zero" if daily_growth == 0 else "measured-positive"
            if daily_growth > 0 and used < limit:
                exhaustion = datetime.fromtimestamp(observed.timestamp() + (limit-used)/daily_growth*86400,
                                                     timezone.utc).isoformat().replace("+00:00", "Z")
    percent = used * 100 / limit
    report = {
        "schema": "eastern-axis.infrastructure-health.v1", "observedAt": observed_at,
        "source": "Authenticated Neon control-plane project metadata; no customer database query.",
        "project": {"id": project_id, "name": project.get("name")},
        "quota": {"usedBytes": used, "limitBytes": limit, "remainingBytes": max(0, limit-used),
                  "percentUsed": round(percent, 3), "state": state(percent, levels),
                  "reportedResetAt": reset_at, "resetVerified": reset_verified,
                  "periodIdentity": f"{project_id}:{limit}:{reset_at}"},
        "thresholds": dict(zip(("advisory", "elevated", "critical", "exhausted"), levels)),
        "growth": {"dailyBytes": round(daily_growth, 2) if daily_growth is not None else None,
                   "state": growth_state, "expectedExhaustionAt": exhaustion,
                   "basis": "Requires two chronological observations in one project/quota period; measured zero is distinct from unavailable."},
        "observationAssessment": {"counterEvent": counter_event, "identityEvent": identity_event,
                                  "counterDecreased": counter_event in {"counter-correction", "confirmed-quota-reset"}},
        "availability": {"status": "unavailable" if used >= limit else "not-probed",
                         "affectedServices": SERVICES if used >= limit else [],
                         "reason": "Transfer quota exhausted" if used >= limit else "Endpoint availability requires a separate bounded probe."},
        "observations": observations, "periodHistory": periods,
        "limitations": ["The free plan does not expose daily branch-consumption telemetry; per-query byte attribution is unavailable.",
                        "The reported reset timestamp is an expectation until a later control-plane observation confirms restored capacity."],
    }
    if isinstance(previous, dict) and "measurements" in previous:
        report["measurements"] = previous["measurements"]
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-json", type=Path, required=True)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--observed-at", required=True)
    parser.add_argument("--expected-project-id")
    parser.add_argument("--thresholds")
    args = parser.parse_args()
    raw = json.loads(args.project_json.read_text())
    previous = json.loads(args.previous.read_text()) if args.previous and args.previous.exists() else None
    report = build(project_record(raw), args.observed_at, previous, thresholds(args.thresholds), args.expected_project_id)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["quota"], sort_keys=True))


if __name__ == "__main__":
    main()
