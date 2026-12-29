"""在临时 PostgreSQL schema 中验证留言板接口。"""

import os
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import text, update
from sqlalchemy.orm import Session

from app.api import guestbook
from app.models import User
from app.schemas.guestbook import GuestbookAdminUpdate
from app.services.guestbook import get_message, update_message, update_own_message

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)

PASSWORD = "correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}


@pytest.fixture
def guestbook_client(api_client):
    return api_client()


def login(client, email):
    response = client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    return response


def logout(client):
    response = client.post("/api/auth/logout", headers=CSRF_HEADERS)
    assert response.status_code == 204


def post_message(client, content="这是第一条留言。"):
    return client.post(
        "/api/guestbook",
        json={"content": content},
        headers=CSRF_HEADERS,
    )


def test_guestbook_requires_login_and_reader_cannot_manage(guestbook_client):
    client = guestbook_client
    assert client.get("/api/guestbook").status_code == 401
    assert client.post(
        "/api/guestbook", json={"content": "未登录留言"}
    ).status_code == 401

    login(client, "reader@example.com")
    response = client.get("/api/guestbook")
    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "total": 0,
        "page": 1,
        "page_size": 10,
    }

    response = client.post("/api/guestbook", json={"content": "缺少 CSRF"})
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "CSRF_CHECK_FAILED"

    response = post_message(client)
    assert response.status_code == 201
    message = response.json()
    assert message["content"] == "这是第一条留言。"
    assert message["status"] == "pending"
    assert message["author_name"] == "Reader"

    # 作者可以看到自己的待审核留言，但管理员接口仍然只对管理员开放。
    response = client.get("/api/guestbook")
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["status"] == "pending"
    assert client.get("/api/admin/guestbook").status_code == 403


