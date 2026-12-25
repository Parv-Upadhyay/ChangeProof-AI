import verify


def test_replay():
    result = verify.run(local=True)
    assert result["decision"] == "Blocked", result
    assert result["runs"]["baseline"]["passed"] == 5
    candidate = result["runs"]["candidate"]
    assert candidate["failed"] == 3
    failures = [name for name, log in candidate["checks"].items() if log]
    assert "test_users_contract" in failures
    for service in ("/orders", "/payments"):
        assert any(service in name for name in failures)


def test_incomplete():
    assert "error" in verify.parse_results("<testsuite/>", 0)
    assert "error" in verify.parse_results("", 2)
    assert verify.decision({"exit_code": 0, "checks": {"a": None}},
                           {"checks": {"b": None}}) == "Inconclusive"


def test_baseline_gate(monkeypatch):
    calls = []

    def fail(folder, local):
        calls.append(folder)
        return {"exit_code": 1}

    monkeypatch.setattr(verify, "execute", fail)
    assert verify.run(True)["decision"] == "Inconclusive"
    assert len(calls) == 1 and not calls[0].exists()


def test_no_automatic_fallback(monkeypatch):
    monkeypatch.setattr(verify.shutil, "which", lambda _: None)
    result = verify.run(False)
    assert result["decision"] == "Inconclusive"
    assert not result["runs"]
