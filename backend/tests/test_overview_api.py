"""在临时 PostgreSQL schema 中验证后台概览。"""

import os
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import GuestbookMessage, Media, Moment, Post, Project, User

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)

PASSWORD = "correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}
NOW = datetime(2026, 6, 1, tzinfo=UTC)


def login(client, email):
    response = client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200


def test_empty_overview(api_client):
    client = api_client()
    assert client.get("/api/admin/overview").status_code == 401
    login(client, "reader@example.com")
    assert client.get("/api/admin/overview").status_code == 403
    login(client, "admin@example.com")
    assert client.get("/api/admin/overview").json() == {
        "status": "ok",
        "message": "管理员权限验证通过",
        "posts": {"published": 0, "draft": 0},
        "projects": {"published": 0, "draft": 0},
        "moments": 0,
        "media": {"count": 0, "bytes": 0},
        "guestbook": {"pending": 0, "approved": 0},
        "users": 2,
        "recent_drafts": [],
        "recent_pending": [],
    }


def test_overview_counts_and_pending_work(api_client, db_engine):
    client = api_client()
    with Session(db_engine) as session:
        reader = session.scalar(select(User).where(User.email == "reader@example.com"))
        reader.display_name = " "
        session.add_all(
            Post(
                title=f"草稿 {index}",
                slug=f"draft-{index}",
                updated_at=NOW + timedelta(hours=index),
            )
            for index in range(7)
        )
        session.add_all(
            [
                Post(title="已发布", slug="live", status="published", published_at=NOW),
                Project(title="项目", slug="p1", status="published", published_at=NOW),
                Project(title="项目草稿", slug="p2"),
                Project(title="项目草稿", slug="p3"),
                Moment(content="动态"),
                # 总字节数超过 32 位整数也要能返回。
                *(
                    Media(
                        stored_name=f"{index}.png",
                        original_name="a.png",
                        content_type="image/png",
                        size=2_000_000_000,
                    )
                    for index in range(2)
                ),
                GuestbookMessage(user_id=reader.id, content="已通过", status="approved"),
                *(
                    GuestbookMessage(
                        user_id=reader.id,
                        content=f"第 {index} 条\n\n" + "长" * 200,
                        created_at=NOW + timedelta(hours=index),
                    )
                    for index in range(6)
                ),
            ]
        )
        session.commit()

    login(client, "admin@example.com")
    response = client.get("/api/admin/overview")
    assert response.status_code == 200
    data = response.json()
    assert data["posts"] == {"published": 1, "draft": 7}
    assert data["projects"] == {"published": 1, "draft": 2}
    assert data["moments"] == 1
    assert data["media"] == {"count": 2, "bytes": 4_000_000_000}
    assert data["guestbook"] == {"pending": 6, "approved": 1}
    assert data["users"] == 2
    assert [item["title"] for item in data["recent_drafts"]] == [
        f"草稿 {index}" for index in (6, 5, 4, 3, 2)
    ]
    assert set(data["recent_drafts"][0]) == {"id", "title", "updated_at"}
    pending = data["recent_pending"]
    assert len(pending) == 5
    assert set(pending[0]) == {"id", "author_name", "excerpt", "created_at"}
    assert pending[0]["author_name"] == "访客"
    assert pending[0]["excerpt"].startswith("第 5 条 长")
    assert len(pending[0]["excerpt"]) == 81
    assert "reader@example.com" not in response.text
