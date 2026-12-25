"""Additional fixed FastAPI scenarios for the reviewed local benchmark."""
import argparse
import difflib
import json
import tempfile
from pathlib import Path

from repair import ROOT, SERVICE, predict
from verify import REVISIONS, TEST, blob, execute

ROUTE = '@users.get("/users/{uid}")'
SIGNATURE = 'def lookup(uid: str) -> User:'
SCENARIOS = {
    "moved_route": {
        "old": ROUTE,
        "candidate": '@users.get("/members/{uid}")',
        "repair": ROUTE + '\n@users.get("/members/{uid}")',
        "signal": "404",
        "strategy": "restore_endpoint",
        "path": "/members/",
        "query": "",
        "expected_failures": 3,
    },
    "required_query": {
        "old": SIGNATURE,
        "candidate": 'def lookup(uid: str, region: str) -> User:',
        "repair": 'def lookup(uid: str, region: str | None = None) -> User:',
        "signal": "422",
        "strategy": "relax_request_requirement",
        "path": "/users/",
        "query": "?region=us",
        "expected_failures": 5,
    },
}

EXTRA = """
from fastapi.testclient import TestClient
from demo.services import users


def test_new_lookup():
    with TestClient(users) as client:
        response = client.get(PATH + 'U123' + QUERY)
    assert response.status_code == 200
    assert response.json() == dict(user_id='U123', name='Demo User')


def test_new_unknown():
    with TestClient(users) as client:
        assert client.get(PATH + 'unknown' + QUERY).status_code == 404


def test_openapi():
    paths = users.openapi()['paths']
    assert 'get' in paths['/users/{uid}']
    params = paths[PATH + '{uid}']['get']['parameters']
    if QUERY:
        region, = [p for p in params if p['name'] == 'region']
        assert region['in'] == 'query' and not region['required']
"""


def replay(source, tests, scenario=None):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for path, data in [(SERVICE, source.encode()), (TEST, tests)]:
            file = folder / path
            file.parent.mkdir()
            file.write_bytes(data)
        if scenario:
            config = f"PATH = {scenario['path']!r}\nQUERY = {scenario['query']!r}\n"
            (folder / "test_versioned.py").write_text(config + EXTRA, encoding="utf-8")
        return execute(folder, True, versioned=bool(scenario))


def evaluate(selected=None):
    revision = REVISIONS["baseline"]
    source = blob(revision, SERVICE).decode()
    tests = blob(revision, TEST)
    baseline = replay(source, tests)
    result = dict(revision=revision, mode="local-reviewed-only", baseline=baseline, scenarios={})
    if baseline.get("passed") != 5:
        result["error"] = "Baseline incomplete"
        return result
    model = json.loads((ROOT / "changeproof_model.json").read_bytes())
    for name, case in SCENARIOS.items():
        if selected and name != selected:
            continue
        if source.count(case["old"]) != 1:
            raise ValueError("Unexpected baseline")
        candidate = source.replace(case["old"], case["candidate"])
        run = replay(candidate, tests)
        row = dict(candidate=run, decision="Inconclusive")
        result["scenarios"][name] = row
        if run.get("failed") != case["expected_failures"]:
            continue
        log = run["checks"].get("test_users_contract") or ""
        if "assert " + case["signal"] + " == 200" not in log:
            continue
        # Translate observed status and known fixture change into a diagnostic.
        message = ("404 route not found GET /users" if name == "moved_route"
                   else "422 required query parameter region")
        row.update(input=message, strategy=predict(model, message), decision="Blocked")
        if row["strategy"] != case["strategy"]:
            continue
        patched = candidate.replace(case["candidate"], case["repair"], 1)
        row["patch"] = "".join(difflib.unified_diff(
            candidate.splitlines(True), patched.splitlines(True), "a/" + SERVICE, "b/" + SERVICE))
        row["repaired"] = replay(patched, tests, case)
        checks = set(baseline["checks"]) | {"test_new_lookup", "test_new_unknown", "test_openapi"}
        if set(row["repaired"].get("checks", {})) != checks:
            row["decision"] = "Inconclusive"
        elif row["repaired"]["passed"] == 8:
            row["decision"] = "Repaired, ready for review"
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--local-reviewed", required=True, action="store_true")
    parser.parse_args()
    report = evaluate()
    Path(__file__).with_name("additional.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    for name, row in report["scenarios"].items():
        print(name, row["decision"], row["candidate"].get("failed"), row.get("strategy"))
    if not report["scenarios"] or any(row["decision"] != "Repaired, ready for review"
                                      for row in report["scenarios"].values()):
        raise SystemExit(1)
