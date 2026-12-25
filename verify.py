"""Replay only the reviewed ChangeProof fixture pair."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

from analyze import ROOT, report

REVISIONS = {
    "baseline": "4c9d9e279ab658eea16eb74896583c27604b4fd2",
    "candidate": "cf6a606af6df2334d785137415be58552605102c",
}
TEST = "trusted_tests/test_services.py"
IMAGE = "changeproof-fixture:local"
PYTEST = ["-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short",
          "--disable-warnings", "--junitxml=results.xml", TEST]


DIGESTS = {
    (REVISIONS["baseline"], "demo/services.py"): "3d63fd3e573402eaeb1cb7d36f649e37cd80203914f24e78b691538c72f0357b",
    (REVISIONS["candidate"], "demo/services.py"): "e3fe49965ecf956cc0201a1294d7531c3563da858e9d98de6ba593dc76a4f164",
}
for revision in REVISIONS.values():
    DIGESTS[revision, TEST] = "c3df9a6c51b335124d4693ab7c800516e71a65a982d5f66669a31c6110b5545c"


def blob(revision, path):
    expected = DIGESTS.get((revision, path))
    if expected is None:
        raise ValueError("Unknown fixture")
    if (ROOT / "fixtures").is_dir():
        data = (ROOT / "fixtures" / revision / path).read_bytes()
    else:
        data = subprocess.check_output(
            ["git", "--no-replace-objects", "show", revision + ":" + path],
            cwd=ROOT, timeout=10, stderr=subprocess.PIPE)
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Fixture checksum mismatch")
    return data


def parse_results(xml, code, expected=5):
    if code not in (0, 1):
        return {"error": f"Runner exited with code {code}"}
    cases = {}
    for case in ET.fromstring(xml).iter("testcase"):
        name = case.attrib["name"]
        if name in cases or case.find("error") is not None or case.find("skipped") is not None:
            return {"error": "Duplicate, errored or skipped check"}
        failure = case.find("failure")
        cases[name] = None if failure is None else re.sub(r"object at 0x[0-9a-fA-F]+", "object at [address]", (failure.text or "Assertion failed")[:1200])
    if len(cases) != expected or bool(code) != any(v is not None for v in cases.values()):
        return {"error": "Incomplete or inconsistent test evidence"}
    return {"exit_code": code, "checks": cases,
            "passed": sum(v is None for v in cases.values()), "failed": sum(v is not None for v in cases.values())}


def decision(baseline, candidate):
    if baseline.get("exit_code") != 0 or "error" in candidate:
        return "Inconclusive"
    if baseline["checks"].keys() != candidate["checks"].keys():
        return "Inconclusive"
    return "Blocked" if candidate["failed"] else "Ready for review"


def execute(folder, local, versioned=False):
    args = PYTEST + (['test_versioned.py'] if versioned else [])
    if local:
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "PATH", "LANG") if k in os.environ}
        env.update(PYTHONPATH=str(ROOT / ".deps"), PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
                   TMP=str(folder), TEMP=str(folder), TMPDIR=str(folder))
        cmd = [sys.executable, "-B", "-s", *args]
    else:
        env = None
        cmd = ["docker", "run", "--rm", "--pull=never", "--network=none", "--read-only",
               "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user=65534:65534",
               "--memory=384m", "--cpus=1", "--pids-limit=64", "--tmpfs=/tmp:size=32m",
               "--mount", f"type=bind,src={folder},dst=/fixture,readonly",
               "-w", "/fixture", IMAGE, "python", "-B", "/worker.py",
               *[arg.replace("=results.xml", "=/tmp/report.xml") for arg in args[2:]]]
    try:
        proc = subprocess.run(cmd, cwd=folder, env=env, capture_output=True, timeout=45)
        if proc.returncode not in (0, 1):
            return {"error": f"Runner exited with code {proc.returncode}"}
        xml = (folder / "results.xml").read_bytes() if local else proc.stdout
        return parse_results(xml, proc.returncode, 8 if versioned else 5)
    except subprocess.TimeoutExpired:
        return {"error": "Test timeout after 45 seconds"}
    except (ET.ParseError, KeyError, OSError) as exc:
        return {"error": f"Missing or invalid results ({type(exc).__name__})"}


def run(local):
    result = {"mode": "local-reviewed-only" if local else "docker",
              "decision": "Inconclusive", "runs": {}}
    try:
        analysis = report()
        analysis.pop("tests_executed", None)
        result["analysis"] = analysis
        tests = blob(REVISIONS["baseline"], TEST)
        result["test_sha256"] = hashlib.sha256(tests).hexdigest()
        for label, revision in REVISIONS.items():
            if analysis[label] != revision or blob(revision, TEST) != tests:
                raise ValueError("Unexpected revision or changed tests")
        if not local and not shutil.which("docker"):
            result["error"] = "Docker unavailable"
            return result
        for label, revision in REVISIONS.items():
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for path, data in [(TEST, tests), ("demo/services.py", blob(revision, "demo/services.py"))]:
                    dest = folder / path
                    dest.parent.mkdir()
                    dest.write_bytes(data)
                if not local:
                    folder.chmod(0o755)
                    for item in folder.rglob("*"):
                        item.chmod(0o755 if item.is_dir() else 0o644)
                result["runs"][label] = execute(folder, local)
            if label == "baseline" and result["runs"][label].get("exit_code") != 0:
                result["error"] = "Baseline did not pass. Candidate skipped."
                return result
        result["decision"] = decision(**result["runs"])
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as exc:
        result["error"] = f"Fixture preparation failed ({type(exc).__name__})"
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--local-reviewed", action="store_true")
    evidence = run(parser.parse_args().local_reviewed)
    output = json.dumps(evidence, indent=2)
    (ROOT / "evidence.json").write_text(output + "\n", encoding="utf-8")
    print(output)
    sys.exit({"Ready for review": 0, "Blocked": 1, "Inconclusive": 2}[evidence["decision"]])
