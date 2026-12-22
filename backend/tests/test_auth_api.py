"""在临时 PostgreSQL schema 中验证认证、验证码和会话接口。"""

import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema, DropSchema

from app.api.auth import PASSWORD_LOGIN_LIMIT
from app.api.deps import get_email_sender
from app.cli import main as cli_main
from app.core.config import Settings
from app.core.security import hash_password, hash_session_token, verify_password
from app.db.session import create_db_engine
from app.main import app
from app.models import AuthSession, EmailCode, User
from app.services.email import EmailDeliveryError
from app.services.email_codes import EmailCodePurpose

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)

PASSWORD = "correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}


@dataclass(frozen=True)
class SentCode:
    email: str
    code: str
    purpose: EmailCodePurpose


class FakeEmailSender:
    def __init__(self):
        self.sent: list[SentCode] = []

    def send_code(self, email: str, code: str, purpose: EmailCodePurpose) -> None:
        self.sent.append(SentCode(email=email, code=code, purpose=purpose))


class FailingEmailSender:
    def send_code(self, email: str, code: str, purpose: EmailCodePurpose) -> None:
        raise EmailDeliveryError("smtp unavailable")


@pytest.fixture
def auth_client(monkeypatch):
    base_engine = create_db_engine(Settings())
    schema = f"test_{uuid4().hex}"
    config = Config(Path(__file__).resolve().parents[1] / "alembic.ini")
    with base_engine.begin() as connection:
        connection.execute(CreateSchema(schema))
    try:
        url = base_engine.url.update_query_dict({"options": f"-csearch_path={schema}"})
        monkeypatch.setenv("DATABASE_URL", url.render_as_string(hide_password=False))
        monkeypatch.setenv("SESSION_COOKIE_SECURE", "false")
        monkeypatch.setenv("ALLOWED_ORIGINS", "http://127.0.0.1:5173")
        command.upgrade(config, "head")

        password_hash = hash_password(PASSWORD)
        verified_at = datetime.now(UTC)
        schema_engine = create_db_engine(Settings())
        with Session(schema_engine) as session:
            session.add_all(
                [
                    User(
                        email="user@example.com",
                        password_hash=password_hash,
                        display_name="Normal User",
                        email_verified_at=verified_at,
                    ),
                    User(
                        email="unverified@example.com",
                        password_hash=password_hash,
                        display_name="Unverified User",
                    ),
                    User(
                        email="inactive@example.com",
                        password_hash=password_hash,
                        display_name="Inactive User",
                        email_verified_at=verified_at,
                        is_active=False,
                    ),
                ]
            )
            session.commit()
        schema_engine.dispose()

        with TestClient(app) as client:
            yield client
    finally:
        with base_engine.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True))
        base_engine.dispose()


@pytest.fixture
def fake_email(auth_client):
    sender = FakeEmailSender()
    app.dependency_overrides[get_email_sender] = lambda: sender
    try:
        yield sender
    finally:
        app.dependency_overrides.pop(get_email_sender, None)


def latest_code(
    fake_email: FakeEmailSender,
    email: str,
    purpose: EmailCodePurpose,
) -> str:
    for sent in reversed(fake_email.sent):
        if sent.email == email and sent.purpose == purpose:
            return sent.code
    raise AssertionError("没有找到预期的验证码邮件")


