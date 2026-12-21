"""在临时 PostgreSQL schema 中验证项目接口。"""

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
def projects_client(monkeypatch):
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


def project_payload(**overrides):
    payload = {
        "title": "第一个项目",
        "slug": "first-project",
        "summary": "项目摘要。",
        "description_md": "# 项目说明\n\n这是正文。",
        "cover_url": "/earth.jpg",
        "demo_url": "https://example.com/demo",
        "repo_url": "https://github.com/example/project",
        "status": "draft",
        "sort_order": 1,
    }
    payload.update(overrides)
    return payload


def test_projects_require_login_and_reader_cannot_manage(projects_client):
    client = projects_client
    assert client.get("/api/projects").status_code == 401
    assert client.get("/api/projects/first-project").status_code == 401

    login(client, "reader@example.com")
    response = client.get("/api/projects")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "page": 1, "page_size": 10}

    response = client.post(
        "/api/admin/projects",
        json=project_payload(),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "FORBIDDEN"
    assert client.get("/api/admin/projects").status_code == 403


def test_project_lifecycle_and_draft_visibility(projects_client):
    client = projects_client
    login(client, "admin@example.com")

    response = client.post("/api/admin/projects", json=project_payload())
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "CSRF_CHECK_FAILED"

    response = client.post(
        "/api/admin/projects",
        json=project_payload(),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    draft = response.json()
    assert draft["status"] == "draft"
    assert draft["published_at"] is None
    assert draft["demo_url"] == "https://example.com/demo"
    assert draft["repo_url"] == "https://github.com/example/project"
    project_id = draft["id"]

    assert client.get("/api/projects").json()["total"] == 0
    response = client.get("/api/projects/first-project")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "PROJECT_NOT_FOUND"

    response = client.post(
        "/api/admin/projects",
        json=project_payload(title="另一个项目"),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "PROJECT_SLUG_EXISTS"

    update = project_payload(
        title="发布后的项目",
        status="published",
        sort_order=3,
        description_md="# 项目说明\n\n更新后的正文。",
    )
    response = client.put(
        f"/api/admin/projects/{project_id}",
        json=update,
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    published = response.json()
    assert published["status"] == "published"
    assert published["published_at"] is not None
    assert published["sort_order"] == 3

    response = client.get("/api/projects")
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["title"] == "发布后的项目"
    response = client.get("/api/projects/first-project")
    assert response.status_code == 200
    assert response.json()["description_md"] == "# 项目说明\n\n更新后的正文。"

    assert client.post("/api/auth/logout", headers=CSRF_HEADERS).status_code == 204
    login(client, "reader@example.com")
    assert client.get("/api/projects/first-project").status_code == 200


def test_admin_can_delete_project(projects_client):
    client = projects_client
    login(client, "admin@example.com")
    response = client.post(
        "/api/admin/projects",
        json=project_payload(status="published"),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    project_id = response.json()["id"]

    response = client.delete(
        f"/api/admin/projects/{project_id}",
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 204
    assert client.get(f"/api/admin/projects/{project_id}").status_code == 404
    assert client.delete(
        f"/api/admin/projects/{project_id}", headers=CSRF_HEADERS
    ).status_code == 404
    assert client.get("/api/projects/first-project").status_code == 404


def test_public_projects_are_ordered_by_sort_order_and_paginated(projects_client):
    client = projects_client
    login(client, "admin@example.com")
    for index, (slug, sort_order) in enumerate(
        [("project-c", 2), ("project-a", 0), ("project-b", 1)], start=1
    ):
        response = client.post(
            "/api/admin/projects",
            json=project_payload(
                title=f"项目 {index}",
                slug=slug,
                status="published",
                sort_order=sort_order,
            ),
            headers=CSRF_HEADERS,
        )
        assert response.status_code == 201

    response = client.get("/api/projects?page_size=2")
    data = response.json()
    assert data["total"] == 3
    assert [item["slug"] for item in data["items"]] == ["project-a", "project-b"]
    response = client.get("/api/projects?page=2&page_size=2")
    assert [item["slug"] for item in response.json()["items"]] == ["project-c"]
