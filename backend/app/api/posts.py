from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import api_error
from app.db.session import get_session
from app.schemas.posts import PostDetail, PostListResponse
from app.services.posts import (
    get_published_post,
    list_published_posts,
    to_post_detail,
    to_post_summary,
)

router = APIRouter(
    prefix="/posts",
    tags=["文章"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=PostListResponse)
def get_posts(
    session: Annotated[Session, Depends(get_session)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
) -> PostListResponse:
    items, total = list_published_posts(session, page, page_size)
    return PostListResponse(
        items=[to_post_summary(post) for post in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{slug}", response_model=PostDetail)
def get_post(
    slug: str,
    session: Annotated[Session, Depends(get_session)],
) -> PostDetail:
    post = get_published_post(session, slug)
    if post is None:
        raise api_error(404, "POST_NOT_FOUND", "文章不存在或尚未发布")
    return to_post_detail(post)
