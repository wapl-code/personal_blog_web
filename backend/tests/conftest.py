"""测试公共配置。

安全约束：测试绝不读取 backend/.env，也绝不连接其中的数据库。
数据库测试需要同时设置 RUN_DB_TESTS=1 和 TEST_DATABASE_URL，且库名必须包含 test。
"""

import os
import tempfile
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.engine import make_url

from app.core.config import Settings

_UNREACHABLE_DATABASE = "postgresql+psycopg://test@127.0.0.1:1/unused_test"
RUN_DB_TESTS = os.getenv("RUN_DB_TESTS") == "1"


def _test_database_url() -> str:
    if not RUN_DB_TESTS:
        return _UNREACHABLE_DATABASE
    value = os.getenv("TEST_DATABASE_URL", "")
    if not value:
        raise pytest.UsageError(
            "RUN_DB_TESTS=1 时必须设置 TEST_DATABASE_URL，指向专用的测试数据库"
        )
    if "test" not in (make_url(value).database or "").lower():
        raise pytest.UsageError("TEST_DATABASE_URL 的数据库名必须包含 test")
    return value


# 必须在任何测试创建 Settings 之前完成，确保 .env 里的真实配置不会被读取。
Settings.model_config["env_file"] = None
os.environ.update(
    DATABASE_URL=_test_database_url(),
    UPLOAD_DIR=tempfile.mkdtemp(prefix="wapl-test-uploads-"),
    SMTP_HOST="127.0.0.1",
    SMTP_PORT="1",
    SMTP_USERNAME="",
    SMTP_PASSWORD="",
    MUSIC_NETEASE_BASE_URL="http://127.0.0.1:1",
    MUSIC_API_BASE_URL="http://127.0.0.1:1/",
    SESSION_COOKIE_SECURE="false",
    ALLOWED_ORIGINS="http://127.0.0.1:5173",
)

from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import Engine, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402
from sqlalchemy.schema import CreateSchema, DropSchema  # noqa: E402

from alembic import command  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.db.session import create_db_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402

PASSWORD = "correct horse battery staple"


def alembic_config() -> Config:
    return Config(Path(__file__).resolve().parents[1] / "alembic.ini")


@contextmanager
def temporary_schema(monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    """创建随机 schema，并让 DATABASE_URL 只指向它；结束后删除。"""
    base_engine = create_db_engine(Settings())
    schema = f"test_{uuid4().hex}"
    with base_engine.begin() as connection:
        connection.execute(CreateSchema(schema))
    try:
        url = base_engine.url.update_query_dict({"options": f"-csearch_path={schema}"})
        monkeypatch.setenv("DATABASE_URL", url.render_as_string(hide_password=False))
        probe = create_db_engine(Settings())
        try:
            with probe.connect() as connection:
                current = connection.scalar(text("select current_schema()"))
            assert current == schema, "测试连接没有落在临时 schema 中"
        finally:
            probe.dispose()
        yield schema
    finally:
        with base_engine.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True))
        base_engine.dispose()


@pytest.fixture
def migrated_schema(monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    with temporary_schema(monkeypatch) as schema:
        command.upgrade(alembic_config(), "head")
        yield schema


@pytest.fixture
def db_engine(migrated_schema: str) -> Iterator[Engine]:
    """直接访问临时 schema，用于准备或核对数据。"""
    engine = create_db_engine(Settings())
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def api_client(
    db_engine: Engine, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> Iterator[Callable[..., TestClient]]:
    """返回工厂：api_client(users=[User(...)], env={...}) -> TestClient。"""
    opened: list[TestClient] = []

    def start(
        users: list[User] | None = None, env: dict[str, str] | None = None
    ) -> TestClient:
        monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
        for key, value in (env or {}).items():
            monkeypatch.setenv(key, value)
        with Session(db_engine) as session:
            session.add_all(default_users() if users is None else users)
            session.commit()
        client = TestClient(app)
        client.__enter__()
        opened.append(client)
        return client

    try:
        yield start
    finally:
        for client in reversed(opened):
            client.__exit__(None, None, None)


def default_users() -> list[User]:
    """admin@example.com 管理员与 reader@example.com 普通用户，密码均为 PASSWORD。"""
    password_hash = hash_password(PASSWORD)
    verified_at = datetime.now(UTC)
    return [
        User(
            email="admin@example.com",
            password_hash=password_hash,
            display_name="Admin",
            role="admin",
            email_verified_at=verified_at,
        ),
        User(
            email="reader@example.com",
            password_hash=password_hash,
            display_name="Reader",
            email_verified_at=verified_at,
        ),
    ]
