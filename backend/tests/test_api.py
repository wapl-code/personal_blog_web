from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.main import app
from app.models import Site


@pytest.fixture
def api(monkeypatch):
    # 单元测试不读开发数据库。
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost/unused")
    session = Mock(spec=Session)
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: session)
    with TestClient(app) as client:
        yield client, session


def test_health_does_not_require_db(api):
    client, session = api
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "message": "wapl 的小站后端在线"}
    session.get.assert_not_called()


def test_site_only_exposes_public_fields(api):
    client, session = api
    session.get.return_value = Site(id=1, title="测试", subtitle="Blog")
    assert client.get("/api/ready").json() == {"status": "ready"}
    assert client.get("/api/site").json() == {"title": "测试", "subtitle": "Blog"}


@pytest.mark.parametrize("path", ["/api/ready", "/api/site"])
def test_missing_site(api, path):
    client, session = api
    session.get.return_value = None
    assert client.get(path).status_code == 503


@pytest.mark.parametrize("path", ["/api/ready", "/api/site"])
def test_database_errors_are_not_exposed(api, path):
    client, session = api
    session.get.side_effect = SQLAlchemyError("private database details")
    response = client.get(path)
    assert response.status_code == 503
    assert "private database details" not in response.text
