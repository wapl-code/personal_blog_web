"""文章历史版本：保存时留下被覆盖的内容。恢复由编辑器载入后再保存，不单独提供接口。"""

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import Post, PostRevision
from app.schemas.posts import PostRevisionDetail, PostRevisionSummary

# 每篇文章保留的份数，超出后删除最早的。
MAX_REVISIONS = 30


def keep_revision(session: Session, post: Post) -> None:
    """记下 post 目前的内容；由调用方在同一事务里修改并提交。"""
    session.add(
        PostRevision(
            post_id=post.id,
            title=post.title,
            summary=post.summary,
            content_md=post.content_md,
            saved_at=post.updated_at,
        )
    )
    session.flush()
    newest = (
        select(PostRevision.id)
        .where(PostRevision.post_id == post.id)
        .order_by(PostRevision.id.desc())
        .limit(MAX_REVISIONS)
    )
    session.execute(
        delete(PostRevision).where(
            PostRevision.post_id == post.id, PostRevision.id.not_in(newest)
        ),
        execution_options={"synchronize_session": False},
    )


def list_revisions(session: Session, post_id: int) -> list[PostRevisionSummary]:
    rows = session.execute(
        select(
            PostRevision.id,
            PostRevision.title,
            PostRevision.saved_at,
            func.length(PostRevision.content_md).label("length"),
        )
        .where(PostRevision.post_id == post_id)
        .order_by(PostRevision.id.desc())
    )
    return [PostRevisionSummary.model_validate(row, from_attributes=True) for row in rows]


def get_revision(
    session: Session, post_id: int, revision_id: int
) -> PostRevisionDetail | None:
    revision = session.scalar(
        select(PostRevision).where(
            PostRevision.id == revision_id, PostRevision.post_id == post_id
        )
    )
    if revision is None:
        return None
    return PostRevisionDetail(
        id=revision.id,
        title=revision.title,
        summary=revision.summary,
        content_md=revision.content_md,
        saved_at=revision.saved_at,
        length=len(revision.content_md),
    )
