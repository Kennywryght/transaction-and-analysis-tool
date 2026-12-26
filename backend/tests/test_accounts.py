import logging
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import StaticPool, create_engine
from sqlalchemy.orm import Session

from app.core.db import Base, get_session
from app.main import app

USER = {"email": "a@example.com", "name": "A", "password": "correct horse battery"}
URL = "/api/v1/auth"


@pytest.fixture
def client() -> Iterator[TestClient]:
    engine = create_engine("sqlite://", poolclass=StaticPool,
                           connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)

    def session() -> Iterator[Session]:
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_session] = session
    yield TestClient(app, base_url="https://testserver")
    app.dependency_overrides.clear()


def register(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING, "app.mail"):
        assert client.post(f"{URL}/register", json=USER).status_code == 202
    token = caplog.records[-1].getMessage().split("=")[-1]
    assert client.post(f"{URL}/verify", json={"token": token}).status_code == 204


def test_sign_in_rotate_and_sign_out(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    register(client, caplog)
    assert client.post(f"{URL}/login", json=USER).status_code == 204
    old = client.cookies["refresh"]
    assert client.get(f"{URL}/me").json()["email"] == USER["email"]
    assert client.post(f"{URL}/refresh").status_code == 204
    assert client.cookies["refresh"] != old
    assert client.post(f"{URL}/logout").status_code == 204
    assert client.get(f"{URL}/me").status_code == 401


def test_unverified_user_cannot_sign_in(client: TestClient) -> None:
    client.post(f"{URL}/register", json=USER)
    assert client.post(f"{URL}/login", json=USER).status_code == 403


def test_repeated_failures_are_blocked(client: TestClient) -> None:
    bad = {"email": USER["email"], "password": "wrong password here"}
    codes = [client.post(f"{URL}/login", json=bad).status_code for _ in range(4)]
    assert codes == [401, 401, 401, 429]


def test_reset_ends_sessions_and_token_is_single_use(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    register(client, caplog)
    client.post(f"{URL}/login", json=USER)
    with caplog.at_level(logging.WARNING, "app.mail"):
        client.post(f"{URL}/password-reset", json=USER)
    token = caplog.records[-1].getMessage().split("=")[-1]
    body = {"token": token, "password": "a new long password"}
    assert client.post(f"{URL}/password-reset/confirm", json=body).status_code == 204
    assert client.get(f"{URL}/me").status_code == 401
    assert client.post(f"{URL}/password-reset/confirm", json=body).status_code == 400


def test_foreign_origin_is_blocked(client: TestClient) -> None:
    headers = {"Origin": "https://evil.example"}
    assert client.post(f"{URL}/register", json=USER, headers=headers).status_code == 403


def test_malformed_email_is_rejected(client: TestClient) -> None:
    body = {**USER, "email": "{&x_s@b(^6~/LP*6"}
    assert client.post(f"{URL}/register", json=body).status_code == 422
