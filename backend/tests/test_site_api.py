"""在临时 PostgreSQL schema 中验证站点设置接口。"""

import json
import os
import time

import pytest
from pydantic import ValidationError
from sqlalchemy import text

from app.schemas.site import SiteLinkInput

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)

PASSWORD = "correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}


@pytest.fixture
def site_client(api_client):
    return api_client()


def login(client, email):
    response = client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    return response


def site_payload(**overrides):
    payload = {
        "title": "测试小站",
        "subtitle": "副标题",
        "display_name": "站长",
        "bio": "签名",
        "avatar_url": "/api/media/1",
        "started_at": "2026-12-19T14:33:41Z",
        "social_links": [{"label": "GitHub", "url": "https://github.com/test"}],
        "footer_links": [{"label": "备案", "url": "https://example.com"}],
        "status_badges": [{"label": "Vue 3", "tone": "vue"}],
        "about_markdown": "关于我",
    }
    payload.update(overrides)
    return payload


def save_site(client, **overrides):
    return client.put(
        "/api/admin/site", json=site_payload(**overrides), headers=CSRF_HEADERS
    )


def test_only_admin_can_change_settings(site_client):
    client = site_client
    assert client.get("/api/admin/site").status_code == 401
    login(client, "reader@example.com")
    assert client.get("/api/site").status_code == 200
    assert client.get("/api/admin/site").status_code == 403
    assert save_site(client).status_code == 403


def test_public_info_needs_no_login_and_contains_nothing_else(site_client):
    client = site_client
    login(client, "admin@example.com")
    assert save_site(client, login_intro=" 欢迎来访 ").status_code == 200
    client.cookies.clear()
    response = client.get("/api/site/public")
    assert response.status_code == 200
    assert response.json() == {
        "title": "测试小站",
        "display_name": "站长",
        "login_intro": "欢迎来访",
        "public_sections": [],
        "registration_enabled": True,
    }
    assert client.get("/api/site").status_code == 401


def test_public_info_reports_closed_registration(api_client):
    client = api_client(env={"REGISTRATION_ENABLED": "false"})
    assert client.get("/api/site/public").json()["registration_enabled"] is False


def test_new_fields_are_kept_when_an_old_page_omits_them(site_client):
    client = site_client
    login(client, "admin@example.com")
    saved = save_site(
        client, login_intro="欢迎", public_sections=["about", "posts", "about"]
    ).json()
    assert saved["login_intro"] == "欢迎"
    assert saved["public_sections"] == ["posts", "about"]

    kept = save_site(client, bio="新签名").json()
    assert kept["bio"] == "新签名"
    assert kept["login_intro"] == "欢迎"
    assert kept["public_sections"] == ["posts", "about"]

    cleared = save_site(client, login_intro="", public_sections=[]).json()
    assert cleared["login_intro"] == ""
    assert cleared["public_sections"] == []


@pytest.mark.parametrize("section", ["moments", "photos", "guestbook", "music", "admin"])
def test_private_sections_can_not_be_opened(site_client, section):
    login(site_client, "admin@example.com")
    assert save_site(site_client, public_sections=[section]).status_code == 422


def test_stale_settings_save_is_rejected(site_client):
    client = site_client
    login(client, "admin@example.com")
    opened = client.get("/api/admin/site").json()
    assert opened["version"]
    assert client.get("/api/admin/site").json()["version"] == opened["version"]
    assert client.get("/api/site").json()["version"] == opened["version"]

    newer = save_site(client, about_markdown="新的介绍", expected_version=opened["version"])
    assert newer.status_code == 200
    assert newer.json()["version"] != opened["version"]

    stale = save_site(client, about_markdown="旧的介绍", expected_version=opened["version"])
    assert stale.status_code == 409
    assert stale.json()["detail"]["code"] == "SITE_STALE"
    assert client.get("/api/site").json()["about_markdown"] == "新的介绍"

    # 只改公开范围也算新版本；不传版本则直接保存。
    opened_up = save_site(client, about_markdown="新的介绍", public_sections=["posts"])
    assert opened_up.status_code == 200
    assert opened_up.json()["version"] != newer.json()["version"]


