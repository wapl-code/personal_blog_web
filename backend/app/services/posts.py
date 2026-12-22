from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Post, Tag
from app.schemas.posts import PostDetail, PostSummary, PostUpsert


class PostSlugConflict(Exception):
    pass


def _slug_taken(session: Session, slug: str, exclude_id: int | None = None) -> bool:
    statement = select(Post.id).where(Post.slug == slug)
    if exclude_id is not None:
        statement = statement.where(Post.id != exclude_id)
    return session.scalar(statement) is not None


def _resolve_tags(session: Session, names: list[str]) -> list[Tag]:
    if not names:
        return []
    existing = {tag.name.casefold(): tag for tag in session.scalars(select(Tag)).all()}
    resolved: list[Tag] = []
    for name in names:
        key = name.casefold()
        tag = existing.get(key)
        if tag is None:
            tag = Tag(name=name)
            session.add(tag)
            existing[key] = tag
        resolved.append(tag)
    return resolved


def _post_query():
    return select(Post).options(selectinload(Post.tags))


def create_post(session: Session, data: PostUpsert) -> Post:
    if _slug_taken(session, data.slug):
        raise PostSlugConflict()
    post = Post(
        title=data.title,
        slug=data.slug,
        summary=data.summary,
        content_md=data.content_md,
        cover_url=data.cover_url,
        status=data.status,
        published_at=datetime.now(UTC) if data.status == "published" else None,
    )
    post.tags = _resolve_tags(session, data.tags)
    session.add(post)
    session.commit()
    session.refresh(post)
    return post


def update_post(session: Session, post: Post, data: PostUpsert) -> Post:
    if _slug_taken(session, data.slug, exclude_id=post.id):
        raise PostSlugConflict()
    post.title = data.title
    post.slug = data.slug
    post.summary = data.summary
    post.content_md = data.content_md
    post.cover_url = data.cover_url
    post.status = data.status
    if data.status == "published" and post.published_at is None:
        post.published_at = datetime.now(UTC)
    post.tags = _resolve_tags(session, data.tags)
    session.commit()
    session.refresh(post)
    return post


def delete_post(session: Session, post: Post) -> None:
    session.delete(post)
    session.commit()


def get_post(session: Session, post_id: int) -> Post | None:
    return session.scalar(_post_query().where(Post.id == post_id))


def get_published_post(session: Session, slug: str) -> Post | None:
    return session.scalar(
        _post_query().where(Post.slug == slug, Post.status == "published")
    )


def list_published_posts(
    session: Session, page: int, page_size: int
) -> tuple[list[Post], int]:
    total = (
        session.scalar(
            select(func.count()).select_from(Post).where(Post.status == "published")
        )
        or 0
    )
    items = session.scalars(
        _post_query()
        .where(Post.status == "published")
        .order_by(Post.published_at.desc(), Post.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def list_admin_posts(
    session: Session, page: int, page_size: int
) -> tuple[list[Post], int]:
    total = session.scalar(select(func.count()).select_from(Post)) or 0
    items = session.scalars(
        _post_query()
        .order_by(Post.updated_at.desc(), Post.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def to_post_summary(post: Post) -> PostSummary:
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
    )


def to_post_detail(post: Post) -> PostDetail:
    summary = to_post_summary(post)
    return PostDetail(
        **summary.model_dump(),
        content_md=post.content_md,
        created_at=post.created_at,
    )
