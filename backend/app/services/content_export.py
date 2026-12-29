"""把文章、项目、动态和图片导出为可以脱离本站阅读的压缩包。

只读取数据；所有内容来自同一个只读快照，文件之间互相一致。
"""

import json
import os
import re
import tempfile
import unicodedata
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings
from app.models import (
    GuestbookMessage,
    HomeSlide,
    Media,
    Moment,
    MomentImage,
    PhotoWallItem,
    Post,
    Project,
    Site,
)
from app.services.media import MediaNotFound, media_file_path

FORMAT_NAME = "wapl-blog-export"
FORMAT_VERSION = 1

_MAX_NAME_BYTES = 120
_WINDOWS_RESERVED = re.compile(r"(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³])", re.IGNORECASE)
# 只处理本站图片：前面若有域名，由 rewrite 判断是否属于本站。
_MEDIA_LINK = re.compile(
    r"(?<![A-Za-z0-9_./-])"
    r"(?P<origin>https?://[^\s/\"'<>()\[\]]+)?"
    r"/api/media/(?P<id>[0-9]{1,10})(?![0-9])"
    r"(?:\?[A-Za-z0-9_-]+=[A-Za-z0-9_=&%-]*)?"
)
# JSON 允许但 YAML 会当作换行或非法字符的内容，统一写成转义。
_YAML_UNSAFE = re.compile("[\x7f-\x9f\u2028\u2029\ufeff\ufffe\uffff]")


class ExportTargetExists(Exception):
    pass


class ExportTargetInvalid(Exception):
    pass


@dataclass
class ExportReport:
    counts: dict[str, int] = field(default_factory=dict)
    # 数据库有记录但文件不存在或无法读取。
    missing_media: list[str] = field(default_factory=list)
    # 正文引用了已经删除的图片，链接保持原样。
    unresolved_links: list[str] = field(default_factory=list)


def export_content(
    engine: Engine,
    settings: Settings,
    output: Path,
    *,
    include_guestbook: bool = False,
    force: bool = False,
) -> ExportReport:
    output = output.absolute()
    if output.suffix.lower() != ".zip":
        raise ExportTargetInvalid("输出文件名必须以 .zip 结尾")
    if not output.parent.is_dir():
        raise ExportTargetInvalid("输出目录不存在")
    if output.is_dir():
        raise ExportTargetInvalid("输出路径是一个目录")
    if output.exists() and not force:
        raise ExportTargetExists()

    # 临时文件只有当前用户可读，写完后再改名，中途失败不会留下残缺的压缩包。
    handle = tempfile.NamedTemporaryFile(
        dir=output.parent, prefix=f".{output.stem[:40]}-", suffix=".tmp", delete=False
    )
    temporary = Path(handle.name)
    try:
        with handle:
            with ZipFile(handle, "w", ZIP_DEFLATED, strict_timestamps=False) as archive:
                report = _write_archive(engine, settings, archive, include_guestbook)
        if output.exists() and not force:
            raise ExportTargetExists()
        os.replace(temporary, output)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
    return report


def _write_archive(
    engine: Engine, settings: Settings, archive: ZipFile, include_guestbook: bool
) -> ExportReport:
    with engine.connect().execution_options(
        isolation_level="REPEATABLE READ", postgresql_readonly=True
    ) as connection:
        with Session(connection) as session:
            exporter = _Exporter(session, settings, archive)
            exporter.write_all(include_guestbook)
            return exporter.report


