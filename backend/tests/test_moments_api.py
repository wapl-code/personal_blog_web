"""在临时 PostgreSQL schema 中验证动态接口。"""

import os
from datetime import UTC, datetime, timedelta
from io import BytesIO

import pytest
from PIL import Image

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)

PASSWORD = "correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}
_PNG_BUFFER = BytesIO()
Image.new("RGB", (8, 8), (60, 120, 200)).save(_PNG_BUFFER, "PNG")
PNG_BYTES = _PNG_BUFFER.getvalue()


@pytest.fixture
def moments_client(api_client):
    return api_client(env={"MAX_UPLOAD_BYTES": "4096"})


def login(client, email):
    response = client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    return response


def upload_image(client, name="moment.png"):
    return client.post(
        "/api/admin/media",
        files={"file": (name, PNG_BYTES, "image/png")},
        headers=CSRF_HEADERS,
    )


def moment_payload(**overrides):
    payload = {
        "content": "今天的记录",
        "media_ids": [],
        "published_at": "2026-12-22T10:00:00+08:00",
    }
    payload.update(overrides)
    return payload


def test_moments_require_login_and_reader_cannot_manage(moments_client):
    client = moments_client
    assert client.get("/api/moments").status_code == 401

    login(client, "reader@example.com")
    response = client.get("/api/moments")
    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "total": 0,
        "page": 1,
        "page_size": 10,
    }
    response = client.post(
        "/api/admin/moments",
        json=moment_payload(),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "FORBIDDEN"
    assert client.get("/api/admin/moments").status_code == 403


def test_moment_lifecycle_images_and_media_delete_protection(moments_client):
    client = moments_client
    login(client, "admin@example.com")

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(),
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "CSRF_CHECK_FAILED"

    first_media = upload_image(client, "first.png").json()
    second_media = upload_image(client, "second.png").json()
    third_media = upload_image(client, "third.png").json()

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(
            media_ids=[second_media["id"], first_media["id"]]
        ),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    moment = response.json()
    assert moment["content"] == "今天的记录"
    assert datetime.fromisoformat(moment["published_at"]) == datetime.fromisoformat(
        "2026-12-22T10:00:00+08:00"
    )
    assert [image["media_id"] for image in moment["images"]] == [
        second_media["id"],
        first_media["id"],
    ]
    assert [image["sort_order"] for image in moment["images"]] == [0, 1]
    assert moment["images"][0]["url"] == f"/api/media/{second_media['id']}"
    moment_id = moment["id"]

    response = client.get("/api/moments")
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["content"] == "今天的记录"
    assert [image["media_id"] for image in response.json()["items"][0]["images"]] == [
        second_media["id"],
        first_media["id"],
    ]

    response = client.get("/api/admin/moments")
    assert response.json()["total"] == 1
    response = client.get(f"/api/admin/moments/{moment_id}")
    assert response.status_code == 200
    assert response.json()["id"] == moment_id

    response = client.put(
        f"/api/admin/moments/{moment_id}",
        json=moment_payload(
            content="更新后的记录",
            media_ids=[third_media["id"]],
            published_at="2026-12-23T09:30:00+08:00",
        ),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["content"] == "更新后的记录"
    assert [image["media_id"] for image in updated["images"]] == [
        third_media["id"]
    ]
    assert datetime.fromisoformat(updated["published_at"]) == datetime.fromisoformat(
        "2026-12-23T09:30:00+08:00"
    )

    response = client.delete(
        f"/api/admin/media/{third_media['id']}", headers=CSRF_HEADERS
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "MEDIA_IN_USE"

    response = client.delete(
        f"/api/admin/moments/{moment_id}", headers=CSRF_HEADERS
    )
    assert response.status_code == 204
    assert client.get("/api/moments").json()["total"] == 0
    assert client.delete(
        f"/api/admin/moments/{moment_id}", headers=CSRF_HEADERS
    ).status_code == 404
    assert client.delete(
        f"/api/admin/media/{third_media['id']}", headers=CSRF_HEADERS
    ).status_code == 204

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(content="", media_ids=[first_media["id"]]),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    image_only = response.json()
    assert image_only["content"] == ""
    assert [image["media_id"] for image in image_only["images"]] == [
        first_media["id"]
    ]


def test_moment_validation_and_pagination(moments_client):
    client = moments_client
    login(client, "admin@example.com")
    media = upload_image(client).json()

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(content="", media_ids=[]),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "MOMENT_EMPTY"

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(media_ids=[media["id"], media["id"]]),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "MOMENT_IMAGE_DUPLICATE"

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(media_ids=list(range(1, 11))),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "MOMENT_IMAGE_LIMIT_EXCEEDED"

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(media_ids=[media["id"], 999999]),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "MEDIA_NOT_FOUND"

    response = client.post(
        "/api/admin/moments",
        json=moment_payload(content="x" * 5001),
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 422

    for index, day in enumerate([1, 3, 2], start=1):
        response = client.post(
            "/api/admin/moments",
            json=moment_payload(
                content=f"第 {index} 条动态",
                published_at=f"2026-01-0{day}T00:00:00Z",
            ),
            headers=CSRF_HEADERS,
        )
        assert response.status_code == 201

    response = client.get("/api/moments?page=1&page_size=2")
    assert response.json()["total"] == 3
    assert [item["content"] for item in response.json()["items"]] == [
        "第 2 条动态",
        "第 3 条动态",
    ]
    response = client.get("/api/moments?page=2&page_size=2")
    assert [item["content"] for item in response.json()["items"]] == [
        "第 1 条动态"
    ]

    response = client.get("/api/admin/moments?page=1&page_size=2")
    assert response.json()["total"] == 3
    assert len(response.json()["items"]) == 2

    assert client.get("/api/admin/moments/999999").status_code == 404
    assert client.put(
        "/api/admin/moments/999999",
        json=moment_payload(),
        headers=CSRF_HEADERS,
    ).status_code == 404
    assert client.delete(
        "/api/admin/moments/999999", headers=CSRF_HEADERS
    ).status_code == 404


def save_moment(client, moment_id=None, **overrides):
    path = "/api/admin/moments"
    return client.request(
        "PUT" if moment_id else "POST",
        f"{path}/{moment_id}" if moment_id else path,
        json=moment_payload(**overrides),
        headers=CSRF_HEADERS,
    )


def test_future_moments_are_hidden_from_readers_until_due(moments_client):
    client = moments_client
    login(client, "admin@example.com")
    visible = save_moment(client, content="已发布", published_at=None).json()
    future = (datetime.now(UTC) + timedelta(days=3)).isoformat()
    scheduled = save_moment(client, content="定时发布", published_at=future).json()

    listed = client.get("/api/moments").json()
    assert listed["total"] == 1
    assert [item["id"] for item in listed["items"]] == [visible["id"]]
    admin_list = client.get("/api/admin/moments").json()
    assert admin_list["total"] == 2
    assert admin_list["items"][0]["id"] == scheduled["id"]
    assert client.get(f"/api/admin/moments/{scheduled['id']}").status_code == 200

    # 改到过去的时间后读者立即可见。
    moved = save_moment(client, scheduled["id"], published_at="2026-01-01T00:00:00Z")
    assert moved.status_code == 200
    assert client.get("/api/moments").json()["total"] == 2


def test_stale_moment_save_is_rejected_and_time_is_kept(moments_client):
    client = moments_client
    login(client, "admin@example.com")
    media = upload_image(client).json()
    opened = save_moment(client, published_at="2026-01-01T10:00:50.123456Z").json()
    version = opened["updated_at"]

    newer = save_moment(
        client,
        opened["id"],
        content="新内容",
        media_ids=[media["id"]],
        published_at=None,
        expected_updated_at=version,
    )
    assert newer.status_code == 200
    assert newer.json()["updated_at"] != version
    assert newer.json()["published_at"] == opened["published_at"]

    stale = save_moment(client, opened["id"], content="旧内容", expected_updated_at=version)
    assert stale.status_code == 409
    assert stale.json()["detail"]["code"] == "MOMENT_STALE"
    current = client.get(f"/api/admin/moments/{opened['id']}").json()
    assert current["content"] == "新内容"
    assert [image["media_id"] for image in current["images"]] == [media["id"]]


@pytest.mark.parametrize(
    "overrides",
    [
        {"published_at": "9999-12-31T23:59:59Z"},
        {"published_at": "0001-01-01T00:00:00+14:00"},
        {"media_ids": [99999999999]},
    ],
)
def test_values_the_database_cannot_return_are_rejected(moments_client, overrides):
    client = moments_client
    login(client, "admin@example.com")
    assert save_moment(client, **overrides).status_code == 422
    assert client.get("/api/admin/moments").status_code == 200
