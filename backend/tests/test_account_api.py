"""在临时 PostgreSQL schema 中验证账号设置接口。"""

import base64
import os
from io import BytesIO

import pytest
from PIL import Image
from sqlalchemy.orm import Session

from app.api.account import AVATAR_UPLOAD_LIMIT, PASSWORD_CHANGE_LIMIT
from app.models import User
from app.services.account import avatar_media_type

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)

PASSWORD = "correct horse battery staple"
NEW_PASSWORD = "new correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}
PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Wl2Z5sAAAAASUVORK5CYII="
)


@pytest.fixture
def account_client(api_client):
    return api_client(env={"MAX_UPLOAD_BYTES": "4096"})


def login(client, email, password=PASSWORD):
    response = client.post(
        "/api/auth/login/password",
        json={"email": email, "password": password},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    return response


def logout(client):
    response = client.post("/api/auth/logout", headers=CSRF_HEADERS)
    assert response.status_code == 204


def test_account_requires_login_and_updates_display_name(account_client):
    client = account_client
    assert client.get("/api/account/guestbook").status_code == 401
    assert client.put(
        "/api/account/profile",
        json={"display_name": "未登录"},
    ).status_code == 401

    login(client, "reader@example.com")
    response = client.put(
        "/api/account/profile", json={"display_name": "新昵称"}
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "CSRF_CHECK_FAILED"

    response = client.put(
        "/api/account/profile",
        json={"display_name": "  新昵称  "},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["display_name"] == "新昵称"
    assert data["avatar_url"] is None
    assert data["created_at"]
    assert client.get("/api/auth/me").json()["display_name"] == "新昵称"

    response = client.put(
        "/api/account/profile",
        json={"display_name": "   "},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "ACCOUNT_NAME_EMPTY"


def test_avatar_upload_serve_replace_and_remove(account_client):
    client = account_client
    login(client, "reader@example.com")

    response = client.post(
        "/api/account/avatar",
        files={"file": ("avatar.png", PNG_BYTES, "image/png")},
    )
    assert response.status_code == 403

    response = client.post(
        "/api/account/avatar",
        files={"file": ("avatar.txt", b"not image", "text/plain")},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 415
    assert response.json()["detail"]["code"] == "AVATAR_TYPE_INVALID"

    oversized = PNG_BYTES + b"\x00" * 4096
    response = client.post(
        "/api/account/avatar",
        files={"file": ("big.png", oversized, "image/png")},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "AVATAR_TOO_LARGE"

    response = client.post(
        "/api/account/avatar",
        files={"file": ("avatar.png", PNG_BYTES, "image/png")},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    first_avatar = response.json()["avatar_url"]
    assert first_avatar.startswith("/api/account/avatar/")
    assert "/api/account/avatar/" in first_avatar

    response = client.get(first_avatar)
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/webp"
    with Image.open(BytesIO(response.content)) as image:
        assert (image.format, image.size) == ("WEBP", (1, 1))

    response = client.post(
        "/api/account/avatar",
        files={"file": ("replacement.png", PNG_BYTES, "image/png")},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    second_avatar = response.json()["avatar_url"]
    assert second_avatar != first_avatar
    assert client.get(second_avatar).status_code == 200
    assert client.get(first_avatar).status_code == 404

    response = client.post(
        "/api/guestbook",
        json={"content": "测试头像展示"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    assert response.json()["author_avatar_url"] == second_avatar

    response = client.delete("/api/account/avatar", headers=CSRF_HEADERS)
    assert response.status_code == 200
    assert response.json()["avatar_url"] is None
    assert client.get(second_avatar).status_code == 404


def test_password_change_and_own_guestbook_management(account_client):
    client = account_client
    login(client, "reader@example.com")

    response = client.post(
        "/api/account/password",
        json={"current_password": "wrong", "new_password": NEW_PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "CURRENT_PASSWORD_INVALID"

    response = client.post(
        "/api/account/password",
        json={"current_password": PASSWORD, "new_password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "PASSWORD_UNCHANGED"

    response = client.post(
        "/api/account/password",
        json={"current_password": PASSWORD, "new_password": "short"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 422

    response = client.post(
        "/api/account/password",
        json={"current_password": PASSWORD, "new_password": NEW_PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 204
    assert client.get("/api/auth/me").status_code == 200

    logout(client)
    assert client.post(
        "/api/auth/login/password",
        json={"email": "reader@example.com", "password": PASSWORD},
        headers=CSRF_HEADERS,
    ).status_code == 401
    login(client, "reader@example.com", NEW_PASSWORD)

    response = client.post(
        "/api/guestbook",
        json={"content": "我的待审核留言"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    message_id = response.json()["id"]

    response = client.get("/api/account/guestbook")
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["status"] == "pending"

    response = client.put(
        f"/api/account/guestbook/{message_id}",
        json={"content": "修改后的留言"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["content"] == "修改后的留言"
    assert response.json()["status"] == "pending"

    response = client.put(
        f"/api/account/guestbook/{message_id}",
        json={"content": "   "},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "GUESTBOOK_EMPTY"

    logout(client)
    login(client, "admin@example.com")
    response = client.put(
        f"/api/account/guestbook/{message_id}",
        json={"content": "越权修改"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 404
    assert client.delete(
        f"/api/account/guestbook/{message_id}", headers=CSRF_HEADERS
    ).status_code == 404

    logout(client)
    login(client, "reader@example.com", NEW_PASSWORD)
    response = client.delete(
        f"/api/account/guestbook/{message_id}", headers=CSRF_HEADERS
    )
    assert response.status_code == 204
    assert client.get("/api/account/guestbook").json()["total"] == 0


def test_editing_approved_message_resets_review_and_reply(account_client):
    client = account_client
    login(client, "reader@example.com")
    response = client.post(
        "/api/guestbook",
        json={"content": "等待审核的留言"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    message_id = response.json()["id"]
    logout(client)

    login(client, "admin@example.com")
    response = client.put(
        f"/api/admin/guestbook/{message_id}",
        json={"status": "approved"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    response = client.put(
        f"/api/admin/guestbook/{message_id}",
        json={"reply": "原回复"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    logout(client)

    login(client, "reader@example.com")
    response = client.put(
        f"/api/account/guestbook/{message_id}",
        json={"content": "修改后重新审核"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    edited = response.json()
    assert edited["status"] == "pending"
    assert edited["admin_reply"] is None
    assert edited["replied_at"] is None


def upload_avatar(client, data):
    return client.post(
        "/api/account/avatar",
        files={"file": ("avatar.jpg", data, "image/jpeg")},
        headers=CSRF_HEADERS,
    )


def test_avatar_is_decoded_resized_and_stripped(api_client, tmp_path):
    client = api_client()
    login(client, "reader@example.com")

    # 只有文件头像图片。
    for junk in (b"\xff\xd8\xffhello", b"GIF89a<script>alert(1)</script>"):
        response = upload_avatar(client, junk)
        assert response.status_code == 415
        assert response.json()["detail"]["code"] == "AVATAR_TYPE_INVALID"

    bomb = BytesIO()
    Image.new("1", (20000, 20000)).save(bomb, "PNG")
    response = upload_avatar(client, bomb.getvalue())
    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "AVATAR_TOO_LARGE"

    photo = BytesIO()
    exif = Image.Exif()
    exif[0x0110] = "PhoneX"
    Image.new("RGB", (1600, 900), "navy").save(photo, "JPEG", exif=exif)
    assert b"PhoneX" in photo.getvalue()
    for _ in range(2):
        response = upload_avatar(client, photo.getvalue())
        assert response.status_code == 200
    content = client.get(response.json()["avatar_url"]).content
    assert b"PhoneX" not in content
    with Image.open(BytesIO(content)) as image:
        assert image.size == (512, 512)
    # 替换后旧文件已删除。
    assert len(list((tmp_path / "avatars").iterdir())) == 1


def test_existing_avatar_files_are_still_served(api_client, tmp_path, db_engine):
    client = api_client()
    user_id = login(client, "reader@example.com").json()["id"]
    (tmp_path / "avatars").mkdir(exist_ok=True)
    (tmp_path / "avatars" / "legacy.gif").write_bytes(b"GIF89a legacy")
    with Session(db_engine) as session:
        session.get(User, user_id).avatar_stored_name = "legacy.gif"
        session.commit()

    response = client.get(client.get("/api/auth/me").json()["avatar_url"])
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/gif"
    assert response.content == b"GIF89a legacy"


def test_avatar_uploads_are_rate_limited(account_client):
    client = account_client
    login(client, "reader@example.com")
    for _ in range(AVATAR_UPLOAD_LIMIT):
        assert upload_avatar(client, b"not image").status_code == 415
    response = upload_avatar(client, PNG_BYTES)
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0


def test_password_change_attempts_are_limited(account_client):
    client = account_client
    login(client, "reader@example.com")

    def change(current, new):
        return client.post(
            "/api/account/password",
            json={"current_password": current, "new_password": new},
            headers=CSRF_HEADERS,
        )

    # 修改成功不占用次数；当前密码正确、只是新旧相同时也不占用。
    assert change(PASSWORD, NEW_PASSWORD).status_code == 204
    for _ in range(PASSWORD_CHANGE_LIMIT + 1):
        response = change(NEW_PASSWORD, NEW_PASSWORD)
        assert response.json()["detail"]["code"] == "PASSWORD_UNCHANGED"
    for _ in range(PASSWORD_CHANGE_LIMIT):
        assert change("wrong", PASSWORD).status_code == 400
    response = change(NEW_PASSWORD, PASSWORD)
    assert response.status_code == 429
    assert "分钟后再试" in response.json()["detail"]["message"]


def test_display_name_drops_invisible_characters(account_client):
    client = account_client
    login(client, "reader@example.com")
    response = client.put(
        "/api/account/profile",
        json={"display_name": "wapl\u202e\u200b"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["display_name"] == "wapl"

    response = client.put(
        "/api/account/profile",
        json={"display_name": "\u200b\u3164"},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "ACCOUNT_NAME_EMPTY"

    response = client.put(
        "/api/account/profile",
        json={"display_name": "名" * 51},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 422


def test_out_of_range_ids_are_rejected_as_input_errors(account_client):
    client = account_client
    login(client, "reader@example.com")
    huge = 10**12
    for response in (
        client.get(f"/api/account/avatar/{huge}"),
        client.get(f"/api/account/guestbook?page={huge}"),
        client.delete(f"/api/account/guestbook/{huge}", headers=CSRF_HEADERS),
    ):
        assert response.status_code == 422
        assert response.json()["detail"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    ("stored_name", "expected"),
    [
        ("1-a.webp", "image/webp"),
        ("1-a.JPG", "image/jpeg"),
        ("1-a.png", "image/png"),
        ("1-a.gif", "image/gif"),
        ("1-a", "application/octet-stream"),
        (None, "application/octet-stream"),
    ],
)
def test_avatar_type_does_not_depend_on_the_server(monkeypatch, stored_name, expected):
    monkeypatch.setattr("mimetypes.guess_type", lambda *_args, **_kwargs: (None, None))
    assert avatar_media_type(User(avatar_stored_name=stored_name)) == expected
