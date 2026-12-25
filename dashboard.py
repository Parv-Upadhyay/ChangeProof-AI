"""Loopback-only review dashboard for the fixed ChangeProof demo."""
import json
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from evaluation.additional import evaluate, replay as run_fixture
from verify import REVISIONS, TEST, blob
from analyze import report
from repair import SERVICE


def scenario_run(key):
    start = time.monotonic()
    analysis = report()
    analysis.pop("tests_executed", None)
    analysis.pop("candidate")
    analysis["potential_incompatibilities"] = []
    result = dict(scenario=key, analysis=analysis, mode="local-reviewed-only",
                  decision="Inconclusive", runs={})
    runs = result["runs"]
    if key == "changed_value":
        ref = REVISIONS["baseline"]
        original = blob(ref, SERVICE).decode()
        tests = blob(ref, TEST)
        runs["baseline"] = run_fixture(original, tests)
        if runs["baseline"].get("passed") == 5:
            candidate = original.replace('name="Demo User"', 'name="Unknown"')
            runs["candidate"] = run_fixture(candidate, tests)
            if runs["candidate"].get("checks", {}).get("test_users_contract"):
                result.update(decision="Blocked", reason="The response shape is unchanged, but the name assertion failed. Manual investigation required.")
    else:
        data = evaluate(key)
        runs["baseline"] = data["baseline"]
        row = data["scenarios"].get(key, {})
        for stage in ("candidate", "repaired"):
            if stage in row:
                runs[stage] = row[stage]
        result["decision"] = row.get("decision", "Inconclusive")
        if "strategy" in row:
            result["model"] = dict(input=row["input"], strategy=row["strategy"], calls=1)
        if "patch" in row:
            result.update(patch=row["patch"], proposal={"path": SERVICE})
    if result["decision"] == "Inconclusive":
        result["error"] = "Required evidence incomplete. Inspect the test logs."
    return dict(report=result, date=datetime.now(timezone.utc).isoformat(),
                seconds=round(time.monotonic()-start, 2))


def metrics():
    def summary(name):
        return json.loads((ROOT / "evaluation" / name).read_bytes())["summary"]
    def external(name):
        data = json.loads((ROOT / "evaluation" / name).read_bytes())
        return {key: data[key] for key in ("correct", "cases", "missed", "operations")}
    return {"before": summary("before.json"), "after": summary("results.json"),
            "first": external("external.json"), "repeat": external("external_recheck.json")}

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
    previous = snapshot()
    result = subprocess.run([sys.executable, "repair.py", "--local-reviewed"],
                            cwd=ROOT, capture_output=True, timeout=170)
    data = snapshot()
    if not data or data == previous or {"Repaired, ready for review": 0, "Blocked": 1,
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
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        assets = {"/playground": ("playground.html", "text/html"),
                  "/playground.js": ("playground.js", "text/javascript"),
                  "/": ("dashboard.html", "text/html"), "/dashboard.js": ("dashboard.js", "text/javascript")}
        if self.path == "/metrics":
            return self.send(metrics())
        if self.path == "/latest":
            try:
                return self.send(snapshot())
            except (OSError, ValueError):
                return self.send({"error": "Unreadable report"}, status=500)
        if self.path not in assets:
            return self.send_error(404)
        name, mime = assets[self.path]
        self.send((ROOT / name).read_bytes(), mime)

    def compare_specs(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 2_097_152:
                return self.send({"error": "Combined JSON must be within 2 MiB."}, status=413)
            self.connection.settimeout(8)
            raw = self.rfile.read(length)
            worker = subprocess.run([sys.executable, "-B", "playground.py"], cwd=ROOT,
                                    input=raw, capture_output=True, timeout=6, check=True)
            response = json.loads(worker.stdout)
        except (ValueError, OSError, subprocess.SubprocessError):
            return self.send({"error": "Comparison failed or exceeded the time limit."}, status=422)
        self.send(response, status=422 if "error" in response else 200)

    def do_POST(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if (self.path not in ("/run", "/compare") or self.headers.get("Host") != host
                or self.headers.get("Origin") != "http://" + host
                or self.headers.get("X-ChangeProof") != "demo"):
            return self.send_error(403)
        if self.path == "/compare":
            if not LOCK.acquire(False):
                return self.send({"error": "A run is already active"}, status=409)
            try:
                return self.compare_specs()
            finally:
                LOCK.release()
        scenario = self.headers.get("X-Scenario", "rename")
        if scenario not in ("rename", "required_query", "moved_route", "changed_value"):
            return self.send_error(400)
        if not LOCK.acquire(False):
            return self.send({"error": "A run is already active"}, status=409)
        try:
            self.send(replay() if scenario == "rename" else scenario_run(scenario))
        except (OSError, ValueError, subprocess.SubprocessError, KeyError):
            self.send({"error": "Execution failed. Showing previous evidence."}, status=500)
        finally:
            LOCK.release()


if __name__ == "__main__":
    print(f"Open http://127.0.0.1:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
