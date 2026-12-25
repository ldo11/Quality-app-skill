#!/usr/bin/env python3
"""Minimal zero-dependency HTTP demo server for TaskBoard performance smoke tests.

Listens on 127.0.0.1 only (safe local/CI target). Never expose publicly.

Usage:
    python3 examples/demo-app/server.py --port 8089
"""

from __future__ import annotations

import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_LOCK = threading.Lock()
_TASKS = [
    {"id": f"task-{i:03d}", "title": f"Demo task {i}", "status": "todo"}
    for i in range(1, 21)
]


class DemoHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/api/health":
            self._send_json(200, {"status": "ok"})
            return
        if self.path.startswith("/api/tasks"):
            with _LOCK:
                items = list(_TASKS[:20])
            self._send_json(200, {"items": items, "count": len(items)})
            return
        self._send_json(404, {"error": "not found"})

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        # Keep perf smoke output clean and quiet.
        return


def main() -> int:
    parser = argparse.ArgumentParser(description="Local-only TaskBoard demo HTTP server.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=8089, help="Bind port (default: 8089).")
    args = parser.parse_args()
    if args.host not in {"127.0.0.1", "localhost"}:
        raise SystemExit("Refusing to bind demo server to a non-loopback address.")
    server = ThreadingHTTPServer((args.host, args.port), DemoHandler)
    print(f"TaskBoard demo server listening on http://{args.host}:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
