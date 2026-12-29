"""在随机创建的独立 PostgreSQL schema 中验证迁移和真实 API。"""

import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.config import Config
from conftest import alembic_config, temporary_schema
from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.schema import CreateSchema, DropSchema

from alembic import command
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


@pytest.fixture
def old_schema(monkeypatch):
    """停在 0011 的数据库，相当于升级前的线上版本。"""
    with temporary_schema(monkeypatch) as schema:
        command.upgrade(alembic_config(), "0011")
        engine = create_db_engine(Settings())
        try:
            yield engine, schema
        finally:
            engine.dispose()


@pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL")
def test_upgrade_keeps_existing_data(old_schema):
    engine, _ = old_schema
    with engine.begin() as connection:
        connection.execute(text("UPDATE site SET title = '旧标题', bio = '旧签名' WHERE id = 1"))
        connection.execute(
            text(
                "INSERT INTO projects (title, slug, description_md, status)"
                " VALUES ('旧项目', 'old', '说明', 'published')"
            )
        )
    command.upgrade(alembic_config(), "head")
    with engine.connect() as connection:
        site = connection.execute(
            text("SELECT title, bio, public_sections FROM site WHERE id = 1")
        ).one()
        project = connection.execute(
            text("SELECT title, description_md, tech_stack, role FROM projects")
        ).one()
    assert tuple(site) == ("旧标题", "旧签名", [])
    assert tuple(project) == ("旧项目", "说明", [], None)


@pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL")
def test_migration_gives_up_when_a_table_stays_locked(old_schema):
    engine, schema = old_schema
    with engine.begin() as connection:
        # 相当于有一个读取过站点设置、但一直没有结束的事务。
        connection.execute(text("SELECT title FROM site"))
        connection.execute(text("LOCK TABLE projects IN ACCESS SHARE MODE"))
        with pytest.raises(OperationalError, match="lock timeout"):
            command.upgrade(alembic_config(), "head")
    columns = {column["name"] for column in inspect(engine).get_columns("site", schema=schema)}
    assert "public_sections" not in columns

    command.upgrade(alembic_config(), "head")
    columns = {column["name"] for column in inspect(engine).get_columns("site", schema=schema)}
    assert "public_sections" in columns
