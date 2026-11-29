import io
import json
import socket
import unittest
from email.message import Message
from urllib.error import HTTPError, URLError

from scripts.neon_release_recovery import ORIGIN, ROUTES, probe

PAYLOADS = {"health": {"message": "Success", "service": "Eastern Axis"},
            "sanctions": {"scope": "RU", "sources": [], "policy": "Public source summaries."},
            "energy": {"code": "RU", "status": "reported", "indicators": [{"id": "oil"}]},
            "source-monitor": {"feeds": [], "records": [], "mode": "Official metadata"}}


class Response:
    def __init__(self, url, payload, status=200, length=True, cors=ORIGIN):
        self.status, self.url = status, url
        self.raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.headers = Message()
        if length: self.headers["Content-Length"] = str(len(self.raw))
        if cors is not None: self.headers["Access-Control-Allow-Origin"] = cors
    def read(self, limit=-1): return self.raw if limit < 0 else self.raw[:limit]
    def geturl(self): return self.url
    def __enter__(self): return self
    def __exit__(self, *_): return False


class Opener:
    def __init__(self, factory): self.factory, self.calls = factory, []
    def open(self, request, timeout):
        self.calls.append((request.full_url, timeout))
        return self.factory(request, len(self.calls) - 1)


def healthy(request, index):
    _, _, kind = ROUTES[index]
    return Response(request.full_url, PAYLOADS[kind])


class RecoveryProbeTests(unittest.TestCase):
    def test_no_request_occurs_before_expected_reset(self):
        opener = Opener(healthy)
        report = probe("https://example.neon.tech", "2026-11-30T23:59:59Z", "2026-12-01T00:00:00Z", opener=opener)
        self.assertEqual(opener.calls, []); self.assertEqual(report["status"], "blocked")

    def test_all_endpoint_contracts_are_required(self):
        report = probe("https://example.neon.tech", "2026-12-01T00:00:01Z", "2026-12-01T00:00:00Z", opener=Opener(healthy))
        self.assertEqual(report["status"], "recovered"); self.assertTrue(all(item["contractValid"] for item in report["routes"]))

    def test_legitimate_json_larger_than_4096_is_accepted(self):
        def large(request, index):
            _, _, kind = ROUTES[index]; payload = dict(PAYLOADS[kind]); payload["padding"] = "x" * 8000
            return Response(request.full_url, payload)
        report = probe("https://example.neon.tech", "2026-12-01T00:00:01Z", "2026-12-01T00:00:00Z", opener=Opener(large))
        self.assertEqual(report["status"], "recovered"); self.assertTrue(all(item["bytesRead"] > 4096 for item in report["routes"]))

    def test_oversized_malformed_and_length_mismatch_fail_closed(self):
        def bad_length(request, _):
            response = Response(request.full_url, PAYLOADS["health"]); response.headers.replace_header("Content-Length", str(len(response.raw) + 1)); return response
        cases = (lambda request, i: Response(request.full_url, b'{' + b'x' * (ROUTES[i][1] + 1), length=False),
                 lambda request, i: Response(request.full_url, b'{bad'), bad_length)
        for factory in cases:
            report = probe("https://example.neon.tech", "2026-12-01T00:00:01Z", "2026-12-01T00:00:00Z", opener=Opener(factory))
            self.assertEqual(report["status"], "unavailable")
            self.assertTrue(all(item.get("errorClass") in {"response-oversized", "malformed-json", "response-length"} for item in report["routes"]))

    def test_redirect_cors_and_arbitrary_json_do_not_establish_recovery(self):
        factories = (lambda request, _: Response("https://other.invalid/api", PAYLOADS["health"]),
                     lambda request, _: Response(request.full_url, PAYLOADS["health"], cors="https://other.invalid"),
                     lambda request, _: Response(request.full_url, {"ok": True}))
        for factory in factories:
            report = probe("https://example.neon.tech", "2026-12-01T00:00:01Z", "2026-12-01T00:00:00Z", opener=Opener(factory))
            self.assertEqual(report["status"], "unavailable")

    def test_http_timeout_dns_and_transport_failures_are_separate_and_sanitized(self):
        errors = ((HTTPError("https://secret.invalid/path?token=x", 503, "bad", {}, io.BytesIO()), "http"),
                  (TimeoutError("https://secret.invalid/token"), "timeout"),
                  (URLError(socket.gaierror("secret host")), "dns"),
                  (URLError(OSError("secret transport")), "transport"))
        for error, expected in errors:
            report = probe("https://example.neon.tech", "2026-12-01T00:00:01Z", "2026-12-01T00:00:00Z", opener=Opener(lambda *_: (_ for _ in ()).throw(error)))
            self.assertTrue(all(item["errorClass"] == expected for item in report["routes"])); self.assertNotIn("secret", json.dumps(report))

    def test_overall_deadline_prevents_unbounded_requests(self):
        clock = iter((0, 0, 50, 50, 50, 50, 50, 50))
        report = probe("https://example.neon.tech", "2026-12-01T00:00:01Z", "2026-12-01T00:00:00Z", overall_timeout=45,
                       opener=Opener(healthy), monotonic=lambda: next(clock))
        self.assertEqual(report["status"], "unavailable"); self.assertTrue(any(item.get("errorClass") == "overall-timeout" for item in report["routes"]))


if __name__ == "__main__": unittest.main()
