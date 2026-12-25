"""Loopback-only review dashboard for the fixed ChangeProof demo."""
import json
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PORT = 8765
LOCK = threading.Lock()


def snapshot():
    file = ROOT / "repair_evidence.json"
    if not file.exists():
        return None
    return dict(report=json.loads(file.read_bytes()),
                date=datetime.fromtimestamp(file.stat().st_mtime, timezone.utc).isoformat())


def replay():
    start = time.monotonic()
    result = subprocess.run([sys.executable, "repair.py", "--local-reviewed"],
                            cwd=ROOT, capture_output=True, timeout=170)
    data = snapshot()
    if not data or {"Repaired, ready for review": 0, "Blocked": 1,
                    "Inconclusive": 2}.get(data["report"]["decision"]) != result.returncode:
        raise ValueError("Runner failed")
    data["seconds"] = round(time.monotonic() - start, 2)
    return data


class Handler(BaseHTTPRequestHandler):
    def send(self, data, mime="application/json", status=200):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        assets = {"/": ("dashboard.html", "text/html"), "/dashboard.js": ("dashboard.js", "text/javascript")}
        if self.path == "/latest":
            try:
                return self.send(snapshot())
            except (OSError, ValueError):
                return self.send({"error": "Unreadable report"}, status=500)
        if self.path not in assets:
            return self.send_error(404)
        name, mime = assets[self.path]
        self.send((ROOT / name).read_bytes(), mime)

    def do_POST(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if (self.path != "/run" or self.headers.get("Host") != host
                or self.headers.get("Origin") != "http://" + host
                or self.headers.get("X-ChangeProof") != "demo"):
            return self.send_error(403)
        if not LOCK.acquire(False):
            return self.send({"error": "A run is already active"}, status=409)
        try:
            self.send(replay())
        except (OSError, ValueError, subprocess.SubprocessError, KeyError):
            self.send({"error": "Execution failed. Showing previous evidence."}, status=500)
        finally:
            LOCK.release()


if __name__ == "__main__":
    print(f"Open http://127.0.0.1:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
