from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select

from app.api.deps import require_reader
from app.db.session import SessionDep
from app.models import Post, Tag
from app.services.posts import is_readable

router = APIRouter(
    prefix="/tags",
    tags=["文章"],
    dependencies=[Depends(require_reader("posts"))],
)


class TagCount(BaseModel):
    name: str
    count: int


class TagListResponse(BaseModel):
    items: list[TagCount]


@router.get("", response_model=TagListResponse)
def get_tags(session: SessionDep) -> TagListResponse:
    """已发布文章使用的标签，按使用次数排序。"""
    count = func.count(Post.id)
    rows = session.execute(
        select(Tag.name, count)
        .join(Tag.posts)
        .where(is_readable())
        .group_by(Tag.id)
        .order_by(count.desc(), Tag.name)
    )
    return TagListResponse(
        items=[TagCount(name=name, count=total) for name, total in rows]
    )
