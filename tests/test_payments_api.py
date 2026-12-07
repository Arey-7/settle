from datetime import datetime
from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient
from werkzeug.test import TestResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Payment


def valid_body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {"phone": "0700000000", "amount": 40, "reference": "EDU-1001"}
    body.update(overrides)
    return body


def post_payment(client: FlaskClient, body: Any, key: str | None = "key-1") -> TestResponse:
    headers = {"Idempotency-Key": key} if key is not None else {}
    return client.post("/payments", json=body, headers=headers)


def count_payments(app: Flask) -> int:
    with Session(app.extensions["settle.engine"]) as session:
        return session.scalar(select(func.count()).select_from(Payment)) or 0


def test_create_payment_returns_201_and_payment(client: FlaskClient, app: Flask):
    response = post_payment(client, valid_body())

    assert response.status_code == 201
    data = response.get_json()
    assert data["phone"] == "254700000000"  # normalized
    assert data["amount"] == 40
    assert data["reference"] == "EDU-1001"
    assert data["currency"] == "KES"
    assert data["status"] == "pending"
    assert datetime.fromisoformat(data["created_at"]).tzinfo is not None
    assert count_payments(app) == 1


@pytest.mark.parametrize("bad_amount", [0, -5, True, 20.5, "20", None])
def test_create_payment_rejects_bad_amount(client: FlaskClient, app: Flask, bad_amount: object):
    response = post_payment(client, valid_body(amount=bad_amount))

    assert response.status_code == 400
    assert "amount" in response.get_json()["error"]
    assert count_payments(app) == 0  # nothing written


def test_create_payment_rejects_bad_phone(client: FlaskClient, app: Flask):
    response = post_payment(client, valid_body(phone="12345"))

    assert response.status_code == 400
    assert "phone" in response.get_json()["error"]
    assert count_payments(app) == 0


@pytest.mark.parametrize("bad_reference", [None, "", "   ", 123, "x" * 65])
def test_create_payment_rejects_bad_reference(client: FlaskClient, bad_reference: object):
    response = post_payment(client, valid_body(reference=bad_reference))

    assert response.status_code == 400
    assert "reference" in response.get_json()["error"]


@pytest.mark.parametrize("raw_body", ["not json", "[1, 2, 3]"])
def test_create_payment_rejects_non_object_body(client: FlaskClient, raw_body: str):
    response = client.post(
        "/payments", data=raw_body, content_type="application/json",
        headers={"Idempotency-Key": "key-1"},
    )

    assert response.status_code == 400
    assert "JSON object" in response.get_json()["error"]


def test_get_payment_returns_saved_payment(client: FlaskClient):
    created = post_payment(client, valid_body()).get_json()

    response = client.get(f"/payments/{created['id']}")

    assert response.status_code == 200
    assert response.get_json() == created


def test_get_payment_returns_404_for_unknown_id(client: FlaskClient):
    response = client.get("/payments/00000000-0000-0000-0000-000000000000")

    assert response.status_code == 404
    assert response.get_json() == {"error": "payment not found"}
