"""Local HTTP service: POST a URL, get structured JSON back.

Run:  python -m tlscoat.service [--port 45793]
Then: curl -X POST localhost:45793/fetch -d '{"url": "https://..."}'

Binds to 127.0.0.1 only. The point is that the fetch exits from
YOUR connection — residential egress is part of why this works.
Do not expose this port to the internet.
"""
from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from .client import TLScoat

COAT = TLScoat()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # quiet
        pass

    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"ok": True, "service": "tlscoat"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/fetch":
            self._send(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            req = json.loads(self.rfile.read(length) or b"{}")
            url = req["url"]
        except Exception:
            self._send(400, {"error": "expected JSON {\"url\": \"...\"}"})
            return
        try:
            page = COAT.fetch(url, referer=req.get("referer"))
        except Exception as exc:
            self._send(502, {"error": str(exc), "url": url})
            return
        self._send(200, {
            "url": page.url,
            "final_url": page.final_url,
            "status": page.status,
            "ok": page.ok,
            "html": page.html,
            "json_ld": page.json_ld,
            "embedded_json": page.embedded_json,
        })


def main() -> None:
    ap = argparse.ArgumentParser(description="TLScoat local fetch service")
    ap.add_argument("--port", type=int, default=45793)
    args = ap.parse_args()
    server = HTTPServer(("127.0.0.1", args.port), Handler)
    print(f"tlscoat listening on 127.0.0.1:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
