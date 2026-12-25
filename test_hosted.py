from fastapi.testclient import TestClient
from app import app
from test_playground import spec

client = TestClient(app)


def test_hosted_assets():
    assert 'data-hosted="true"' in client.get("/").text
    assert "Run locally" not in client.get("/").text
    assert "sends both documents" in client.get("/playground").text
    for path in ("/metrics", "/dashboard.js", "/playground.js"):
        assert client.get(path).status_code == 200
    assert client.get("/private-evidence/ChangeProof-Codex-Evidence.pdf").status_code == 404


def test_recorded_reports():
    for name in ("rename", "moved_route", "required_query", "changed_value"):
        data = client.post("/run", headers={"X-Scenario": name}).json()
        report = data["report"]
        assert report["mode"] == "Recorded local verification"
        assert report["runs"]["baseline"]["passed"] == 5
        if name == "changed_value":
            assert report["decision"] == "Blocked"
        else:
            assert report["runs"]["repaired"]["passed"] == 8
    assert client.post("/run", headers={"X-Scenario": "unknown"}).status_code == 400
    assert client.get("/latest").json() == client.post("/run").json()


def test_hosted_compare():
    headers = {"X-ChangeProof": "demo"}
    data = client.post("/compare", headers=headers,
                       json={"baseline": spec(), "candidate": spec("integer")}).json()
    assert data["findings"][0]["rule"] == "type_changed"
    assert data["tests_executed"] is False
    assert client.post("/compare", headers=headers, json={}).status_code == 422
    assert client.post("/compare", headers=headers, content=b"x"*524289).status_code == 413
    assert client.post("/compare").status_code == 403
