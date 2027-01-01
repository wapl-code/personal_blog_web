"""查找图片被哪些内容引用：删除保护和公开访问判断共用同一套匹配规则。"""

from sqlalchemy import ColumnElement, Text, cast, exists, or_, select
from sqlalchemy.orm import Session

from app.models import HomeSlide, Moment, MomentImage, PhotoWallItem, Post, Project, Site
from app.services.posts import is_readable

_MAX_LISTED_USAGES = 5


def _mentions(media_id: int, *columns) -> ColumnElement[bool]:
    # 编号后面不能再跟数字，否则 /api/media/1 会误中 /api/media/12；
    # 带 ?w= 参数或写成完整网址的引用同样算数。
    pattern = f"/api/media/0*{int(media_id)}([^0-9]|$)"
    return or_(*(column.regexp_match(pattern) for column in columns))


def find_media_usages(session: Session, media_id: int) -> list[str]:
    """返回引用位置的中文说明，草稿也算在内；空列表表示可以安全删除。"""
    usages: list[str] = []
    if session.scalar(select(exists().where(HomeSlide.media_id == media_id))):
        usages.append("首页轮播")
    if session.scalar(select(exists().where(PhotoWallItem.media_id == media_id))):
        usages.append("照片墙")

    site = session.execute(
        select(
            _mentions(media_id, Site.avatar_url),
            _mentions(media_id, Site.about_markdown),
            _mentions(
                media_id, cast(Site.social_links, Text), cast(Site.footer_links, Text)
            ),
        ).where(Site.id == 1)
    ).one_or_none()
    if site is not None:
        labels = ("站点头像", "关于页面", "站点链接")
        usages.extend(label for label, used in zip(labels, site, strict=True) if used)

    posts = session.scalars(
        select(Post.title)
        .where(_mentions(media_id, Post.cover_url, Post.content_md))
        .order_by(Post.id)
    )
    usages.extend(f"文章《{title}》" for title in posts)
    projects = session.scalars(
        select(Project.title)
        .where(_mentions(media_id, Project.cover_url, Project.description_md))
        .order_by(Project.id)
    )
    usages.extend(f"项目《{title}》" for title in projects)
    moments = session.scalars(
        select(Moment.id)
        .join(MomentImage, MomentImage.moment_id == Moment.id)
        .where(MomentImage.media_id == media_id)
        .order_by(Moment.id)
    )
    usages.extend(f"动态 #{moment_id}" for moment_id in moments)
    return usages


def describe_usages(usages: list[str]) -> str:
    text = "、".join(usages[:_MAX_LISTED_USAGES])
    if len(usages) > _MAX_LISTED_USAGES:
        text += f"等 {len(usages)} 处"
    return text


def is_media_public(session: Session, media_id: int, sections: frozenset[str]) -> bool:
    """未登录访客能否看到这张图：必须被当前公开的内容引用。"""
    if not sections:
        return False
    # 任一栏目公开时，访客就能看到首页轮播和站点头像。
    conditions = [
        exists().where(HomeSlide.media_id == media_id),
        exists().where(Site.id == 1, _mentions(media_id, Site.avatar_url)),
    ]
    if "about" in sections:
        conditions.append(
            exists().where(Site.id == 1, _mentions(media_id, Site.about_markdown))
        )
    if "posts" in sections:
        conditions.append(
            exists().where(
                is_readable(),
                _mentions(media_id, Post.cover_url, Post.content_md),
            )
        )
    if "projects" in sections:
        conditions.append(
            exists().where(
                Project.status == "published",
                _mentions(media_id, Project.cover_url, Project.description_md),
            )
        )
    return bool(session.scalar(select(or_(*conditions))))
