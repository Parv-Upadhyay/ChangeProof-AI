"""Static OpenAPI comparison for the local playground. No imports from input."""
import json
import sys
from hashlib import sha256

from response_preview import preview
from analyze import compare, METHODS, resolve


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON keys")
    return obj


def validate(doc):
    if isinstance(doc.get("openapi"), dict):
        doc = doc["openapi"]
    if not str(doc.get("openapi", "")).startswith(("3.0.", "3.1.")) or not isinstance(doc.get("paths"), dict):
        raise ValueError("Expected OpenAPI 3.0 or 3.1 JSON with paths")
    stack = [(doc, 0)]
    warnings = set()
    while stack:
        value, depth = stack.pop()
        if depth > 55:
            raise ValueError("Document nested too deeply")
        if isinstance(value, list):
            stack.extend((v, depth+1) for v in value)
        if isinstance(value, dict):
            if "$ref" in value:
                if not value["$ref"].startswith("#/"):
                    raise ValueError("Only local JSON references are allowed")
                resolve(doc, value)
            if {"allOf", "oneOf", "anyOf", "not", "discriminator"} & value.keys():
                warnings.add("Composed schemas may hide changes.")
            if "security" in value:
                warnings.add("Authentication rules are outside comparison scope.")
            if isinstance(value.get("enum"), list) and len(value["enum"]) > 500:
                raise ValueError("Enum too large")
            stack.extend((v, depth+1) for v in value.values())
    for path, route in doc["paths"].items():
        if path.startswith("x-"):
            continue
        if not path.startswith("/") or not isinstance(route, dict) or "$ref" in route:
            raise ValueError("Expected inline path definitions")
        for method in METHODS.intersection(route):
            if not isinstance(route[method].get("responses"), dict) or not route[method]["responses"]:
                raise ValueError("Each operation needs responses")
    return doc, warnings


def invalid_constant(value):
    raise ValueError("Invalid JSON number")


def inspect(raw):
    data = json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_constant)
    docs, warnings, ids = [], set(), {}
    for key in ("baseline", "candidate"):
        doc, notes = validate(data[key])
        docs.append(doc)
        warnings.update(notes)
        ids[key] = sha256(json.dumps(doc, sort_keys=True).encode()).hexdigest()
    changes = compare(*docs, budget=12000)
    operations = [set((p, m) for p, route in d["paths"].items() if p.startswith("/")
                      for m in METHODS.intersection(route)) for d in docs]
    return dict(preview=preview(*docs, changes), findings=changes, warnings=sorted(warnings), tests_executed=False,
                scope="Static comparison only. No service execution or release approval.",
                fingerprints=ids, baseline_operations=len(operations[0]),
                candidate_operations=len(operations[1]), added_operations=len(operations[1]-operations[0]))


if __name__ == "__main__":
    try:
        print(json.dumps(inspect(sys.stdin.buffer.read()), allow_nan=False))
    except (ValueError, TypeError, KeyError, AttributeError, IndexError, RecursionError, OverflowError):
        print(json.dumps({"error": "Check JSON, version, operation responses and local references. Large or complex schemas may exceed comparison limits."}))
