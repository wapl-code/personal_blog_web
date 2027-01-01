"""在临时 PostgreSQL schema 中验证后台用户管理和留言提醒邮件。"""

import os

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api import notifications
from app.core.config import Settings
from app.main import app
from app.services.email import EmailDeliveryError, SmtpEmailSender

PASSWORD = "correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}
needs_database = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)


def login(client, email):
    return client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )


def set_active(client, user_id, active):
    return client.put(
        f"/api/admin/users/{user_id}", json={"is_active": active}, headers=CSRF_HEADERS
    )


def post_message(client, content="你好"):
    response = client.post("/api/guestbook", json={"content": content}, headers=CSRF_HEADERS)
    assert response.status_code == 201
    return response.json()


@needs_database
def test_admin_can_search_and_filter_users(api_client):
    client = api_client()
    login(client, "reader@example.com")
    assert client.get("/api/admin/users").status_code == 403
    post_message(client)

    login(client, "admin@example.com")
    data = client.get("/api/admin/users").json()
    assert data["total"] == 2
    users = {item["email"]: item for item in data["items"]}
    assert users["reader@example.com"]["message_count"] == 1
    assert users["admin@example.com"]["role"] == "admin"
    assert "password_hash" not in users["reader@example.com"]

    def emails(**params):
        items = client.get("/api/admin/users", params=params).json()["items"]
        return [item["email"] for item in items]

    assert emails(q="READER") == ["reader@example.com"]
    assert emails(q="%") == []
    assert emails(status="disabled") == []


@needs_database
def test_disabling_a_user_ends_their_login(api_client):
    admin = api_client()
    login(admin, "admin@example.com")
    reader_id = admin.get("/api/admin/users", params={"q": "reader"}).json()["items"][0]["id"]
    with TestClient(app) as reader:
        assert login(reader, "reader@example.com").status_code == 200
        response = set_active(admin, reader_id, False)
        assert response.status_code == 200
        assert response.json()["is_active"] is False
        assert reader.get("/api/auth/me").status_code == 401
        assert login(reader, "reader@example.com").status_code == 401

        assert set_active(admin, reader_id, True).json()["is_active"] is True
        # 重新启用后要重新登录，之前的登录不会恢复。
        assert reader.get("/api/auth/me").status_code == 401
        assert login(reader, "reader@example.com").status_code == 200


@needs_database
def test_admins_are_protected(api_client):
    client = api_client()
    login(client, "admin@example.com")
    admin_id = client.get("/api/auth/me").json()["id"]
    response = set_active(client, admin_id, False)
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "ADMIN_PROTECTED"
    assert client.get("/api/auth/me").status_code == 200
    assert set_active(client, 999_999, False).status_code == 404


@pytest.fixture
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(
        SmtpEmailSender,
        "send_guestbook_notice",
        lambda _self, *args: sent.append(args),
    )
    return sent


@needs_database
def test_new_and_edited_messages_notify_the_owner(api_client, outbox):
    client = api_client(env={"GUESTBOOK_NOTIFY_EMAIL": "owner@example.com"})
    login(client, "reader@example.com")
    message = post_message(client, "第一条")
    client.put(
        f"/api/account/guestbook/{message['id']}",
        json={"content": "改过"},
        headers=CSRF_HEADERS,
    )
    assert outbox == [
        ("owner@example.com", "Reader", "第一条"),
        ("owner@example.com", "Reader", "改过"),
    ]
    login(client, "admin@example.com")
    post_message(client, "自己写的")
    assert len(outbox) == 2


@needs_database
def test_notifications_are_off_by_default_and_limited(api_client, outbox, monkeypatch):
    client = api_client()
    login(client, "reader@example.com")
    post_message(client)
    assert outbox == []

    monkeypatch.setattr(notifications, "NOTIFY_LIMIT", 1)
    app.state.settings.guestbook_notify_email = "owner@example.com"
    post_message(client)
    post_message(client)
    assert len(outbox) == 1


@needs_database
def test_mail_failure_does_not_affect_the_message(api_client, monkeypatch, caplog):
    def fail(*_args):
        raise EmailDeliveryError("SMTPServerDisconnected")

    monkeypatch.setattr(SmtpEmailSender, "send_guestbook_notice", fail)
    client = api_client(env={"GUESTBOOK_NOTIFY_EMAIL": "owner@example.com"})
    login(client, "reader@example.com")
    post_message(client)
    assert "留言提醒邮件发送失败" in caplog.text
    assert "owner@example.com" not in caplog.text


def test_notice_text_is_shortened_and_keeps_names_out_of_headers(monkeypatch):
    sent = []
    monkeypatch.setattr(SmtpEmailSender, "_send", lambda _self, message: sent.append(message))
    sender = SmtpEmailSender(Settings(database_url="postgresql+psycopg://localhost/unused"))
    sender.send_guestbook_notice("owner@example.com", "坏名字\nBcc: x@example.com", "字" * 400)
    message = sent[0]
    assert message["Subject"] == "有新留言待审核 · wapl 的小站"
    assert message["Bcc"] is None
    assert "字" * 300 + "……" in message.get_content()
    assert "字" * 301 not in message.get_content()


def test_notify_email_is_validated():
    def notify_email(value):
        return Settings(
            database_url="postgresql+psycopg://localhost/unused", guestbook_notify_email=value
        ).guestbook_notify_email

    assert notify_email("  ") == ""
    assert notify_email(" me@example.com ") == "me@example.com"
    with pytest.raises(ValidationError):
        notify_email("不是邮箱")
