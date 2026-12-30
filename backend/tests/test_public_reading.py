"""公开阅读的访问矩阵：全部接口 x 关闭/公开 x 访客/读者。

接口清单取自应用本身：以后新增的接口如果没有在这里登记，会按“必须登录”检查。
"""

import os
from datetime import UTC, datetime
from itertools import combinations

import pytest
from sqlalchemy import select, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.api import deps
from app.main import app
from app.models import Media, Post, Project, Site, Tag

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)

PASSWORD = "correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}
SECTIONS = ("posts", "projects", "about")
SECRET = "尚未公开的内容"

# 始终不需要登录。
OPEN = {
    ("get", "/api/health"),
    ("get", "/api/ready"),
    ("get", "/api/site/public"),
    ("post", "/api/auth/register/send-code"),
    ("post", "/api/auth/register"),
    ("post", "/api/auth/login/send-code"),
    ("post", "/api/auth/login/code"),
    ("post", "/api/auth/login/password"),
    ("post", "/api/auth/password/send-code"),
    ("post", "/api/auth/password/reset"),
    ("post", "/api/auth/logout"),
}
# 任一对应栏目公开后，访客可以读取。
BY_SECTION = {
    "/api/posts": {"posts"},
    "/api/posts/{slug}": {"posts"},
    "/api/tags": {"posts"},
    "/api/projects": {"projects"},
    "/api/projects/{slug}": {"projects"},
    "/api/site": set(SECTIONS),
    "/api/home-slides": set(SECTIONS),
}
# 图片按引用关系判断，没有被公开内容引用时返回 404。
MEDIA = "/api/media/{media_id}"


def all_routes():
    return [
        (method, path)
        for path, methods in app.openapi()["paths"].items()
        for method in methods
    ]


def concrete(path):
    path = path.replace("{slug}", "live")
    while "{" in path:
        path = path[: path.index("{")] + "1" + path[path.index("}") + 1 :]
    return path


@pytest.fixture
def world(api_client, db_engine):
    client = api_client()
    published_at = datetime(2026, 1, 1, tzinfo=UTC)
    with Session(db_engine) as session:
        for model, body in ((Post, "content_md"), (Project, "description_md")):
            session.add_all(
                [
                    model(
                        title="已发布",
                        slug="live",
                        status="published",
                        published_at=published_at,
                        **{body: "公开正文"},
                    ),
                    # 撤回的草稿保留了发布时间，最容易被误当作已发布。
                    model(
                        title=SECRET,
                        slug="hidden",
                        summary=SECRET,
                        status="draft",
                        published_at=published_at,
                        **{body: SECRET},
                    ),
                ]
            )
        session.flush()
        draft = session.scalar(select(Post).where(Post.slug == "hidden"))
        draft.tags = [Tag(name=SECRET)]
        session.add(
            Media(
                stored_name="private.png",
                original_name=f"{SECRET}.png",
                content_type="image/png",
                size=1,
            )
        )
        session.commit()
    return client


def set_sections(engine, sections):
    with Session(engine) as session:
        session.execute(update(Site).values(public_sections=list(sections)))
        session.commit()


def login(client, email):
    response = client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200


def every_combination():
    return [
        subset for size in range(len(SECTIONS) + 1) for subset in combinations(SECTIONS, size)
    ]


@pytest.mark.parametrize("opened", every_combination(), ids=lambda value: "+".join(value) or "关闭")
def test_anonymous_access(world, db_engine, opened):
    set_sections(db_engine, opened)
    actual, expected = {}, {}
    for method, path in all_routes():
        if (method, path) in OPEN:
            continue
        response = world.request(method, concrete(path), headers=CSRF_HEADERS)
        assert SECRET not in response.text, f"{method} {path} 泄露了未公开内容"
        actual[method, path] = response.status_code
        if path == MEDIA:
            expected[method, path] = 404 if opened else 401
        elif method == "get" and BY_SECTION.get(path, set()) & set(opened):
            expected[method, path] = 200
        else:
            expected[method, path] = 401
    assert actual == expected
    assert expected.keys() >= {("get", path) for path in BY_SECTION}


