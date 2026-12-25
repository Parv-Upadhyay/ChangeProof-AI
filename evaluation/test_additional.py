import json

from evaluation.additional import evaluate
from repair import ROOT, predict


def test_low_information():
    model = json.loads((ROOT / "changeproof_model.json").read_bytes())
    assert predict(model, "502 from upstream") == "manual_review"
    assert predict(model, "Endpoint gone") == "restore_endpoint"


def test_extra_scenarios():
    report = evaluate()
    assert report["baseline"]["passed"] == 5
    assert set(report["scenarios"]) == {"moved_route", "required_query"}
    for name, row in report["scenarios"].items():
        assert row["candidate"]["failed"] == (3 if name == "moved_route" else 5)
        assert row["decision"] == "Repaired, ready for review"
        assert row["repaired"]["passed"] == 8
