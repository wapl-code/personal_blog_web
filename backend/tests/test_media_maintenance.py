"""旧图片清理：默认只检查、可以重复执行、失败时不丢文件。"""

import os
import time
from io import BytesIO

import pytest
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Media, User
from app.services import media_maintenance
from app.services.media_maintenance import clean_media

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL"
)


def photo(size=(120, 80), image_format="JPEG", orientation=6, **options):
    exif = Image.Exif()
    exif[0x0110] = "SECRET-PHONE"
    exif[0x0112] = orientation
    exif.get_ifd(0x8825)[1] = "N"
    buffer = BytesIO()
    Image.linear_gradient("L").resize(size).convert("RGB").save(
        buffer, image_format, exif=exif, **options
    )
    return buffer.getvalue()


def plain_png():
    buffer = BytesIO()
    Image.new("RGB", (20, 20), "red").save(buffer, "PNG")
    return buffer.getvalue()


def animated_gif():
    frames = [Image.new("RGB", (20, 20), color) for color in ("red", "blue")]
    buffer = BytesIO()
    frames[0].save(buffer, "GIF", save_all=True, append_images=frames[1:])
    return buffer.getvalue()


@pytest.fixture
def library(db_engine, tmp_path):
    """按旧版本的方式准备数据：文件原样保存，没有经过处理。"""
    for name in ("media", "avatars", "cache/media"):
        (tmp_path / name).mkdir(parents=True)
    with Session(db_engine, expire_on_commit=False) as session:

        def add_media(name, data, content_type="image/jpeg"):
            if data is not None:
                (tmp_path / "media" / name).write_bytes(data)
            media = Media(
                stored_name=name,
                original_name=name,
                content_type=content_type,
                size=len(data or b""),
            )
            session.add(media)
            session.commit()
            return media.id

        def add_avatar(name, data):
            (tmp_path / "avatars" / name).write_bytes(data)
            user = User(
                email=f"{name}@example.com",
                password_hash="x",
                display_name="用户",
                avatar_stored_name=name,
            )
            session.add(user)
            session.commit()
            return user.id

        yield session, Settings(upload_dir=tmp_path), add_media, add_avatar


def snapshot(root):
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file()
    }


def test_dry_run_reports_without_changing_anything(library, tmp_path):
    session, settings, add_media, add_avatar = library
    media_id = add_media("old.jpg", photo())
    user_id = add_avatar("1-old.jpg", photo((900, 900)))
    (tmp_path / "cache/media" / f"{media_id}-320.webp").write_bytes(b"old")
    before = snapshot(tmp_path)

    report = clean_media(session, settings, apply=False)
    assert not report.applied
    assert (report.checked, report.cleaned, report.failed) == (2, 2, 0)
    assert report.cache_files == 1
    text = "\n".join(report.messages)
    assert f"图片 #{media_id}：需要清理" in text
    assert f"用户 #{user_id} 的头像：需要清理" in text
    assert snapshot(tmp_path) == before
    assert session.scalar(select(Media.stored_name)) == "old.jpg"


def test_apply_cleans_media_and_avatars_and_is_repeatable(library, tmp_path):
    session, settings, add_media, add_avatar = library
    media_id = add_media("old.jpg", photo())
    gif = add_media("move.gif", animated_gif(), "image/gif")
    png = add_media("plain.png", plain_png(), "image/png")
    user_id = add_avatar("1-old.jpg", photo((900, 700)))
    cache = tmp_path / "cache/media"
    for name in ("old-320.webp", "plain-320.webp", "plain-777.webp", f"{png}-320.webp"):
        (cache / name).write_bytes(b"cached")
    stale_temp, active_temp = cache / ".a.tmp", cache / ".b.tmp"
    for path in (stale_temp, active_temp):
        path.write_bytes(b"")
    os.utime(stale_temp, (time.time() - 7200,) * 2)

    report = clean_media(session, settings, apply=True)
    assert report.applied
    assert (report.checked, report.cleaned, report.unchanged) == (4, 2, 2)
    assert (report.failed, report.orphan_files) == (0, 0)

    session.expire_all()
    media = session.get(Media, media_id)
    assert media.stored_name != "old.jpg" and media.stored_name.endswith(".jpg")
    data = (tmp_path / "media" / media.stored_name).read_bytes()
    assert media.size == len(data)
    assert b"SECRET" not in data
    with Image.open(BytesIO(data)) as image:
        assert image.size == (80, 120)
    assert not (tmp_path / "media/old.jpg").exists()
    assert session.get(Media, gif).stored_name == "move.gif"
    assert session.get(Media, png).stored_name == "plain.png"

    avatar = session.get(User, user_id).avatar_stored_name
    assert avatar.startswith(f"{user_id}-") and avatar.endswith(".webp")
    with Image.open(tmp_path / "avatars" / avatar) as image:
        assert image.size == (512, 512)
    assert not (tmp_path / "avatars/1-old.jpg").exists()

    assert sorted(path.name for path in cache.iterdir()) == [".b.tmp", "plain-320.webp"]

    before = snapshot(tmp_path)
    again = clean_media(session, settings, apply=True)
    assert (again.checked, again.cleaned, again.unchanged) == (4, 0, 4)
    assert again.messages == []
    assert snapshot(tmp_path) == before


