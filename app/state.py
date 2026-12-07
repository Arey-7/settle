from app.models import Payment

ALLOWED: dict[str,set[str]] = {
    "pending" : {"paid", "failed"},
    "paid" : set(),
    "failed" : set()
}

class InvalidTransition(Exception):
    pass

def can_transition(current: str, requested: str) -> bool:
    return requested in ALLOWED.get(current,set())

def transition(payment: Payment, requested: str) -> None:
    if not can_transition(payment.status, requested):
        raise InvalidTransition(
            f"Cannot transition payment from {payment.status!r} to {requested!r}"
        )
    payment.status = requested