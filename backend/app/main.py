"""wapl 的小站 · 后端入口。"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.system import router as system_router
from app.core.config import Settings
from app.db.session import create_db_engine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    engine = create_db_engine(settings)
    app.state.engine = engine
    app.state.settings = settings
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(
    title="wapl 的小站 API",
    description="wapl 的小站后端接口",
    version="0.4.0",
    lifespan=lifespan,
)


@app.exception_handler(SQLAlchemyError)
async def database_error_handler(
    request: Request, exc: SQLAlchemyError
) -> JSONResponse:
    logger.error("数据库操作失败 (%s) %s", type(exc).__name__, request.url.path)
    return JSONResponse(
        status_code=503,
        content={"detail": {"code": "SERVICE_UNAVAILABLE", "message": "服务暂不可用"}},
    )


app.include_router(system_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
