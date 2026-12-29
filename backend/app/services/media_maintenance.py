"""清理旧图片：去掉拍摄信息、缩小过大的头像、删除无用的缩略图缓存。

默认只检查不改动，可以重复执行。每张图片的处理顺序是：写入新文件、提交数据库、
删除旧文件；中途中断最多留下一个没有记录的文件，不会出现记录指向缺失文件的情况。
图片编号不变，所以文章里的 /api/media/{id} 仍然有效。
"""

import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

from sqlalchemy import Update, select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Media, User
from app.services.images import (
    ImageInvalid,
    ImageTooLarge,
    PreparedImage,
    avatar_needs_cleaning,
    prepare_avatar,
    prepare_upload,
)
from app.services.media import (
    THUMBNAIL_WIDTHS,
    media_root,
    remove_file,
    remove_thumbnails,
    thumbnail_root,
    write_new_file,
)

_CACHE_NAME = re.compile(r"(?P<stem>.+)-(?P<width>\d+)\.webp")
# 服务可能正在写入临时文件，只清理明显过期的。
_TEMP_MAX_AGE_SECONDS = 3600


@dataclass
class MediaCleanReport:
    """各项计数；检查模式下 cleaned 和 cache_files 表示需要处理的数量。"""

    applied: bool
    checked: int = 0
    cleaned: int = 0
    unchanged: int = 0
    failed: int = 0
    cache_files: int = 0
    orphan_files: int = 0
    messages: list[str] = field(default_factory=list)


def clean_media(
    session: Session, settings: Settings, *, apply: bool
) -> MediaCleanReport:
    report = MediaCleanReport(applied=apply)

    images = session.execute(select(Media.id, Media.stored_name).order_by(Media.id)).all()
    avatars = session.execute(
        select(User.id, User.avatar_stored_name)
        .where(User.avatar_stored_name.is_not(None))
        .order_by(User.id)
    ).all()
    # 处理图片期间不占用事务。
    session.commit()

    for media_id, stored_name in images:
        _clean_library_image(session, settings, report, media_id, stored_name)
    for user_id, stored_name in avatars:
        _clean_avatar(session, settings, report, user_id, stored_name)
    _clean_cache(session, settings, report)
    _report_orphans(session, settings, report)
    return report


def _clean_library_image(
    session: Session,
    settings: Settings,
    report: MediaCleanReport,
    media_id: int,
    stored_name: str,
) -> None:
    def statement(image: PreparedImage, new_name: str) -> Update:
        return (
            update(Media)
            .where(Media.id == media_id, Media.stored_name == stored_name)
            .values(
                stored_name=new_name,
                size=len(image.data),
                content_type=image.content_type,
            )
        )

    replaced = _clean_file(
        session,
        report,
        label=f"图片 #{media_id}",
        root=media_root(settings),
        stored_name=stored_name,
        prepare=prepare_upload,
        statement=statement,
    )
    if replaced:
        remove_thumbnails(settings, stored_name)


def _clean_avatar(
    session: Session,
    settings: Settings,
    report: MediaCleanReport,
    user_id: int,
    stored_name: str,
) -> None:
    def prepare(data: bytes) -> PreparedImage:
        # 旧的动图头像保留动画，只去掉附带的信息。
        return prepare_avatar(data) if avatar_needs_cleaning(data) else prepare_upload(data)

    def statement(_image: PreparedImage, new_name: str) -> Update:
        return (
            update(User)
            .where(User.id == user_id, User.avatar_stored_name == stored_name)
            .values(avatar_stored_name=new_name)
        )

    _clean_file(
        session,
        report,
        label=f"用户 #{user_id} 的头像",
        root=_avatar_root(settings),
        stored_name=stored_name,
        prepare=prepare,
        statement=statement,
        prefix=f"{user_id}-",
    )


