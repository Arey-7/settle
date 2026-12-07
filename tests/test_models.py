from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.models import Base, Payment


def test_create_and_read_payment():
    engine = create_engine(
        "postgresql+psycopg://settle:settle@localhost:5432/settle_test")

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        payment = Payment(
            phone="254700000000",
            reference="EDU-1001",
            amount=40,
            idempotency_key="key-1",
            request_hash="0" * 64,
        )
        session.add(payment)
        session.commit()
        payment_id = payment.id

    with Session(engine) as session:
        saved = session.get(Payment, payment_id)

        assert saved is not None
        assert saved.amount == 40
        assert saved.status == "pending"
        assert saved.created_at.tzinfo is not None