def test_guestbook_moderation_reply_visibility_and_delete(guestbook_client):
    client = guestbook_client
    login(client, "reader@example.com")
    message = post_message(client, "请审核我的留言。").json()
    message_id = message["id"]
    logout(client)

    login(client, "admin@example.com")
    response = client.get("/api/guestbook")
    assert response.json()["total"] == 0

    response = client.get("/api/admin/guestbook")
    assert response.status_code == 200
    admin_list = response.json()
    assert admin_list["total"] == 1
    assert admin_list["items"][0]["author_email"] == "reader@example.com"
    assert admin_list["items"][0]["status"] == "pending"

    response = client.put(
        f"/api/admin/guestbook/{message_id}",
        json={"status": "approved"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "approved"

    response = client.get("/api/guestbook?page=1&page_size=1")
    assert response.json()["total"] == 1
    public_message = response.json()["items"][0]
    assert public_message["content"] == "请审核我的留言。"
    assert public_message["author_name"] == "Reader"
    assert "author_email" not in public_message
    assert "user_id" not in public_message

    response = client.get("/api/admin/guestbook?status=approved")
    assert response.json()["total"] == 1

    response = client.put(
        f"/api/admin/guestbook/{message_id}",
        json={"reply": "谢谢你的留言。"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    replied = response.json()
    assert replied["admin_reply"] == "谢谢你的留言。"
    assert replied["replied_at"] is not None
    assert replied["status"] == "approved"

    response = client.get("/api/guestbook")
    assert response.json()["items"][0]["admin_reply"] == "谢谢你的留言。"

    response = client.put(
        f"/api/admin/guestbook/{message_id}",
        json={"reply": "   "},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["admin_reply"] is None
    assert response.json()["replied_at"] is None

    response = client.put(
        f"/api/admin/guestbook/{message_id}",
        json={"status": "pending"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    assert client.get("/api/guestbook").json()["total"] == 0

    logout(client)
    login(client, "reader@example.com")
    response = client.get("/api/guestbook")
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["status"] == "pending"
    logout(client)

    login(client, "admin@example.com")
    response = client.delete(
        f"/api/admin/guestbook/{message_id}", headers=CSRF_HEADERS
    )
    assert response.status_code == 204
    assert client.get("/api/admin/guestbook").json()["total"] == 0
    assert client.delete(
        f"/api/admin/guestbook/{message_id}", headers=CSRF_HEADERS
    ).status_code == 404


def test_guestbook_validation_and_filters(guestbook_client):
    client = guestbook_client
    login(client, "reader@example.com")

    response = post_message(client, "   ")
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "GUESTBOOK_EMPTY"

    response = post_message(client, "x" * 2001)
    assert response.status_code == 422

    message = post_message(client, "用于校验的留言").json()
    logout(client)

    login(client, "admin@example.com")
    response = client.put(
        f"/api/admin/guestbook/{message['id']}",
        json={},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "GUESTBOOK_UPDATE_EMPTY"

    assert client.put(
        "/api/admin/guestbook/999999",
        json={"status": "approved"},
        headers=CSRF_HEADERS,
    ).status_code == 404
    assert client.delete(
        "/api/admin/guestbook/999999", headers=CSRF_HEADERS
    ).status_code == 404
    assert client.get("/api/admin/guestbook?status=unknown").status_code == 422


def moderate(client, message_id, **payload):
    return client.put(
        f"/api/admin/guestbook/{message_id}", json=payload, headers=CSRF_HEADERS
    )


def test_posting_is_limited_per_user(guestbook_client):
    client = guestbook_client
    login(client, "reader@example.com")
    # 空留言和过长的留言不占用次数。
    assert post_message(client, "   ").status_code == 400
    assert post_message(client, "x" * 2001).status_code == 422
    for index in range(5):
        assert post_message(client, f"留言 {index}").status_code == 201
    blocked = post_message(client, "第六条")
    assert blocked.status_code == 429
    assert blocked.json()["detail"]["code"] == "RATE_LIMITED"
    assert client.get("/api/guestbook").json()["total"] == 5
    logout(client)

    # 其他用户不受影响。
    login(client, "admin@example.com")
    assert post_message(client, "站长留言").status_code == 201


def test_posting_has_a_daily_limit(guestbook_client, monkeypatch):
    ten_minutes, daily = guestbook.POST_LIMITS
    assert ten_minutes[1:] == (5, 600)
    assert daily[1:] == (30, 86400)
    # 放宽短时间限制，只验证每天的上限。
    monkeypatch.setattr(guestbook, "POST_LIMITS", ((ten_minutes[0], 1000, 600), daily))
    client = guestbook_client
    login(client, "reader@example.com")
    codes = [post_message(client, f"留言 {index}").status_code for index in range(31)]
    assert codes == [201] * 30 + [429]


def test_messages_mark_the_owner_and_never_show_an_email(guestbook_client, db_engine):
    client = guestbook_client
    login(client, "reader@example.com")
    assert post_message(client).json()["author_is_admin"] is False
    # 历史账号的昵称可能是空白。
    with Session(db_engine) as session:
        session.execute(
            update(User).where(User.email == "reader@example.com").values(display_name=" ")
        )
        session.commit()
    response = client.get("/api/guestbook")
    assert response.json()["items"][0]["author_name"] == "访客"
    assert "reader@example.com" not in response.text
    logout(client)

    login(client, "admin@example.com")
    assert post_message(client, "站长留言").json()["author_is_admin"] is True
    items = client.get("/api/admin/guestbook").json()["items"]
    assert [item["author_is_admin"] for item in items] == [True, False]


def test_moderation_refuses_text_the_admin_has_not_seen(guestbook_client):
    client = guestbook_client
    login(client, "reader@example.com")
    message_id = post_message(client, "很不错的网站").json()["id"]
    logout(client)
    login(client, "admin@example.com")
    seen = client.get("/api/admin/guestbook").json()["items"][0]["updated_at"]
    logout(client)
    login(client, "reader@example.com")
    edited = client.put(
        f"/api/account/guestbook/{message_id}",
        json={"content": "换成广告"},
        headers=CSRF_HEADERS,
    )
    assert edited.status_code == 200
    logout(client)

    login(client, "admin@example.com")
    for action in ({"status": "approved"}, {"reply": "谢谢"}):
        response = moderate(client, message_id, **action, expected_updated_at=seen)
        assert response.status_code == 409
        assert response.json()["detail"]["code"] == "GUESTBOOK_CHANGED"
    current = client.get("/api/admin/guestbook").json()["items"][0]
    assert current["status"] == "pending"
    assert current["admin_reply"] is None

    approved = moderate(
        client, message_id, status="approved", expected_updated_at=current["updated_at"]
    )
    assert approved.status_code == 200
    assert approved.json()["updated_at"] != current["updated_at"]
    only_version = moderate(
        client, message_id, expected_updated_at=approved.json()["updated_at"]
    )
    assert only_version.status_code == 400
    assert only_version.json()["detail"]["code"] == "GUESTBOOK_UPDATE_EMPTY"


def test_editing_an_approved_message_needs_a_new_review(guestbook_client, db_engine):
    """作者读取后、保存前管理员通过了审核，修改后的内容也必须重新审核。"""
    client = guestbook_client
    login(client, "reader@example.com")
    message_id = post_message(client, "原文").json()["id"]
    with Session(db_engine) as author, Session(db_engine) as admin:
        stale = get_message(author, message_id)
        assert stale.status == "pending"
        update_message(
            admin,
            get_message(admin, message_id, for_update=True),
            GuestbookAdminUpdate(status="approved"),
        )
        update_own_message(author, stale, "没有审核过的内容")
    with Session(db_engine) as session:
        assert get_message(session, message_id).status == "pending"


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_changing_a_message_while_it_is_deleted_returns_404(
    guestbook_client, db_engine, method
):
    """另一个页面正在删除同一条留言时，应提示留言不存在，而不是服务故障。"""
    client = guestbook_client
    login(client, "reader@example.com")
    message_id = post_message(client).json()["id"]

    def request():
        return client.request(
            method,
            f"/api/account/guestbook/{message_id}",
            json={"content": "改过的留言"} if method == "PUT" else None,
            headers=CSRF_HEADERS,
        )

    waiting = text("select count(*) from pg_locks where pid <> pg_backend_pid() and not granted")
    with ThreadPoolExecutor(1) as pool, Session(db_engine) as other:
        other.delete(get_message(other, message_id, for_update=True))
        other.flush()
        pending = pool.submit(request)
        with db_engine.connect() as probe:
            deadline = time.monotonic() + 5
            while not probe.scalar(waiting) and time.monotonic() < deadline:
                time.sleep(0.02)
                probe.rollback()
        other.commit()
        response = pending.result(timeout=10)
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "GUESTBOOK_NOT_FOUND"
