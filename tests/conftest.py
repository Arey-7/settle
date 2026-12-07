from collections.abc import Iterator

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine, create_engine

from app import create_app
from app.models import Base

TEST_DATABASE_URL = "postgresql+psycopg://settle:settle@localhost:5432/settle_test"


@pytest.fixture
def app() -> Iterator[Flask]:
    # Start every test from empty tables; create_app() recreates them.
    cleanup_engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.drop_all(cleanup_engine)
    cleanup_engine.dispose()

    app = create_app({"TESTING": True, "DATABASE_URL": TEST_DATABASE_URL})
    yield app

    engine: Engine = app.extensions["settle.engine"]
    engine.dispose()


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()
