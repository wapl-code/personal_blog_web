"""验证统一的错误格式、请求日志和生产环境设置。"""

import logging
import os

import pytest
from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import text
from sqlalchemy.exc import DataError, DBAPIError, IntegrityError

from app.core.config import Settings
from app.core.error_handlers import register_error_handlers
from app.core.logging import SafeFormatter
from app.main import create_app

UNUSED_DATABASE = "postgresql+psycopg://localhost/unused_test"


class Payload(BaseModel):
    title: str = Field(min_length=1, max_length=5)
    password: SecretStr = Field(min_length=8)
    media_ids: list[int] = Field(default=[], max_length=2)


router = APIRouter()


@router.post("/echo")
def echo(payload: Payload) -> str:
    return payload.title


@router.get("/crash")
def crash(token: str = "") -> None:
    raise RuntimeError("boom")


@router.get("/data-error")
def data_error() -> None:
    raise DataError("SELECT 1", {}, ValueError("secret value"))


@router.get("/database-error")
def database_error() -> None:
    raise IntegrityError("SELECT 1", {}, ValueError("secret value"))


@router.get("/items/{post_id}")
def item(post_id: int) -> int:
    return post_id


@router.get("/text-detail")
def text_detail() -> None:
    raise HTTPException(status_code=400, detail="Not translated")


@pytest.fixture
def client():
    # 不进入 lifespan，因此不会连接数据库，也不会改动日志设置。
    application = create_app(Settings(database_url=UNUSED_DATABASE))
    application.include_router(router, prefix="/api")
    return TestClient(application)


def test_validation_errors_name_the_field_without_echoing_input(client):
    response = client.post(
        "/api/echo",
        json={"title": "太长的标题文字", "password": "hunter2", "media_ids": [1, 2, 3]},
    )
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail == {
        "code": "VALIDATION_ERROR",
        "message": "标题：不能超过 5 个字符；密码：至少需要 8 个字符；图片：不能超过 2 项",
        "fields": [
            {"field": "title", "message": "不能超过 5 个字符"},
            {"field": "password", "message": "至少需要 8 个字符"},
            {"field": "media_ids", "message": "不能超过 2 项"},
        ],
    }

    response = client.get("/api/items/abc")
    assert response.status_code == 422
    assert response.json()["detail"]["message"] == "文章编号：必须是整数"


@pytest.mark.parametrize(
    "body",
    [
        '{"title": "\\ud800", "password": "long enough"}',
        '{"title": ',
        "[]",
        '{"\\ud800": 1}',
    ],
)
def test_unusual_bodies_never_cause_server_errors(client, body):
    response = client.post(
        "/api/echo", content=body, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "VALIDATION_ERROR"


def test_unhandled_errors_are_json_and_logged_without_query(client, caplog):
    with caplog.at_level(logging.INFO, logger="app"):
        response = client.get("/api/crash?token=private-token")
    assert response.status_code == 500
    assert response.json() == {
        "detail": {"code": "INTERNAL_ERROR", "message": "服务器内部错误，请稍后重试"}
    }
    assert response.headers["X-Request-ID"]
    messages = [record.getMessage() for record in caplog.records]
    assert "请求处理出错 GET /api/crash" in messages
    assert any(message.startswith("GET /api/crash 500 ") for message in messages)
    assert "private-token" not in caplog.text


def test_database_errors_are_mapped(client):
    response = client.get("/api/data-error")
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "INVALID_INPUT"

    response = client.get("/api/database-error")
    assert response.status_code == 503
    assert response.json()["detail"] == {
        "code": "SERVICE_UNAVAILABLE",
        "message": "服务暂不可用",
    }
    assert "secret value" not in response.text


def test_framework_errors_use_the_same_shape(client):
    for path, status_code, code in (
        ("/api/missing", 404, "NOT_FOUND"),
        ("/api/echo", 405, "METHOD_NOT_ALLOWED"),
        ("/api/text-detail", 400, "BAD_REQUEST"),
    ):
        response = client.get(path)
        assert response.status_code == status_code
        detail = response.json()["detail"]
        assert detail["code"] == code
        assert not detail["message"].isascii()


def test_request_id_is_reused_only_when_it_is_safe(client):
    given = "abcdef-12345678"
    response = client.get("/api/health", headers={"X-Request-ID": given})
    assert response.headers["X-Request-ID"] == given
    response = client.get("/api/health", headers={"X-Request-ID": "bad id !"})
    assert response.headers["X-Request-ID"] != "bad id !"


@pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="需要本地 PostgreSQL")
def test_logged_database_errors_do_not_contain_submitted_values(db_engine):
    # PostgreSQL 的错误说明会引用提交的内容，日志里只能留下错误码和约束名。
    def log_text(statement, **values):
        with pytest.raises(DBAPIError) as caught:
            with db_engine.begin() as connection:
                for _ in range(2):
                    connection.execute(text(statement), values)
        exc = caught.value
        return SafeFormatter().formatException((type(exc), exc, exc.__traceback__))

    logged = log_text(
        "INSERT INTO users (email, password_hash, display_name) VALUES (:email, 'x', 'x')",
        email="reader@example.com",
    )
    assert "sqlstate=23505" in logged
    assert "constraint=uq_users_email" in logged
    assert "reader@example.com" not in logged

    logged = log_text("SELECT CAST(:value AS integer)", value="private-text")
    assert "sqlstate=22P02" in logged
    assert "private-text" not in logged


def test_documentation_is_only_available_in_development():
    def status_of(app_env, path):
        settings = Settings(database_url=UNUSED_DATABASE, app_env=app_env)
        return TestClient(create_app(settings)).get(path).status_code

    for path in ("/docs", "/openapi.json"):
        assert status_of("development", path) == 200
        assert status_of("production", path) == 404


def test_configuration_warnings_do_not_block_http_deployments():
    def warnings(**values):
        return Settings(database_url=UNUSED_DATABASE, **values).configuration_warnings()

    assert warnings(app_env="development", allowed_origins="http://localhost:5173") == []
    assert (
        warnings(
            app_env="production",
            session_cookie_secure=True,
            allowed_origins="https://blog.example.com",
        )
        == []
    )
    found = " ".join(
        warnings(
            app_env="production",
            session_cookie_secure=False,
            allowed_origins="http://203.0.113.5,http://localhost:5173",
        )
    )
    assert "SESSION_COOKIE_SECURE" in found
    assert "本机地址" in found
    # 只说明问题，不带出配置内容。
    assert "203.0.113.5" not in found


def test_error_handlers_keep_headers():
    # Retry-After 等响应头不能在统一格式时丢失。
    application = FastAPI()
    register_error_handlers(application)

    @application.get("/limited")
    def limited() -> None:
        raise HTTPException(
            429, detail={"code": "RATE_LIMITED", "message": "稍后"}, headers={"Retry-After": "9"}
        )

    response = TestClient(application).get("/limited")
    assert response.headers["Retry-After"] == "9"
    assert response.json() == {"detail": {"code": "RATE_LIMITED", "message": "稍后"}}
