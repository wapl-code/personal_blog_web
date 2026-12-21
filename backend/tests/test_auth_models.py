"""在临时 PostgreSQL schema 中验证认证表结构和约束。"""

import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema, DropSchema

from app.core.config import Settings
from app.db.session import create_db_engine
from app.models import AuthSession, EmailCode, User

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)


@pytest.fixture
def migrated_engine(monkeypatch):
    base_engine = create_db_engine(Settings())
    schema = f"test_{uuid4().hex}"
    config = Config(Path(__file__).resolve().parents[1] / "alembic.ini")
    with base_engine.begin() as connection:
        connection.execute(CreateSchema(schema))
    engine = None
    try:
        url = base_engine.url.update_query_dict({"options": f"-csearch_path={schema}"})
        monkeypatch.setenv("DATABASE_URL", url.render_as_string(hide_password=False))
        command.upgrade(config, "head")
        engine = create_db_engine(Settings())
        yield engine, schema
    finally:
        if engine is not None:
            engine.dispose()
        with base_engine.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True))
        base_engine.dispose()


def test_auth_table_constraints_and_indexes(migrated_engine):
    engine, schema = migrated_engine
    inspector = inspect(engine)

    assert {
        constraint["name"]
        for constraint in inspector.get_unique_constraints("users", schema=schema)
    } >= {"uq_users_email"}
    assert {
        constraint["name"]
        for constraint in inspector.get_unique_constraints(
            "auth_sessions", schema=schema
        )
    } >= {"uq_auth_sessions_token_hash"}
    assert {
        constraint["name"]
        for constraint in inspector.get_check_constraints("users", schema=schema)
    } >= {"ck_users_role"}
    assert {
        constraint["name"]
        for constraint in inspector.get_check_constraints(
            "email_codes", schema=schema
        )
    } >= {"ck_email_codes_purpose", "ck_email_codes_attempts"}
    assert {
        index["name"]
        for index in inspector.get_indexes("email_codes", schema=schema)
    } >= {"ix_email_codes_email_purpose_created_at"}
    assert {
        index["name"]
        for index in inspector.get_indexes("auth_sessions", schema=schema)
    } >= {"ix_auth_sessions_user_id", "ix_auth_sessions_expires_at"}
    assert {
        constraint["name"]
        for constraint in inspector.get_check_constraints(
            "auth_rate_limits", schema=schema
        )
    } >= {"ck_auth_rate_limits_count"}
    foreign_keys = inspector.get_foreign_keys("auth_sessions", schema=schema)
    assert any(
        foreign_key["referred_table"] == "users"
        and foreign_key["constrained_columns"] == ["user_id"]
        for foreign_key in foreign_keys
    )


def test_auth_constraints_reject_invalid_rows(migrated_engine):
    engine, _ = migrated_engine
    expires_at = datetime.now(UTC) + timedelta(minutes=10)

    with Session(engine) as session:
        user = User(
            email="user@example.com",
            password_hash="password-hash",
            display_name="User",
        )
        session.add(user)
        session.flush()
        user_id = user.id
        session.commit()

    def expect_integrity_error(instance):
        with Session(engine) as session:
            with pytest.raises(IntegrityError):
                session.add(instance)
                session.commit()
            session.rollback()

    expect_integrity_error(
        User(
            email="user@example.com",
            password_hash="password-hash",
            display_name="Duplicate",
        )
    )
    expect_integrity_error(
        User(
            email="invalid-role@example.com",
            password_hash="password-hash",
            display_name="Invalid role",
            role="owner",
        )
    )
    expect_integrity_error(
        AuthSession(
            user_id=user_id + 999999,
            token_hash="a" * 64,
            expires_at=expires_at,
        )
    )
    expect_integrity_error(
        EmailCode(
            email="user@example.com",
            purpose="unknown",
            code_hash="code-hash",
            expires_at=expires_at,
        )
    )
    expect_integrity_error(
        EmailCode(
            email="user@example.com",
            purpose="login",
            code_hash="code-hash",
            expires_at=expires_at,
            attempts=-1,
        )
    )
