"""在临时 PostgreSQL schema 中验证认证、验证码和会话接口。"""

import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.auth import (
    CODE_FAILURE_SOURCE_DAILY_LIMIT,
    EMAIL_CODE_IP_HOURLY_LIMIT,
    EMAIL_CODE_SOURCE_HOURLY_LIMIT,
    PASSWORD_LOGIN_IP_LIMIT,
    PASSWORD_LOGIN_LIMIT,
    REGISTER_CHECK_IP_LIMIT,
)
from app.api.deps import get_email_sender
from app.cli import main as cli_main
from app.core.security import hash_password, hash_session_token, verify_password
from app.main import app
from app.models import AuthRateLimit, AuthSession, EmailCode, User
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
def auth_client(api_client):
    password_hash = hash_password(PASSWORD)
    verified_at = datetime.now(UTC)
    return api_client(
        users=[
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
    overview = response.json()
    assert overview["status"] == "ok"
    assert overview["users"] == 4


def post(client, path, **payload):
    return client.post(f"/api/auth/{path}", json=payload, headers=CSRF_HEADERS)


def other_client(address):
    """来自另一个 IP 的客户端，共用已经启动的应用。"""
    return TestClient(app, client=(address, 50000))


def skip_wait(seconds):
    """让所有限流窗口提前开始，相当于等待了一段时间。"""
    with Session(app.state.engine) as session:
        for row in session.scalars(select(AuthRateLimit)):
            row.window_started_at -= timedelta(seconds=seconds)
        session.commit()


def rate_limit_rows():
    with Session(app.state.engine) as session:
        return session.scalar(select(func.count()).select_from(AuthRateLimit))


def assert_rate_limited(response):
    assert response.status_code == 429
    detail = response.json()["detail"]
    assert detail["code"] == "RATE_LIMITED"
    assert "后再试" in detail["message"]
    assert int(response.headers["Retry-After"]) > 0


def test_another_ip_cannot_block_the_owner_from_receiving_codes(
    auth_client, fake_email
):
    email = "user@example.com"
    attacker = other_client("203.0.113.9")
    for path in ("login/send-code", "password/send-code"):
        for _ in range(EMAIL_CODE_SOURCE_HOURLY_LIMIT):
            assert post(attacker, path, email=email).status_code == 202
            skip_wait(61)
        assert_rate_limited(post(attacker, path, email=email))

        fake_email.sent.clear()
        assert post(auth_client, path, email=email).status_code == 202
        assert len(fake_email.sent) == 1


def test_blocked_ip_does_not_use_up_email_quota_or_add_rows(auth_client, fake_email):
    attacker = other_client("203.0.113.9")
    for index in range(EMAIL_CODE_IP_HOURLY_LIMIT):
        response = post(attacker, "login/send-code", email=f"nobody{index}@example.com")
        assert response.status_code == 202
    rows = rate_limit_rows()
    for index in range(5):
        assert_rate_limited(
            post(attacker, "login/send-code", email=f"blocked{index}@example.com")
        )
    assert rate_limit_rows() == rows


def test_blocked_password_logins_do_not_add_rows(auth_client):
    for index in range(PASSWORD_LOGIN_IP_LIMIT):
        response = post(
            auth_client,
            "login/password",
            email=f"nobody{index}@example.com",
            password=PASSWORD,
        )
        assert response.status_code == 401
    rows = rate_limit_rows()
    response = post(
        auth_client, "login/password", email="blocked@example.com", password=PASSWORD
    )
    assert_rate_limited(response)
    assert rate_limit_rows() == rows


def test_registration_lookups_are_rate_limited(auth_client, fake_email):
    for _ in range(REGISTER_CHECK_IP_LIMIT):
        response = post(auth_client, "register/send-code", email="user@example.com")
        assert response.status_code == 409
    assert_rate_limited(
        post(auth_client, "register/send-code", email="user@example.com")
    )
    # 查询次数单独计算，不影响登录验证码。
    assert (
        post(auth_client, "login/send-code", email="user@example.com").status_code == 202
    )


def test_code_failures_are_capped_across_reissued_codes(auth_client, fake_email):
    email = "user@example.com"
    failures = 0
    while failures < CODE_FAILURE_SOURCE_DAILY_LIMIT:
        assert post(auth_client, "login/send-code", email=email).status_code == 202
        skip_wait(61)
        code = latest_code(fake_email, email, EmailCodePurpose.LOGIN)
        wrong_code = "000000" if code != "000000" else "000001"
        for _ in range(5):
            response = post(auth_client, "login/code", email=email, code=wrong_code)
            assert response.status_code == 401
            failures += 1

    assert post(auth_client, "login/send-code", email=email).status_code == 202
    code = latest_code(fake_email, email, EmailCodePurpose.LOGIN)
    assert_rate_limited(post(auth_client, "login/code", email=email, code=code))

    # 邮箱主人从自己的网络仍然可以登录，成功不计入次数。
    owner = other_client("198.51.100.7")
    assert post(owner, "login/code", email=email, code=code).status_code == 200


def test_failed_delivery_releases_the_email_quota_for_registration(auth_client):
    app.dependency_overrides[get_email_sender] = lambda: FailingEmailSender()
    try:
        for _ in range(EMAIL_CODE_SOURCE_HOURLY_LIMIT + 1):
            response = post(auth_client, "register/send-code", email="new@example.com")
            assert response.status_code == 503
    finally:
        app.dependency_overrides.pop(get_email_sender, None)

    sender = FakeEmailSender()
    app.dependency_overrides[get_email_sender] = lambda: sender
    try:
        response = post(auth_client, "register/send-code", email="new@example.com")
        assert response.status_code == 202
        assert len(sender.sent) == 1
        assert_rate_limited(
            post(auth_client, "register/send-code", email="new@example.com")
        )
    finally:
        app.dependency_overrides.pop(get_email_sender, None)


@pytest.mark.parametrize("path", ["login/send-code", "password/send-code"])
def test_delivery_failure_does_not_reveal_existing_accounts(auth_client, path):
    app.dependency_overrides[get_email_sender] = lambda: FailingEmailSender()
    try:
        for email in ("user@example.com", "missing@example.com"):
            response = post(auth_client, path, email=email)
            assert response.status_code == 202
            assert response.json() == {"status": "accepted"}
            assert_rate_limited(post(auth_client, path, email=email))
    finally:
        app.dependency_overrides.pop(get_email_sender, None)
    with Session(app.state.engine) as session:
        assert session.scalars(select(EmailCode)).one().consumed_at is not None


@pytest.mark.parametrize("path", ["login/send-code", "password/send-code"])
def test_repeated_delivery_failures_do_not_reveal_existing_accounts(auth_client, path):
    """邮件服务故障时，多次重试得到的结果也必须一致。"""
    app.dependency_overrides[get_email_sender] = lambda: FailingEmailSender()
    results = {}
    try:
        for email in ("user@example.com", "missing@example.com"):
            results[email] = []
            for _ in range(EMAIL_CODE_SOURCE_HOURLY_LIMIT + 1):
                results[email].append(post(auth_client, path, email=email).status_code)
                skip_wait(61)
    finally:
        app.dependency_overrides.pop(get_email_sender, None)
    expected = [202] * EMAIL_CODE_SOURCE_HOURLY_LIMIT + [429]
    assert results == {"user@example.com": expected, "missing@example.com": expected}


def test_registration_can_be_closed(api_client, fake_email):
    client = api_client(users=[], env={"REGISTRATION_ENABLED": "false"})
    response = post(client, "register/send-code", email="new@example.com")
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "REGISTRATION_CLOSED"
    response = post(
        client, "register", email="new@example.com", code="123456", password=PASSWORD
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "REGISTRATION_CLOSED"
    assert fake_email.sent == []
    assert client.get("/api/site/public").json()["registration_enabled"] is False


def test_registration_without_nickname_does_not_reveal_the_email(
    auth_client, fake_email
):
    email = "123456789@qq.com"
    assert post(auth_client, "register/send-code", email=email).status_code == 202
    response = post(
        auth_client,
        "register",
        email=email,
        code=latest_code(fake_email, email, EmailCodePurpose.REGISTER),
        password=PASSWORD,
        display_name=" \u200b ",
    )
    assert response.status_code == 201
    assert response.json()["display_name"].startswith("访客")
    assert "123456789" not in response.json()["display_name"]


def test_unknown_accounts_take_as_long_as_existing_ones(auth_client, monkeypatch):
    calls = []
    monkeypatch.setattr(
        "app.services.auth.verify_dummy_password", lambda value: calls.append("password")
    )
    monkeypatch.setattr(
        "app.services.email_codes.verify_dummy_password", lambda value: calls.append("code")
    )
    post(auth_client, "login/password", email="missing@example.com", password=PASSWORD)
    post(auth_client, "login/code", email="missing@example.com", code="123456")
    assert calls == ["password", "code"]


def test_validation_errors_do_not_echo_passwords(auth_client):
    response = post(
        auth_client, "register", email="new@example.com", code="123456", password="hunter2"
    )
    assert response.status_code == 422
    assert response.json() == {
        "detail": {
            "code": "VALIDATION_ERROR",
            "message": "密码：至少需要 8 个字符",
            "fields": [{"field": "password", "message": "至少需要 8 个字符"}],
        }
    }

    response = auth_client.post(
        "/api/auth/login/password",
        content='{"email": "user@example.com", "password": "\\ud800hunter2"}',
        headers={**CSRF_HEADERS, "Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "VALIDATION_ERROR"
    assert "hunter2" not in response.text


def test_login_occasionally_purges_expired_sessions(auth_client, monkeypatch):
    post(auth_client, "login/password", email="user@example.com", password=PASSWORD)
    with Session(app.state.engine) as session:
        session.scalars(select(AuthSession)).one().expires_at -= timedelta(days=30)
        session.commit()
    monkeypatch.setattr("app.api.auth.PURGE_LOGIN_INTERVAL", 1)
    post(auth_client, "login/password", email="user@example.com", password=PASSWORD)
    with Session(app.state.engine) as session:
        assert session.scalar(select(func.count()).select_from(AuthSession)) == 1
