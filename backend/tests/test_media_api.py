"""在临时 PostgreSQL schema 和临时上传目录中验证图库接口。"""

import os
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from PIL import Image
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
_PNG_BUFFER = BytesIO()
Image.new("RGB", (64, 64), (40, 80, 120)).save(_PNG_BUFFER, "PNG")
PNG_BYTES = _PNG_BUFFER.getvalue()
GIF_BYTES = b"GIF89a" + b"\x00" * 20


@pytest.fixture
def media_client(monkeypatch, tmp_path):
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


def login(client, email):
    response = client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    return response


def upload_image(client, name="photo.png", content=PNG_BYTES, content_type="image/png"):
    return client.post(
        "/api/admin/media",
        files={"file": (name, content, content_type)},
        headers=CSRF_HEADERS,
    )


def test_media_requires_login_and_admin(media_client):
    client = media_client
    assert client.get("/api/media/1").status_code == 401
    assert client.get("/api/home-slides").status_code == 401

    login(client, "reader@example.com")
    assert client.get("/api/home-slides").status_code == 200
    response = upload_image(client)
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "FORBIDDEN"


def test_media_upload_access_logout_and_delete(media_client):
    client = media_client
    login(client, "admin@example.com")

    response = client.post(
        "/api/admin/media",
        files={"file": ("photo.png", PNG_BYTES, "image/png")},
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "CSRF_CHECK_FAILED"

    response = upload_image(client)
    assert response.status_code == 201
    media = response.json()
    assert media["original_name"] == "photo.png"
    assert media["content_type"] == "image/png"
    assert media["size"] == len(PNG_BYTES)
    assert media["url"] == f"/api/media/{media['id']}"

    response = client.get(media["url"])
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content == PNG_BYTES

    response = client.get(f"{media['url']}?w=800")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/webp"
    assert response.content.startswith(b"RIFF")

    response = client.get("/api/admin/media")
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == media["id"]

    assert client.post("/api/auth/logout", headers=CSRF_HEADERS).status_code == 204
    assert client.get(media["url"]).status_code == 401
    login(client, "admin@example.com")

    response = client.delete(
        f"/api/admin/media/{media['id']}", headers=CSRF_HEADERS
    )
    assert response.status_code == 204
    assert client.get(media["url"]).status_code == 404
    assert client.get("/api/admin/media").json()["total"] == 0


def test_media_upload_rejects_invalid_type_and_size(media_client):
    client = media_client
    login(client, "admin@example.com")

    response = upload_image(
        client, "not-image.txt", b"plain text", "text/plain"
    )
    assert response.status_code == 415
    assert response.json()["detail"]["code"] == "MEDIA_TYPE_INVALID"

    oversized = PNG_BYTES + b"\x00" * 4096
    response = upload_image(client, "large.png", oversized)
    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "MEDIA_TOO_LARGE"


def test_home_slide_selection_order_conflict_and_delete(media_client):
    client = media_client
    login(client, "admin@example.com")
    first_media = upload_image(client, "first.png").json()
    second_media = upload_image(
        client, "second.gif", GIF_BYTES, "image/gif"
    ).json()

    response = client.post(
        "/api/admin/home-slides",
        json={"media_id": first_media["id"]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    first_slide = response.json()
    response = client.post(
        "/api/admin/home-slides",
        json={"media_id": second_media["id"]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    second_slide = response.json()
    assert first_slide["sort_order"] == 0
    assert second_slide["sort_order"] == 1

    response = client.post(
        "/api/admin/home-slides",
        json={"media_id": first_media["id"]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "HOME_SLIDE_EXISTS"

    response = client.put(
        "/api/admin/home-slides/order",
        json={"slide_ids": [second_slide["id"], first_slide["id"]]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    ordered = response.json()["items"]
    assert [item["media_id"] for item in ordered] == [
        second_media["id"],
        first_media["id"],
    ]
    assert [item["sort_order"] for item in ordered] == [0, 1]

    response = client.put(
        "/api/admin/home-slides/order",
        json={"slide_ids": [second_slide["id"]]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "HOME_SLIDE_ORDER_INVALID"

    response = client.get("/api/home-slides")
    assert response.status_code == 200
    assert [item["media_id"] for item in response.json()["items"]] == [
        second_media["id"],
        first_media["id"],
    ]

    response = client.delete(
        f"/api/admin/media/{first_media['id']}", headers=CSRF_HEADERS
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "MEDIA_IN_USE"

    response = client.delete(
        f"/api/admin/home-slides/{first_slide['id']}", headers=CSRF_HEADERS
    )
    assert response.status_code == 204
    assert client.delete(
        f"/api/admin/home-slides/{first_slide['id']}", headers=CSRF_HEADERS
    ).status_code == 404
    assert client.delete(
        f"/api/admin/media/{first_media['id']}", headers=CSRF_HEADERS
    ).status_code == 204


def test_media_used_as_article_cover_cannot_be_deleted(media_client):
    client = media_client
    login(client, "admin@example.com")
    media = upload_image(client).json()
    response = client.post(
        "/api/admin/posts",
        json={
            "title": "使用媒体封面的文章",
            "slug": "media-cover-article",
            "summary": "",
            "content_md": "",
            "cover_url": media["url"],
            "tags": [],
            "status": "draft",
        },
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    response = client.delete(
        f"/api/admin/media/{media['id']}", headers=CSRF_HEADERS
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "MEDIA_IN_USE"


def test_photo_wall_requires_login_and_reader_cannot_manage(media_client):
    client = media_client
    assert client.get("/api/photo-wall").status_code == 401
    login(client, "reader@example.com")
    assert client.get("/api/photo-wall").status_code == 200
    response = client.put(
        "/api/admin/photo-wall",
        json={"media_ids": []},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "FORBIDDEN"


def test_photo_wall_selection_order_limits_and_delete_protection(media_client):
    client = media_client
    login(client, "admin@example.com")
    first_media = upload_image(client, "first.png").json()
    second_media = upload_image(
        client, "second.gif", GIF_BYTES, "image/gif"
    ).json()
    third_media = upload_image(client, "third.png").json()

    response = client.put(
        "/api/admin/photo-wall",
        json={"media_ids": [second_media["id"], first_media["id"]]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["media_id"] for item in items] == [
        second_media["id"],
        first_media["id"],
    ]
    assert [item["sort_order"] for item in items] == [0, 1]

    response = client.get("/api/photo-wall")
    assert response.status_code == 200
    assert [item["media_id"] for item in response.json()["items"]] == [
        second_media["id"],
        first_media["id"],
    ]

    response = client.put(
        "/api/admin/photo-wall",
        json={"media_ids": [first_media["id"], first_media["id"]]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "PHOTO_WALL_ORDER_INVALID"

    response = client.put(
        "/api/admin/photo-wall",
        json={"media_ids": [first_media["id"], 999999]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "MEDIA_NOT_FOUND"

    response = client.put(
        "/api/admin/photo-wall",
        json={"media_ids": list(range(1, 38))},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "PHOTO_WALL_LIMIT_EXCEEDED"

    response = client.delete(
        f"/api/admin/media/{first_media['id']}", headers=CSRF_HEADERS
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "MEDIA_IN_USE"

    response = client.put(
        "/api/admin/photo-wall",
        json={"media_ids": [third_media["id"]]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    assert client.delete(
        f"/api/admin/media/{first_media['id']}", headers=CSRF_HEADERS
    ).status_code == 204


def test_site_settings_require_admin_and_can_be_updated(media_client):
    client = media_client
    assert client.get("/api/admin/site").status_code == 401
    login(client, "reader@example.com")
    assert client.get("/api/admin/site").status_code == 403
    site_info = client.get("/api/site").json()
    assert site_info["title"] == "wapl 的小站"
    assert site_info["display_name"] == "wapl"
    assert site_info["status_badges"][0]["label"] == "Vue 3"

    login(client, "admin@example.com")
    response = client.get("/api/admin/site")
    assert response.status_code == 200
    assert response.json()["social_links"][0]["label"] == "GitHub"

    payload = {
        "title": "新的小站",
        "subtitle": "NEW SUBTITLE",
        "display_name": "新的昵称",
        "bio": "新的签名",
        "avatar_url": "/api/media/1",
        "started_at": "2026-12-20T10:00:00+08:00",
        "social_links": [
            {"label": "GitHub", "url": "https://github.com/example"},
            {"label": "邮箱", "url": "mailto:me@example.com"},
        ],
        "footer_links": [{"label": "备案", "url": "https://example.com/icp"}],
        "status_badges": [{"label": "Vue 3", "tone": "vue"}],
        "about_markdown": "## 关于\n\n你好。",
    }
    response = client.put(
        "/api/admin/site", json=payload, headers=CSRF_HEADERS
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "新的小站"
    assert data["social_links"] == payload["social_links"]
    assert data["footer_links"] == payload["footer_links"]
    assert data["about_markdown"] == payload["about_markdown"]

    site_info = client.get("/api/site").json()
    assert site_info["display_name"] == "新的昵称"
    assert site_info["bio"] == "新的签名"
    assert site_info["started_at"].startswith("2026-12-20T10:00:00")
