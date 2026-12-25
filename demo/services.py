from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel


class User(BaseModel):
    customer_id: str
    name: str


users = FastAPI(title="Users")
orders = FastAPI(title="Orders")
payments = FastAPI(title="Payments")


@users.get("/users/{uid}")
def lookup(uid: str) -> User:
    if uid != "U123":
        raise HTTPException(404, "Unknown user")
    return User(customer_id=uid, name="Demo User")


def resolve_identity(uid: str) -> str:
    with TestClient(users) as client:
        response = client.get(
            "/users/" + uid, follow_redirects=False
        )
    if response.status_code == 404:
        raise HTTPException(404, "Unknown user")
    if response.status_code != 200 or "user_id" not in response.json():
        raise HTTPException(502, "Users response missing user_id")
    return response.json()["user_id"]


@orders.post("/orders/{uid}", status_code=201)
def create_order(uid: str):
    return {"order_id": "O1", "user_id": resolve_identity(uid)}


@payments.post("/payments/{uid}")
def prepare_payment(uid: str):
    return {"status": "mock_prepared", "user_id": resolve_identity(uid)}