def test_password_login_me_and_logout(auth_client):
    client = auth_client

    response = client.get("/api/auth/me")
    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "AUTH_REQUIRED"

    response = client.post(
        "/api/auth/login/password",
        json={"email": "  USER@Example.com ", "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    user = response.json()
    assert set(user) == {
        "id",
        "email",
        "display_name",
        "role",
        "avatar_url",
        "created_at",
    }
    assert user["email"] == "user@example.com"
    assert user["display_name"] == "Normal User"
    assert user["role"] == "user"

    cookie_header = response.headers["set-cookie"].lower()
    assert "wapl_session=" in cookie_header
    assert "httponly" in cookie_header
    assert "samesite=lax" in cookie_header
    assert "max-age=604800" in cookie_header

    raw_token = client.cookies.get("wapl_session")
    assert raw_token
    with Session(app.state.engine) as session:
        sessions = session.scalars(select(AuthSession)).all()
        assert len(sessions) == 1
        assert sessions[0].token_hash == hash_session_token(raw_token)
        assert sessions[0].revoked_at is None

    response = client.get("/api/auth/me")
    assert response.status_code == 200
    assert response.json() == user

    response = client.post("/api/auth/logout", headers=CSRF_HEADERS)
    assert response.status_code == 204
    assert response.content == b""

    with Session(app.state.engine) as session:
        assert session.scalars(select(AuthSession)).one().revoked_at is not None

    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_login_rejects_invalid_credentials_and_unusable_accounts(auth_client):
    cases = [
        ("user@example.com", "wrong password"),
        ("missing@example.com", PASSWORD),
        ("unverified@example.com", PASSWORD),
        ("inactive@example.com", PASSWORD),
    ]
    for email, password in cases:
        response = auth_client.post(
            "/api/auth/login/password",
            json={"email": email, "password": password},
            headers=CSRF_HEADERS,
        )
        assert response.status_code == 401
        assert response.json() == {
            "detail": {
                "code": "INVALID_CREDENTIALS",
                "message": "邮箱或密码错误",
            }
        }
        assert auth_client.cookies.get("wapl_session") is None


def test_write_requests_require_csrf_header_and_allowed_origin(auth_client):
    payload = {"email": "user@example.com", "password": PASSWORD}

    response = auth_client.post("/api/auth/login/password", json=payload)
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "CSRF_CHECK_FAILED"

    response = auth_client.post(
        "/api/auth/login/password",
        json=payload,
        headers={**CSRF_HEADERS, "Origin": "https://evil.example"},
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "CSRF_CHECK_FAILED"

    response = auth_client.post(
        "/api/auth/login/password",
        json=payload,
        headers={**CSRF_HEADERS, "Origin": "http://127.0.0.1:5173"},
    )
    assert response.status_code == 200


def test_expired_session_is_rejected(auth_client):
    response = auth_client.post(
        "/api/auth/login/password",
        json={"email": "user@example.com", "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200

    with Session(app.state.engine) as session:
        auth_session = session.scalars(select(AuthSession)).one()
        auth_session.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        session.commit()

    response = auth_client.get("/api/auth/me")
    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "AUTH_REQUIRED"


def test_registration_verifies_email_and_logs_in(auth_client, fake_email):
    email = "new@example.com"
    response = auth_client.post(
        "/api/auth/register/send-code",
        json={"email": email},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 202
    assert response.json() == {"status": "accepted"}
    assert len(fake_email.sent) == 1
    sent = fake_email.sent[0]
    assert sent.email == email
    assert sent.purpose == EmailCodePurpose.REGISTER
    assert re.fullmatch(r"\d{6}", sent.code)

    response = auth_client.post(
        "/api/auth/register",
        json={
            "email": email,
            "code": sent.code,
            "password": PASSWORD,
            "display_name": "New User",
        },
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    user = response.json()
    assert set(user) == {
        "id",
        "email",
        "display_name",
        "role",
        "avatar_url",
        "created_at",
    }
    assert user["email"] == email
    assert user["display_name"] == "New User"
    assert user["role"] == "user"
    assert auth_client.cookies.get("wapl_session")

    response = auth_client.get("/api/auth/me")
    assert response.status_code == 200
    assert response.json() == user

    with Session(app.state.engine) as session:
        created = session.scalar(select(User).where(User.email == email))
        assert created is not None
        assert created.email_verified_at is not None
        assert verify_password(PASSWORD, created.password_hash)

    response = auth_client.post(
        "/api/auth/register/send-code",
        json={"email": email},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "EMAIL_ALREADY_REGISTERED"


def test_code_login_does_not_reveal_accounts_and_existing_user_can_login(
    auth_client, fake_email
):
    for email in (
        "missing@example.com",
        "unverified@example.com",
        "inactive@example.com",
    ):
        response = auth_client.post(
            "/api/auth/login/send-code",
            json={"email": email},
            headers=CSRF_HEADERS,
        )
        assert response.status_code == 202
        assert response.json() == {"status": "accepted"}
    assert fake_email.sent == []

    response = auth_client.post(
        "/api/auth/login/code",
        json={"email": "missing@example.com", "code": "123456"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "INVALID_CODE"

    response = auth_client.post(
        "/api/auth/login/send-code",
        json={"email": "user@example.com"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 202
    assert len(fake_email.sent) == 1
    code = latest_code(fake_email, "user@example.com", EmailCodePurpose.LOGIN)

    response = auth_client.post(
        "/api/auth/login/code",
        json={"email": "USER@Example.COM", "code": code},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["email"] == "user@example.com"
    assert auth_client.cookies.get("wapl_session")
    assert auth_client.get("/api/auth/me").status_code == 200

    response = auth_client.post(
        "/api/auth/login/code",
        json={"email": "user@example.com", "code": code},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "INVALID_CODE"


def test_code_send_has_cooldown(auth_client, fake_email):
    email = "cooldown@example.com"
    response = auth_client.post(
        "/api/auth/register/send-code",
        json={"email": email},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 202

    response = auth_client.post(
        "/api/auth/register/send-code",
        json={"email": email},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 429
    assert response.json()["detail"]["code"] == "RATE_LIMITED"
    assert len(fake_email.sent) == 1


def test_registration_code_attempts_are_limited(auth_client, fake_email):
    email = "attempts@example.com"
    response = auth_client.post(
        "/api/auth/register/send-code",
        json={"email": email},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 202
    code = latest_code(fake_email, email, EmailCodePurpose.REGISTER)
    wrong_code = "000000" if code != "000000" else "000001"

    for _ in range(5):
        response = auth_client.post(
            "/api/auth/register",
            json={"email": email, "code": wrong_code, "password": PASSWORD},
            headers=CSRF_HEADERS,
        )
        assert response.status_code == 401
        assert response.json()["detail"]["code"] == "INVALID_CODE"

    response = auth_client.post(
        "/api/auth/register",
        json={"email": email, "code": code, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 401
    with Session(app.state.engine) as session:
        assert session.scalar(select(User.id).where(User.email == email)) is None


def test_expired_email_code_is_rejected(auth_client, fake_email):
    email = "user@example.com"
    response = auth_client.post(
        "/api/auth/login/send-code",
        json={"email": email},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 202
    code = latest_code(fake_email, email, EmailCodePurpose.LOGIN)

    with Session(app.state.engine) as session:
        email_code = session.scalar(
            select(EmailCode).where(
                EmailCode.email == email,
                EmailCode.purpose == EmailCodePurpose.LOGIN.value,
            )
        )
        assert email_code is not None
        email_code.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        session.commit()

    response = auth_client.post(
        "/api/auth/login/code",
        json={"email": email, "code": code},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "INVALID_CODE"


def test_password_reset_changes_password_and_revokes_sessions(
    auth_client, fake_email
):
    email = "user@example.com"
    new_password = "a different correct password"
    response = auth_client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    response = auth_client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200

    response = auth_client.post(
        "/api/auth/password/send-code",
        json={"email": email},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 202
    code = latest_code(fake_email, email, EmailCodePurpose.RESET_PASSWORD)

    response = auth_client.post(
        "/api/auth/password/reset",
        json={"email": email, "code": code, "new_password": new_password},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 204
    assert response.content == b""
    assert auth_client.get("/api/auth/me").status_code == 401

    with Session(app.state.engine) as session:
        sessions = session.scalars(select(AuthSession)).all()
        assert len(sessions) == 2
        assert all(auth_session.revoked_at is not None for auth_session in sessions)
        user = session.scalar(select(User).where(User.email == email))
        assert user is not None
        assert verify_password(new_password, user.password_hash)

    response = auth_client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 401

    response = auth_client.post(
        "/api/auth/login/password",
        json={"email": email, "password": new_password},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200


def test_password_login_is_rate_limited(auth_client):
    payload = {"email": "missing@example.com", "password": PASSWORD}
    for _ in range(PASSWORD_LOGIN_LIMIT):
        response = auth_client.post(
            "/api/auth/login/password",
            json=payload,
            headers=CSRF_HEADERS,
        )
        assert response.status_code == 401

    response = auth_client.post(
        "/api/auth/login/password",
        json=payload,
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 429
    assert response.json()["detail"]["code"] == "RATE_LIMITED"


def test_email_delivery_failure_returns_503_and_invalidates_code(auth_client):
    app.dependency_overrides[get_email_sender] = lambda: FailingEmailSender()
    try:
        response = auth_client.post(
            "/api/auth/register/send-code",
            json={"email": "mail-failure@example.com"},
            headers=CSRF_HEADERS,
        )
    finally:
        app.dependency_overrides.pop(get_email_sender, None)

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "EMAIL_DELIVERY_FAILED"
    with Session(app.state.engine) as session:
        email_code = session.scalar(
            select(EmailCode).where(EmailCode.email == "mail-failure@example.com")
        )
        assert email_code is not None
        assert email_code.consumed_at is not None


def test_admin_overview_requires_admin_role(auth_client):
    email = "admin@example.com"
    response = auth_client.post(
        "/api/auth/login/password",
        json={"email": "user@example.com", "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200

    response = auth_client.get("/api/admin/overview")
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "FORBIDDEN"

    response = auth_client.post("/api/auth/logout", headers=CSRF_HEADERS)
    assert response.status_code == 204
    response = auth_client.get("/api/admin/overview")
    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "AUTH_REQUIRED"

    exit_code = cli_main(
        [
            "create-admin",
            "--email",
            email,
            "--password",
            PASSWORD,
            "--name",
            "Admin User",
        ]
    )
    assert exit_code == 0

    response = auth_client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["role"] == "admin"

    response = auth_client.get("/api/admin/overview")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "message": "管理员权限验证通过",
    }
