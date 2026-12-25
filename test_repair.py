import json

import pytest

import repair


def test_model():
    model = json.loads((repair.ROOT / "changeproof_model.json").read_bytes())
    assert repair.predict(model, "Users response missing user_id") == "restore_response_field"
    assert repair.predict(model, "xyzzy") == "manual_review"
    model["weights"][0].pop()
    with pytest.raises(ValueError):
        repair.predict(model, "Users response missing user_id")


def test_scope():
    plan = repair.proposal("example")
    plan["path"] = "../trusted_tests/test_services.py"
    with pytest.raises(ValueError):
        repair.apply("example", plan)
    plan = repair.proposal("example")
    plan["edits"].append(["example", "unexpected"])
    with pytest.raises(ValueError):
        repair.apply("example", plan)


def test_end_to_end():
    result = repair.run(True)
    assert result["decision"] == "Blocked"
    repair.repair(result, True)
    assert result["decision"] == "Repaired, ready for review", result
    assert result["runs"]["candidate"]["failed"] == 3
    assert result["runs"]["repaired"]["passed"] == 8
    assert "/v2/users/{uid}" in result["patch"]
