from typing import Any, cast

from flask import Blueprint, current_app, request
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.models import Payment
from app.parsing import ValidationError, normalize_phone, parse_amount, parse_reference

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
    phone = normalize_phone(fields.get("phone"))
    amount = parse_amount(fields.get("amount"))
    reference = parse_reference(fields.get("reference"))

    with Session(get_engine()) as session, session.begin():
        payment = Payment(phone=phone, amount=amount, reference=reference)
        session.add(payment)
        session.flush()  # fills in defaults (id, status, created_at)
        data = payment.to_dict()

    return data, 201


@payments.get("/payments/<payment_id>")
def get_payment(payment_id: str):
    with Session(get_engine()) as session:
        payment = session.get(Payment, payment_id)
        if payment is None:
            return {"error": "payment not found"}, 404
        return payment.to_dict(), 200
