from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.deps import get_current_admin
from app.models import User

router = APIRouter(prefix="/admin", tags=["后台"])


class AdminOverview(BaseModel):
    status: str
    message: str


@router.get("/overview", response_model=AdminOverview)
def admin_overview(
    _admin: Annotated[User, Depends(get_current_admin)],
) -> AdminOverview:
    return AdminOverview(status="ok", message="管理员权限验证通过")
