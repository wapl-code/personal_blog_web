import logging
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageOps
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import HomeSlide, Media, MomentImage, PhotoWallItem, Post, Project
from app.schemas.media import MediaSummary

logger = logging.getLogger(__name__)


class MediaTypeInvalid(Exception):
    pass


class MediaTooLarge(Exception):
    pass


class MediaNotFound(Exception):
    pass


class MediaInUse(Exception):
    pass


_IMAGE_TYPES = (
    (b"\xff\xd8\xff", "image/jpeg", ".jpg"),
    (b"\x89PNG\r\n\x1a\n", "image/png", ".png"),
    (b"GIF87a", "image/gif", ".gif"),
    (b"GIF89a", "image/gif", ".gif"),
)


def detect_image_type(data: bytes) -> tuple[str, str] | None:
    for signature, content_type, extension in _IMAGE_TYPES:
        if data.startswith(signature):
            return content_type, extension
    if (
        len(data) >= 12
        and data[0:4] == b"RIFF"
        and data[8:12] == b"WEBP"
    ):
        return "image/webp", ".webp"
    return None


def _media_root(settings: Settings) -> Path:
    root = Path(settings.upload_dir) / "media"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _clean_original_name(name: str | None) -> str:
    if not name:
        return "image"
    name = name.replace("\\", "/").split("/")[-1]
    name = "".join(character for character in name if character >= " ")
    return (name.strip() or "image")[:255]


def media_file_path(settings: Settings, media: Media) -> Path:
    root = _media_root(settings).resolve()
    path = (root / media.stored_name).resolve()
    if root != path and root not in path.parents:
        raise MediaNotFound()
    return path


def media_thumbnail_path(settings: Settings, media: Media, width: int) -> Path | None:
    source = media_file_path(settings, media)
    cache_dir = Path(settings.upload_dir) / "cache" / "media"
    cache_dir.mkdir(parents=True, exist_ok=True)
    target = cache_dir / f"{media.id}-{width}.webp"
    if target.is_file():
        return target

    try:
        with Image.open(source) as image:
            if getattr(image, "is_animated", False):
                return None
            image = ImageOps.exif_transpose(image)
            if image.width > width:
                height = max(1, round(image.height * width / image.width))
                image = image.resize((width, height), Image.Resampling.LANCZOS)
            if image.mode not in ("RGB", "RGBA"):
                has_alpha = "A" in image.getbands() or "transparency" in image.info
                image = image.convert("RGBA" if has_alpha else "RGB")
            temp = cache_dir / f".{media.id}-{width}.{uuid4().hex}.tmp"
            try:
                image.save(temp, "WEBP", quality=82, method=4)
                temp.replace(target)
            finally:
                temp.unlink(missing_ok=True)
        return target
    except (OSError, ValueError):
        logger.warning("生成媒体缩略图失败：media=%s width=%s", media.id, width)
        return None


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
    if len(data) > settings.max_upload_bytes:
        raise MediaTooLarge()
    detected = detect_image_type(data)
    if detected is None:
        raise MediaTypeInvalid()
    content_type, extension = detected
    stored_name = f"{uuid4().hex}{extension}"
    path = _media_root(settings) / stored_name
    path.write_bytes(data)
    media = Media(
        stored_name=stored_name,
        original_name=_clean_original_name(original_name),
        content_type=content_type,
        size=len(data),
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
    if (
        session.scalar(
            select(HomeSlide.id).where(HomeSlide.media_id == media_id)
        )
        is not None
    ):
        raise MediaInUse()
    media_url = f"/api/media/{media_id}"
    if session.scalar(
        select(Post.id).where(
            or_(
                Post.cover_url == media_url,
                Post.content_md.contains(media_url),
            )
        )
    ) is not None:
        raise MediaInUse()
    if session.scalar(
        select(Project.id).where(
            or_(
                Project.cover_url == media_url,
                Project.description_md.contains(media_url),
            )
        )
    ) is not None:
        raise MediaInUse()
    if session.scalar(
        select(PhotoWallItem.id).where(PhotoWallItem.media_id == media_id)
    ) is not None:
        raise MediaInUse()
    if session.scalar(
        select(MomentImage.id).where(MomentImage.media_id == media_id)
    ) is not None:
        raise MediaInUse()
    path = media_file_path(settings, media)
    session.delete(media)
    session.commit()
    try:
        path.unlink(missing_ok=True)
    except OSError:
        logger.warning("删除媒体文件失败：%s", path)
    cache_dir = Path(settings.upload_dir) / "cache" / "media"
    for variant in cache_dir.glob(f"{media.id}-*.webp"):
        try:
            variant.unlink(missing_ok=True)
        except OSError:
            logger.warning("删除媒体缩略图失败：%s", variant)


def to_media_summary(media: Media) -> MediaSummary:
    return MediaSummary(
        id=media.id,
        original_name=media.original_name,
        content_type=media.content_type,
        size=media.size,
        created_at=media.created_at,
        url=f"/api/media/{media.id}",
    )
