"""Offline mutation evaluation on the public GitHub REST description."""
import hashlib
import json
import sys
from copy import deepcopy
from pathlib import Path

from analyze import compare

SOURCE = "https://raw.githubusercontent.com/github/rest-api-description/main/descriptions/api.github.com/api.github.com.json"


def cases():
    # Expected labels were set before the first run. Codes describe synthetic edits.
    return [
        ("remove_success", True, lambda op: op["responses"].pop("200")),
        ("required_header", True, lambda op: op.setdefault("parameters", []).append(
            {"name": "X-Demo", "in": "header", "required": True, "schema": {"type": "string"}})),
        ("restrict_query_pattern", True, lambda op: op["parameters"][-1]["schema"].update(pattern="^[A-Z]+$")),
        ("optional_header", False, lambda op: op.setdefault("parameters", []).append(
            {"name": "X-Demo", "in": "header", "required": False, "schema": {"type": "string"}})),
        ("change_summary", False, lambda op: op.update(summary="Synthetic summary")),
        ("document_response", False, lambda op: op.update(description="Edited documentation")),
    ]


def evaluate(raw):
    doc = json.loads(raw)
    eligible = sorted(p for p, r in doc["paths"].items() if "200" in r.get("get", {}).get("responses", {})
                      and len(r["get"]["responses"]) > 1)
    selected = sorted(eligible, key=lambda s: hashlib.sha256(s.encode()).digest())[:20]
    rows = []
    for path in selected:
        op = deepcopy(doc["paths"][path]["get"])
        op.setdefault("parameters", []).append({"in": "query", "name": "demo_filter",
                                                "schema": {"type": "string"}})
        def wrap(operation):
            return {"components": doc["components"], "paths": {path: {"get": operation}}}
        for name, expected, mutate in cases():
            candidate = deepcopy(op)
            mutate(candidate)
            row = dict(path=path, change=name, expected=expected)
            try:
                findings = compare(wrap(op), wrap(candidate), budget=12000)
                row.update(flagged=bool(findings), rules=sorted({f["rule"] for f in findings}))
            except (ValueError, KeyError, TypeError, AttributeError, RecursionError) as exc:
                row.update(flagged=None, error=type(exc).__name__)
            rows.append(row)
    return dict(source=SOURCE, sha256=hashlib.sha256(raw).hexdigest(), version=doc["info"]["version"],
                operations=len(selected), cases=len(rows), correct=sum(r["flagged"] == r["expected"] for r in rows),
                missed=sum(r["expected"] and r["flagged"] is False for r in rows),
                false_alarms=sum(not r["expected"] and r["flagged"] is True for r in rows),
                errors=sum(r["flagged"] is None for r in rows), results=rows)


if __name__ == "__main__":
    report = evaluate(Path(sys.argv[1]).read_bytes())
    print({k: v for k, v in report.items() if k != "results"})
    Path(__file__).with_name("external_recheck.json").write_text(json.dumps(report, indent=2), encoding="utf8")
