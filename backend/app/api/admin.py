from fastapi import APIRouter, Depends

from app.api.deps import get_current_admin
from app.db.session import SessionDep
from app.schemas.overview import AdminOverview
from app.services.overview import get_overview

router = APIRouter(
    prefix="/admin",
    tags=["后台"],
    dependencies=[Depends(get_current_admin)],
)


@router.get("/overview", response_model=AdminOverview)
def admin_overview(session: SessionDep) -> AdminOverview:
    return get_overview(session)
