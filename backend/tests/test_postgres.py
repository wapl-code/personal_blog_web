"""在随机创建的独立 PostgreSQL schema 中验证迁移和真实 API。"""

import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlalchemy.schema import CreateSchema, DropSchema

from app.core.config import Settings
from app.db.session import create_db_engine
from app.main import app


@pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL")
def test_migrations_and_api(monkeypatch):
    engine = create_db_engine(Settings())
    schema = f"test_{uuid4().hex}"
    config = Config(Path(__file__).resolve().parents[1] / "alembic.ini")
    with engine.begin() as connection:
        connection.execute(CreateSchema(schema))
    try:
        url = engine.url.update_query_dict({"options": f"-csearch_path={schema}"})
        monkeypatch.setenv("DATABASE_URL", url.render_as_string(hide_password=False))
        command.upgrade(config, "head")
        inspector = inspect(engine)
        for table in (
            "site",
            "users",
            "auth_sessions",
            "email_codes",
            "auth_rate_limits",
            "posts",
            "tags",
            "post_tags",
            "projects",
            "media",
            "home_slides",
        ):
            assert inspector.has_table(table, schema=schema)
        command.check(config)
        with TestClient(app) as client:
            assert client.get("/api/ready").status_code == 200
            assert client.get("/api/site").status_code == 401
        command.downgrade(config, "base")
        inspector = inspect(engine)
        for table in (
            "site",
            "users",
            "auth_sessions",
            "email_codes",
            "auth_rate_limits",
            "posts",
            "tags",
            "post_tags",
            "projects",
            "media",
            "home_slides",
        ):
            assert not inspector.has_table(table, schema=schema)
    finally:
        with engine.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True))
        engine.dispose()
