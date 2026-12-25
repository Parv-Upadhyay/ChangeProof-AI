from copy import deepcopy

import pytest

from analyze import compare, impact, report


def test_snapshot():
    result = report()
    change, = result["potential_incompatibilities"]
    assert change["rule"] == "required_response_field_removed"
    assert change["location"] == "GET /users/{uid} response 200 application/json.user_id"
    assert change["old"]["type"] == "string" and change["new"] is None
    assert result["declared_dependencies"]["direct"] == ["orders", "payments"]
    assert result["tests_executed"] is False


def test_graph():
    graph = {name: {"depends_on": deps} for name, deps in {
        "users": ["gateway"], "gateway": ["orders", "payments"],
        "orders": ["users"], "payments": ["users"], "inventory": []
    }.items()}
    result = impact(graph, "users")
    assert result["direct"] == ["orders", "payments"]
    assert result["transitive"] == ["gateway"]
    assert result["no_declared_path"] == ["inventory"]
    del graph["orders"]
    with pytest.raises(ValueError):
        impact(graph, "users")


def test_operations():
    op = {"responses": {"200": {}}}
    base = {"paths": {"/x": {"get": op, "post": op}}}
    assert compare(base, base) == []
    assert compare(base, {"paths": {}})[0]["rule"] == "route_removed"
    candidate = {"paths": {"/x": {"get": {"responses": {"204": {}}}}}}
    assert [c["rule"] for c in compare(base, candidate)] == ["status_removed", "method_removed"]


def test_request_and_response():
    schema = {"type": "object", "properties": {"id": {"type": "string"}}}
    body = {"content": {"application/json": {"schema": schema}}}
    op = {"requestBody": deepcopy(body), "responses": {"200": body}}
    base = {"paths": {"/x": {"post": op}}}
    candidate = deepcopy(base)
    new = candidate["paths"]["/x"]["post"]
    new["parameters"] = [{"in": "query", "name": "key", "required": True}]
    new["requestBody"]["content"]["application/json"]["schema"]["required"] = ["id"]
    new["responses"]["200"]["content"]["application/json"]["schema"]["properties"]["id"]["type"] = "integer"
    assert [c["rule"] for c in compare(base, candidate)] == [
        "parameter_required", "request_field_required", "type_changed"]

