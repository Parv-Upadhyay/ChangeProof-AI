import http.client
import json
import threading

import pytest

import dashboard


@pytest.fixture
def client():
    server = dashboard.ThreadingHTTPServer(("127.0.0.1", 0), dashboard.Handler)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    conn = http.client.HTTPConnection(*server.server_address)
    try:
        yield conn
    finally:
        conn.close()
        server.shutdown()
        server.server_close()
        thread.join()


def test_assets(client):
    for url, code in [("/", 200), ("/dashboard.js", 200), ("/../repair.py", 404)]:
        client.request("GET", url)
        response = client.getresponse()
        assert response.status == code
        assert response.read()


def test_local_only(client, monkeypatch):
    monkeypatch.setattr(dashboard, "replay", lambda: {"test": True})
    for origin, status in [("https://example.org", 403), (f"http://127.0.0.1:{client.port}", 200)]:
        client.request("POST", "/run", headers={"Origin": origin, "X-ChangeProof": "demo"})
        response = client.getresponse()
        assert response.status == status
        data = response.read()
        if status == 200:
            assert json.loads(data)["test"]