@pytest.mark.parametrize(
    ("value", "stored"),
    [
        ("", ""),
        ("  https://example.com/a  ", "https://example.com/a"),
        ("me@example.com", "mailto:me@example.com"),
        ("github.com/wapl", "https://github.com/wapl"),
        ("//example.com/a", "https://example.com/a"),
        ("tel:+8612345", "tel:+8612345"),
        ("tencent://message/?uin=1", "tencent://message/?uin=1"),
        ("/about", "/about"),
    ],
)
def test_links_are_completed_on_save(site_client, value, stored):
    login(site_client, "admin@example.com")
    links = [{"label": "链接", "url": value}]
    response = save_site(site_client, social_links=links, footer_links=links)
    assert response.status_code == 200, response.text
    assert response.json()["social_links"] == [{"label": "链接", "url": stored}]
    assert response.json()["footer_links"] == [{"label": "链接", "url": stored}]


@pytest.mark.parametrize(
    "value",
    [
        "javascript:alert(1)",
        "JavaScript:alert(1)",
        "java\tscript:alert(1)",
        "data:text/html,x",
        "vbscript:x",
        "/\\example.com",
        "随便写的文字",
        "https://example.com/" + "a" * 500,
        # 补全 https:// 之后才超长。
        "example.com/" + "a" * 485,
    ],
)
def test_unsafe_or_meaningless_links_are_rejected(site_client, value):
    login(site_client, "admin@example.com")
    links = [{"label": "链接", "url": value}]
    assert save_site(site_client, social_links=links).status_code == 422
    assert save_site(site_client, footer_links=links).status_code == 422


def test_very_long_links_are_rejected_quickly():
    started = time.perf_counter()
    with pytest.raises(ValidationError, match="不能超过"):
        SiteLinkInput(label="链接", url="a@" + "b." * 200_000 + "/")
    assert time.perf_counter() - started < 1


@pytest.mark.parametrize(
    "overrides",
    [
        {"started_at": "0001-01-01T00:00:00+14:00"},
        {"started_at": "9999-12-31T23:59:59Z"},
        {"avatar_url": "javascript:alert(1)"},
        {"login_intro": "x" * 301},
        {"about_markdown": "x" * 20001},
    ],
)
def test_invalid_settings_do_not_break_the_site(site_client, overrides):
    login(site_client, "admin@example.com")
    assert save_site(site_client, **overrides).status_code == 422
    assert site_client.get("/api/site").status_code == 200


def test_legacy_settings_stay_readable_and_can_be_saved(site_client, db_engine):
    links = [
        {"label": "QQ", "url": "123456"},
        {"label": "邮箱", "url": "me@example.com"},
        {"label": "旧链接", "url": "java\nscript:alert(1)"},
        {"label": "x" * 200, "url": None, "icon": "多余字段"},
        "不是对象",
    ]
    with db_engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE site SET social_links = CAST(:links AS jsonb),"
                " footer_links = CAST('\"坏数据\"' AS jsonb),"
                " status_badges = CAST('[{\"label\": 1}]' AS jsonb),"
                " public_sections = CAST('{\"posts\": true}' AS jsonb)"
            ),
            {"links": json.dumps(links)},
        )
    client = site_client
    # 无法识别的公开范围按关闭处理。
    assert client.get("/api/site").status_code == 401
    assert client.get("/api/posts").status_code == 401
    assert client.get("/api/site/public").json()["public_sections"] == []

    login(client, "admin@example.com")
    for path in ("/api/site", "/api/admin/site"):
        response = client.get(path)
        assert response.status_code == 200
        data = response.json()
        assert [link["url"] for link in data["social_links"]] == [
            "123456",
            "me@example.com",
            "",
            "",
        ]
        assert data["footer_links"] == []
        assert data["status_badges"] == [{"label": "", "tone": "vue"}]
    saved = save_site(client, expected_version=data["version"])
    assert saved.status_code == 200
    assert saved.json()["public_sections"] == []