def test_animated_avatar_keeps_its_frames_and_loses_metadata(library, tmp_path):
    session, settings, _add_media, add_avatar = library
    frames = [Image.new("RGB", (20, 20), color) for color in ("red", "blue")]
    exif = Image.Exif()
    exif[0x0110] = "SECRET-PHONE"
    buffer = BytesIO()
    frames[0].save(buffer, "WEBP", save_all=True, append_images=frames[1:], exif=exif)
    user_id = add_avatar("1-move.webp", buffer.getvalue())
    add_avatar("2-move.gif", animated_gif())

    report = clean_media(session, settings, apply=True)
    assert (report.checked, report.cleaned, report.unchanged) == (2, 1, 1)
    session.expire_all()
    path = tmp_path / "avatars" / session.get(User, user_id).avatar_stored_name
    assert b"SECRET" not in path.read_bytes()
    with Image.open(path) as image:
        assert image.n_frames == 2
    assert clean_media(session, settings, apply=True).cleaned == 0


def test_unreadable_files_are_reported_and_kept(library, tmp_path):
    session, settings, add_media, add_avatar = library
    broken = add_media("broken.jpg", b"\xff\xd8\xffhello")
    missing = add_media("missing.jpg", None)
    outside = add_media("../../outside.jpg", None)
    user_id = add_avatar("1-junk.gif", b"GIF89a<html>")
    good = add_media("good.jpg", photo())

    report = clean_media(session, settings, apply=True)
    assert (report.failed, report.cleaned) == (4, 1)
    text = "\n".join(report.messages)
    assert f"图片 #{broken}：无法打开" in text
    assert f"图片 #{missing}：文件不存在" in text
    assert f"图片 #{outside}：文件不存在" in text
    assert f"用户 #{user_id} 的头像：无法打开" in text
    assert (tmp_path / "media/broken.jpg").read_bytes() == b"\xff\xd8\xffhello"
    session.expire_all()
    assert session.get(Media, broken).stored_name == "broken.jpg"
    assert session.get(Media, good).stored_name != "good.jpg"


def test_interrupted_run_keeps_a_usable_file(library, tmp_path, monkeypatch):
    session, settings, add_media, _add_avatar = library
    media_id = add_media("old.jpg", photo())

    def crash(path):
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(media_maintenance, "remove_file", crash)
        with pytest.raises(KeyboardInterrupt):
            clean_media(session, settings, apply=True)
    session.rollback()
    session.expire_all()
    stored_name = session.get(Media, media_id).stored_name
    assert stored_name != "old.jpg"
    assert (tmp_path / "media" / stored_name).is_file()

    # 再次执行会提示遗留的旧文件，但不会自动删除。
    report = clean_media(session, settings, apply=True)
    assert (report.cleaned, report.orphan_files) == (0, 1)
    assert "old.jpg" in report.messages[0]
    assert (tmp_path / "media/old.jpg").is_file()


def test_failed_write_keeps_the_original(library, tmp_path, monkeypatch):
    session, settings, add_media, _add_avatar = library
    media_id = add_media("old.jpg", photo())

    def full_disk(path, data):
        raise OSError("disk full")

    monkeypatch.setattr(media_maintenance, "write_new_file", full_disk)
    report = clean_media(session, settings, apply=True)
    assert (report.failed, report.cleaned) == (1, 0)
    session.expire_all()
    assert session.get(Media, media_id).stored_name == "old.jpg"
    assert [path.name for path in (tmp_path / "media").iterdir()] == ["old.jpg"]


def test_image_replaced_during_processing_is_left_alone(library, tmp_path, monkeypatch):
    session, settings, add_media, _add_avatar = library
    media_id = add_media("old.jpg", photo())
    prepare = media_maintenance.prepare_upload

    def prepare_while_changed(data):
        with Session(session.get_bind()) as other:
            other.get(Media, media_id).stored_name = "new.jpg"
            other.commit()
        (tmp_path / "media/new.jpg").write_bytes(plain_png())
        return prepare(data)

    monkeypatch.setattr(media_maintenance, "prepare_upload", prepare_while_changed)
    report = clean_media(session, settings, apply=True)
    assert (report.cleaned, report.unchanged) == (0, 1)
    session.expire_all()
    assert session.get(Media, media_id).stored_name == "new.jpg"
    assert (tmp_path / "media/new.jpg").is_file()
