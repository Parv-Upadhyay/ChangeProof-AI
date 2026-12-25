from copy import deepcopy
import json

import pytest

from playground import inspect
from response_preview import preview
from analyze import compare


def contract(field):
    obj = {"type": "object", "required": [field], "properties": {field: {"type": "string"}}}
    response = {"description": "Invoice", "content": {"application/json": {"schema": obj}}}
    return {"openapi": "3.0.3", "info": {"title": "Test", "version": "1"},
            "paths": {"/billing~v1/items": {"get": {"responses": {"200": response}}}}}


def media(doc):
    return doc["paths"]["/billing~v1/items"]["get"]["responses"]["200"]["content"]["application/json"]


def test_new_names_and_pointer():
    a, b = contract("invoice_ref"), contract("billing_ref")
    original = deepcopy(b)
    result = preview(a, b, compare(a, b))
    assert result["status"] == "preview" and not result["tests_executed"]
    check, replace = result["patch"]
    assert check["path"] == replace["path"] == "/paths/~1billing~0v1~1items/get/responses/200/content/application~1json/schema"
    assert b == original and check["value"] == media(b)["schema"]
    media(b)["schema"] = replace["value"]
    assert set(replace["value"]["required"]) == {"invoice_ref", "billing_ref"}
    assert compare(a, b) == []


def test_shared_component_stays_unchanged():
    a, b = contract("invoice_ref"), contract("billing_ref")
    for doc in (a, b):
        doc["components"] = {"schemas": {"Bill": media(doc)["schema"]}}
        media(doc)["schema"] = {"$ref": "#/components/schemas/Bill"}
    result = inspect(json.dumps(dict(baseline=a, candidate=b)))
    guard, check, change = result["preview"]["patch"]
    assert guard == {"op": "test", "path": "/components/schemas/Bill",
                     "value": b["components"]["schemas"]["Bill"]}
    assert check["value"] == media(b)["schema"]
    assert "$ref" not in change["value"]
    assert "invoice_ref" not in b["components"]["schemas"]["Bill"]["properties"]


@pytest.mark.parametrize("case", ["multiple", "different", "closed", "optional", "removed"])
def test_refuse_guess(case):
    a, b = contract("reference"), contract("customer")
    schema = media(b)["schema"]
    if case == "multiple":
        schema["properties"]["extra"] = {"type": "string"}
    if case == "different":
        schema["properties"]["customer"]["format"] = "date"
    if case == "closed":
        media(a)["schema"]["additionalProperties"] = False
    if case == "optional":
        schema["required"] = []
    if case == "removed":
        b["paths"] = {}
    result = inspect(json.dumps(dict(baseline=a, candidate=b)))
    assert result["preview"]["status"] == "manual"
    assert "patch" not in result["preview"]
