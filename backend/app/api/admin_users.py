from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_current_admin, verify_request_source
from app.api.params import DbId, PageParam, PageSizeParam
from app.core.errors import api_error
from app.db.session import SessionDep
from app.schemas.common import CleanText
from app.schemas.users import AdminUser, AdminUserListResponse, AdminUserUpdate
from app.services.users import (
    AdminProtected,
    UserNotFound,
    list_users,
    set_reader_active,
)

router = APIRouter(
    prefix="/admin/users",
    tags=["用户管理"],
    dependencies=[Depends(get_current_admin), Depends(verify_request_source)],
)


@router.get("", response_model=AdminUserListResponse)
def get_users(
    session: SessionDep,
    q: Annotated[CleanText, Query(max_length=100)] = "",
    status: Annotated[Literal["active", "disabled"] | None, Query()] = None,
    page: PageParam = 1,
    page_size: PageSizeParam = 20,
) -> AdminUserListResponse:
    active = None if status is None else status == "active"
    items, total = list_users(session, page, page_size, q=q, active=active)
    return AdminUserListResponse(items=items, total=total, page=page, page_size=page_size)


@router.put("/{user_id}", response_model=AdminUser)
def update_user(user_id: DbId, payload: AdminUserUpdate, session: SessionDep) -> AdminUser:
    """停用或启用普通用户；停用后对方的登录立即失效。"""
    try:
        return set_reader_active(session, user_id, active=payload.is_active)
    except UserNotFound as exc:
        raise api_error(404, "USER_NOT_FOUND", "用户不存在") from exc
    except AdminProtected as exc:
        raise api_error(
            409, "ADMIN_PROTECTED", "管理员账号不能在这里停用，请使用服务器上的命令行"
        ) from exc
