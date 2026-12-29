import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import get_optional_user, get_settings, require_reader
from app.core.config import Settings
from app.core.errors import api_error
from app.db.session import SessionDep
from app.models import Site, User
from app.schemas.site import PublicSiteInfo, SiteSettings
from app.services.reading import PUBLIC_SECTIONS
from app.services.site import (
    anonymous_site_settings,
    public_site_info,
    site_settings_from_model,
)

router = APIRouter(tags=["系统"])
logger = logging.getLogger(__name__)


def load_site(session: SessionDep) -> Site:
    # 读取初始站点记录，同步检查数据库连接、迁移和初始化数据。
    try:
        site = session.get(Site, 1)
    except SQLAlchemyError as exc:
        logger.error("读取站点信息失败", exc_info=exc)
        raise api_error(503, "SERVICE_UNAVAILABLE", "数据库暂不可用") from exc
    if site is None:
        raise api_error(503, "SITE_NOT_READY", "站点尚未初始化")
    return site


@router.get("/health")
def health_check():
    """检查 API 进程是否在线，不访问数据库。"""
    return {"status": "ok", "message": "wapl 的小站后端在线"}


@router.get("/ready", dependencies=[Depends(load_site)])
def readiness():
    """确认数据库可用且站点配置已初始化。"""
    return {"status": "ready"}


@router.get("/site/public", response_model=PublicSiteInfo)
def public_site(
    site: Annotated[Site, Depends(load_site)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> PublicSiteInfo:
    """登录页和公开阅读需要的最小信息，不需要登录。"""
    return public_site_info(site, registration_enabled=settings.registration_enabled)


@router.get(
    "/site",
    response_model=SiteSettings,
    dependencies=[Depends(require_reader(*PUBLIC_SECTIONS))],
)
def site_info(
    user: Annotated[User | None, Depends(get_optional_user)],
    site: Annotated[Site, Depends(load_site)],
) -> SiteSettings:
    """登录用户看到完整设置；访客只有在公开了某个栏目后才能读取。"""
    return anonymous_site_settings(site) if user is None else site_settings_from_model(site)
