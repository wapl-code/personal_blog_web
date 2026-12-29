"""在临时 PostgreSQL schema 中验证文章接口。"""

import os
import threading
import time
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event, func, select, text
from sqlalchemy.orm import Session

from app.models import Post, Tag
from app.services.posts import get_post, list_published_posts

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)

PASSWORD = "correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}


@pytest.fixture
def posts_client(api_client):
    return api_client()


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


def create_post(client, slug, **overrides):
    response = client.post(
        "/api/admin/posts",
        json=post_payload(slug=slug, **overrides),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201, response.text
    return response.json()


def update_post(client, post_id, **overrides):
    return client.put(
        f"/api/admin/posts/{post_id}",
        json=post_payload(**overrides),
        headers=CSRF_HEADERS,
    )


def slugs(response):
    assert response.status_code == 200, response.text
    return [item["slug"] for item in response.json()["items"]]


def tag_names(engine):
    with Session(engine) as session:
        return sorted(session.scalars(select(Tag.name)))


def test_stale_save_is_rejected_and_keeps_newer_text(posts_client):
    client = posts_client
    login(client, "admin@example.com")
    opened = create_post(client, "first-post")

    newer = update_post(
        client,
        opened["id"],
        content_md="笔记本上写的新内容",
        expected_updated_at=opened["updated_at"],
    )
    assert newer.status_code == 200
    assert newer.json()["updated_at"] != opened["updated_at"]

    stale = update_post(
        client,
        opened["id"],
        content_md="旧标签页的内容",
        expected_updated_at=opened["updated_at"],
    )
    assert stale.status_code == 409
    assert stale.json()["detail"]["code"] == "POST_STALE"
    current = client.get(f"/api/admin/posts/{opened['id']}").json()
    assert current["content_md"] == "笔记本上写的新内容"

    # 详情接口返回的时间字符串原样传回即可通过；不传则保持原来的直接覆盖。
    again = update_post(client, opened["id"], expected_updated_at=current["updated_at"])
    assert again.status_code == 200
    assert update_post(client, opened["id"], content_md="直接覆盖").status_code == 200


def test_changing_only_tags_or_nothing_still_changes_the_version(posts_client):
    client = posts_client
    login(client, "admin@example.com")
    post = create_post(client, "first-post")
    versions = [post["updated_at"]]
    versions.append(update_post(client, post["id"], tags=["SQL"]).json()["updated_at"])
    versions.append(update_post(client, post["id"], tags=["SQL"]).json()["updated_at"])
    assert len(set(versions)) == 3


def test_version_is_compared_after_waiting_for_a_concurrent_save(posts_client, db_engine):
    client = posts_client
    login(client, "admin@example.com")
    post = create_post(client, "first-post")
    responses = []

    def save():
        responses.append(
            update_post(
                client,
                post["id"],
                content_md="后到的保存",
                expected_updated_at=post["updated_at"],
            )
        )

    waiter = threading.Thread(target=save)
    with Session(db_engine) as session, db_engine.connect() as probe:
        locked = get_post(session, post["id"], for_update=True)
        own_pid = session.scalar(select(func.pg_backend_pid()))
        blocked = text(
            "SELECT count(*) FROM pg_stat_activity WHERE :pid = ANY(pg_blocking_pids(pid))"
        )
        waiter.start()
        # 等到请求确实阻塞在行锁上，再让先到的保存提交。
        deadline = time.monotonic() + 10
        while not probe.scalar(blocked, {"pid": own_pid}):
            probe.rollback()
            assert time.monotonic() < deadline, "请求没有等待行锁"
            time.sleep(0.02)
        locked.content_md = "先到的保存"
        locked.updated_at = func.clock_timestamp()
        session.commit()
    waiter.join(timeout=10)

    assert [response.status_code for response in responses] == [409]
    assert responses[0].json()["detail"]["code"] == "POST_STALE"
    current = client.get(f"/api/admin/posts/{post['id']}").json()
    assert current["content_md"] == "先到的保存"


def test_published_at_can_be_backdated_but_not_set_in_the_future(posts_client):
    client = posts_client
    login(client, "admin@example.com")
    post = create_post(
        client,
        "old-post",
        status="published",
        published_at="2020-05-01T08:00:00+08:00",
    )
    original = datetime(2020, 5, 1, tzinfo=UTC)
    assert datetime.fromisoformat(post["published_at"]) == original

    def published_at(**overrides):
        response = update_post(client, post["id"], slug="old-post", **overrides)
        assert response.status_code == 200, response.text
        return datetime.fromisoformat(response.json()["published_at"])

    # 不传或传空都保留原时间，撤回草稿再发布也一样。
    assert published_at(status="published") == original
    assert published_at(status="draft", published_at=None) == original
    assert published_at(status="published") == original
    corrected = published_at(status="published", published_at="2021-01-02T03:04:05Z")
    assert corrected == datetime(2021, 1, 2, 3, 4, 5, tzinfo=UTC)

    now = datetime.now(UTC)
    for value in (now + timedelta(minutes=10), now + timedelta(days=400)):
        response = update_post(
            client, post["id"], status="published", published_at=value.isoformat()
        )
        assert response.status_code == 422
    # 允许几分钟的时钟误差。
    slightly_ahead = now + timedelta(minutes=2)
    assert (
        published_at(status="published", published_at=slightly_ahead.isoformat())
        == slightly_ahead
    )

    # 首次发布仍然取当前时间，文章按发布时间排序。
    create_post(client, "older", status="published", published_at="2019-01-01T00:00:00Z")
    fresh = create_post(client, "fresh", status="published")
    assert datetime.fromisoformat(fresh["published_at"]) >= now
    assert slugs(client.get("/api/posts")) == ["old-post", "fresh", "older"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"title": "   "},
        {"slug": "有 空格"},
        {"cover_url": "javascript:alert(1)"},
        {"cover_url": "//example.com/a.jpg"},
        {"content_md": "x" * 200_001},
        {"published_at": "0001-01-01T00:00:00Z"},
        {"expected_updated_at": "不是时间"},
        {"tags": ["x" * 51]},
    ],
)
def test_invalid_post_input_is_rejected(posts_client, overrides):
    login(posts_client, "admin@example.com")
    response = posts_client.post(
        "/api/admin/posts", json=post_payload(**overrides), headers=CSRF_HEADERS
    )
    assert response.status_code == 422


