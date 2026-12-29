"""验证管理命令：账号启停、清理、配置检查和内容导出。"""

import json
import os
from datetime import UTC, datetime, timedelta
from io import BytesIO
from zipfile import ZipFile

import pytest
from conftest import PASSWORD, default_users
from PIL import Image
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.cli import main
from app.models import (
    AuthRateLimit,
    AuthSession,
    EmailCode,
    GuestbookMessage,
    Media,
    Moment,
    MomentImage,
    PhotoWallItem,
    Post,
    Project,
    Site,
    Tag,
    User,
)

needs_database = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)
CSRF_HEADERS = {"X-Requested-With": "XMLHttpRequest"}


@pytest.fixture
def database(db_engine, monkeypatch, tmp_path):
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    with Session(db_engine) as session:
        session.add_all(default_users())
        session.commit()
    return db_engine


# ---- 账号 ----


@needs_database
def test_disable_user_revokes_sessions_until_enabled_again(api_client, capsys):
    client = api_client()

    def login():
        return client.post(
            "/api/auth/login/password",
            json={"email": "reader@example.com", "password": PASSWORD},
            headers=CSRF_HEADERS,
        ).status_code

    assert login() == 200
    assert main(["disable-user", "--email", " Reader@Example.com "]) == 0
    assert "已停用 reader@example.com" in capsys.readouterr().out
    assert client.get("/api/auth/me").status_code == 401
    assert login() == 401
    assert main(["disable-user", "--email", "reader@example.com"]) == 0

    assert main(["enable-user", "--email", "reader@example.com"]) == 0
    # 重新启用不会恢复之前的登录。
    assert client.get("/api/auth/me").status_code == 401
    assert login() == 200


@needs_database
def test_last_active_admin_cannot_be_disabled(database, capsys):
    assert main(["disable-user", "--email", "admin@example.com"]) == 1
    assert "最后一个可用的管理员" in capsys.readouterr().out
    assert main(["promote-admin", "--email", "reader@example.com"]) == 0
    assert main(["disable-user", "--email", "admin@example.com"]) == 0
    assert main(["disable-user", "--email", "reader@example.com"]) == 1
    with Session(database) as session:
        active = session.scalars(select(User.email).where(User.is_active)).all()
    assert active == ["reader@example.com"]


@needs_database
def test_unknown_or_invalid_accounts_are_reported(database, capsys):
    assert main(["disable-user", "--email", "nobody@example.com"]) == 1
    assert main(["disable-user", "--email", "not-an-email"]) == 2
    output = capsys.readouterr().out
    assert "找不到账号" in output
    assert "邮箱格式不正确" in output


@needs_database
def test_create_admin_uses_a_neutral_name(database):
    arguments = ["create-admin", "--email", "123456@qq.com", "--password", PASSWORD]
    assert main(arguments) == 0
    assert main(arguments) == 1
    with Session(database) as session:
        admin = session.scalar(select(User).where(User.email == "123456@qq.com"))
        assert (admin.display_name, admin.role) == ("管理员", "admin")


# ---- 清理 ----


@needs_database
def test_cleanup_removes_only_expired_rows(database, monkeypatch, capsys):
    monkeypatch.setattr("app.services.maintenance._BATCH_SIZE", 2)
    now = datetime.now(UTC)

    def auth_session(name, **values):
        return AuthSession(
            user_id=user_id, token_hash=name, **{"expires_at": now + timedelta(days=5), **values}
        )

    with Session(database) as session:
        user_id = session.scalar(select(User.id).where(User.email == "reader@example.com"))
        session.add_all(
            [
                auth_session("active"),
                auth_session("just-expired", expires_at=now - timedelta(days=1)),
                auth_session("just-revoked", revoked_at=now - timedelta(days=1)),
                auth_session("old-revoked", revoked_at=now - timedelta(days=8)),
                *(
                    auth_session(f"old-{index}", expires_at=now - timedelta(days=8))
                    for index in range(4)
                ),
                *(
                    EmailCode(
                        email="old@example.com",
                        purpose="login",
                        code_hash=name,
                        expires_at=created_at + timedelta(minutes=10),
                        created_at=created_at,
                    )
                    for name, created_at in (("new", now), ("old", now - timedelta(days=2)))
                ),
                # 每天的计数窗口还没有结束，不能提前删除。
                AuthRateLimit(
                    key_hash="recent", window_started_at=now - timedelta(hours=23), count=9
                ),
                AuthRateLimit(key_hash="old", window_started_at=now - timedelta(days=3), count=9),
            ]
        )
        session.commit()

    assert main(["cleanup"]) == 0
    assert "登录会话 5 条，验证码 1 条，限流记录 1 条" in capsys.readouterr().out
    with Session(database) as session:
        assert set(session.scalars(select(AuthSession.token_hash))) == {
            "active",
            "just-expired",
            "just-revoked",
        }
        assert session.scalars(select(EmailCode.code_hash)).all() == ["new"]
        assert session.scalars(select(AuthRateLimit.key_hash)).all() == ["recent"]
    assert main(["cleanup"]) == 0


