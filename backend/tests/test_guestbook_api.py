"""在临时 PostgreSQL schema 中验证留言板接口。"""

import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateSchema, DropSchema

from app.core.config import Settings
from app.core.security import hash_password
from app.db.session import create_db_engine
from app.main import app
from app.models import User

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)

PASSWORD = "correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}


@pytest.fixture
def guestbook_client(monkeypatch):
    base_engine = create_db_engine(Settings())
    schema = f"test_{uuid4().hex}"
    config = Config(Path(__file__).resolve().parents[1] / "alembic.ini")
    with base_engine.begin() as connection:
        connection.execute(CreateSchema(schema))
    try:
        url = base_engine.url.update_query_dict(
            {"options": f"-csearch_path={schema}"}
        )
        monkeypatch.setenv(
            "DATABASE_URL", url.render_as_string(hide_password=False)
        )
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
            )
            session.commit()
        schema_engine.dispose()

        with TestClient(app) as client:
            yield client
    finally:
        with base_engine.begin() as connection:
            connection.execute(DropSchema(schema, cascade=True))
        base_engine.dispose()


def login(client, email):
    response = client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    return response


def logout(client):
    response = client.post("/api/auth/logout", headers=CSRF_HEADERS)
    assert response.status_code == 204


def post_message(client, content="这是第一条留言。"):
    return client.post(
        "/api/guestbook",
        json={"content": content},
        headers=CSRF_HEADERS,
    )


def test_guestbook_requires_login_and_reader_cannot_manage(guestbook_client):
    client = guestbook_client
    assert client.get("/api/guestbook").status_code == 401
    assert client.post(
        "/api/guestbook", json={"content": "未登录留言"}
    ).status_code == 401

    login(client, "reader@example.com")
    response = client.get("/api/guestbook")
    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "total": 0,
        "page": 1,
        "page_size": 10,
    }

    response = client.post("/api/guestbook", json={"content": "缺少 CSRF"})
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "CSRF_CHECK_FAILED"

    response = post_message(client)
    assert response.status_code == 201
    message = response.json()
    assert message["content"] == "这是第一条留言。"
    assert message["status"] == "pending"
    assert message["author_name"] == "Reader"

    # 作者可以看到自己的待审核留言，但管理员接口仍然只对管理员开放。
    response = client.get("/api/guestbook")
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["status"] == "pending"
    assert client.get("/api/admin/guestbook").status_code == 403


def test_guestbook_moderation_reply_visibility_and_delete(guestbook_client):
    client = guestbook_client
    login(client, "reader@example.com")
    message = post_message(client, "请审核我的留言。").json()
    message_id = message["id"]
    logout(client)

    login(client, "admin@example.com")
    response = client.get("/api/guestbook")
    assert response.json()["total"] == 0

    response = client.get("/api/admin/guestbook")
    assert response.status_code == 200
    admin_list = response.json()
    assert admin_list["total"] == 1
    assert admin_list["items"][0]["author_email"] == "reader@example.com"
    assert admin_list["items"][0]["status"] == "pending"

    response = client.put(
        f"/api/admin/guestbook/{message_id}",
        json={"status": "approved"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "approved"

    response = client.get("/api/guestbook?page=1&page_size=1")
    assert response.json()["total"] == 1
    public_message = response.json()["items"][0]
    assert public_message["content"] == "请审核我的留言。"
    assert public_message["author_name"] == "Reader"
    assert "author_email" not in public_message
    assert "user_id" not in public_message

    response = client.get("/api/admin/guestbook?status=approved")
    assert response.json()["total"] == 1

    response = client.put(
        f"/api/admin/guestbook/{message_id}",
        json={"reply": "谢谢你的留言。"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    replied = response.json()
    assert replied["admin_reply"] == "谢谢你的留言。"
    assert replied["replied_at"] is not None
    assert replied["status"] == "approved"

    response = client.get("/api/guestbook")
    assert response.json()["items"][0]["admin_reply"] == "谢谢你的留言。"

    response = client.put(
        f"/api/admin/guestbook/{message_id}",
        json={"reply": "   "},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["admin_reply"] is None
    assert response.json()["replied_at"] is None

    response = client.put(
        f"/api/admin/guestbook/{message_id}",
        json={"status": "pending"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    assert client.get("/api/guestbook").json()["total"] == 0

    logout(client)
    login(client, "reader@example.com")
    response = client.get("/api/guestbook")
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["status"] == "pending"
    logout(client)

    login(client, "admin@example.com")
    response = client.delete(
        f"/api/admin/guestbook/{message_id}", headers=CSRF_HEADERS
    )
    assert response.status_code == 204
    assert client.get("/api/admin/guestbook").json()["total"] == 0
    assert client.delete(
        f"/api/admin/guestbook/{message_id}", headers=CSRF_HEADERS
    ).status_code == 404


def test_guestbook_validation_and_filters(guestbook_client):
    client = guestbook_client
    login(client, "reader@example.com")

    response = post_message(client, "   ")
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "GUESTBOOK_EMPTY"

    response = post_message(client, "x" * 2001)
    assert response.status_code == 422

    message = post_message(client, "用于校验的留言").json()
    logout(client)

    login(client, "admin@example.com")
    response = client.put(
        f"/api/admin/guestbook/{message['id']}",
        json={},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "GUESTBOOK_UPDATE_EMPTY"

    assert client.put(
        "/api/admin/guestbook/999999",
        json={"status": "approved"},
        headers=CSRF_HEADERS,
    ).status_code == 404
    assert client.delete(
        "/api/admin/guestbook/999999", headers=CSRF_HEADERS
    ).status_code == 404
    assert client.get("/api/admin/guestbook?status=unknown").status_code == 422
