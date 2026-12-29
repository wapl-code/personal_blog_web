from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_current_admin, verify_request_source
from app.api.system import load_site
from app.core.errors import api_error
from app.db.session import SessionDep
from app.models import Site
from app.schemas.site import SiteSettings, SiteSettingsUpdate
from app.services.site import SiteStale, site_settings_from_model, update_site_settings

router = APIRouter(
    prefix="/admin/site",
    tags=["站点设置"],
    dependencies=[Depends(get_current_admin), Depends(verify_request_source)],
)


@router.get("", response_model=SiteSettings)
def get_admin_site(
    site: Annotated[Site, Depends(load_site)],
) -> SiteSettings:
    return site_settings_from_model(site)


@router.put("", response_model=SiteSettings)
def update_admin_site(
    payload: SiteSettingsUpdate,
    session: SessionDep,
    site: Annotated[Site, Depends(load_site)],
) -> SiteSettings:
    try:
        updated = update_site_settings(session, site, payload)
    except SiteStale as exc:
        raise api_error(409, "SITE_STALE", "站点设置已在别处更新，请先查看最新内容") from exc
    return site_settings_from_model(updated)