def _clean_file(
    session: Session,
    report: MediaCleanReport,
    *,
    label: str,
    root: Path,
    stored_name: str,
    prepare: Callable[[bytes], PreparedImage],
    statement: Callable[[PreparedImage, str], Update],
    prefix: str = "",
) -> bool:
    """处理一个文件，返回是否已经换成新文件。"""
    report.checked += 1
    path = root / stored_name
    problem = None
    try:
        if root.resolve() not in path.resolve().parents:
            raise FileNotFoundError()
        data = path.read_bytes()
        image = prepare(data)
    except FileNotFoundError:
        problem = "文件不存在"
    except ImageInvalid:
        problem = "无法打开，保持原样，建议重新上传"
    except ImageTooLarge:
        problem = "像素过大，保持原样，建议缩小后重新上传"
    except MemoryError:
        problem = "内存不足，保持原样"
    except OSError as exc:
        problem = f"读取失败（{type(exc).__name__}）"
    if problem is not None:
        report.failed += 1
        report.messages.append(f"{label}：{problem}")
        return False

    if image.data == data:
        report.unchanged += 1
        return False
    change = f"{len(data) / 1024:.1f} KB → {len(image.data) / 1024:.1f} KB"
    if not report.applied:
        report.cleaned += 1
        report.messages.append(f"{label}：需要清理（{change}）")
        return False

    new_name = f"{prefix}{uuid4().hex}{image.extension}"
    try:
        write_new_file(root / new_name, image.data)
    except OSError as exc:
        report.failed += 1
        report.messages.append(f"{label}：写入失败（{type(exc).__name__}），保持原样")
        return False
    # 提交出错时不删除新文件：结果可能已经生效，多一个文件好过记录指向空处。
    result = session.execute(
        statement(image, new_name).execution_options(synchronize_session=False)
    )
    session.commit()
    if result.rowcount != 1:
        remove_file(root / new_name)
        report.unchanged += 1
        report.messages.append(f"{label}：处理期间已被更换或删除，跳过")
        return False

    report.cleaned += 1
    if remove_file(path):
        report.messages.append(f"{label}：已清理（{change}）")
    else:
        report.messages.append(f"{label}：已清理，但旧文件 {path.name} 删除失败，请手动删除")
    return True


def _clean_cache(
    session: Session, settings: Settings, report: MediaCleanReport
) -> None:
    """删除旧命名方式、不再使用的宽度和图片已删除的缩略图；需要时会重新生成。"""
    stems = {Path(name).stem for name in session.scalars(select(Media.stored_name))}
    session.commit()
    expired = time.time() - _TEMP_MAX_AGE_SECONDS
    for path in sorted(thumbnail_root(settings).iterdir()):
        if path.suffix == ".tmp":
            try:
                unused = path.stat().st_mtime < expired
            except FileNotFoundError:
                continue
        elif match := _CACHE_NAME.fullmatch(path.name):
            unused = (
                match["stem"] not in stems or int(match["width"]) not in THUMBNAIL_WIDTHS
            )
        else:
            continue
        if unused and (not report.applied or remove_file(path)):
            report.cache_files += 1


def _report_orphans(
    session: Session, settings: Settings, report: MediaCleanReport
) -> None:
    """只提示，不删除：数据库可能是从较早的备份恢复的，这些文件也许还有用。"""
    for label, root, column in (
        ("图片", media_root(settings), Media.stored_name),
        ("头像", _avatar_root(settings), User.avatar_stored_name),
    ):
        # 先列文件再查记录，减少把刚上传的图片算进来的可能。
        files = {
            path.name
            for path in root.iterdir()
            if path.is_file() and not path.name.startswith(".")
        }
        orphans = sorted(files - set(session.scalars(select(column))))
        session.commit()
        if orphans:
            report.orphan_files += len(orphans)
            listed = "、".join(orphans[:5]) + ("等" if len(orphans) > 5 else "")
            report.messages.append(
                f"有 {len(orphans)} 个{label}文件没有对应记录，"
                f"可能仍含拍摄信息，确认无用后可手动删除：{listed}"
            )


def _avatar_root(settings: Settings) -> Path:
    root = Path(settings.upload_dir) / "avatars"
    root.mkdir(parents=True, exist_ok=True)
    return root
