from copy import deepcopy
import json
import subprocess

import pytest

from analyze import compare, ROOT
import dashboard


def test_external_snapshot_consistency():
    first, repeat = [json.loads((ROOT / "evaluation" / name).read_bytes())
                     for name in ("external.json", "external_recheck.json")]
    assert first["sha256"] == repeat["sha256"]
    for data in (first, repeat):
        assert data["cases"] == len(data["results"]) == 120
        assert data["correct"] == sum(row["expected"] == row["flagged"] for row in data["results"])
    assert [(r["path"], r["change"], r["expected"]) for r in first["results"]] == [
        (r["path"], r["change"], r["expected"]) for r in repeat["results"]]


def test_query_pattern_is_compared_as_data():
    op = {"responses": {"200": {}}, "parameters": [
        {"in": "query", "name": "sku", "schema": {"type": "string"}}]}
    before = {"paths": {"/products": {"get": op}}}
    after = deepcopy(before)
    after["paths"]["/products"]["get"]["parameters"][0]["schema"]["pattern"] = "[A-Z]+"
    assert compare(before, after)[0]["rule"] == "pattern_changed"
    assert not compare(after, before)
    assert not compare(after, after)


def test_stale_report_not_reused(monkeypatch):
    monkeypatch.setattr(dashboard, "snapshot", lambda: {"report": {"decision": "Repaired, ready for review"}})
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess([], 0))
    with pytest.raises(ValueError):
        dashboard.replay()
