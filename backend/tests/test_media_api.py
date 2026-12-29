"""在临时 PostgreSQL schema 和临时上传目录中验证图库接口。"""

import os
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from io import BytesIO

import pytest
from PIL import Image
from sqlalchemy import delete, event, update
from sqlalchemy.orm import Session

from app.models import Media, Moment, MomentImage, Post, Project, Site
from app.services import media as media_service

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)

PASSWORD = "correct horse battery staple"
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}
_PNG_BUFFER = BytesIO()
Image.new("RGB", (64, 64), (40, 80, 120)).save(_PNG_BUFFER, "PNG")
PNG_BYTES = _PNG_BUFFER.getvalue()
_GIF_BUFFER = BytesIO()
Image.new("RGB", (8, 8), (200, 60, 60)).save(_GIF_BUFFER, "GIF")
GIF_BYTES = _GIF_BUFFER.getvalue()


@pytest.fixture
def media_client(api_client):
    return api_client(env={"MAX_UPLOAD_BYTES": "4096"})


def login(client, email):
    response = client.post(
        "/api/auth/login/password",
        json={"email": email, "password": PASSWORD},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    return response


def upload_image(client, name="photo.png", content=PNG_BYTES, content_type="image/png"):
    return client.post(
        "/api/admin/media",
        files={"file": (name, content, content_type)},
        headers=CSRF_HEADERS,
    )


def test_media_requires_login_and_admin(media_client):
    client = media_client
    assert client.get("/api/media/1").status_code == 401
    assert client.get("/api/home-slides").status_code == 401

    login(client, "reader@example.com")
    assert client.get("/api/home-slides").status_code == 200
    response = upload_image(client)
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "FORBIDDEN"


def test_media_upload_access_logout_and_delete(media_client):
    client = media_client
    login(client, "admin@example.com")

    response = client.post(
        "/api/admin/media",
        files={"file": ("photo.png", PNG_BYTES, "image/png")},
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "CSRF_CHECK_FAILED"

    response = upload_image(client)
    assert response.status_code == 201
    media = response.json()
    assert media["original_name"] == "photo.png"
    assert media["content_type"] == "image/png"
    assert media["size"] == len(PNG_BYTES)
    assert media["url"] == f"/api/media/{media['id']}"

    response = client.get(media["url"])
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content == PNG_BYTES

    response = client.get(f"{media['url']}?w=800")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/webp"
    assert response.content.startswith(b"RIFF")

    response = client.get("/api/admin/media")
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == media["id"]

    assert client.post("/api/auth/logout", headers=CSRF_HEADERS).status_code == 204
    assert client.get(media["url"]).status_code == 401
    login(client, "admin@example.com")

    response = client.delete(
        f"/api/admin/media/{media['id']}", headers=CSRF_HEADERS
    )
    assert response.status_code == 204
    assert client.get(media["url"]).status_code == 404
    assert client.get("/api/admin/media").json()["total"] == 0


def test_media_upload_rejects_invalid_type_and_size(media_client):
    client = media_client
    login(client, "admin@example.com")

    response = upload_image(
        client, "not-image.txt", b"plain text", "text/plain"
    )
    assert response.status_code == 415
    assert response.json()["detail"]["code"] == "MEDIA_TYPE_INVALID"

    oversized = PNG_BYTES + b"\x00" * 4096
    response = upload_image(client, "large.png", oversized)
    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "MEDIA_TOO_LARGE"


def test_home_slide_selection_order_conflict_and_delete(media_client):
    client = media_client
    login(client, "admin@example.com")
    first_media = upload_image(client, "first.png").json()
    second_media = upload_image(
        client, "second.gif", GIF_BYTES, "image/gif"
    ).json()

    response = client.post(
        "/api/admin/home-slides",
        json={"media_id": first_media["id"]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    first_slide = response.json()
    response = client.post(
        "/api/admin/home-slides",
        json={"media_id": second_media["id"]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    second_slide = response.json()
    assert first_slide["sort_order"] == 0
    assert second_slide["sort_order"] == 1

    response = client.post(
        "/api/admin/home-slides",
        json={"media_id": first_media["id"]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "HOME_SLIDE_EXISTS"

    response = client.put(
        "/api/admin/home-slides/order",
        json={"slide_ids": [second_slide["id"], first_slide["id"]]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    ordered = response.json()["items"]
    assert [item["media_id"] for item in ordered] == [
        second_media["id"],
        first_media["id"],
    ]
    assert [item["sort_order"] for item in ordered] == [0, 1]

    response = client.put(
        "/api/admin/home-slides/order",
        json={"slide_ids": [second_slide["id"]]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "HOME_SLIDES_CHANGED"

    response = client.put(
        "/api/admin/home-slides/order",
        json={"slide_ids": [second_slide["id"], second_slide["id"]]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "HOME_SLIDE_ORDER_INVALID"

    response = client.get("/api/home-slides")
    assert response.status_code == 200
    assert [item["media_id"] for item in response.json()["items"]] == [
        second_media["id"],
        first_media["id"],
    ]

    response = client.delete(
        f"/api/admin/media/{first_media['id']}", headers=CSRF_HEADERS
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "MEDIA_IN_USE"

    response = client.delete(
        f"/api/admin/home-slides/{first_slide['id']}", headers=CSRF_HEADERS
    )
    assert response.status_code == 204
    assert client.delete(
        f"/api/admin/home-slides/{first_slide['id']}", headers=CSRF_HEADERS
    ).status_code == 404
    assert client.delete(
        f"/api/admin/media/{first_media['id']}", headers=CSRF_HEADERS
    ).status_code == 204


def test_media_used_as_article_cover_cannot_be_deleted(media_client):
    client = media_client
    login(client, "admin@example.com")
    media = upload_image(client).json()
    response = client.post(
        "/api/admin/posts",
        json={
            "title": "使用媒体封面的文章",
            "slug": "media-cover-article",
            "summary": "",
            "content_md": "",
            "cover_url": media["url"],
            "tags": [],
            "status": "draft",
        },
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201
    response = client.delete(
        f"/api/admin/media/{media['id']}", headers=CSRF_HEADERS
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "MEDIA_IN_USE"


def test_photo_wall_requires_login_and_reader_cannot_manage(media_client):
    client = media_client
    assert client.get("/api/photo-wall").status_code == 401
    login(client, "reader@example.com")
    assert client.get("/api/photo-wall").status_code == 200
    response = client.put(
        "/api/admin/photo-wall",
        json={"media_ids": []},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "FORBIDDEN"


def test_photo_wall_selection_order_limits_and_delete_protection(media_client):
    client = media_client
    login(client, "admin@example.com")
    first_media = upload_image(client, "first.png").json()
    second_media = upload_image(
        client, "second.gif", GIF_BYTES, "image/gif"
    ).json()
    third_media = upload_image(client, "third.png").json()

    response = client.put(
        "/api/admin/photo-wall",
        json={"media_ids": [second_media["id"], first_media["id"]]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["media_id"] for item in items] == [
        second_media["id"],
        first_media["id"],
    ]
    assert [item["sort_order"] for item in items] == [0, 1]

    response = client.get("/api/photo-wall")
    assert response.status_code == 200
    assert [item["media_id"] for item in response.json()["items"]] == [
        second_media["id"],
        first_media["id"],
    ]

    response = client.put(
        "/api/admin/photo-wall",
        json={"media_ids": [first_media["id"], first_media["id"]]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "PHOTO_WALL_ORDER_INVALID"

    response = client.put(
        "/api/admin/photo-wall",
        json={"media_ids": [first_media["id"], 999999]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "MEDIA_NOT_FOUND"

    response = client.put(
        "/api/admin/photo-wall",
        json={"media_ids": list(range(1, 38))},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "PHOTO_WALL_LIMIT_EXCEEDED"

    response = client.delete(
        f"/api/admin/media/{first_media['id']}", headers=CSRF_HEADERS
    )
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "MEDIA_IN_USE"

    response = client.put(
        "/api/admin/photo-wall",
        json={"media_ids": [third_media["id"]]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 200
    assert client.delete(
        f"/api/admin/media/{first_media['id']}", headers=CSRF_HEADERS
    ).status_code == 204


def test_site_settings_require_admin_and_can_be_updated(media_client):
    client = media_client
    assert client.get("/api/admin/site").status_code == 401
    login(client, "reader@example.com")
    assert client.get("/api/admin/site").status_code == 403
    site_info = client.get("/api/site").json()
    assert site_info["title"] == "wapl 的小站"
    assert site_info["display_name"] == "wapl"
    assert site_info["status_badges"][0]["label"] == "Vue 3"

    login(client, "admin@example.com")
    response = client.get("/api/admin/site")
    assert response.status_code == 200
    assert response.json()["social_links"][0]["label"] == "GitHub"

    payload = {
        "title": "新的小站",
        "subtitle": "NEW SUBTITLE",
        "display_name": "新的昵称",
        "bio": "新的签名",
        "avatar_url": "/api/media/1",
        "started_at": "2026-12-20T10:00:00+08:00",
        "social_links": [
            {"label": "GitHub", "url": "https://github.com/example"},
            {"label": "邮箱", "url": "mailto:me@example.com"},
        ],
        "footer_links": [{"label": "备案", "url": "https://example.com/icp"}],
        "status_badges": [{"label": "Vue 3", "tone": "vue"}],
        "about_markdown": "## 关于\n\n你好。",
    }
    response = client.put(
        "/api/admin/site", json=payload, headers=CSRF_HEADERS
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "新的小站"
    assert data["social_links"] == payload["social_links"]
    assert data["footer_links"] == payload["footer_links"]
    assert data["about_markdown"] == payload["about_markdown"]

    site_info = client.get("/api/site").json()
    assert site_info["display_name"] == "新的昵称"
    assert site_info["bio"] == "新的签名"
    assert datetime.fromisoformat(site_info["started_at"]) == datetime.fromisoformat(
        "2026-12-20T10:00:00+08:00"
    )


@pytest.fixture
def admin_client(api_client):
    client = api_client()
    login(client, "admin@example.com")
    return client


def image_bytes(size=(900, 600), image_format="JPEG", **options):
    buffer = BytesIO()
    Image.linear_gradient("L").resize(size).convert("RGB").save(
        buffer, image_format, **options
    )
    return buffer.getvalue()


def cached_files(tmp_path):
    return sorted(path.name for path in (tmp_path / "cache" / "media").glob("*"))


def delete_response(client, media):
    return client.delete(f"/api/admin/media/{media['id']}", headers=CSRF_HEADERS)


def put_wall(client, media_ids, **extra):
    return client.put(
        "/api/admin/photo-wall",
        json={"media_ids": media_ids, **extra},
        headers=CSRF_HEADERS,
    )


def test_upload_removes_location_and_applies_rotation(admin_client):
    exif = Image.Exif()
    exif[0x0110] = "PhoneX"
    exif[0x0112] = 6
    exif.get_ifd(0x8825)[1] = "N"
    media = upload_image(
        admin_client, "photo.jpg", image_bytes(exif=exif), "image/jpeg"
    ).json()

    response = admin_client.get(media["url"])
    assert media["size"] == len(response.content)
    assert b"PhoneX" not in response.content
    with Image.open(BytesIO(response.content)) as image:
        assert image.size == (600, 900)
        assert not image.getexif()


@pytest.mark.parametrize(
    "content", [b"\xff\xd8\xffhello", b"GIF89a<script>alert(1)</script>", PNG_BYTES[:60]]
)
def test_upload_rejects_files_that_cannot_be_decoded(admin_client, tmp_path, content):
    response = upload_image(admin_client, "broken.png", content)
    assert response.status_code == 415
    assert response.json()["detail"]["code"] == "MEDIA_TYPE_INVALID"
    assert not list(tmp_path.glob("media/*"))


def test_upload_rejects_too_many_pixels(admin_client, monkeypatch):
    monkeypatch.setattr("app.services.images.MAX_IMAGE_PIXELS", 1000)
    response = upload_image(admin_client)
    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "MEDIA_TOO_LARGE"
    assert "像素" in response.json()["detail"]["message"]


def test_thumbnail_widths_share_a_fixed_ladder(admin_client, tmp_path):
    media = upload_image(
        admin_client, "wide.jpg", image_bytes((900, 600)), "image/jpeg"
    ).json()
    stored_name = next((tmp_path / "media").iterdir()).stem

    widths = {}
    for width in (*range(590, 601), 800, 1000, 1001, 1600, 2400):
        response = admin_client.get(f"{media['url']}?w={width}")
        assert response.headers["content-type"] == "image/webp"
        with Image.open(BytesIO(response.content)) as image:
            widths[width] = image.width
    assert widths[590] == widths[600] == 600
    assert widths[800] == 800
    # 不放大：超过原图宽度的请求共用同一个文件。
    assert widths[1000] == widths[1001] == widths[2400] == 900
    assert cached_files(tmp_path) == [
        f"{stored_name}-1000.webp",
        f"{stored_name}-600.webp",
        f"{stored_name}-800.webp",
    ]

    assert delete_response(admin_client, media).status_code == 204
    assert cached_files(tmp_path) == []
    assert not list((tmp_path / "media").iterdir())


def test_ladder_contains_every_width_used_by_the_frontend():
    assert {320, 400, 512, 600, 800, 1000, 1600} <= set(media_service.THUMBNAIL_WIDTHS)


def test_thumbnail_of_reused_id_does_not_come_from_old_cache(admin_client, tmp_path):
    media = upload_image(admin_client).json()
    old_cache = tmp_path / "cache" / "media"
    old_cache.mkdir(parents=True)
    (old_cache / f"{media['id']}-320.webp").write_bytes(b"old picture")
    response = admin_client.get(f"{media['url']}?w=320")
    assert response.content.startswith(b"RIFF")


def test_animated_image_is_served_unchanged(admin_client, tmp_path):
    frames = [Image.new("RGB", (40, 40), color) for color in ("red", "blue")]
    buffer = BytesIO()
    frames[0].save(buffer, "WEBP", save_all=True, append_images=frames[1:], duration=100)
    media = upload_image(
        admin_client, "move.webp", buffer.getvalue(), "image/webp"
    ).json()
    response = admin_client.get(f"{media['url']}?w=320")
    assert response.content == buffer.getvalue()
    assert cached_files(tmp_path) == []


def test_broken_old_file_falls_back_to_original(admin_client, tmp_path):
    media = upload_image(admin_client).json()
    next((tmp_path / "media").iterdir()).write_bytes(b"\x89PNG broken")
    response = admin_client.get(f"{media['url']}?w=320")
    assert response.status_code == 200
    assert response.content == b"\x89PNG broken"
    assert response.headers["cache-control"] == "private, max-age=300"


def test_thumbnail_generation_releases_connection_and_is_bounded(
    admin_client, monkeypatch
):
    media = upload_image(admin_client).json()
    engine = admin_client.app.state.engine
    render = media_service.render_thumbnail
    state = {"running": 0, "peak": 0, "connections": []}
    lock = threading.Lock()
    pause = threading.Event()

    def slow_render(path, width):
        with lock:
            state["running"] += 1
            state["peak"] = max(state["peak"], state["running"])
            state["connections"].append(engine.pool.checkedout())
        pause.wait(0.2)
        try:
            return render(path, width)
        finally:
            with lock:
                state["running"] -= 1

    monkeypatch.setattr(media_service, "render_thumbnail", slow_render)
    # 让每个宽度都需要单独生成。
    monkeypatch.setattr(media_service, "displayed_width", lambda path: 2400)
    with ThreadPoolExecutor(6) as pool:
        responses = list(
            pool.map(
                lambda width: admin_client.get(f"{media['url']}?w={width}"),
                (160, 320, 400, 512, 600, 800),
            )
        )
    assert {response.status_code for response in responses} == {200}
    assert len(state["connections"]) == 6
    assert state["peak"] <= 2
    assert state["connections"][-1] == 0


def test_busy_renderer_falls_back_to_original(admin_client, monkeypatch):
    media = upload_image(admin_client).json()
    monkeypatch.setattr(media_service, "_render_slots", threading.BoundedSemaphore(1))
    monkeypatch.setattr(media_service, "_RENDER_WAIT_SECONDS", 0.01)
    with media_service._render_slots:
        response = admin_client.get(f"{media['url']}?w=320")
    assert response.content == PNG_BYTES
    assert response.headers["cache-control"] == "private, max-age=300"


def test_delete_protection_covers_every_reference(admin_client, db_engine):
    uploads = [upload_image(admin_client).json() for _ in range(12)]
    now = datetime.now(UTC)
    with Session(db_engine) as session:
        session.execute(
            update(Site).values(
                avatar_url=uploads[1]["url"],
                about_markdown=f"![]({uploads[2]['url']})",
                footer_links=[{"label": "图", "url": uploads[3]["url"]}],
            )
        )
        session.add_all(
            [
                Post(title="带参数封面", slug="a", cover_url=f"{uploads[4]['url']}?w=800"),
                Post(title="正文配图", slug="b", content_md=f"![图]({uploads[5]['url']})"),
                Project(
                    title="项目配图",
                    slug="c",
                    description_md=f'<img src="https://example.com{uploads[6]["url"]}">',
                ),
                # 12 号图片被引用，不应影响 1 号。
                Post(title="两位数编号", slug="d", content_md=uploads[11]["url"]),
                Moment(
                    content="动态",
                    published_at=now,
                    images=[MomentImage(media_id=uploads[7]["id"], sort_order=0)],
                ),
            ]
        )
        session.commit()
    assert uploads[11]["id"] == 12 and uploads[0]["id"] == 1

    expected = {
        1: "站点头像",
        2: "关于页面",
        3: "站点链接",
        4: "文章《带参数封面》",
        5: "文章《正文配图》",
        6: "项目《项目配图》",
        7: "动态 #",
        11: "文章《两位数编号》",
    }
    for index, place in expected.items():
        response = delete_response(admin_client, uploads[index])
        assert response.status_code == 409, place
        assert response.json()["detail"]["code"] == "MEDIA_IN_USE"
        assert place in response.json()["detail"]["message"]
    assert delete_response(admin_client, uploads[0]).status_code == 204


def test_reference_added_during_delete_returns_in_use(admin_client, monkeypatch):
    media = upload_image(admin_client).json()
    assert put_wall(admin_client, [media["id"]]).status_code == 200
    find = media_service.find_media_usages
    calls = []

    def find_too_early(session, media_id):
        # 第一次检查时引用还没有出现。
        calls.append(media_id)
        return find(session, media_id) if len(calls) > 1 else []

    monkeypatch.setattr(media_service, "find_media_usages", find_too_early)
    response = delete_response(admin_client, media)
    assert response.status_code == 409
    assert "照片墙" in response.json()["detail"]["message"]
    assert admin_client.get(media["url"]).status_code == 200


def test_photo_wall_rejects_stale_order(admin_client):
    first, second = (upload_image(admin_client).json()["id"] for _ in range(2))
    assert put_wall(admin_client, [first], expected_media_ids=[]).status_code == 200

    response = put_wall(admin_client, [second], expected_media_ids=[])
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "PHOTO_WALL_STALE"
    items = admin_client.get("/api/photo-wall").json()["items"]
    assert [item["media_id"] for item in items] == [first]

    response = put_wall(admin_client, [second, first], expected_media_ids=[first])
    assert response.status_code == 200
    # 不传 expected_media_ids 时与原来一样直接覆盖。
    assert put_wall(admin_client, []).status_code == 200


def test_photo_wall_reports_conflict_when_image_disappears(admin_client, db_engine):
    media = upload_image(admin_client).json()

    @event.listens_for(admin_client.app.state.engine, "before_cursor_execute")
    def delete_image_first(_connection, _cursor, statement, *_args):
        # 检查通过之后、写入之前，图片在另一个窗口被删除。
        if statement.startswith("DELETE FROM photo_wall_items"):
            with db_engine.begin() as other:
                other.execute(delete(Media))

    response = put_wall(admin_client, [media["id"]])
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "PHOTO_WALL_CONFLICT"


def test_concurrent_photo_wall_saves_all_succeed(admin_client):
    ids = [upload_image(admin_client).json()["id"] for _ in range(3)]
    with ThreadPoolExecutor(4) as pool:
        statuses = list(
            pool.map(lambda _: put_wall(admin_client, ids).status_code, range(12))
        )
    assert statuses == [200] * 12


def test_concurrent_slides_get_distinct_positions(admin_client):
    ids = [upload_image(admin_client).json()["id"] for _ in range(6)]
    with ThreadPoolExecutor(4) as pool:
        responses = list(
            pool.map(
                lambda media_id: admin_client.post(
                    "/api/admin/home-slides",
                    json={"media_id": media_id},
                    headers=CSRF_HEADERS,
                ),
                ids,
            )
        )
    assert sorted(response.json()["sort_order"] for response in responses) == list(range(6))


def test_out_of_range_ids_are_rejected_before_the_database(admin_client):
    huge = 2**31
    assert admin_client.get(f"/api/media/{huge}").status_code == 422
    assert put_wall(admin_client, [huge]).status_code == 422
    for path in (f"/api/admin/media/{huge}", f"/api/admin/home-slides/{huge}"):
        assert admin_client.delete(path, headers=CSRF_HEADERS).status_code == 422


def test_anonymous_visitors_only_get_images_of_public_content(admin_client, db_engine):
    client = admin_client
    names = (
        "slide avatar about post post_body draft project project_draft moment wall unused"
    ).split()
    media = {name: upload_image(client, f"{name}.png").json() for name in names}
    now = datetime.now(UTC)
    with Session(db_engine) as session:
        session.execute(
            update(Site).values(
                avatar_url=media["avatar"]["url"],
                about_markdown=f"![]({media['about']['url']})",
            )
        )
        session.add_all(
            [
                Post(
                    title="公开",
                    slug="open",
                    status="published",
                    published_at=now,
                    cover_url=media["post"]["url"],
                    content_md=f"![]({media['post_body']['url']})",
                ),
                Post(title="草稿", slug="draft", cover_url=media["draft"]["url"]),
                Project(
                    title="公开",
                    slug="open",
                    status="published",
                    published_at=now,
                    cover_url=media["project"]["url"],
                ),
                Project(
                    title="草稿", slug="draft", cover_url=media["project_draft"]["url"]
                ),
                Moment(
                    content="动态",
                    published_at=now,
                    images=[MomentImage(media_id=media["moment"]["id"], sort_order=0)],
                ),
            ]
        )
        session.commit()
    assert put_wall(client, [media["wall"]["id"]]).status_code == 200
    response = client.post(
        "/api/admin/home-slides",
        json={"media_id": media["slide"]["id"]},
        headers=CSRF_HEADERS,
    )
    assert response.status_code == 201

    def visible(*sections):
        with Session(db_engine) as session:
            session.execute(update(Site).values(public_sections=list(sections)))
            session.commit()
        result = set()
        for name, item in media.items():
            response = client.get(item["url"])
            if response.status_code == 200:
                assert response.headers["cache-control"] == "private, max-age=3600"
                result.add(name)
            else:
                expected = (404, "MEDIA_NOT_FOUND") if sections else (401, "AUTH_REQUIRED")
                assert (response.status_code, response.json()["detail"]["code"]) == expected
        return result

    assert client.get(media["unused"]["url"]).headers["cache-control"] == (
        "private, max-age=2592000"
    )
    assert client.post("/api/auth/logout", headers=CSRF_HEADERS).status_code == 204

    assert visible() == set()
    assert client.get("/api/home-slides").status_code == 401
    shared = {"slide", "avatar"}
    assert visible("about") == shared | {"about"}
    assert visible("projects") == shared | {"project"}
    assert visible("posts") == shared | {"post", "post_body"}
    # 不存在的编号与不公开的图片返回完全相同的内容。
    hidden, missing = client.get(media["draft"]["url"]), client.get("/api/media/9999")
    assert hidden.status_code == missing.status_code == 404
    assert hidden.json() == missing.json()

    slides = client.get("/api/home-slides").json()["items"]
    assert [slide["original_name"] for slide in slides] == [""]
    assert client.get("/api/photo-wall").status_code == 401

    login(client, "reader@example.com")
    slides = client.get("/api/home-slides").json()["items"]
    assert [slide["original_name"] for slide in slides] == ["slide.png"]
    assert client.get(media["draft"]["url"]).status_code == 200


def test_old_media_record_without_file_returns_not_found(admin_client, db_engine):
    with Session(db_engine) as session:
        session.add_all(
            Media(stored_name=name, original_name="x", content_type="image/png", size=1)
            for name in ("missing.png", "../outside.png")
        )
        session.commit()
    for media_id in (1, 2):
        assert admin_client.get(f"/api/media/{media_id}").status_code == 404
