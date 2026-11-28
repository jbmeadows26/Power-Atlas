#!/usr/bin/env python3
"""Perform one bounded public availability probe before a release recovery."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import urllib.error
import urllib.request


ROUTES = ("/api/_healthcheck", "/api/allied-sanctions/RU", "/api/energy-supply/RU", "/api/source-monitor")


def utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError("timestamp must identify UTC")
    return parsed


def probe(base: str, now: str, not_before: str, timeout: int = 20) -> dict:
    current, earliest = utc(now), utc(not_before)
    report = {"schema": "eastern-axis.release-recovery-probe.v1", "checkedAt": now,
              "notBefore": not_before, "routes": [], "status": "blocked"}
    if current < earliest:
        report["reason"] = "Expected quota reset time has not passed; no service request was sent."
        return report
    for route in ROUTES:
        request = urllib.request.Request(base.rstrip("/") + route, headers={"Accept": "application/json", "Origin": "https://jbmeadows26.github.io"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read(4096)
                status = response.status
        except urllib.error.HTTPError as exc:
            status, raw = exc.code, exc.read(4096)
        except Exception as exc:
            report["routes"].append({"route": route, "status": -1, "error": type(exc).__name__})
            continue
        valid_json = False
        try: valid_json = isinstance(json.loads(raw), dict)
        except Exception: pass
        report["routes"].append({"route": route, "status": status, "validJsonObject": valid_json, "bytesRead": len(raw)})
    report["status"] = "recovered" if len(report["routes"]) == len(ROUTES) and all(item["status"] == 200 and item["validJsonObject"] for item in report["routes"]) else "unavailable"
    report["reason"] = "All bounded recovery probes passed." if report["status"] == "recovered" else "At least one required public service remains unavailable; deployment was not requested."
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--now", required=True)
    parser.add_argument("--not-before", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = probe(args.base, args.now, args.not_before)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["status"], result["reason"])
    raise SystemExit(0 if result["status"] == "recovered" else 3)


if __name__ == "__main__":
    main()
