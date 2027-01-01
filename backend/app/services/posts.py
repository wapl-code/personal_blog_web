from datetime import UTC, datetime

from sqlalchemy import (
    ColumnElement,
    Integer,
    and_,
    case,
    cast,
    delete,
    func,
    or_,
    select,
    tuple_,
)
from sqlalchemy.orm import Session, defer, selectinload

from app.models import Post, Tag
from app.models.post import post_tags
from app.schemas.posts import PostDetail, PostLink, PostSummary, PostUpsert
from app.services.post_revisions import keep_revision

# 事务级咨询锁编号：同一时间只允许一个请求增删文章标签。
_TAG_LOCK_KEY = 730_001

# 中日韩文字按字计数，其余按单词计数。
_CJK_PATTERN = "[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af\uf900-\ufaff]"
_WORD_PATTERN = "[A-Za-z0-9\u00c0-\u024f\u0370-\u04ff]+"


class PostSlugConflict(Exception):
    pass


class PostStale(Exception):
    pass


def is_readable() -> ColumnElement[bool]:
    """读者能看到的文章：已发布，并且到了发布时间。"""
    return and_(
        Post.status == "published",
        or_(Post.published_at.is_(None), Post.published_at <= datetime.now(UTC)),
    )


def _reading_minutes() -> ColumnElement[int]:
    """在数据库里估算阅读分钟数，列表因此不必把正文取回来。"""
    prose = Post.content_md
    # 代码块和链接地址不算正文。
    for pattern, replacement in (
        ("```.*?```", " "),
        ("~~~.*?~~~", " "),
        (r"\]\([^)]*\)", "]"),
    ):
        prose = func.regexp_replace(prose, pattern, replacement, "g")
    minutes = func.ceil(
        func.regexp_count(prose, _CJK_PATTERN) / 400.0
        + func.regexp_count(prose, _WORD_PATTERN) / 200.0
    )
    return cast(func.greatest(minutes, 1), Integer)


def _slug_taken(session: Session, slug: str, exclude_id: int | None = None) -> bool:
    statement = select(Post.id).where(Post.slug == slug)
    if exclude_id is not None:
        statement = statement.where(Post.id != exclude_id)
    return session.scalar(statement) is not None


def _lock_tags(session: Session) -> None:
    session.execute(select(func.pg_advisory_xact_lock(_TAG_LOCK_KEY)))


def _used_elsewhere(session: Session, tag: Tag, post_id: int | None) -> bool:
    statement = select(post_tags.c.post_id).where(post_tags.c.tag_id == tag.id)
    if post_id is not None:
        statement = statement.where(post_tags.c.post_id != post_id)
    return session.scalar(statement.limit(1)) is not None


def _resolve_tags(
    session: Session, names: list[str], post_id: int | None = None
) -> list[Tag]:
    """不区分大小写复用标签；没有其他文章使用时，改用这次输入的写法。"""
    if not names:
        return []
    candidates = session.scalars(
        select(Tag)
        .where(func.lower(Tag.name).in_([func.lower(name) for name in names]))
        # 历史数据可能有只差大小写的标签，此时固定复用最早的一个。
        .order_by(Tag.id.desc())
    ).all()
    by_name = {tag.name: tag for tag in candidates}
    by_key = {tag.name.casefold(): tag for tag in candidates}
    resolved: list[Tag] = []
    for name in names:
        tag = by_name.get(name) or by_key.get(name.casefold())
        if tag is None:
            tag = Tag(name=name)
            session.add(tag)
        elif tag.name != name and not _used_elsewhere(session, tag, post_id):
            tag.name = name
        resolved.append(tag)
    return resolved


def _delete_orphan_tags(session: Session) -> None:
    session.flush()
    used = select(post_tags.c.tag_id).where(post_tags.c.tag_id == Tag.id).exists()
    session.execute(
        delete(Tag).where(~used), execution_options={"synchronize_session": False}
    )


def _post_query():
    return select(Post).options(selectinload(Post.tags))


def create_post(session: Session, data: PostUpsert) -> Post:
    _lock_tags(session)
    if _slug_taken(session, data.slug):
        raise PostSlugConflict()
    published_at = data.published_at
    if published_at is None and data.status == "published":
        published_at = datetime.now(UTC)
    post = Post(
        title=data.title,
        slug=data.slug,
        summary=data.summary,
        content_md=data.content_md,
        cover_url=data.cover_url,
        status=data.status,
        published_at=published_at,
    )
    post.tags = _resolve_tags(session, data.tags)
    session.add(post)
    session.commit()
    session.refresh(post)
    return post


