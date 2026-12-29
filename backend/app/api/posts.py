from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import require_reader
from app.api.params import PageParam, PageSizeParam
from app.core.errors import api_error
from app.db.session import SessionDep
from app.schemas.common import CleanText
from app.schemas.posts import PostDetail, PostListResponse
from app.services.posts import (
    get_published_post,
    list_published_posts,
    to_post_detail,
)

router = APIRouter(
    prefix="/posts",
    tags=["文章"],
    dependencies=[Depends(require_reader("posts"))],
)


@router.get("", response_model=PostListResponse)
def get_posts(
    session: SessionDep,
    q: Annotated[CleanText, Query(max_length=100)] = "",
    tag: Annotated[CleanText, Query(max_length=50)] = "",
    page: PageParam = 1,
    page_size: PageSizeParam = 10,
) -> PostListResponse:
    items, total = list_published_posts(session, page, page_size, q=q, tag=tag)
    return PostListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{slug}", response_model=PostDetail)
def get_post(
    slug: CleanText,
    session: SessionDep,
) -> PostDetail:
    post = get_published_post(session, slug)
    if post is None:
        raise api_error(404, "POST_NOT_FOUND", "文章不存在或尚未发布")
    return to_post_detail(session, post, with_neighbours=True)
