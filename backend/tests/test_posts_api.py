"""在临时 PostgreSQL schema 中验证文章接口。"""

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
def posts_client(monkeypatch):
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


def post_payload(**overrides):
    payload = {
        "title": "第一篇文章",
        "slug": "first-post",
        "summary": "这是第一篇文章的摘要。",
        "content_md": "# 你好\n\n这是正文。",
        "cover_url": "/earth.jpg",
        "tags": ["Vue", "Python"],
        "status": "draft",
    }
    payload.update(overrides)
    return payload


def test_posts_require_login_and_reader_cannot_manage(posts_client):
    client = posts_client
    assert client.get("/api/posts").status_code == 401
    assert client.get("/api/posts/first-post").status_code == 401

    login(client, "reader@example.com")
    response = client.get("/api/posts")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "page": 1, "page_size": 10}

    response = client.post(
        "/api/admin/posts",
        json=post_payload(),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "FORBIDDEN"
    assert client.get("/api/admin/posts").status_code == 403


def test_article_lifecycle_and_reader_visibility(posts_client):
    client = posts_client
    login(client, "admin@example.com")

    response = client.post("/api/admin/posts", json=post_payload())
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "CSRF_CHECK_FAILED"

    response = client.post(
        "/api/admin/posts",
        json=post_payload(),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    draft = response.json()
    assert draft["status"] == "draft"
    assert draft["published_at"] is None
    assert draft["tags"] == ["Python", "Vue"]
    assert draft["content_md"] == "# 你好\n\n这是正文。"
    post_id = draft["id"]

    response = client.get("/api/admin/posts")
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["status"] == "draft"

    assert client.get("/api/posts").json()["total"] == 0
    response = client.get("/api/posts/first-post")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "POST_NOT_FOUND"

    response = client.post(
        "/api/admin/posts",
        json=post_payload(title="另一个标题"),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "POST_SLUG_EXISTS"

    update = post_payload(
        title="发布后的文章",
        status="published",
        content_md="# 你好\n\n更新后的正文。",
        tags=["Python", "SQL"],
    )
    response = client.put(
        f"/api/admin/posts/{post_id}",
        json=update,
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    published = response.json()
    assert published["status"] == "published"
    assert published["published_at"] is not None
    assert published["tags"] == ["Python", "SQL"]

    response = client.get("/api/posts")
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["title"] == "发布后的文章"
    response = client.get("/api/posts/first-post")
    assert response.status_code == 200
    assert response.json()["content_md"] == "# 你好\n\n更新后的正文。"

    assert client.post("/api/auth/logout", headers=CSRF_HEADERS).status_code == 204
    login(client, "reader@example.com")
    response = client.get("/api/posts/first-post")
    assert response.status_code == 200
    assert response.json()["status"] == "published"


def test_admin_can_delete_article(posts_client):
    client = posts_client
    login(client, "admin@example.com")
    response = client.post(
        "/api/admin/posts",
        json=post_payload(status="published"),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    post_id = response.json()["id"]

    response = client.delete(
        f"/api/admin/posts/{post_id}",
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 204
    assert client.get(f"/api/admin/posts/{post_id}").status_code == 404
    assert client.delete(
        f"/api/admin/posts/{post_id}", headers=CSRF_HEADERS
    ).status_code == 404
    assert client.get("/api/posts/first-post").status_code == 404


def test_admin_and_public_pagination(posts_client):
    client = posts_client
    login(client, "admin@example.com")
    for index in range(3):
        response = client.post(
            "/api/admin/posts",
            json=post_payload(
                title=f"文章 {index + 1}",
                slug=f"post-{index + 1}",
                status="published" if index < 2 else "draft",
            ),
            headers=CSRF_HEADERS,
        )
        assert response.status_code == 201

    response = client.get("/api/admin/posts?page=1&page_size=2")
    assert response.json()["total"] == 3
    assert len(response.json()["items"]) == 2
    response = client.get("/api/admin/posts?page=2&page_size=2")
    assert len(response.json()["items"]) == 1

    response = client.get("/api/posts?page=1&page_size=1")
    assert response.json()["total"] == 2
    assert len(response.json()["items"]) == 1
    response = client.get("/api/posts?page=2&page_size=1")
    assert response.json()["total"] == 2
    assert len(response.json()["items"]) == 1
