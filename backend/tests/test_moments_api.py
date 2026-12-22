"""在临时 PostgreSQL schema 中验证动态接口。"""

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
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}
PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Wl2Z5sAAAAASUVORK5CYII="
)


@pytest.fixture
def moments_client(monkeypatch, tmp_path):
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


def login(client, email):
    response = client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    return response


def upload_image(client, name="moment.png"):
    return client.post(
        "/api/admin/media",
        files={"file": (name, PNG_BYTES, "image/png")},
        headers=CSRF_HEADERS,
    )


def moment_payload(**overrides):
    payload = {
        "content": "今天的记录",
        "media_ids": [],
        "published_at": "2026-12-22T10:00:00+08:00",
    }
    payload.update(overrides)
    return payload


def test_moments_require_login_and_reader_cannot_manage(moments_client):
    client = moments_client
    assert client.get("/api/moments").status_code == 401

    login(client, "reader@example.com")
    response = client.get("/api/moments")
    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "total": 0,
        "page": 1,
        "page_size": 10,
    }
    response = client.post(
        "/api/admin/moments",
        json=moment_payload(),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "FORBIDDEN"
    assert client.get("/api/admin/moments").status_code == 403


def test_moment_lifecycle_images_and_media_delete_protection(moments_client):
    client = moments_client
    login(client, "admin@example.com")

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(),
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "CSRF_CHECK_FAILED"

    first_media = upload_image(client, "first.png").json()
    second_media = upload_image(client, "second.png").json()
    third_media = upload_image(client, "third.png").json()

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(
            media_ids=[second_media["id"], first_media["id"]]
        ),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    moment = response.json()
    assert moment["content"] == "今天的记录"
    assert moment["published_at"].startswith("2026-12-22T10:00:00")
    assert [image["media_id"] for image in moment["images"]] == [
        second_media["id"],
        first_media["id"],
    ]
    assert [image["sort_order"] for image in moment["images"]] == [0, 1]
    assert moment["images"][0]["url"] == f"/api/media/{second_media['id']}"
    moment_id = moment["id"]

    response = client.get("/api/moments")
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["content"] == "今天的记录"
    assert [image["media_id"] for image in response.json()["items"][0]["images"]] == [
        second_media["id"],
        first_media["id"],
    ]

    response = client.get("/api/admin/moments")
    assert response.json()["total"] == 1
    response = client.get(f"/api/admin/moments/{moment_id}")
    assert response.status_code == 200
    assert response.json()["id"] == moment_id

    response = client.put(
        f"/api/admin/moments/{moment_id}",
        json=moment_payload(
            content="更新后的记录",
            media_ids=[third_media["id"]],
            published_at="2026-12-23T09:30:00+08:00",
        ),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["content"] == "更新后的记录"
    assert [image["media_id"] for image in updated["images"]] == [
        third_media["id"]
    ]
    assert updated["published_at"].startswith("2026-12-23T09:30:00")

    response = client.delete(
        f"/api/admin/media/{third_media['id']}", headers=CSRF_HEADERS
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "MEDIA_IN_USE"

    response = client.delete(
        f"/api/admin/moments/{moment_id}", headers=CSRF_HEADERS
    )
    assert response.status_code == 204
    assert client.get("/api/moments").json()["total"] == 0
    assert client.delete(
        f"/api/admin/moments/{moment_id}", headers=CSRF_HEADERS
    ).status_code == 404
    assert client.delete(
        f"/api/admin/media/{third_media['id']}", headers=CSRF_HEADERS
    ).status_code == 204

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(content="", media_ids=[first_media["id"]]),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    image_only = response.json()
    assert image_only["content"] == ""
    assert [image["media_id"] for image in image_only["images"]] == [
        first_media["id"]
    ]


def test_moment_validation_and_pagination(moments_client):
    client = moments_client
    login(client, "admin@example.com")
    media = upload_image(client).json()

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(content="", media_ids=[]),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "MOMENT_EMPTY"

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(media_ids=[media["id"], media["id"]]),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "MOMENT_IMAGE_DUPLICATE"

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(media_ids=list(range(1, 11))),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "MOMENT_IMAGE_LIMIT_EXCEEDED"

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(media_ids=[media["id"], 999999]),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "MEDIA_NOT_FOUND"

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(content="x" * 5001),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 422

    for index, day in enumerate([1, 3, 2], start=1):
        response = client.post(
            "/api/admin/moments",
            json=moment_payload(
                content=f"第 {index} 条动态",
                published_at=f"2026-01-0{day}T00:00:00Z",
            ),
            headers=CSRF_HEADERS,
        )
        assert response.status_code == 201

    response = client.get("/api/moments?page=1&page_size=2")
    assert response.json()["total"] == 3
    assert [item["content"] for item in response.json()["items"]] == [
        "第 2 条动态",
        "第 3 条动态",
    ]
    response = client.get("/api/moments?page=2&page_size=2")
    assert [item["content"] for item in response.json()["items"]] == [
        "第 1 条动态"
    ]

    response = client.get("/api/admin/moments?page=1&page_size=2")
    assert response.json()["total"] == 3
    assert len(response.json()["items"]) == 2

    assert client.get("/api/admin/moments/999999").status_code == 404
    assert client.put(
        "/api/admin/moments/999999",
        json=moment_payload(),
        headers=CSRF_HEADERS,
    ).status_code == 404
    assert client.delete(
        "/api/admin/moments/999999", headers=CSRF_HEADERS
    ).status_code == 404
