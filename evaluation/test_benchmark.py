from analyze import compare
from evaluation.benchmark import cases


def test_coverage():
    scenarios = list(cases())
    assert len({s[0] for s in scenarios}) == 32
    for name, expected, before, after in scenarios:
        assert bool(compare(before, after)) == expected, name


def test_reversed_constraints():
    cases_by_name = {name: (base, candidate) for name, _, base, candidate in cases()}
    for name in ("restrict input enum", "minimum input length", "positive limit"):
        before, after = cases_by_name[name]
        assert not compare(after, before)
    before, after = cases_by_name["widen request number"]
    assert compare(after, before)[0]["rule"] == "type_changed"


def test_response_direction():
    def spec(schema):
        response = {"content": {"application/json": {"schema": schema}}}
        return {"paths": {"/": {"get": {"responses": {"200": response}}}}}
    old = spec({"type": "number", "maximum": 12})
    new = spec({"type": "integer", "maximum": 8})
    assert not compare(old, new)
    assert compare(new, old)
    assert compare(old, spec({"type": "number"}))[0]["rule"] == "constraint_changed"
