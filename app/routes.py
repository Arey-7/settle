from typing import Any, cast

from flask import Blueprint, current_app, request
from sqlalchemy import Engine, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.idempotency import request_fingerprint
from app.models import Payment
from app.parsing import (
    ValidationError,
    normalize_phone,
    parse_amount,
    parse_idempotency_key,
    parse_reference,
)

payments = Blueprint("payments", __name__)


def get_engine() -> Engine:
    return current_app.extensions["settle.engine"]


@payments.errorhandler(ValidationError)
def handle_validation_error(error: ValidationError):
    return {"error": str(error)}, 400


@payments.post("/payments")
def create_payment():
    body: Any = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ValidationError("request body must be a JSON object")
    fields = cast(dict[str, object], body)

    # Validate everything before touching the database.
    key = parse_idempotency_key(request.headers.get("Idempotency-Key"))
    phone = normalize_phone(fields.get("phone"))
    amount = parse_amount(fields.get("amount"))
    reference = parse_reference(fields.get("reference"))
    request_hash = request_fingerprint(phone=phone, amount=amount, reference=reference)

    with Session(get_engine()) as session, session.begin():
        # Insert, or do nothing if this key already exists. The UNIQUE constraint
        # decides, so two simultaneous retries cannot both create a payment.
        created = session.scalars(
            insert(Payment)
            .values(
                phone=phone,
                amount=amount,
                reference=reference,
                idempotency_key=key,
                request_hash=request_hash,
            )
            .on_conflict_do_nothing(index_elements=["idempotency_key"])
            .returning(Payment)
        ).first()
        if created is not None:
            return created.to_dict(), 201

        existing = session.scalars(
            select(Payment).where(Payment.idempotency_key == key)
        ).one()
        if existing.request_hash != request_hash:
            return {"error": "Idempotency-Key was already used with a different request"}, 409
        return existing.to_dict(), 200  # a retry: same payment, nothing new created


@payments.get("/payments/<payment_id>")
def get_payment(payment_id: str):
    with Session(get_engine()) as session:
        payment = session.get(Payment, payment_id)
        if payment is None:
            return {"error": "payment not found"}, 404
        return payment.to_dict(), 200