def test_out_of_range_numbers_and_nul_do_not_reach_the_database(posts_client):
    client = posts_client
    login(client, "admin@example.com")
    assert client.get("/api/admin/posts/99999999999").status_code == 422
    assert client.get("/api/posts?page=99999999999999999999").status_code == 422
    assert client.get("/api/posts", params={"q": "\x00"}).status_code == 200
    assert client.get("/api/posts/%00").status_code == 404
    post = create_post(client, "nul", content_md="前\x00后", tags=["标\x00签"])
    assert post["content_md"] == "前后"
    assert post["tags"] == ["标签"]


def test_stored_rows_that_break_new_rules_stay_readable(posts_client, db_engine):
    with Session(db_engine) as session:
        session.add(
            Post(
                title="旧文章",
                slug="Legacy Slug",
                content_md="字" * 200_500,
                cover_url="not a url",
                status="published",
                published_at=datetime(2020, 1, 1, tzinfo=UTC),
            )
        )
        session.commit()
    client = posts_client
    login(client, "admin@example.com")
    assert slugs(client.get("/api/posts")) == ["Legacy Slug"]
    detail = client.get("/api/posts/Legacy Slug")
    assert detail.status_code == 200
    assert detail.json()["cover_url"] == "not a url"
    assert client.get(f"/api/admin/posts/{detail.json()['id']}").status_code == 200


def test_tag_spelling_can_be_corrected_and_unused_tags_disappear(posts_client, db_engine):
    client = posts_client
    login(client, "admin@example.com")
    first = create_post(client, "first", tags=["Fastapi", "临时"])
    corrected = update_post(client, first["id"], slug="first", tags=["FastAPI"])
    assert corrected.json()["tags"] == ["FastAPI"]
    assert tag_names(db_engine) == ["FastAPI"]

    # 其他文章也在使用时沿用已有写法，不会悄悄改掉别的文章。
    second = create_post(client, "second", tags=["fastapi", "SQL"])
    assert second["tags"] == ["FastAPI", "SQL"]

    path = f"/api/admin/posts/{second['id']}"
    assert client.delete(path, headers=CSRF_HEADERS).status_code == 204
    assert tag_names(db_engine) == ["FastAPI"]
    assert client.get(f"/api/admin/posts/{first['id']}").json()["tags"] == ["FastAPI"]


def test_tag_list_counts_published_posts_only(posts_client):
    client = posts_client
    login(client, "admin@example.com")
    assert client.get("/api/tags").json() == {"items": []}
    create_post(client, "a", status="published", tags=["SQL", "Vue"])
    create_post(client, "b", status="published", tags=["Vue"])
    create_post(client, "c", status="draft", tags=["Vue", "未公开"])
    assert client.get("/api/tags").json() == {
        "items": [{"name": "Vue", "count": 2}, {"name": "SQL", "count": 1}]
    }


