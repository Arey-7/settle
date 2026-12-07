import pytest
from flask import Flask
from sqlalchemy import Engine, inspect

from app import create_app


def test_create_app_requires_database_url(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        create_app()


def test_create_app_stores_engine_and_creates_tables(app: Flask):
    engine = app.extensions["settle.engine"]

    assert isinstance(engine, Engine)
    assert engine.url.database == "settle_test"
    assert "payments" in inspect(engine).get_table_names()
