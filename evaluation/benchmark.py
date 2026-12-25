"""ChangeProof benchmark v1. Run with python -m evaluation.benchmark."""
import argparse
import json
import platform
import statistics
import subprocess
import time
from copy import deepcopy
from pathlib import Path

import analyze
import repair

ROOT = analyze.ROOT
OUT = ROOT / "evaluation"
ROUTE = "/accounts"
MEDIA = "application/json"


def cases():
    obj = {"type": "object", "properties": {"id": {"type": "string"},
           "name": {"type": "string"}, "tags": {"type": "array", "items": {"type": "string"}}},
           "required": ["id", "name", "tags"]}
    body = {"content": {MEDIA: {"schema": obj}}}
    op = {"requestBody": deepcopy(body), "responses": {"200": dict(body, description="OK")},
          "parameters": [{"name": "limit", "in": "query", "schema": {"type": "integer"}}]}
    base = {"paths": {ROUTE: {"post": op}}}
    actual = [json.loads((ROOT / "demo" / f"{name}.json").read_bytes())
              for name in ("baseline", "candidate")]
    yield "users-rename", True, actual[0]["openapi"], actual[1]["openapi"]
    # Response clients here ignore unknown properties. Requests must still accept old inputs.
    for name, breaking, edit in [
        ("route removal", True, lambda: paths.clear()),
        ("method removal", True, lambda: route.clear()),
        ("status replacement", True, lambda: responses.update({"201": responses.pop("200")})),
        ("media replacement", True, lambda: content.update({"text/plain": content.pop(MEDIA)})),
        ("missing id", True, lambda: (props.pop("id"), out["required"].remove("id"))),
        ("optional name", True, lambda: out["required"].remove("name")),
        ("numeric id", True, lambda: props["id"].update(type="integer")),
        ("nested tag type", True, lambda: props["tags"]["items"].update(type="number")),
        ("response array", True, lambda: content[MEDIA].update(schema={"type":"array","items":out})),
        ("body required", True, lambda: post["requestBody"].update(required=True)),
        ("query required", True, lambda: query.update(required=True)),
        ("query type", True, lambda: query["schema"].update(type="boolean")),
        ("request type", True, lambda: req["properties"]["name"].update(type="boolean")),
        ("new required input", True, lambda: (req["properties"].update(pin={"type":"string"}), req["required"].append("pin"))),
        ("restrict input enum", True, lambda: req["properties"]["name"].update(enum=["test"])),
        ("minimum input length", True, lambda: req["properties"]["id"].update(minLength=6)),
        ("positive limit", True, lambda: query["schema"].update(minimum=1)),
        ("require header", True, lambda: post["parameters"].append(dict(header, required=True))),
        ("refactor", False, lambda: None),
        ("new endpoint", False, lambda: paths.update({"/extra":deepcopy(route)})),
        ("new method", False, lambda: route.update(put=deepcopy(post))),
        ("additional response field", False, lambda: props.update(email={"type":"string"})),
        ("optional input", False, lambda: req["properties"].update(note={"type":"string"})),
        ("optional header", False, lambda: post["parameters"].append(header)),
        ("relax input", False, lambda: req["required"].remove("name")),
        ("response description", False, lambda: responses["200"].update(description="Account")),
        ("deprecated operation", False, lambda: post.update(deprecated=True)),
        ("reorder keys", False, lambda: out["required"].reverse()),
        ("input example", False, lambda: req["properties"]["id"].update(example="demo")),
        ("response format added", False, lambda: content.update({"application/vnd.demo+json":deepcopy(content[MEDIA])})),
        ("widen request number", False, lambda: query["schema"].update(type="number")),
    ]:
        candidate = deepcopy(base)
        paths = candidate["paths"]
        route = paths[ROUTE]
        post = route["post"]
        query = post["parameters"][0]
        header = {"in":"header","name":"X-Trace","schema":{"type":"string"}}
        responses = post["responses"]
        content = responses["200"]["content"]
        out = content[MEDIA]["schema"]
        props = out["properties"]
        req = post["requestBody"]["content"][MEDIA]["schema"]
        edit()
        yield name, breaking, base, candidate


MESSAGES = {
    "restore_response_field": ["Invoice response missing invoice_id", "Expected key absent from JSON",
                               "Identifier no longer returned"],
    "restore_response_type": ["Balance expected integer got string", "Wrong type for result",
                              "Amount arrived as text instead of decimal"],
    "restore_endpoint": ["Route not found GET /catalog", "Method not allowed 405", "Endpoint gone"],
    "relax_request_requirement": ["Missing required query parameter", "422 input requires email",
                                   "Provide a postal code to continue"],
    "manual_review": ["Timeout contacting search", "Permission denied", "502 from upstream"],
}


def benchmark(local=False):
    rows, timings = [], []
    for name, expected, before, after in cases():
        start = time.perf_counter_ns()
        findings = analyze.compare(before, after)
        timings.append((time.perf_counter_ns() - start) / 1e6)
        rows.append(dict(case=name, expected_breaking=expected, flagged=bool(findings), findings=findings))
    positives = sum(r["expected_breaking"] for r in rows)
    flagged = sum(r["flagged"] for r in rows)
    tp = sum(r["expected_breaking"] and r["flagged"] for r in rows)
    model = json.loads((ROOT / "changeproof_model.json").read_bytes())
    predictions = [dict(message=m, expected=k, predicted=repair.predict(model, m))
                   for k, messages in MESSAGES.items() for m in messages]
    correct = sum(p["predicted"] == p["expected"] for p in predictions)
    summary = dict(cases=len(rows), breaking=positives, true_positive=tp,
                   precision=tp / flagged if flagged else None, recall=tp / positives,
                   false_positive_rate=(flagged-tp)/(len(rows)-positives),
                   median_ms=statistics.median(timings), p95_ms=sorted(timings)[int(.95*len(rows))],
                   model_correct=correct, model_calls=len(predictions), external_api_calls=0)
    result = dict(version=1, revision=subprocess.check_output(
        ["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
        python=platform.python_version(), system=platform.system(),
        scope="Synthetic contract flags and separate classifier probes. Only users-rename supports replay.",
        summary=summary, contracts=rows, classifier=predictions)
    if local:
        start = time.perf_counter()
        evidence = repair.run(True)
        repair.repair(evidence, True)
        result["users_replay"] = evidence
        summary["replay_seconds"] = time.perf_counter()-start
        summary["replay_decision"] = evidence["decision"]
        summary["replay_model_calls"] = evidence.get("model", {}).get("calls", 0)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--local-reviewed", action="store_true")
    report = benchmark(parser.parse_args().local_reviewed)
    (OUT / "results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    print("Misclassified contracts:", [r["case"] for r in report["contracts"]
                                       if r["flagged"] != r["expected_breaking"]])
