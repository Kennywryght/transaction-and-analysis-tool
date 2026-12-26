import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.modules.health import service

client = TestClient(app)


def test_live_returns_ok_and_request_id() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.headers["X-Request-ID"]


@pytest.mark.parametrize(("database", "status"), [(True, 200), (False, 503)])
def test_ready_reflects_dependencies(
    monkeypatch: pytest.MonkeyPatch, database: bool, status: int
) -> None:
    monkeypatch.setattr(service, "check_database", lambda: database)
    monkeypatch.setattr(service, "check_redis", lambda: True)
    assert client.get("/api/v1/health/ready").status_code == status
