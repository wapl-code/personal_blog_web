"""在临时 PostgreSQL schema 中验证账号设置接口。"""

import base64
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
NEW_PASSWORD = "new correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}
PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Wl2Z5sAAAAASUVORK5CYII="
)


@pytest.fixture
def account_client(monkeypatch, tmp_path):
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
        monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
        monkeypatch.setenv("MAX_UPLOAD_BYTES", "4096")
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


def login(client, email, password=PASSWORD):
    response = client.post(
        "/api/auth/login/password",
        json={"email": email, "password": password},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    return response


def logout(client):
    response = client.post("/api/auth/logout", headers=CSRF_HEADERS)
    assert response.status_code == 204


def test_account_requires_login_and_updates_display_name(account_client):
    client = account_client
    assert client.get("/api/account/guestbook").status_code == 401
    assert client.put(
        "/api/account/profile",
        json={"display_name": "未登录"},
    ).status_code == 401

    login(client, "reader@example.com")
    response = client.put(
        "/api/account/profile", json={"display_name": "新昵称"}
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "CSRF_CHECK_FAILED"

    response = client.put(
        "/api/account/profile",
        json={"display_name": "  新昵称  "},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["display_name"] == "新昵称"
    assert data["avatar_url"] is None
    assert data["created_at"]
    assert client.get("/api/auth/me").json()["display_name"] == "新昵称"

    response = client.put(
        "/api/account/profile",
        json={"display_name": "   "},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "ACCOUNT_NAME_EMPTY"


def test_avatar_upload_serve_replace_and_remove(account_client):
    client = account_client
    login(client, "reader@example.com")

    response = client.post(
        "/api/account/avatar",
        files={"file": ("avatar.png", PNG_BYTES, "image/png")},
    )
    assert response.status_code == 403

    response = client.post(
        "/api/account/avatar",
        files={"file": ("avatar.txt", b"not image", "text/plain")},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 415
    assert response.json()["detail"]["code"] == "AVATAR_TYPE_INVALID"

    oversized = PNG_BYTES + b"\x00" * 4096
    response = client.post(
        "/api/account/avatar",
        files={"file": ("big.png", oversized, "image/png")},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "AVATAR_TOO_LARGE"

    response = client.post(
        "/api/account/avatar",
        files={"file": ("avatar.png", PNG_BYTES, "image/png")},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    first_avatar = response.json()["avatar_url"]
    assert first_avatar.startswith("/api/account/avatar/")
    assert "/api/account/avatar/" in first_avatar

    response = client.get(first_avatar)
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content == PNG_BYTES

    response = client.post(
        "/api/account/avatar",
        files={"file": ("replacement.png", PNG_BYTES, "image/png")},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    second_avatar = response.json()["avatar_url"]
    assert second_avatar != first_avatar
    assert client.get(second_avatar).status_code == 200
    assert client.get(first_avatar).status_code == 404

    response = client.post(
        "/api/guestbook",
        json={"content": "测试头像展示"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    assert response.json()["author_avatar_url"] == second_avatar

    response = client.delete("/api/account/avatar", headers=CSRF_HEADERS)
    assert response.status_code == 200
    assert response.json()["avatar_url"] is None
    assert client.get(second_avatar).status_code == 404


def test_password_change_and_own_guestbook_management(account_client):
    client = account_client
    login(client, "reader@example.com")

    response = client.post(
        "/api/account/password",
        json={"current_password": "wrong", "new_password": NEW_PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "CURRENT_PASSWORD_INVALID"

    response = client.post(
        "/api/account/password",
        json={"current_password": PASSWORD, "new_password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "PASSWORD_UNCHANGED"

    response = client.post(
        "/api/account/password",
        json={"current_password": PASSWORD, "new_password": "short"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 422

    response = client.post(
        "/api/account/password",
        json={"current_password": PASSWORD, "new_password": NEW_PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 204
    assert client.get("/api/auth/me").status_code == 200

    logout(client)
    assert client.post(
        "/api/auth/login/password",
        json={"email": "reader@example.com", "password": PASSWORD},
        headers=CSRF_HEADERS,
    ).status_code == 401
    login(client, "reader@example.com", NEW_PASSWORD)

    response = client.post(
        "/api/guestbook",
        json={"content": "我的待审核留言"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    message_id = response.json()["id"]

    response = client.get("/api/account/guestbook")
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["status"] == "pending"

    response = client.put(
        f"/api/account/guestbook/{message_id}",
        json={"content": "修改后的留言"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["content"] == "修改后的留言"
    assert response.json()["status"] == "pending"

    response = client.put(
        f"/api/account/guestbook/{message_id}",
        json={"content": "   "},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "GUESTBOOK_EMPTY"

    logout(client)
    login(client, "admin@example.com")
    response = client.put(
        f"/api/account/guestbook/{message_id}",
        json={"content": "越权修改"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 404
    assert client.delete(
        f"/api/account/guestbook/{message_id}", headers=CSRF_HEADERS
    ).status_code == 404

    logout(client)
    login(client, "reader@example.com", NEW_PASSWORD)
    response = client.delete(
        f"/api/account/guestbook/{message_id}", headers=CSRF_HEADERS
    )
    assert response.status_code == 204
    assert client.get("/api/account/guestbook").json()["total"] == 0


def test_editing_approved_message_resets_review_and_reply(account_client):
    client = account_client
    login(client, "reader@example.com")
    response = client.post(
        "/api/guestbook",
        json={"content": "等待审核的留言"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    message_id = response.json()["id"]
    logout(client)

    login(client, "admin@example.com")
    response = client.put(
        f"/api/admin/guestbook/{message_id}",
        json={"status": "approved"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    response = client.put(
        f"/api/admin/guestbook/{message_id}",
        json={"reply": "原回复"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    logout(client)

    login(client, "reader@example.com")
    response = client.put(
        f"/api/account/guestbook/{message_id}",
        json={"content": "修改后重新审核"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    edited = response.json()
    assert edited["status"] == "pending"
    assert edited["admin_reply"] is None
    assert edited["replied_at"] is None
