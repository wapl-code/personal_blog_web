from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_session
from app.main import app
from app.models import Site, User


@pytest.fixture
def api(monkeypatch):
    # 单元测试不读开发数据库。
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost/unused")
    session = Mock(spec=Session)
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: session)
    with TestClient(app) as client:
        yield client, session


@pytest.fixture
def auth_api(api, monkeypatch):
    client, session = api
    monkeypatch.setitem(
        app.dependency_overrides,
        get_current_user,
        lambda: User(
            id=1,
            email="tester@example.com",
            display_name="Tester",
            role="user",
        ),
    )
    return client, session


def test_health_does_not_require_db(api):
    client, session = api
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "message": "wapl 的小站后端在线"}
    session.get.assert_not_called()


def test_site_only_exposes_public_fields(auth_api):
    client, session = auth_api
    session.get.return_value = Site(id=1, title="测试", subtitle="Blog")
    assert client.get("/api/ready").json() == {"status": "ready"}
    assert client.get("/api/site").json() == {"title": "测试", "subtitle": "Blog"}


def test_site_requires_login(api):
    client, session = api
    response = client.get("/api/site")
    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "AUTH_REQUIRED"
    session.get.assert_not_called()


@pytest.mark.parametrize("path", ["/api/ready", "/api/site"])
def test_missing_site(auth_api, path):
    client, session = auth_api
    session.get.return_value = None
    assert client.get(path).status_code == 503


@pytest.mark.parametrize("path", ["/api/ready", "/api/site"])
def test_database_errors_are_not_exposed(auth_api, path):
    client, session = auth_api
    session.get.side_effect = SQLAlchemyError("private database details")
    response = client.get(path)
    assert response.status_code == 503
    assert "private database details" not in response.text


def test_unhandled_database_errors_return_safe_error(api):
    client, session = api
    session.scalar.side_effect = SQLAlchemyError("private database details")
    response = client.post(
        "/api/auth/login/password",
        json={"email": "user@example.com", "password": "password"},
        headers={"X-Requested-With": "XMLHttpRequest"},
    )
    assert response.status_code == 503
    assert response.json() == {
        "detail": {"code": "SERVICE_UNAVAILABLE", "message": "服务暂不可用"}
    }
    assert "private database details" not in response.text
