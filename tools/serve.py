#!/usr/bin/env python3
"""Serve src/ on localhost so clipboard APIs work (Firefox/Chrome/Edge)."""

from __future__ import annotations

import argparse
import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
METAR_UPSTREAM = "https://aviationweather.gov/api/data/metar"


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        self.send_header("Permissions-Policy", "clipboard-read=*, clipboard-write=*")
        self.send_header("Referrer-Policy", "no-referrer")
        super().end_headers()

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/api/metar":
            self._proxy_metar(parsed.query)
            return
        super().do_GET()

    def log_message(self, fmt: str, *args: object) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _proxy_metar(self, query: str) -> None:
        ids = parse_qs(query).get("ids", ["KJFK"])[0]
        url = f"{METAR_UPSTREAM}?ids={ids}&format=json&hours=1"
        req = Request(url, headers={"User-Agent": "onebox/0.1"})
        try:
            with urlopen(req, timeout=12) as resp:  # noqa: S310
                body = resp.read()
                status = resp.status
                content_type = resp.headers.get("Content-Type", "application/json")
        except HTTPError as exc:
            body = exc.read()
            status = exc.code
            content_type = "application/json"
        except URLError as exc:
            payload = json.dumps({"error": str(exc.reason)}).encode("utf-8")
            self.send_response(502)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> int:
    parser = argparse.ArgumentParser(description="Serve Onebox locally.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    handler = partial(Handler, directory=str(SRC))
    httpd = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"Onebox http://{args.host}:{args.port}/", flush=True)
    print("Clipboard APIs need this localhost origin (not file://).", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstop", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
