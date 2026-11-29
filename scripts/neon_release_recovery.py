#!/usr/bin/env python3
"""Perform one bounded, contract-aware public availability recovery probe."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

ORIGIN = "https://jbmeadows26.github.io"
ROUTES = (
    ("/api/_healthcheck", 8 * 1024, "health"),
    ("/api/allied-sanctions/RU", 256 * 1024, "sanctions"),
    ("/api/energy-supply/RU", 256 * 1024, "energy"),
    ("/api/source-monitor", 256 * 1024, "source-monitor"),
)


def utc(value: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError("timestamp must identify UTC")
    try: parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc: raise ValueError("timestamp must identify UTC") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError("timestamp must identify UTC")
    return parsed


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _base(value: str) -> str:
    parsed = urllib.parse.urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("probe base must be a credential-free HTTPS origin")
    if parsed.path not in ("", "/"):
        raise ValueError("probe base must not contain a path")
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, "", "", ""))


def _diagnostic(exc: Exception) -> dict:
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return {"errorClass": "timeout", "diagnostic": "request deadline exceeded"}
    if isinstance(exc, ssl.SSLError):
        return {"errorClass": "tls", "diagnostic": "TLS validation failed"}
    if isinstance(exc, urllib.error.URLError):
        reason = exc.reason
        if isinstance(reason, (TimeoutError, socket.timeout)):
            return {"errorClass": "timeout", "diagnostic": "request deadline exceeded"}
        if isinstance(reason, ssl.SSLError):
            return {"errorClass": "tls", "diagnostic": "TLS validation failed"}
        if isinstance(reason, socket.gaierror):
            return {"errorClass": "dns", "diagnostic": "host resolution failed"}
        return {"errorClass": "transport", "diagnostic": "public endpoint request failed"}
    return {"errorClass": "transport", "diagnostic": type(exc).__name__[:60]}


def _read(response, limit: int) -> tuple[bytes | None, dict | None]:
    declared = response.headers.get("Content-Length") if getattr(response, "headers", None) else None
    if declared is not None:
        try: expected = int(declared)
        except (TypeError, ValueError): return None, {"errorClass": "response-length", "diagnostic": "invalid Content-Length"}
        if expected < 0: return None, {"errorClass": "response-length", "diagnostic": "invalid Content-Length"}
        if expected > limit: return None, {"errorClass": "response-oversized", "diagnostic": "declared response exceeds route limit"}
    else:
        expected = None
    raw = response.read(limit + 1)
    if len(raw) > limit:
        return None, {"errorClass": "response-oversized", "diagnostic": "response exceeds route limit"}
    if expected is not None and len(raw) != expected:
        return None, {"errorClass": "response-length", "diagnostic": "response length does not match Content-Length"}
    return raw, None


def _contract(kind: str, payload: object) -> str | None:
    if not isinstance(payload, dict): return "response must be a JSON object"
    if kind == "health":
        return None if payload.get("message") == "Success" and payload.get("service") == "Eastern Axis" else "health response contract mismatch"
    if kind == "sanctions":
        sources = payload.get("sources")
        return None if payload.get("scope") == "RU" and isinstance(sources, list) and all(isinstance(x, dict) for x in sources) and isinstance(payload.get("policy"), str) else "sanctions response contract mismatch"
    if kind == "energy":
        indicators = payload.get("indicators")
        valid_status = payload.get("status") in {"unavailable", "reported", "no-country-match"}
        return None if payload.get("code") == "RU" and valid_status and isinstance(indicators, list) and indicators and all(isinstance(x, dict) for x in indicators) else "energy response contract mismatch"
    if kind == "source-monitor":
        return None if isinstance(payload.get("feeds"), list) and isinstance(payload.get("records"), list) and isinstance(payload.get("mode"), str) else "source-monitor response contract mismatch"
    return "unknown endpoint contract"


def probe(base: str, now: str, not_before: str, timeout: int = 12, overall_timeout: int = 45,
          opener=None, monotonic=time.monotonic) -> dict:
    current, earliest = utc(now), utc(not_before)
    origin = _base(base)
    report = {"schema": "eastern-axis.release-recovery-probe.v1", "checkedAt": now,
              "notBefore": not_before, "routes": [], "status": "blocked"}
    if current < earliest:
        report["reason"] = "Expected quota reset time has not passed; no service request was sent."
        return report
    client = opener or urllib.request.build_opener(_NoRedirect())
    started = monotonic()
    for route, limit, kind in ROUTES:
        remaining = overall_timeout - (monotonic() - started)
        if remaining <= 0:
            report["routes"].append({"route": route, "status": -1, "errorClass": "overall-timeout", "diagnostic": "overall probe deadline exceeded"})
            continue
        request = urllib.request.Request(origin + route, headers={"Accept": "application/json", "Origin": ORIGIN})
        item = {"route": route, "status": -1, "responseLimitBytes": limit}
        try:
            with client.open(request, timeout=min(timeout, max(0.1, remaining))) as response:
                item["status"] = response.status
                final = urllib.parse.urlsplit(response.geturl())
                requested = urllib.parse.urlsplit(request.full_url)
                if (final.scheme, final.netloc, final.path) != (requested.scheme, requested.netloc, requested.path):
                    item.update(errorClass="redirect", diagnostic="redirected response rejected")
                    report["routes"].append(item); continue
                if response.headers.get("Access-Control-Allow-Origin") != ORIGIN:
                    item.update(errorClass="cors", diagnostic="Pages origin is not permitted")
                    report["routes"].append(item); continue
                raw, error = _read(response, limit)
                if error:
                    item.update(error); report["routes"].append(item); continue
        except urllib.error.HTTPError as exc:
            item.update(status=exc.code, errorClass="http", diagnostic=f"HTTP {exc.code}")
            report["routes"].append(item); continue
        except Exception as exc:
            item.update(_diagnostic(exc)); report["routes"].append(item); continue
        item["bytesRead"] = len(raw)
        try: payload = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError):
            item.update(errorClass="malformed-json", diagnostic="response is not valid JSON")
            report["routes"].append(item); continue
        mismatch = _contract(kind, payload)
        if item["status"] != 200:
            item.update(errorClass="http", diagnostic=f"HTTP {item['status']}")
        elif mismatch:
            item.update(errorClass="contract", diagnostic=mismatch)
        else:
            item["contractValid"] = True
        report["routes"].append(item)
    passed = len(report["routes"]) == len(ROUTES) and all(item.get("status") == 200 and item.get("contractValid") is True for item in report["routes"])
    report["status"] = "recovered" if passed else "unavailable"
    report["reason"] = "All bounded endpoint contracts passed." if passed else "At least one required public endpoint contract failed; deployment was not requested."
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--now", required=True)
    parser.add_argument("--not-before", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=12)
    parser.add_argument("--overall-timeout", type=int, default=45)
    args = parser.parse_args()
    if not 1 <= args.timeout <= 30 or not 4 <= args.overall_timeout <= 90:
        raise SystemExit("invalid bounded timeout policy")
    result = probe(args.base, args.now, args.not_before, args.timeout, args.overall_timeout)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["status"], result["reason"])
    raise SystemExit(0 if result["status"] == "recovered" else 3)


if __name__ == "__main__":
    main()
