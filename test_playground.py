import json
import pytest

from playground import inspect
from test_dashboard import client


def spec(kind="string"):
    schema = {"type": "array", "items": {"type": "object", "properties": {
        "total": {"type": kind}}}}
    response = {"description": "Totals", "content": {"application/json": {"schema": schema}}}
    return {"openapi": "3.1.0", "info": {"title": "Billing", "version": "1"},
            "paths": {"/bills": {"get": {"responses": {"200": response}}}}}


def test_nested():
    result = inspect(json.dumps({"baseline": spec(), "candidate": spec("integer")}))
    finding, = result["findings"]
    assert finding["location"].endswith("[].total")
    assert finding["rule"] == "type_changed"
    assert not result["tests_executed"]


@pytest.mark.parametrize("bad", [
    {}, {"swagger": "2.0"}, dict(spec(), paths=[]),
    dict(spec(), components={"schemas": {"X": {"$ref": "https://example.invalid/spec"}}}),
    dict(spec(), components={"schemas": {"X": {"$ref": "#/missing"}}})
])
def test_invalid_documents(bad):
    with pytest.raises((ValueError, KeyError)):
        inspect(json.dumps({"baseline": spec(), "candidate": bad}))


def test_comparison_endpoint(client):
    headers = {"Origin": f"http://127.0.0.1:{client.port}", "X-ChangeProof": "demo"}
    valid = json.dumps({"baseline": spec(), "candidate": spec()})
    for payload, code in [(valid, 200), ("{}", 422), ('{"x":1,"x":2}', 422)]:
        client.request("POST", "/compare", body=payload, headers=headers)
        response = client.getresponse()
        data = json.loads(response.read())
        assert response.status == code
        if code == 200:
            assert data["findings"] == []
    client.request("POST", "/compare", body=valid)
    assert client.getresponse().status == 403


def test_recursive_schema():
    doc = spec()
    schema = doc["paths"]["/bills"]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
    schema["items"] = {"$ref": "#/components/schemas/Bill"}
    doc["components"] = {"schemas": {"Bill": {"type": "object", "properties": {
        "parent": schema["items"], "total": {"type": "number"}}}}}
    assert not inspect(json.dumps({"baseline": doc, "candidate": doc}))["findings"]
