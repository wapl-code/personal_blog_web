from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.exc import IntegrityError

from app.api.deps import get_current_admin, verify_request_source
from app.api.params import DbId, PageParam, PageSizeParam
from app.core.errors import api_error
from app.db.session import SessionDep
from app.schemas.common import CleanText
from app.schemas.posts import (
    PostDetail,
    PostListResponse,
    PostRevisionDetail,
    PostRevisionListResponse,
    PostStatus,
    PostUpsert,
)
from app.services.post_revisions import get_revision, list_revisions
from app.services.posts import (
    PostSlugConflict,
    PostStale,
    create_post,
    delete_post,
    get_post,
    list_admin_posts,
    to_post_detail,
    update_post,
)

router = APIRouter(
    prefix="/admin/posts",
    tags=["文章管理"],
    dependencies=[Depends(get_current_admin), Depends(verify_request_source)],
)


@router.get("", response_model=PostListResponse)
def get_admin_posts(
    session: SessionDep,
    q: Annotated[CleanText, Query(max_length=100)] = "",
    status_filter: Annotated[PostStatus | None, Query(alias="status")] = None,
    page: PageParam = 1,
    page_size: PageSizeParam = 10,
) -> PostListResponse:
    items, total = list_admin_posts(session, page, page_size, q=q, status=status_filter)
    return PostListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{post_id}", response_model=PostDetail)
def get_admin_post(
    post_id: DbId,
    session: SessionDep,
) -> PostDetail:
    post = get_post(session, post_id)
    if post is None:
        raise api_error(404, "POST_NOT_FOUND", "文章不存在")
    return to_post_detail(session, post)


@router.get("/{post_id}/revisions", response_model=PostRevisionListResponse)
def get_post_revisions(post_id: DbId, session: SessionDep) -> PostRevisionListResponse:
    """最近被覆盖的版本，新的在前；文章不存在时为空。"""
    return PostRevisionListResponse(items=list_revisions(session, post_id))


@router.get("/{post_id}/revisions/{revision_id}", response_model=PostRevisionDetail)
def get_post_revision(
    post_id: DbId, revision_id: DbId, session: SessionDep
) -> PostRevisionDetail:
    revision = get_revision(session, post_id, revision_id)
    if revision is None:
        raise api_error(404, "REVISION_NOT_FOUND", "这个历史版本已经不在了")
    return revision


@router.post("", response_model=PostDetail, status_code=status.HTTP_201_CREATED)
def create_admin_post(
    payload: PostUpsert,
    session: SessionDep,
) -> PostDetail:
    try:
        post = create_post(session, payload)
    except PostSlugConflict as exc:
        raise api_error(409, "POST_SLUG_EXISTS", "文章地址已存在") from exc
    except IntegrityError as exc:
        session.rollback()
        raise api_error(409, "POST_CONFLICT", "文章保存冲突，请检查内容后重试") from exc
    return to_post_detail(session, post)


@router.put("/{post_id}", response_model=PostDetail)
def update_admin_post(
    post_id: DbId,
    payload: PostUpsert,
    session: SessionDep,
) -> PostDetail:
    post = get_post(session, post_id, for_update=True)
    if post is None:
        raise api_error(404, "POST_NOT_FOUND", "文章不存在")
    try:
        post = update_post(session, post, payload)
    except PostStale as exc:
        raise api_error(409, "POST_STALE", "文章已在别处更新，请先查看最新版本") from exc
    except PostSlugConflict as exc:
        raise api_error(409, "POST_SLUG_EXISTS", "文章地址已存在") from exc
    except IntegrityError as exc:
        session.rollback()
        raise api_error(409, "POST_CONFLICT", "文章保存冲突，请检查内容后重试") from exc
    return to_post_detail(session, post)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_admin_post(
    post_id: DbId,
    session: SessionDep,
) -> Response:
    post = get_post(session, post_id, for_update=True)
    if post is None:
        raise api_error(404, "POST_NOT_FOUND", "文章不存在")
    delete_post(session, post)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
