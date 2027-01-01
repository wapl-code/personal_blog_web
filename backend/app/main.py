"""wapl 的小站 · 后端入口。"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.account import router as account_router
from app.api.admin import router as admin_router
from app.api.admin_guestbook import router as admin_guestbook_router
from app.api.admin_home_slides import router as admin_home_slides_router
from app.api.admin_media import router as admin_media_router
from app.api.admin_moments import router as admin_moments_router
from app.api.admin_photo_wall import router as admin_photo_wall_router
from app.api.admin_posts import router as admin_posts_router
from app.api.admin_projects import router as admin_projects_router
from app.api.admin_site import router as admin_site_router
from app.api.admin_users import router as admin_users_router
from app.api.auth import router as auth_router
from app.api.guestbook import router as guestbook_router
from app.api.home_slides import router as home_slides_router
from app.api.media import router as media_router
from app.api.moments import router as moments_router
from app.api.music import router as music_router
from app.api.photo_wall import router as photo_wall_router
from app.api.posts import router as posts_router
from app.api.projects import router as projects_router
from app.api.system import router as system_router
from app.api.tags import router as tags_router
from app.core.config import Settings
from app.core.error_handlers import register_error_handlers
from app.core.logging import setup_logging
from app.core.middleware import RequestLogMiddleware
from app.db.session import create_db_engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    setup_logging(settings.log_level)
    for warning in settings.configuration_warnings():
        logger.warning("配置提醒：%s", warning)
    engine = create_db_engine(settings)
    app.state.engine = engine
    app.state.settings = settings
    try:
        yield
    finally:
        engine.dispose()


ROUTERS = (
    system_router,
    auth_router,
    admin_router,
    posts_router,
    tags_router,
    admin_posts_router,
    projects_router,
    admin_projects_router,
    media_router,
    admin_media_router,
    home_slides_router,
    admin_home_slides_router,
    music_router,
    photo_wall_router,
    admin_photo_wall_router,
    admin_site_router,
    moments_router,
    admin_moments_router,
    guestbook_router,
    admin_guestbook_router,
    admin_users_router,
    account_router,
)


def create_app(settings: Settings) -> FastAPI:
    # 接口文档只在开发环境提供；其余配置在启动时由 lifespan 读取。
    docs = (
        {"docs_url": None, "redoc_url": None, "openapi_url": None}
        if settings.app_env == "production"
        else {}
    )
    application = FastAPI(
        title="wapl 的小站 API",
        description="wapl 的小站后端接口",
        version="0.14.0",
        lifespan=lifespan,
        **docs,
    )
    register_error_handlers(application)
    application.add_middleware(RequestLogMiddleware)
    for router in ROUTERS:
        application.include_router(router, prefix="/api")
    return application


app = create_app(Settings())