# ---- 配置检查 ----


def test_check_config_reports_problems_without_values(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "new" / "uploads"))
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql+psycopg://wapl:s3cret-value@db.internal/wapl_test"
    )
    assert main(["check-config"]) == 0
    output = capsys.readouterr().out
    assert "配置检查通过" in output
    assert not (tmp_path / "new").exists()

    monkeypatch.setenv("DATABASE_URL", "mysql://wapl:s3cret-value@db.internal/")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SMTP_FROM_EMAIL", "not-an-address")
    assert main(["check-config"]) == 1
    output += capsys.readouterr().out
    assert "错误：DATABASE_URL 需要以 postgresql+psycopg:// 开头" in output
    assert "错误：SMTP_FROM_EMAIL" in output
    assert "提醒：SESSION_COOKIE_SECURE" in output

    monkeypatch.setenv("SMTP_PORT", "s3cret-value")
    monkeypatch.delenv("DATABASE_URL")
    assert main(["check-config"]) == 1
    output += capsys.readouterr().out
    assert "SMTP_PORT：格式或范围不正确" in output
    assert "DATABASE_URL：没有填写" in output
    for value in ("s3cret-value", "db.internal", "not-an-address"):
        assert value not in output


@pytest.mark.parametrize(
    "url", ["s3cret-value", "postgresql://user:s3cret-value@127.0.0.1:1/unused_test"]
)
def test_commands_report_an_invalid_database_url(monkeypatch, capsys, url):
    monkeypatch.setenv("DATABASE_URL", url)
    assert main(["cleanup"]) == 1
    output = capsys.readouterr().out
    assert "DATABASE_URL" in output
    assert "s3cret-value" not in output


# ---- 图片清理 ----


@needs_database
def test_clean_media_only_writes_with_apply(database, tmp_path, capsys):
    folder = tmp_path / "uploads" / "media"
    folder.mkdir(parents=True)
    exif = Image.Exif()
    exif[0x0110] = "PhoneX"
    photo = BytesIO()
    Image.new("RGB", (40, 30), "navy").save(photo, "JPEG", exif=exif)
    (folder / "photo.jpg").write_bytes(photo.getvalue())
    with Session(database) as session:
        session.add(
            Media(
                stored_name="photo.jpg",
                original_name="photo.jpg",
                content_type="image/jpeg",
                size=len(photo.getvalue()),
            )
        )
        session.commit()

    assert main(["clean-media"]) == 0
    assert "--apply" in capsys.readouterr().out
    assert (folder / "photo.jpg").read_bytes() == photo.getvalue()

    assert main(["clean-media", "--apply"]) == 0
    with Session(database) as session:
        stored_name = session.scalars(select(Media.stored_name)).one()
    assert b"PhoneX" not in (folder / stored_name).read_bytes()


# ---- 内容导出 ----


@pytest.fixture
def library(database, tmp_path):
    """一篇已发布文章、两篇草稿、一个项目、一条动态、一条留言和三张图片。"""
    folder = tmp_path / "uploads" / "media"
    folder.mkdir(parents=True)
    (folder / "aaa.jpg").write_bytes(b"image one")
    (folder / "bbb.png").write_bytes(b"image two")
    published_at = datetime(2026, 5, 1, 8, 30, tzinfo=UTC)
    with Session(database) as session:
        media = [
            Media(
                stored_name=stored,
                original_name=original,
                content_type="image/jpeg",
                size=9,
            )
            for stored, original in (
                ("aaa.jpg", "海边 (1).JPG"),
                ("bbb.png", "../CON"),
                ("gone.webp", "missing.webp"),
            )
        ]
        session.add_all(media)
        session.flush()
        first, second, gone = (item.id for item in media)
        long_slug = "很长的地址" * 40
        session.add_all(
            [
                Post(
                    title='标题: "引号" ',
                    slug="你好-world",
                    summary="摘要",
                    content_md=(
                        f"![图](/api/media/{first}?w=800) ![图](/api/media/{second})\n"
                        f"http://127.0.0.1:5173/api/media/{first} "
                        f"https://other.example/api/media/{first}\n"
                        "![](/api/media/99999)"
                    ),
                    cover_url=f"/api/media/{second}?w=1600",
                    status="published",
                    published_at=published_at,
                    tags=[Tag(name="随笔"), Tag(name="Python")],
                ),
                Post(title="草稿一", slug=long_slug, content_md="甲"),
                Post(title="草稿二", slug=long_slug[:-1], content_md="乙"),
                Project(
                    title="项目",
                    slug="con",
                    description_md="说明",
                    status="published",
                    repo_url="https://github.com/wapl/blog",
                    tech_stack=["Vue"],
                ),
                Moment(
                    content="动态",
                    published_at=published_at,
                    images=[MomentImage(media_id=gone, sort_order=0)],
                ),
                PhotoWallItem(media_id=first, sort_order=0),
                GuestbookMessage(
                    user_id=session.scalar(
                        select(User.id).where(User.email == "reader@example.com")
                    ),
                    content="你好",
                ),
            ]
        )
        session.get(Site, 1).about_markdown = f"![我](/api/media/{first})"
        session.commit()
    return database, first, second, gone


