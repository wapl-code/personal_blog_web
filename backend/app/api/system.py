import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_session
from app.models import Site, User

router = APIRouter(tags=["系统"])
logger = logging.getLogger(__name__)


class SiteInfo(BaseModel):
    title: str
    subtitle: str


def load_site(session: Annotated[Session, Depends(get_session)]) -> Site:
    # 读取初始站点记录，同步检查数据库连接、迁移和初始化数据。
    try:
        site = session.get(Site, 1)
    except SQLAlchemyError as exc:
        logger.error("读取站点信息失败 (%s)", type(exc).__name__)
        raise HTTPException(503, "数据库暂不可用") from exc
    if site is None:
        raise HTTPException(503, "站点尚未初始化")
    return site


@router.get("/health")
def health_check():
    """检查 API 进程是否在线，不访问数据库。"""
    return {"status": "ok", "message": "wapl 的小站后端在线"}


@router.get("/ready", dependencies=[Depends(load_site)])
def readiness():
    """确认数据库可用且站点配置已初始化。"""
    return {"status": "ready"}


@router.get("/site")
def site_info(
    _current_user: Annotated[User, Depends(get_current_user)],
    site: Annotated[Site, Depends(load_site)],
) -> SiteInfo:
    """返回登录用户可见的站点信息。"""
    return SiteInfo(title=site.title, subtitle=site.subtitle)
