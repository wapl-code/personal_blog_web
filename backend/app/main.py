"""wapl 的小站 · 后端入口。"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.system import router
from app.core.config import Settings
from app.db.session import create_db_engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = create_db_engine(Settings())
    app.state.engine = engine
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(
    title="wapl 的小站 API",
    description="个人博客后端接口",
    version="0.2.0",
    lifespan=lifespan,
)
app.include_router(router, prefix="/api")