class _Exporter:
    def __init__(self, session: Session, settings: Settings, archive: ZipFile) -> None:
        self.session = session
        self.settings = settings
        self.archive = archive
        self.report = ExportReport()
        self.site_origins = settings.allowed_origin_set
        self.media = list(session.scalars(select(Media).order_by(Media.id)))
        self.media_paths = {item.id: _media_archive_path(item) for item in self.media}

    def write_all(self, include_guestbook: bool) -> None:
        drafts = {
            "posts": self._write_posts(),
            "projects": self._write_projects(),
        }
        self._write_moments()
        self._write_site()
        if include_guestbook:
            self._write_guestbook()
        media = self._write_media()
        self._write_json(
            "manifest.json",
            {
                "format": FORMAT_NAME,
                "format_version": FORMAT_VERSION,
                "exported_at": datetime.now(UTC).isoformat(),
                "includes_guestbook": include_guestbook,
                "counts": self.report.counts,
                "drafts": drafts,
                "media": media,
                "missing_media": self.report.missing_media,
                "unresolved_links": self.report.unresolved_links,
            },
        )

    def _write_posts(self) -> list[str]:
        posts = self.session.scalars(
            select(Post).options(selectinload(Post.tags)).order_by(Post.id)
        ).all()
        return self._write_documents(
            "posts",
            [
                (
                    post,
                    {"tags": sorted(tag.name for tag in post.tags)},
                    post.content_md,
                )
                for post in posts
            ],
        )

    def _write_projects(self) -> list[str]:
        projects = self.session.scalars(select(Project).order_by(Project.id)).all()
        return self._write_documents(
            "projects",
            [
                (
                    project,
                    {
                        "demo_url": project.demo_url,
                        "repo_url": project.repo_url,
                        "tech_stack": project.tech_stack,
                        "role": project.role,
                        "period": project.period,
                        "sort_order": project.sort_order,
                    },
                    project.description_md,
                )
                for project in projects
            ],
        )

    def _write_documents(
        self, folder: str, documents: list[tuple[Post | Project, dict[str, Any], str]]
    ) -> list[str]:
        """写出 Markdown 文件，返回其中的草稿。"""
        used: set[str] = set()
        drafts: list[str] = []
        for item, extra, body in documents:
            stem = _safe_stem(item.slug)
            # Windows 和 macOS 的文件名不区分大小写。
            while stem.casefold() in used:
                stem = f"{stem}-{item.id}"
            used.add(stem.casefold())
            path = f"{folder}/{stem}.md"
            draft = item.status != "published"
            if draft:
                drafts.append(path)
            front_matter = {
                "title": item.title,
                "slug": item.slug,
                "status": item.status,
                "draft": draft,
                "summary": item.summary,
                "cover": self._rewrite(item.cover_url, "../", path),
                **extra,
                "published_at": _iso(item.published_at),
                "created_at": _iso(item.created_at),
                "updated_at": _iso(item.updated_at),
            }
            lines = [f"{key}: {_yaml_value(value)}" for key, value in front_matter.items()]
            text = "\n".join(["---", *lines, "---", "", self._rewrite(body, "../", path), ""])
            self._write_text(path, text)
        self.report.counts[folder] = len(documents)
        return drafts

    def _write_moments(self) -> None:
        moments = self.session.scalars(
            select(Moment)
            .options(selectinload(Moment.images).selectinload(MomentImage.media))
            .order_by(Moment.published_at, Moment.id)
        ).all()
        self._write_json(
            "moments.json",
            [
                {
                    "id": moment.id,
                    "content": self._rewrite(moment.content, "", f"moments.json#{moment.id}"),
                    "published_at": _iso(moment.published_at),
                    "created_at": _iso(moment.created_at),
                    "updated_at": _iso(moment.updated_at),
                    "images": [self.media_paths[image.media_id] for image in moment.images],
                }
                for moment in moments
            ],
        )
        self.report.counts["moments"] = len(moments)

    def _write_site(self) -> None:
        site = self.session.get(Site, 1)
        if site is None:
            return
        self._write_json(
            "site.json",
            {
                "title": site.title,
                "subtitle": site.subtitle,
                "display_name": site.display_name,
                "bio": site.bio,
                "avatar_url": self._rewrite(site.avatar_url, "", "site.json#avatar_url"),
                "started_at": _iso(site.started_at),
                "social_links": site.social_links,
                "footer_links": site.footer_links,
                "status_badges": site.status_badges,
                "about_markdown": self._rewrite(
                    site.about_markdown, "", "site.json#about_markdown"
                ),
                "login_intro": site.login_intro,
                "public_sections": site.public_sections,
                "home_slides": self._ordered_media(HomeSlide),
                "photo_wall": self._ordered_media(PhotoWallItem),
            },
        )

    def _ordered_media(self, model: type[HomeSlide] | type[PhotoWallItem]) -> list[str]:
        ids = self.session.scalars(
            select(model.media_id).order_by(model.sort_order, model.id)
        )
        return [self.media_paths[media_id] for media_id in ids]

    def _write_guestbook(self) -> None:
        messages = self.session.scalars(
            select(GuestbookMessage)
            .options(selectinload(GuestbookMessage.user))
            .order_by(GuestbookMessage.id)
        ).all()
        # 只写显示名称，不写邮箱。
        self._write_json(
            "guestbook.json",
            [
                {
                    "id": message.id,
                    "author_name": message.user.display_name,
                    "content": message.content,
                    "status": message.status,
                    "admin_reply": message.admin_reply,
                    "replied_at": _iso(message.replied_at),
                    "created_at": _iso(message.created_at),
                }
                for message in messages
            ],
        )
        self.report.counts["guestbook"] = len(messages)

    def _write_media(self) -> list[dict[str, Any]]:
        entries: list[dict[str, Any]] = []
        written = 0
        for item in self.media:
            path = self.media_paths[item.id]
            try:
                data = media_file_path(self.settings, item).read_bytes()
            except (MediaNotFound, OSError):
                self.report.missing_media.append(path)
            else:
                # 图片本身已经压缩过。
                self.archive.writestr(path, data, compress_type=ZIP_STORED)
                written += 1
            entries.append(
                {
                    "id": item.id,
                    "file": path,
                    "original_name": item.original_name,
                    "content_type": item.content_type,
                    "created_at": _iso(item.created_at),
                }
            )
        self.report.counts["media"] = written
        return entries

    def _rewrite(self, text: str | None, prefix: str, source: str) -> str | None:
        """把正文里的站内图片地址换成压缩包内的相对路径。"""
        if not text:
            return text

        def replace(match: re.Match[str]) -> str:
            origin = match["origin"]
            if origin is not None and origin not in self.site_origins:
                return match[0]
            path = self.media_paths.get(int(match["id"]))
            if path is None:
                link = f"{source}: /api/media/{match['id']}"
                if link not in self.report.unresolved_links:
                    self.report.unresolved_links.append(link)
                return match[0]
            return prefix + path

        return _MEDIA_LINK.sub(replace, text)

    def _write_text(self, path: str, text: str) -> None:
        self.archive.writestr(path, text.encode("utf-8"))

    def _write_json(self, path: str, value: Any) -> None:
        self._write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def _iso(value: datetime | None) -> str | None:
    return value.astimezone(UTC).isoformat() if value is not None else None


def _yaml_value(value: Any) -> str:
    # JSON 是 YAML 的子集，标题里的冒号和引号不需要额外处理。
    text = json.dumps(value, ensure_ascii=False)
    return _YAML_UNSAFE.sub(lambda match: f"\\u{ord(match[0]):04x}", text)


def _safe_stem(name: str) -> str:
    """得到在常见系统上都能使用、写进 Markdown 链接时也不需要转义的文件名。"""
    stem = re.sub(r"[^\w-]+", "_", unicodedata.normalize("NFC", name)).strip("_")
    encoded = stem.encode("utf-8")[:_MAX_NAME_BYTES]
    # 按字节截断时去掉末尾不完整的字符。
    stem = encoded.decode("utf-8", "ignore") or "untitled"
    return f"_{stem}" if _WINDOWS_RESERVED.fullmatch(stem) else stem


def _media_archive_path(media: Media) -> str:
    stem = _safe_stem(Path(media.original_name).stem)
    return f"media/{media.id}-{stem}{Path(media.stored_name).suffix}"
