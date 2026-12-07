import threading

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.idempotency import request_fingerprint
from app.models import Payment
from tests.test_payments_api import count_payments, post_payment, valid_body


def test_missing_key_returns_400_and_writes_nothing(client: FlaskClient, app: Flask):
    response = post_payment(client, valid_body(), key=None)

    assert response.status_code == 400
    assert "Idempotency-Key" in response.get_json()["error"]
    assert count_payments(app) == 0


def test_retry_with_same_key_returns_original_payment(client: FlaskClient, app: Flask):
    first = post_payment(client, valid_body(), key="retry-1")
    second = post_payment(client, valid_body(), key="retry-1")

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.get_json() == first.get_json()
    assert count_payments(app) == 1


def test_retry_with_equivalent_phone_format_is_same_request(client: FlaskClient, app: Flask):
    first = post_payment(client, valid_body(phone="0700000000"), key="retry-2")
    second = post_payment(client, valid_body(phone="+254700000000"), key="retry-2")

    assert second.status_code == 200
    assert second.get_json()["id"] == first.get_json()["id"]
    assert count_payments(app) == 1


def test_same_key_with_different_body_returns_409(client: FlaskClient, app: Flask):
    first = post_payment(client, valid_body(amount=40), key="reused")
    second = post_payment(client, valid_body(amount=4000), key="reused")

    assert second.status_code == 409
    assert "different request" in second.get_json()["error"]
    assert count_payments(app) == 1
    # The original payment is untouched.
    original = client.get(f"/payments/{first.get_json()['id']}").get_json()
    assert original["amount"] == 40


def test_different_keys_create_different_payments(client: FlaskClient, app: Flask):
    # Keys, not bodies, decide what is a duplicate: two identical school-fee
    # payments on purpose must both be recorded.
    a = post_payment(client, valid_body(), key="key-a")
    b = post_payment(client, valid_body(), key="key-b")

    assert (a.status_code, b.status_code) == (201, 201)
    assert a.get_json()["id"] != b.get_json()["id"]
    assert count_payments(app) == 2


def test_database_rejects_duplicate_key_without_python_checks(app: Flask):
    # Bypass the route entirely: the UNIQUE constraint alone must refuse this.
    request_hash = request_fingerprint(phone="254700000000", amount=40, reference="EDU-1001")

    def make() -> Payment:
        return Payment(
            phone="254700000000", amount=40, reference="EDU-1001",
            idempotency_key="dup", request_hash=request_hash,
        )

    with Session(app.extensions["settle.engine"]) as session:
        session.add(make())
        session.commit()
        session.add(make())
        with pytest.raises(IntegrityError):
            session.commit()


def test_concurrent_retries_create_exactly_one_payment(app: Flask):
    engine: Engine = app.extensions["settle.engine"]
    threads_count = engine.pool.size()  # one pooled connection per thread
    # Warm the pool first. Otherwise the first thread reuses the idle connection
    # left by create_all() and commits while the others are still connecting,
    # so the requests never actually overlap and the test proves nothing.
    connections = [engine.connect() for _ in range(threads_count)]
    for connection in connections:
        connection.close()

    barrier = threading.Barrier(threads_count)
    results: list[tuple[int, str]] = []

    def send() -> None:
        client = app.test_client()  # one client per thread
        barrier.wait()  # release all threads at the same moment
        response = post_payment(client, valid_body(), key="race")
        results.append((response.status_code, response.get_json()["id"]))

    threads = [threading.Thread(target=send) for _ in range(threads_count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    statuses = sorted(status for status, _ in results)
    assert statuses == [200] * (threads_count - 1) + [201]
    assert len({payment_id for _, payment_id in results}) == 1
    assert count_payments(app) == 1


def test_fingerprint_changes_when_any_field_changes():
    base = request_fingerprint(phone="254700000000", amount=40, reference="EDU-1001")

    assert base == request_fingerprint(phone="254700000000", amount=40, reference="EDU-1001")
    assert base != request_fingerprint(phone="254700000001", amount=40, reference="EDU-1001")
    assert base != request_fingerprint(phone="254700000000", amount=41, reference="EDU-1001")
    assert base != request_fingerprint(phone="254700000000", amount=40, reference="EDU-1002")
