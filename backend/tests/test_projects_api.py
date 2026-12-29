"""在临时 PostgreSQL schema 中验证项目接口。"""

import os
from datetime import UTC, datetime

import pytest
from sqlalchemy.orm import Session

from app.models import Project

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)

PASSWORD = "correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}


@pytest.fixture
def projects_client(api_client):
    return api_client()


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


def save_project(client, project_id=None, **overrides):
    path = "/api/admin/projects"
    return client.request(
        "PUT" if project_id else "POST",
        f"{path}/{project_id}" if project_id else path,
        json=project_payload(**overrides),
        headers=CSRF_HEADERS,
    )


def test_portfolio_fields_are_kept_when_omitted(projects_client):
    client = projects_client
    login(client, "admin@example.com")
    plain = save_project(client, slug="plain").json()
    assert (plain["tech_stack"], plain["role"], plain["period"]) == ([], None, None)

    response = save_project(
        client,
        status="published",
        tech_stack=[" Vue 3 ", "FastAPI", "fastapi", ""],
        role=" 独立开发 ",
        period="2026.03 - 至今",
    )
    assert response.status_code == 201
    project = response.json()
    assert project["tech_stack"] == ["Vue 3", "FastAPI"]
    assert project["role"] == "独立开发"
    assert project["period"] == "2026.03 - 至今"
    listed = client.get("/api/projects").json()["items"][0]
    assert listed["tech_stack"] == ["Vue 3", "FastAPI"]
    assert listed["role"] == "独立开发"

    # 旧页面不提交这三项，保存后不能丢失。
    kept = save_project(client, project["id"], title="改个标题").json()
    assert kept["tech_stack"] == ["Vue 3", "FastAPI"]
    assert kept["role"] == "独立开发"
    assert kept["period"] == "2026.03 - 至今"

    cleared = save_project(client, project["id"], tech_stack=[], role="", period=None).json()
    assert (cleared["tech_stack"], cleared["role"], cleared["period"]) == ([], None, None)


@pytest.mark.parametrize(
    "overrides",
    [
        {"tech_stack": [f"技术 {index}" for index in range(13)]},
        {"tech_stack": ["x" * 31]},
        {"role": "x" * 81},
        {"period": "x" * 61},
        {"demo_url": "javascript:alert(1)"},
        {"description_md": "x" * 200_001},
        {"sort_order": -1},
    ],
)
def test_invalid_project_input_is_rejected(projects_client, overrides):
    login(projects_client, "admin@example.com")
    assert save_project(projects_client, **overrides).status_code == 422


def test_stale_project_save_is_rejected(projects_client):
    client = projects_client
    login(client, "admin@example.com")
    opened = save_project(client).json()
    version = opened["updated_at"]
    newer = save_project(client, opened["id"], title="新标题", expected_updated_at=version)
    assert newer.status_code == 200
    assert newer.json()["updated_at"] != version

    stale = save_project(client, opened["id"], title="旧标题", expected_updated_at=version)
    assert stale.status_code == 409
    assert stale.json()["detail"]["code"] == "PROJECT_STALE"
    assert client.get(f"/api/admin/projects/{opened['id']}").json()["title"] == "新标题"

    # 内容没有变化的保存也会产生新版本。
    same = save_project(client, opened["id"], title="新标题")
    assert same.json()["updated_at"] != newer.json()["updated_at"]


def test_stored_projects_that_break_new_rules_stay_readable(projects_client, db_engine):
    with Session(db_engine) as session:
        session.add(
            Project(
                title="旧项目",
                slug="legacy",
                cover_url="cover.jpg",
                demo_url="example.com",
                tech_stack=["x" * 50, 3, None],
                status="published",
                published_at=datetime(2020, 1, 1, tzinfo=UTC),
            )
        )
        session.commit()
    login(projects_client, "reader@example.com")
    detail = projects_client.get("/api/projects/legacy")
    assert detail.status_code == 200
    assert detail.json()["tech_stack"] == ["x" * 50]
    listed = projects_client.get("/api/projects")
    assert listed.status_code == 200
    assert "description_md" not in listed.json()["items"][0]