@needs_database
def test_export_contains_readable_content(library, tmp_path, capsys):
    engine, first, second, gone = library
    target = tmp_path / "export.zip"
    # 有一张图片缺失：照常导出，但用退出码提醒。
    assert main(["export-content", "--output", str(target)]) == 1
    assert "缺少 1 个图片文件" in capsys.readouterr().out
    assert [path.name for path in tmp_path.iterdir() if path.suffix == ".tmp"] == []

    with ZipFile(target) as archive:
        assert archive.testzip() is None
        files = {name: archive.read(name) for name in archive.namelist()}
    photo = f"media/{first}-海边_1.jpg"
    other = f"media/{second}-_CON.png"
    assert files[photo] == b"image one"
    assert files[other] == b"image two"
    assert "projects/_con.md" in files

    post = files["posts/你好-world.md"].decode()
    front_matter, body = post.split("---\n\n", 1)
    values = {
        key: json.loads(value)
        for key, value in (line.split(": ", 1) for line in front_matter.splitlines()[1:])
    }
    assert values["title"] == '标题: "引号" '
    assert " " not in post
    assert values["tags"] == ["Python", "随笔"]
    assert values["draft"] is False
    assert values["published_at"] == "2026-05-01T08:30:00+00:00"
    assert values["cover"] == f"../{other}"
    assert body == (
        f"![图](../{photo}) ![图](../{other})\n"
        f"../{photo} https://other.example/api/media/{first}\n"
        "![](/api/media/99999)\n"
    )

    manifest = json.loads(files["manifest.json"])
    assert manifest["counts"] == {"posts": 3, "projects": 1, "moments": 1, "media": 2}
    assert manifest["missing_media"] == [f"media/{gone}-missing.webp"]
    assert manifest["unresolved_links"] == ["posts/你好-world.md: /api/media/99999"]
    # 截断后重名的草稿不会互相覆盖。
    drafts = manifest["drafts"]["posts"]
    assert len(set(drafts)) == 2
    assert all(b"draft: true" in files[name] for name in drafts)
    assert all(len(name.encode()) < 200 for name in files)

    site = json.loads(files["site.json"])
    assert site["about_markdown"] == f"![我]({photo})"
    assert site["photo_wall"] == [photo]
    moments = json.loads(files["moments.json"])
    assert moments[0]["images"] == [f"media/{gone}-missing.webp"]

    # 默认不包含留言，也不包含任何账号信息。
    assert "guestbook.json" not in files
    everything = b"\n".join(files.values())
    assert b"@example.com" not in everything
    assert b"$argon2" not in everything
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Post)) == 3


@needs_database
def test_export_can_include_guestbook_without_emails(library, tmp_path):
    target = tmp_path / "export.zip"
    main(["export-content", "--output", str(target), "--include-guestbook"])
    with ZipFile(target) as archive:
        guestbook = archive.read("guestbook.json").decode()
    assert json.loads(guestbook)[0]["author_name"] == "Reader"
    assert "@example.com" not in guestbook


@needs_database
def test_export_does_not_overwrite_or_leave_partial_files(
    library, tmp_path, monkeypatch, capsys
):
    target = tmp_path / "export.zip"
    target.write_bytes(b"keep me")
    assert main(["export-content", "--output", str(target)]) == 2
    assert "--force" in capsys.readouterr().out
    assert target.read_bytes() == b"keep me"
    assert main(["export-content", "--output", str(tmp_path / "export.tar")]) == 2
    assert main(["export-content", "--output", str(tmp_path / "none" / "a.zip")]) == 2

    before = set(tmp_path.iterdir())
    with monkeypatch.context() as patch:
        patch.setattr(
            "app.services.content_export._Exporter._write_moments",
            lambda self: (_ for _ in ()).throw(OSError("disk full")),
        )
        assert main(["export-content", "--output", str(target), "--force"]) == 1
    assert target.read_bytes() == b"keep me"
    assert set(tmp_path.iterdir()) == before

    main(["export-content", "--output", str(target), "--force"])
    with ZipFile(target) as archive:
        assert "manifest.json" in archive.namelist()