def update_post(session: Session, post: Post, data: PostUpsert) -> Post:
    """post 要用 get_post(..., for_update=True) 取得，版本比较才可靠。"""
    if data.expected_updated_at is not None and data.expected_updated_at != post.updated_at:
        raise PostStale()
    _lock_tags(session)
    if _slug_taken(session, data.slug, exclude_id=post.id):
        raise PostSlugConflict()
    if (post.title, post.summary, post.content_md) != (
        data.title,
        data.summary,
        data.content_md,
    ):
        keep_revision(session, post)
    post.title = data.title
    post.slug = data.slug
    post.summary = data.summary
    post.content_md = data.content_md
    post.cover_url = data.cover_url
    post.status = data.status
    if data.published_at is not None:
        post.published_at = data.published_at
    elif data.status == "published" and post.published_at is None:
        post.published_at = datetime.now(UTC)
    # 只改标签时 posts 行本身没有变化，因此要显式更新时间。
    post.updated_at = func.clock_timestamp()
    post.tags = _resolve_tags(session, data.tags, post.id)
    _delete_orphan_tags(session)
    session.commit()
    session.refresh(post)
    return post


def delete_post(session: Session, post: Post) -> None:
    _lock_tags(session)
    session.delete(post)
    _delete_orphan_tags(session)
    session.commit()


def get_post(
    session: Session, post_id: int, *, for_update: bool = False
) -> Post | None:
    query = _post_query().where(Post.id == post_id)
    if for_update:
        query = query.with_for_update()
    return session.scalar(query)


def get_published_post(session: Session, slug: str) -> Post | None:
    return session.scalar(_post_query().where(Post.slug == slug, is_readable()))


def _list_posts(
    session: Session,
    conditions: list[ColumnElement[bool]],
    order_by: list[ColumnElement],
    page: int,
    page_size: int,
) -> tuple[list[PostSummary], int]:
    total = (
        session.scalar(select(func.count()).select_from(Post).where(*conditions)) or 0
    )
    rows = session.execute(
        select(Post, _reading_minutes())
        .options(selectinload(Post.tags), defer(Post.content_md, raiseload=True))
        .where(*conditions)
        .order_by(*order_by)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return [_to_summary(post, minutes) for post, minutes in rows], total


def _search(q: str) -> tuple[list[ColumnElement[bool]], list[ColumnElement]]:
    """每个关键词都要出现在标题、摘要或正文里；标题命中全部关键词的排在前面。"""
    terms = q.split()
    if not terms:
        return [], []
    in_title = [Post.title.icontains(term, autoescape=True) for term in terms]
    conditions = [
        or_(
            title_match,
            Post.summary.icontains(term, autoescape=True),
            Post.content_md.icontains(term, autoescape=True),
        )
        for term, title_match in zip(terms, in_title, strict=True)
    ]
    return conditions, [case((and_(*in_title), 0), else_=1)]


def list_published_posts(
    session: Session, page: int, page_size: int, *, q: str = "", tag: str = ""
) -> tuple[list[PostSummary], int]:
    matches, ranking = _search(q)
    conditions = [is_readable(), *matches]
    tag = " ".join(tag.split())
    if tag:
        conditions.append(Post.tags.any(func.lower(Tag.name) == func.lower(tag)))
    return _list_posts(
        session,
        conditions,
        [*ranking, Post.published_at.desc(), Post.id.desc()],
        page,
        page_size,
    )


def list_admin_posts(
    session: Session,
    page: int,
    page_size: int,
    *,
    q: str = "",
    status: str | None = None,
) -> tuple[list[PostSummary], int]:
    conditions, ranking = _search(q)
    if status is not None:
        conditions.append(Post.status == status)
    return _list_posts(
        session,
        conditions,
        [*ranking, Post.updated_at.desc(), Post.id.desc()],
        page,
        page_size,
    )


def _neighbours(session: Session, post: Post) -> tuple[PostLink | None, PostLink | None]:
    """按列表的 (published_at, id) 顺序取相邻的已发布文章，返回（更早，更新）。"""
    if post.published_at is None:
        return None, None
    position = tuple_(Post.published_at, Post.id)
    current = tuple_(post.published_at, post.id)
    query = select(Post.title, Post.slug).where(is_readable()).limit(1)
    older = session.execute(
        query.where(position < current).order_by(Post.published_at.desc(), Post.id.desc())
    ).first()
    newer = session.execute(
        query.where(position > current).order_by(Post.published_at.asc(), Post.id.asc())
    ).first()
    return (
        PostLink(title=older.title, slug=older.slug) if older else None,
        PostLink(title=newer.title, slug=newer.slug) if newer else None,
    )


def _to_summary(post: Post, reading_minutes: int) -> PostSummary:
    return PostSummary(
        id=post.id,
        title=post.title,
        slug=post.slug,
        summary=post.summary,
        cover_url=post.cover_url,
        status=post.status,
        published_at=post.published_at,
        updated_at=post.updated_at,
        tags=sorted(tag.name for tag in post.tags),
        reading_minutes=reading_minutes,
    )


def to_post_detail(
    session: Session, post: Post, *, with_neighbours: bool = False
) -> PostDetail:
    minutes = session.scalar(select(_reading_minutes()).where(Post.id == post.id)) or 1
    older, newer = _neighbours(session, post) if with_neighbours else (None, None)
    return PostDetail(
        **_to_summary(post, minutes).model_dump(),
        content_md=post.content_md,
        created_at=post.created_at,
        previous=older,
        next=newer,
    )