def test_search_and_tag_filter(posts_client):
    client = posts_client
    login(client, "admin@example.com")

    def create(slug, title, content="无关正文", summary="", tags=(), status="published"):
        create_post(
            client,
            slug,
            title=title,
            content_md=content,
            summary=summary,
            tags=list(tags),
            status=status,
        )

    create("title", "数据库连接池", tags=["SQL"])
    create("body", "杂记", content="说说连接池和 50% 折扣", tags=["Vue"])
    create("summary", "a_b", summary="也讲连接池")
    create("draft", "连接池草稿", tags=["SQL"], status="draft")

    def search(**params):
        return client.get("/api/posts", params=params)

    # 标题命中的排在前面，尽管它发布得最早；草稿不出现。
    found = search(q="连接池")
    assert slugs(found) == ["title", "summary", "body"]
    assert found.json()["total"] == 3
    second_page = search(q="连接池", page_size=2, page=2)
    assert slugs(second_page) == ["body"]
    assert second_page.json()["total"] == 3

    # % 和 _ 按普通字符匹配，多个关键词需要同时出现。
    assert slugs(search(q="%")) == ["body"]
    assert slugs(search(q="_")) == ["summary"]
    assert slugs(search(q="连接池 折扣")) == ["body"]
    assert slugs(search(q="不存在")) == []
    assert len(slugs(search(q="   "))) == 3
    assert search(q="x" * 101).status_code == 422

    assert slugs(search(tag="sql")) == ["title"]
    assert search(tag="sql").json()["total"] == 1
    assert slugs(search(tag="SQL", q="杂记")) == []
    assert slugs(search(tag="没有")) == []

    admin = client.get("/api/admin/posts", params={"q": "连接池", "status": "draft"})
    assert slugs(admin) == ["draft"]
    assert admin.json()["total"] == 1
    assert client.get("/api/admin/posts?status=published").json()["total"] == 3
    assert client.get("/api/admin/posts").json()["total"] == 4
    assert client.get("/api/admin/posts?status=unknown").status_code == 422


@pytest.mark.parametrize(
    ("content", "minutes"),
    [
        ("", 1),
        ("字" * 400, 1),
        ("字" * 401, 2),
        ("word " * 401, 3),
        ("字" * 400 + " word" * 200, 2),
        ("```python\n" + "code " * 5000 + "\n```\n正文", 1),
        ("[链接](https://example.com/" + "a/" * 2000 + ")", 1),
    ],
)
def test_reading_minutes(posts_client, content, minutes):
    client = posts_client
    login(client, "admin@example.com")
    post = create_post(client, "timed", content_md=content, status="published")
    assert post["reading_minutes"] == minutes
    assert client.get("/api/posts/timed").json()["reading_minutes"] == minutes
    assert client.get("/api/posts").json()["items"][0]["reading_minutes"] == minutes


def test_list_does_not_load_article_bodies(posts_client, db_engine):
    client = posts_client
    login(client, "admin@example.com")
    create_post(client, "listed", status="published", content_md="列表不需要的正文")
    assert "content_md" not in client.get("/api/posts").json()["items"][0]

    loaded = []
    listener = lambda post, _context: loaded.append("content_md" in post.__dict__)  # noqa: E731
    event.listen(Post, "load", listener)
    try:
        with Session(db_engine) as session:
            list_published_posts(session, 1, 10)
    finally:
        event.remove(Post, "load", listener)
    assert loaded == [False]


def test_previous_and_next_follow_the_list_order(posts_client):
    client = posts_client
    login(client, "admin@example.com")
    same_time = "2024-01-01T00:00:00Z"
    create_post(client, "oldest", status="published", published_at="2023-01-01T00:00:00Z")
    create_post(client, "same-1", status="published", published_at=same_time)
    hidden = create_post(client, "hidden", status="draft", published_at=same_time)
    create_post(client, "same-2", status="published", published_at=same_time)
    create_post(client, "newest", status="published", published_at="2025-01-01T00:00:00Z")

    order = slugs(client.get("/api/posts"))
    assert order == ["newest", "same-2", "same-1", "oldest"]
    for index, slug in enumerate(order):
        detail = client.get(f"/api/posts/{slug}").json()
        newer = order[index - 1] if index else None
        older = order[index + 1] if index + 1 < len(order) else None
        assert (detail["next"] or {}).get("slug") == newer
        assert (detail["previous"] or {}).get("slug") == older
    assert client.get("/api/posts/same-1").json()["previous"] == {
        "title": "第一篇文章",
        "slug": "oldest",
    }

    # 后台详情不返回相邻文章。
    admin_detail = client.get(f"/api/admin/posts/{hidden['id']}").json()
    assert admin_detail["previous"] is None
    assert admin_detail["next"] is None