@pytest.mark.parametrize("opened", [(), SECTIONS], ids=["关闭", "公开"])
def test_reader_access_does_not_depend_on_public_sections(world, db_engine, opened):
    set_sections(db_engine, opened)
    login(world, "reader@example.com")
    for method, path in all_routes():
        if (method, path) in OPEN:
            continue
        # 只检查权限，写入接口不带有效内容。
        response = world.request(method, concrete(path), headers=CSRF_HEADERS)
        if path.startswith("/api/admin/"):
            assert response.status_code == 403, f"{method} {path}"
        else:
            assert response.status_code not in (401, 403), f"{method} {path}"
        assert response.status_code < 500 or path.startswith("/api/music"), f"{method} {path}"
        if path != MEDIA:
            assert SECRET not in response.text, f"{method} {path} 泄露了草稿"
        if method == "get" and path in BY_SECTION:
            assert response.status_code == 200, f"{method} {path}"


@pytest.mark.parametrize("email", [None, "reader@example.com"], ids=["访客", "读者"])
def test_drafts_can_not_be_found_in_any_way(world, db_engine, email):
    set_sections(db_engine, SECTIONS)
    if email:
        login(world, email)
    for kind in ("posts", "projects"):
        assert world.get(f"/api/{kind}/hidden").status_code == 404
        listed = world.get(f"/api/{kind}").json()
        assert [item["slug"] for item in listed["items"]] == ["live"]
        assert listed["total"] == 1
    assert world.get("/api/posts", params={"q": SECRET}).json()["total"] == 0
    assert world.get("/api/posts", params={"tag": SECRET}).json()["total"] == 0
    assert world.get("/api/tags").json() == {"items": []}
    detail = world.get("/api/posts/live").json()
    assert detail["previous"] is None
    assert detail["next"] is None


def test_anonymous_settings_hide_the_about_page_until_it_is_open(world, db_engine):
    with Session(db_engine) as session:
        session.execute(
            update(Site).values(
                about_markdown="我的经历",
                social_links=[{"label": "邮箱", "url": "mailto:me@example.com"}],
            )
        )
        session.commit()
    set_sections(db_engine, ["posts"])
    response = world.get("/api/site")
    assert response.status_code == 200
    data = response.json()
    assert data["about_markdown"] == ""
    assert data["social_links"] == []
    assert data["public_sections"] == ["posts"]
    assert "me@example.com" not in response.text

    set_sections(db_engine, ["about"])
    opened = world.get("/api/site").json()
    assert opened["about_markdown"] == "我的经历"
    assert opened["social_links"] == [{"label": "邮箱", "url": "mailto:me@example.com"}]

    # 登录用户不受公开范围影响。
    set_sections(db_engine, [])
    login(world, "reader@example.com")
    assert world.get("/api/site").json()["about_markdown"] == "我的经历"


def test_an_invalid_session_is_treated_as_anonymous(world, db_engine):
    world.cookies.set("wapl_session", "expired")
    assert world.get("/api/posts").status_code == 401
    set_sections(db_engine, ["posts"])
    assert world.get("/api/posts").status_code == 200
    assert world.get("/api/projects").status_code == 401


@pytest.mark.parametrize("value", [None, "posts", {"posts": True}, ["moments", "全部", 1, None]])
def test_unknown_setting_values_mean_closed(world, db_engine, value):
    with Session(db_engine) as session:
        session.get(Site, 1).public_sections = value
        session.commit()
    for path in BY_SECTION:
        assert world.get(concrete(path)).status_code == 401
    assert world.get("/api/site/public").json()["public_sections"] == []


def test_failure_to_read_the_setting_means_closed(world, db_engine, monkeypatch):
    set_sections(db_engine, SECTIONS)

    def fail(_session):
        raise OperationalError("select", {}, Exception("数据库故障"))

    monkeypatch.setattr(deps, "open_sections", fail)
    for path in BY_SECTION:
        response = world.get(concrete(path))
        assert response.status_code in (401, 503), path
        assert "公开正文" not in response.text
