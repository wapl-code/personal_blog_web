from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, verify_request_source
from app.core.errors import api_error
from app.db.session import get_session
from app.schemas.posts import PostDetail, PostListResponse, PostUpsert
from app.services.posts import (
    PostSlugConflict,
    create_post,
    delete_post,
    get_post,
    list_admin_posts,
    to_post_detail,
    to_post_summary,
    update_post,
)

router = APIRouter(
    prefix="/admin/posts",
    tags=["文章管理"],
    dependencies=[Depends(get_current_admin), Depends(verify_request_source)],
)


@router.get("", response_model=PostListResponse)
def get_admin_posts(
    session: Annotated[Session, Depends(get_session)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
) -> PostListResponse:
    items, total = list_admin_posts(session, page, page_size)
    return PostListResponse(
        items=[to_post_summary(post) for post in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{post_id}", response_model=PostDetail)
def get_admin_post(
    post_id: int,
    session: Annotated[Session, Depends(get_session)],
) -> PostDetail:
    post = get_post(session, post_id)
    if post is None:
        raise api_error(404, "POST_NOT_FOUND", "文章不存在")
    return to_post_detail(post)


@router.post("", response_model=PostDetail, status_code=status.HTTP_201_CREATED)
def create_admin_post(
    payload: PostUpsert,
    session: Annotated[Session, Depends(get_session)],
) -> PostDetail:
    try:
        post = create_post(session, payload)
    except PostSlugConflict as exc:
        raise api_error(409, "POST_SLUG_EXISTS", "文章地址已存在") from exc
    except IntegrityError as exc:
        session.rollback()
        raise api_error(409, "POST_CONFLICT", "文章保存冲突，请检查内容后重试") from exc
    return to_post_detail(post)


@router.put("/{post_id}", response_model=PostDetail)
def update_admin_post(
    post_id: int,
    payload: PostUpsert,
    session: Annotated[Session, Depends(get_session)],
) -> PostDetail:
    post = get_post(session, post_id)
    if post is None:
        raise api_error(404, "POST_NOT_FOUND", "文章不存在")
    try:
        post = update_post(session, post, payload)
    except PostSlugConflict as exc:
        raise api_error(409, "POST_SLUG_EXISTS", "文章地址已存在") from exc
    except IntegrityError as exc:
        session.rollback()
        raise api_error(409, "POST_CONFLICT", "文章保存冲突，请检查内容后重试") from exc
    return to_post_detail(post)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_admin_post(
    post_id: int,
    session: Annotated[Session, Depends(get_session)],
) -> Response:
    post = get_post(session, post_id)
    if post is None:
        raise api_error(404, "POST_NOT_FOUND", "文章不存在")
    delete_post(session, post)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
