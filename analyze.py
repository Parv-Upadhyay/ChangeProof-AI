"""Compare trusted OpenAPI snapshots and trace declared service dependencies."""
import json
from collections import defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent
METHODS = set("get post put patch delete options head trace".split())


def resolve(doc, schema):
    ref = schema.get("$ref")
    if not ref:
        return schema
    if not ref.startswith("#/"):
        raise ValueError(f"Unsupported external reference: {ref}")
    target = doc
    for key in ref[2:].split("/"):
        target = target[key.replace("~1", "/").replace("~0", "~")]
    return target


def compare(before, after, *, budget=None):
    changes = []
    remaining = 1_000_000

    def charge():
        nonlocal budget
        if budget is not None:
            budget -= 1
            if budget < 0:
                raise ValueError("Comparison limit exceeded")

    def record(rule, location, old, new):
        nonlocal remaining
        if budget is not None:
            remaining -= len(json.dumps([location, old, new]))
            if remaining < 0 or len(changes) >= 500:
                raise ValueError("Report limit exceeded")
        changes.append(dict(rule=rule, location=location, old=old, new=new))

    def fields(a, b, loc, request=False, seen=frozenset()):
        charge()
        a, b = resolve(before, a), resolve(after, b)
        pair = (id(a), id(b))
        if pair in seen:
            return
        seen = seen | {pair}
        # A request must still accept every previously valid input.
        # A response must stay within the previously promised output range.
        narrow, wide = (a, b) if request else (b, a)
        numeric_subset = narrow.get("type") == "integer" and wide.get("type") == "number"
        if a.get("type") != b.get("type") and not numeric_subset:
            record("type_changed", loc, a.get("type"), b.get("type"))
            return
        # Never execute uploaded regular expressions. Flag uncertain changes for review.
        if "pattern" in wide and narrow.get("pattern") != wide["pattern"]:
            record("pattern_changed", loc, a.get("pattern"), b.get("pattern"))
        if "enum" in wide and ("enum" not in narrow or any(
                value not in wide["enum"] for value in narrow["enum"])):
            record("enum_incompatible", loc, a.get("enum"), b.get("enum"))
        for key in ("minimum", "maximum", "minLength", "maxLength", "minItems", "maxItems"):
            if key not in wide:
                continue
            floor = key.startswith("min")
            default = 0 if key in ("minLength", "minItems") else None
            bound = narrow.get(key, default)
            if bound is None or (bound < wide[key] if floor else bound > wide[key]):
                record("constraint_changed", loc + "." + key, a.get(key), b.get(key))
        if "items" in a or "items" in b:
            fields(a.get("items", {}), b.get("items", {}), loc + "[]", request, seen)
        left, right = a.get("properties", {}), b.get("properties", {})
        was, now = set(a.get("required", [])), set(b.get("required", []))
        if request:
            for name in sorted(now - was):
                record("request_field_required", loc + "." + name, False, True)
        else:
            for name in sorted(left.keys() - right.keys()):
                rule = "required_response_field_removed" if name in was else "response_field_removed"
                record(rule, loc + "." + name, left[name], None)
            for name in sorted((was - now) & right.keys()):
                record("response_field_optional", loc + "." + name, True, False)
        for name in sorted(left.keys() & right.keys()):
            fields(left[name], right[name], loc + "." + name, request, seen)

    def content(a, b, loc, request=False):
        a, b = a.get("content", {}), b.get("content", {})
        for media in sorted(a.keys() | b.keys()):
            path = f"{loc} {media}"
            if media not in b:
                record("media_removed", path, a[media], None)
            elif media in a or request:
                fields(a.get(media, {}).get("schema", {}), b[media].get("schema", {}), path, request)

    def parameters(doc, route, op):
        result = {}
        for raw in route.get("parameters", []) + op.get("parameters", []):
            charge()
            p = resolve(doc, raw)
            result[p["in"], p["name"]] = p
        return result

    for path, route in sorted(before["paths"].items()):
        if path not in after["paths"]:
            record("route_removed", path, sorted(METHODS.intersection(route)), None)
            continue
        candidate = after["paths"][path]
        for method in sorted(METHODS.intersection(route)):
            loc = f"{method.upper()} {path}"
            if method not in candidate:
                record("method_removed", loc, method, None)
                continue
            a, b = route[method], candidate[method]
            prev = parameters(before, route, a)
            for key, param in sorted(parameters(after, candidate, b).items()):
                old = prev.get(key, {})
                label = f"{loc} {key[0]}.{key[1]}"
                if param.get("required") and not old.get("required"):
                    record("parameter_required", label, False, True)
                if old:
                    fields(old.get("schema", {}), param.get("schema", {}), label, True)
            x = resolve(before, a.get("requestBody", {}))
            y = resolve(after, b.get("requestBody", {}))
            if y.get("required") and not x.get("required"):
                record("body_required", loc, False, True)
            content(x, y, loc + " request", True)
            for status, response in sorted(a["responses"].items()):
                label = f"{loc} response {status}"
                if status not in b["responses"]:
                    record("status_removed", label, status, None)
                else:
                    content(resolve(before, response), resolve(after, b["responses"][status]), label)
    return changes


def impact(manifest, provider):
    reverse = defaultdict(set)
    edges = []
    if provider not in manifest:
        raise ValueError(f"Unknown provider: {provider}")
    for consumer, service in sorted(manifest.items()):
        for target in sorted(set(service["depends_on"])):
            if target not in manifest:
                raise ValueError(f"Unknown dependency: {target}")
            reverse[target].add(consumer)
            edges.append(dict(consumer=consumer, provider=target, source="manifest"))
    distance = {provider: 0}
    queue = deque([provider])
    while queue:
        current = queue.popleft()
        for node in sorted(reverse[current]):
            if node not in distance:
                distance[node] = distance[current] + 1
                queue.append(node)
    return dict(provider=provider, edges=edges,
                direct=sorted(n for n in distance if distance[n] == 1),
                transitive=sorted(n for n in distance if distance[n] > 1),
                no_declared_path=sorted(manifest.keys() - distance.keys()))


def report():
    def read(name):
        return json.loads((ROOT / "demo" / name).read_text(encoding="utf-8"))

    baseline, candidate = read("baseline.json"), read("candidate.json")
    findings = compare(baseline["openapi"], candidate["openapi"])
    return dict(baseline=baseline["revision"], candidate=candidate["revision"],
                potential_incompatibilities=findings,
                declared_dependencies=impact(read("service-manifest.json"), "users"),
                tests_executed=False)


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
