from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, verify_request_source
from app.api.system import load_site
from app.db.session import get_session
from app.models import Site
from app.schemas.site import SiteSettings, SiteSettingsUpdate
from app.services.site import site_settings_from_model, update_site_settings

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
    session: Annotated[Session, Depends(get_session)],
    site: Annotated[Site, Depends(load_site)],
) -> SiteSettings:
    updated = update_site_settings(session, site, payload)
    return site_settings_from_model(updated)
