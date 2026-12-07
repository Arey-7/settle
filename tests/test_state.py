import pytest

from app.models import Payment
from app.state import InvalidTransition, transition

def make_payment(status: str = "pending") -> Payment:
    return Payment(
        phone="254700000000",
        reference="EDU-1001",
        amount=40,
        status=status,
    )

def test_pending_to_paid():
    payment = make_payment("pending")
    transition(payment, "paid")
    assert payment.status == "paid"

def test_pending_to_failed():
    payment = make_payment("pending")
    transition(payment, "failed")
    assert payment.status == "failed"

@pytest.mark.parametrize(
    ("current", "requested"),
    [
        ("paid", "failed"),
        ("failed", "paid"),
        ("paid", "pending"),
    ],
)
def test_invalid_transition_raise(current: str, requested:str):
    payment = make_payment(current)
    with pytest.raises(InvalidTransition):
        transition(payment, requested)
    assert payment.status == current