"""wapl 的小站 · 后端入口。

FastAPI 应用从这里启动：uvicorn app.main:app --reload --port 8000
"""

from fastapi import FastAPI

app = FastAPI(
    title="wapl 的小站 API",
    description="个人博客后端接口",
    version="0.1.0",
)


@app.get("/api/health", tags=["系统"])
def health_check():
    """健康检查：用来确认后端服务在线。"""
    return {"status": "ok", "message": "wapl 的小站后端在线"}
