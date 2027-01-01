"""在临时 PostgreSQL schema 中验证定时发布和文章历史版本。"""

import os
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import Post, PostRevision, Site
from app.services import post_revisions

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)

PASSWORD = "correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}


@pytest.fixture
def client(api_client):
    client = api_client()
    login(client, "admin@example.com")
    return client


def login(client, email):
    response = client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200


def save(client, slug, post_id=None, **fields):
    payload = {
        "title": slug,
        "slug": slug,
        "content_md": "正文",
        "status": "published",
        **fields,
    }
    url = "/api/admin/posts" if post_id is None else f"/api/admin/posts/{post_id}"
    method = "POST" if post_id is None else "PUT"
    response = client.request(method, url, json=payload, headers=CSRF_HEADERS)
    assert response.status_code in (200, 201), response.text
    return response.json()


def slugs(response):
    return [item["slug"] for item in response.json()["items"]]


def revisions(client, post_id):
    response = client.get(f"/api/admin/posts/{post_id}/revisions")
    assert response.status_code == 200
    return response.json()["items"]


def test_scheduled_post_is_hidden_everywhere_until_due(client, db_engine):
    save(client, "today", tags=["Vue"], published_at="2026-01-01T00:00:00Z")
    due = datetime.now(UTC) + timedelta(days=2)
    later = save(client, "later", tags=["Vue", "未来"], published_at=due.isoformat())
    assert datetime.fromisoformat(later["published_at"]) == due

    # 后台能看到；读者在列表、搜索、标签、详情和上下篇里都看不到。
    assert slugs(client.get("/api/admin/posts")) == ["later", "today"]
    login(client, "reader@example.com")
    assert slugs(client.get("/api/posts")) == ["today"]
    assert slugs(client.get("/api/posts", params={"q": "later"})) == []
    assert client.get("/api/posts/later").status_code == 404
    assert client.get("/api/posts/today").json()["next"] is None
    assert client.get("/api/tags").json()["items"] == [{"name": "Vue", "count": 1}]

    # 到时间后不需要任何操作就会出现。
    with Session(db_engine) as session:
        session.execute(
            update(Post)
            .where(Post.slug == "later")
            .values(published_at=datetime.now(UTC) - timedelta(seconds=1))
        )
        session.commit()
    assert client.get("/api/posts/later").status_code == 200
    assert client.get("/api/posts/today").json()["next"]["slug"] == "later"


def test_images_of_scheduled_posts_stay_private(client, db_engine):
    from app.services.media_refs import is_media_public

    due = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    save(client, "later", cover_url="/api/media/5", published_at=due)
    sections = frozenset({"posts"})
    with Session(db_engine) as session:
        session.execute(update(Site).values(public_sections=["posts"]))
        assert not is_media_public(session, 5, sections)
        session.execute(update(Post).values(published_at=datetime.now(UTC)))
        assert is_media_public(session, 5, sections)


def test_saving_keeps_the_replaced_version(client):
    post = save(client, "a", title="第一版", summary="摘要一", content_md="内容一")
    assert revisions(client, post["id"]) == []
    second = save(client, "a", post["id"], title="第二版", content_md="内容二二")
    save(client, "a", post["id"], title="第三版", content_md="内容三")

    items = revisions(client, post["id"])
    assert [(item["title"], item["length"]) for item in items] == [("第二版", 4), ("第一版", 3)]
    assert items[0]["saved_at"] == second["updated_at"]
    detail = client.get(f"/api/admin/posts/{post['id']}/revisions/{items[1]['id']}").json()
    assert (detail["title"], detail["summary"], detail["content_md"]) == (
        "第一版",
        "摘要一",
        "内容一",
    )


def test_only_text_changes_create_a_version(client):
    post = save(client, "a")
    save(client, "a", post["id"], tags=["Vue"], cover_url="/earth.jpg")
    save(client, "a", post["id"], status="draft")
    assert revisions(client, post["id"]) == []


def test_failed_save_does_not_leave_a_version(client):
    post = save(client, "a")
    save(client, "b")
    response = client.put(
        f"/api/admin/posts/{post['id']}",
        json={"title": "新", "slug": "b", "content_md": "新"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 409
    assert revisions(client, post["id"]) == []


def test_old_versions_are_trimmed_per_post_and_deleted_with_it(client, db_engine, monkeypatch):
    monkeypatch.setattr(post_revisions, "MAX_REVISIONS", 2)
    other = save(client, "other", content_md="0")
    save(client, "other", other["id"], content_md="1")
    post = save(client, "a", content_md="1")
    for number in range(2, 6):
        save(client, "a", post["id"], content_md=str(number) * number)
    assert [item["length"] for item in revisions(client, post["id"])] == [4, 3]
    assert len(revisions(client, other["id"])) == 1

    client.delete(f"/api/admin/posts/{post['id']}", headers=CSRF_HEADERS)
    with Session(db_engine) as session:
        assert session.scalar(select(func.count()).select_from(PostRevision)) == 1


def test_versions_belong_to_their_post_and_need_admin(client):
    post = save(client, "a", content_md="1")
    other = save(client, "b")
    save(client, "a", post["id"], content_md="2")
    revision_id = revisions(client, post["id"])[0]["id"]
    response = client.get(f"/api/admin/posts/{other['id']}/revisions/{revision_id}")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "REVISION_NOT_FOUND"

    login(client, "reader@example.com")
    path = f"/api/admin/posts/{post['id']}/revisions"
    assert client.get(path).status_code == 403
    assert client.get(f"{path}/{revision_id}").status_code == 403
