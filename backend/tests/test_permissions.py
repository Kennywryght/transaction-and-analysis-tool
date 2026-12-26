import logging

import pytest
from fastapi.testclient import TestClient
from test_accounts import URL, client  # noqa: F401  (fixture)

from app.main import app

P = "/api/v1/projects"


def signed_in(email: str, caplog: pytest.LogCaptureFixture) -> TestClient:
    user = TestClient(app, base_url="https://testserver")
    body = {"email": email, "name": "U", "password": "a long test password"}
    with caplog.at_level(logging.WARNING, "app.mail"):
        user.post(f"{URL}/register", json=body)
    token = caplog.records[-1].getMessage().split("=")[-1]
    user.post(f"{URL}/verify", json={"token": token})
    assert user.post(f"{URL}/login", json=body).status_code == 204
    return user


def test_roles_and_removal(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:  # noqa: F811
    owner = signed_in("owner@example.com", caplog)
    other = signed_in("other@example.com", caplog)
    url = f"{P}/{owner.post(P, json={'title': 'Study'}).json()['id']}"

    assert client.get(url).status_code == 401
    assert other.get(url).status_code == 404
    assert other.get(P).json() == []

    for role in ("viewer", "analyst"):
        invite = {"email": "other@example.com", "role": role}
        owner.post(f"{url}/members", json=invite)
        assert other.get(url).json()["role"] == role
        assert other.get(f"{url}/members").status_code == 403
        assert other.post(f"{url}/members", json=invite).status_code == 403
        assert other.post(f"{url}/archive").status_code == 403
        assert other.delete(url).status_code == 403
        uid = next(m["user_id"] for m in owner.get(f"{url}/members").json() if m["role"] == role)
        assert owner.delete(f"{url}/members/{uid}").status_code == 204
        assert other.get(url).status_code == 404


def test_archive_delete_restore(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:  # noqa: F811
    owner = signed_in("owner@example.com", caplog)
    url = f"{P}/{owner.post(P, json={'title': 'Study'}).json()['id']}"
    invite = {"email": "new@example.com", "role": "viewer"}
    owner.post(f"{url}/members", json=invite)
    viewer = signed_in("new@example.com", caplog)
    assert viewer.get(url).status_code == 200

    owner.post(f"{url}/archive")
    assert owner.patch(url, json={"title": "X", "version": 1}).status_code == 409
    owner.delete(url)
    assert viewer.get(url).status_code == 404
    assert owner.post(f"{url}/restore").status_code == 204
    assert viewer.get(url).status_code == 200
