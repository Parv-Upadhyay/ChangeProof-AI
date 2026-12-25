import pytest
from fastapi.testclient import TestClient
from demo.services import orders, payments, users


def test_users_contract():
    with TestClient(users) as client:
        result = client.get("/users/U123")
    assert result.status_code == 200
    assert result.json() == {"user_id": "U123", "name": "Demo User"}


@pytest.mark.parametrize("app,path,status,extra", [
    (orders, "/orders", 201, {"order_id": "O1"}),
    (payments, "/payments", 200, {"status": "mock_prepared"}),
])
def test_consumer(app, path, status, extra):
    with TestClient(app) as client:
        result = client.post(path + "/U123")
    assert result.status_code == status, result.text
    assert result.json() == {"user_id": "U123", **extra}


@pytest.mark.parametrize("app,path", [(orders, "/orders"), (payments, "/payments")])
def test_unknown_user(app, path):
    with TestClient(app) as client:
        assert client.post(path + "/unknown").status_code == 404
