import logging
import os
import threading
from glob import escape
from pathlib import Path
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Media
from app.schemas.media import MediaSummary
from app.services.images import (
    displayed_width,
    prepare_upload,
    render_thumbnail,
)
from app.services.media_refs import find_media_usages

logger = logging.getLogger(__name__)

# 只生成这些宽度，避免每个数值都留下一份缓存；前端用到的宽度都在其中。
THUMBNAIL_WIDTHS = (160, 320, 400, 512, 600, 800, 1000, 1280, 1600, 2000, 2400)

# 缩放大图耗内存也耗 CPU，同时最多处理两张；排队过久就先返回原图。
_render_slots = threading.BoundedSemaphore(2)
_RENDER_WAIT_SECONDS = 10


class MediaTooLarge(Exception):
    pass


class MediaNotFound(Exception):
    pass


class MediaInUse(Exception):
    def __init__(self, usages: list[str]) -> None:
        super().__init__()
        self.usages = usages


class ThumbnailUnavailable(Exception):
    """暂时无法生成缩略图，应改用原图，且不要让浏览器长期缓存。"""


def lock_until_commit(session: Session, name: str) -> None:
    """同名操作排队执行，事务结束时自动释放。"""
    session.execute(select(func.pg_advisory_xact_lock(func.hashtext(name))))


def media_root(settings: Settings) -> Path:
    root = Path(settings.upload_dir) / "media"
    root.mkdir(parents=True, exist_ok=True)
    return root


def thumbnail_root(settings: Settings) -> Path:
    root = Path(settings.upload_dir) / "cache" / "media"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _clean_original_name(name: str | None) -> str:
    if not name:
        return "image"
    name = name.replace("\\", "/").split("/")[-1]
    name = "".join(character for character in name if character >= " ")
    return (name.strip() or "image")[:255]


def media_file_path(settings: Settings, media: Media) -> Path:
    root = media_root(settings).resolve()
    path = (root / media.stored_name).resolve()
    if root not in path.parents:
        raise MediaNotFound()
    return path


def write_new_file(path: Path, data: bytes) -> None:
    """写入并落盘；失败时不留下半个文件。"""
    try:
        with path.open("xb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
    except Exception:
        path.unlink(missing_ok=True)
        raise


def media_thumbnail_path(settings: Settings, media: Media, width: int) -> Path | None:
    """返回不小于请求宽度的缩略图；动图返回 None，应直接使用原图。"""
    cache_dir = thumbnail_root(settings)
    step = _ladder_step(width)
    # 缓存按 stored_name 命名：编号会在恢复数据库后重复使用，文件名不会。
    target = _thumbnail_target(cache_dir, media, step)
    if target.is_file():
        return target

    source = media_file_path(settings, media)
    try:
        original_width = displayed_width(source)
        if original_width is None:
            return None
        # 超过原图宽度的请求共用同一个文件，不放大。
        step = min(step, _ladder_step(original_width))
        target = _thumbnail_target(cache_dir, media, step)
        if target.is_file():
            return target
        if not _render_slots.acquire(timeout=_RENDER_WAIT_SECONDS):
            raise ThumbnailUnavailable("排队超时")
        try:
            if not target.is_file():
                _store_thumbnail(target, render_thumbnail(source, step))
        finally:
            _render_slots.release()
    except ThumbnailUnavailable:
        raise
    except Exception as exc:
        # 旧文件可能损坏或超过现在的像素上限，仍然可以查看原图。
        raise ThumbnailUnavailable(type(exc).__name__) from exc
    return target


def _ladder_step(width: int) -> int:
    return next((step for step in THUMBNAIL_WIDTHS if step >= width), THUMBNAIL_WIDTHS[-1])


def _thumbnail_target(cache_dir: Path, media: Media, step: int) -> Path:
    return cache_dir / f"{Path(media.stored_name).stem}-{step}.webp"


def _store_thumbnail(target: Path, data: bytes) -> None:
    temp = target.with_name(f".{target.stem}.{uuid4().hex}.tmp")
    try:
        temp.write_bytes(data)
        temp.replace(target)
    except PermissionError:
        # Windows 不能替换正在读取的文件；此时另一个请求已经生成好了。
        if not target.is_file():
            raise
    finally:
        temp.unlink(missing_ok=True)


def get_media(session: Session, media_id: int) -> Media | None:
    return session.get(Media, media_id)


def list_media(
    session: Session, page: int, page_size: int
) -> tuple[list[Media], int]:
    total = session.scalar(select(func.count()).select_from(Media)) or 0
    items = session.scalars(
        select(Media)
        .order_by(Media.created_at.desc(), Media.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def create_media(
    session: Session,
    settings: Settings,
    original_name: str | None,
    data: bytes,
) -> Media:
    """图片无效时抛出 images 模块的 ImageInvalid 或 ImageTooLarge。"""
    if len(data) > settings.max_upload_bytes:
        raise MediaTooLarge()
    image = prepare_upload(data)
    stored_name = f"{uuid4().hex}{image.extension}"
    path = media_root(settings) / stored_name
    write_new_file(path, image.data)
    media = Media(
        stored_name=stored_name,
        original_name=_clean_original_name(original_name),
        content_type=image.content_type,
        size=len(image.data),
    )
    session.add(media)
    try:
        session.commit()
    except Exception:
        session.rollback()
        path.unlink(missing_ok=True)
        raise
    session.refresh(media)
    return media


def delete_media(session: Session, settings: Settings, media_id: int) -> None:
    media = get_media(session, media_id)
    if media is None:
        raise MediaNotFound()
    usages = find_media_usages(session, media_id)
    if usages:
        raise MediaInUse(usages)
    path = media_file_path(settings, media)
    stored_name = media.stored_name
    session.delete(media)
    try:
        session.commit()
    except IntegrityError as exc:
        # 检查之后图片刚好被轮播、照片墙或动态选用。
        session.rollback()
        raise MediaInUse(find_media_usages(session, media_id)) from exc
    remove_file(path)
    remove_thumbnails(settings, stored_name)
    # 早期版本按编号命名的缓存。
    remove_thumbnails(settings, str(media_id))


def remove_thumbnails(settings: Settings, stored_name: str) -> None:
    pattern = f"{escape(Path(stored_name).stem)}-*.webp"
    for variant in thumbnail_root(settings).glob(pattern):
        remove_file(variant)


def remove_file(path: Path) -> bool:
    try:
        path.unlink(missing_ok=True)
    except OSError:
        logger.warning("删除文件失败：%s", path.name)
        return False
    return True


def to_media_summary(media: Media) -> MediaSummary:
    return MediaSummary(
        id=media.id,
        original_name=media.original_name,
        content_type=media.content_type,
        size=media.size,
        created_at=media.created_at,
        url=f"/api/media/{media.id}",
    )
