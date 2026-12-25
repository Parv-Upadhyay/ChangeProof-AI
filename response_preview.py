"""Propose a response-only JSON Patch. Never write the supplied contracts."""
from copy import deepcopy
import json

from analyze import METHODS, compare, resolve
from repair import ROOT, predict


def pointer(parts):
    return "/" + "/".join(part.replace("~", "~0").replace("/", "~1") for part in parts)


def objects(doc):
    for path, route in doc["paths"].items():
        if not path.startswith("/"):
            continue
        for method in sorted(METHODS.intersection(route)):
            for status, response in route[method]["responses"].items():
                if not status.startswith("2") or "$ref" in response:
                    continue
                for media, body in response.get("content", {}).items():
                    if media != "application/json" or "schema" not in body:
                        continue
                    schema = body["schema"]
                    if "$ref" in schema and len(schema) != 1:
                        continue
                    obj = resolve(doc, schema)
                    if obj.get("type") != "object" or set(obj) - {
                            "type", "title", "description", "properties", "required", "additionalProperties"}:
                        continue
                    parts = ("paths", path, method, "responses", status, "content", media, "schema")
                    yield parts, obj


def match(old, new):
    a, b = old.get("properties", {}), new.get("properties", {})
    removed, added = a.keys() - b.keys(), b.keys() - a.keys()
    if len(removed) != 1 or len(added) != 1 or old.get("additionalProperties") is False:
        return None
    original, replacement = next(iter(removed)), next(iter(added))
    if original not in old.get("required", []) or replacement not in new.get("required", []):
        return None
    if original in new["required"] or replacement in old["required"]:
        return None
    def shape(field):
        return {k: v for k, v in field.items() if k not in ("description", "title", "example")}
    if a[original].get("type") not in ("string", "integer", "number", "boolean"):
        return None
    if shape(a[original]) != shape(b[replacement]):
        return None
    return original, replacement


def preview(before, after, findings):
    if not findings:
        return None
    manual = {"status": "manual", "reason": "Only one unambiguous required scalar rename in a JSON response is supported."}
    if len(findings) != 1 or findings[0]["rule"] != "required_response_field_removed":
        return manual
    previous = dict(objects(before))
    for parts, obj in objects(after):
        if parts not in previous:
            continue
        old = previous[parts]
        names = match(old, obj)
        if not names:
            continue
        original, replacement = names
        message = "Response missing " + original[:100]
        try:
            model = json.loads((ROOT / "changeproof_model.json").read_bytes())
            strategy = predict(model, message)
        except (OSError, ValueError, KeyError, TypeError, IndexError, OverflowError):
            return {"status": "manual", "reason": "Classifier unavailable. Review the finding manually."}
        if strategy != "restore_response_field":
            return {"status": "manual", "reason": "Classifier did not recommend restoring a field."}
        revised = deepcopy(obj)
        revised["properties"][original] = deepcopy(old["properties"][original])
        revised["required"].append(original)
        trial = deepcopy(after)
        parent = trial
        for part in parts[:-1]:
            parent = parent[part]
        target = pointer(parts)
        patch = [dict(op="test", path=target, value=parent["schema"]),
                 dict(op="replace", path=target, value=revised)]
        ref = parent["schema"].get("$ref")
        if ref:
            if not ref.startswith("#/components/schemas/") or "%" in ref:
                return manual
            patch.insert(0, dict(op="test", path=ref[1:], value=obj))
        if len(json.dumps(patch)) > 100000:
            return manual
        parent["schema"] = revised
        if compare(before, trial, budget=12000):
            return manual
        return dict(status="preview", original=original, replacement=replacement,
                    model_input=message, strategy=strategy, patch=patch,
                    static_findings_after=0, tests_executed=False)
    return manual
