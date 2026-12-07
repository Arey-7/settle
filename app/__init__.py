import os
from typing import Any

from flask import Flask
from sqlalchemy import create_engine

from app.models import Base
from app.routes import payments


def create_app(config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__)
    app.config["DATABASE_URL"] = os.environ.get("DATABASE_URL")
    if config:
        app.config.update(config)

    database_url = app.config["DATABASE_URL"]
    if not database_url:
        raise RuntimeError("DATABASE_URL is not set (pass it in config or the environment)")

    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    app.extensions["settle.engine"] = engine

    @app.get("/health")
    def health():
        return {"status": "ok"}

    app.register_blueprint(payments)

    return app
