from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.exc import IntegrityError

from app.api.deps import get_current_admin, verify_request_source
from app.api.params import DbId, PageParam, PageSizeParam
from app.core.errors import api_error
from app.db.session import SessionDep
from app.schemas.moments import (
    MomentListResponse,
    MomentSummary,
    MomentUpsert,
)
from app.services.moments import (
    MomentEmpty,
    MomentImageDuplicate,
    MomentImageLimitExceeded,
    MomentMediaNotFound,
    MomentStale,
    create_moment,
    delete_moment,
    get_moment,
    list_moments,
    to_moment_summary,
    update_moment,
)

router = APIRouter(
    prefix="/admin/moments",
    tags=["动态管理"],
    dependencies=[Depends(get_current_admin), Depends(verify_request_source)],
)


def _raise_moment_error(exc: Exception) -> None:
    if isinstance(exc, MomentEmpty):
        raise api_error(400, "MOMENT_EMPTY", "动态内容不能为空") from exc
    if isinstance(exc, MomentImageLimitExceeded):
        raise api_error(
            400, "MOMENT_IMAGE_LIMIT_EXCEEDED", "每条动态最多支持 9 张图片"
        ) from exc
    if isinstance(exc, MomentImageDuplicate):
        raise api_error(
            400, "MOMENT_IMAGE_DUPLICATE", "动态里有重复的图片"
        ) from exc
    if isinstance(exc, MomentMediaNotFound):
        raise api_error(
            404, "MEDIA_NOT_FOUND", "动态里有图片已经不存在，请重新选择"
        ) from exc
    raise exc


@router.get("", response_model=MomentListResponse)
def get_admin_moments(
    session: SessionDep,
    page: PageParam = 1,
    page_size: PageSizeParam = 10,
) -> MomentListResponse:
    items, total = list_moments(session, page, page_size, include_future=True)
    return MomentListResponse(
        items=[to_moment_summary(moment) for moment in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{moment_id}", response_model=MomentSummary)
def get_admin_moment(
    moment_id: DbId,
    session: SessionDep,
) -> MomentSummary:
    moment = get_moment(session, moment_id)
    if moment is None:
        raise api_error(404, "MOMENT_NOT_FOUND", "动态不存在")
    return to_moment_summary(moment)


@router.post(
    "", response_model=MomentSummary, status_code=status.HTTP_201_CREATED
)
def create_admin_moment(
    payload: MomentUpsert,
    session: SessionDep,
) -> MomentSummary:
    try:
        moment = create_moment(session, payload)
    except (
        MomentEmpty,
        MomentImageLimitExceeded,
        MomentImageDuplicate,
        MomentMediaNotFound,
    ) as exc:
        _raise_moment_error(exc)
    except IntegrityError as exc:
        session.rollback()
        raise api_error(
            409, "MOMENT_CONFLICT", "动态保存冲突，请检查内容后重试"
        ) from exc
    return to_moment_summary(moment)


@router.put("/{moment_id}", response_model=MomentSummary)
def update_admin_moment(
    moment_id: DbId,
    payload: MomentUpsert,
    session: SessionDep,
) -> MomentSummary:
    moment = get_moment(session, moment_id, for_update=True)
    if moment is None:
        raise api_error(404, "MOMENT_NOT_FOUND", "动态不存在")
    try:
        moment = update_moment(session, moment, payload)
    except MomentStale as exc:
        raise api_error(
            409, "MOMENT_STALE", "动态已在别处更新，请先查看最新版本"
        ) from exc
    except (
        MomentEmpty,
        MomentImageLimitExceeded,
        MomentImageDuplicate,
        MomentMediaNotFound,
    ) as exc:
        _raise_moment_error(exc)
    except IntegrityError as exc:
        session.rollback()
        raise api_error(
            409, "MOMENT_CONFLICT", "动态保存冲突，请检查内容后重试"
        ) from exc
    return to_moment_summary(moment)


@router.delete("/{moment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_admin_moment(
    moment_id: DbId,
    session: SessionDep,
) -> Response:
    moment = get_moment(session, moment_id, for_update=True)
    if moment is None:
        raise api_error(404, "MOMENT_NOT_FOUND", "动态不存在")
    delete_moment(session, moment)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
