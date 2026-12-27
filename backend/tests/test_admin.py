import pytest
from fastapi.testclient import TestClient
from test_accounts import URL, client  # noqa: F401  (fixture)
from test_permissions import P, signed_in

API = "/api/v1"


def test_profile_limits_and_deletion(client: TestClient,  # noqa: F811
                                     caplog: pytest.LogCaptureFixture) -> None:
    user = signed_in("u@example.com", caplog)
    profile = {"name": "New", "language": "ny", "timezone": "Africa/Blantyre"}
    assert user.patch(f"{API}/account", json=profile).status_code == 204
    assert user.get(f"{URL}/me").json()["name"] == "New"
    assert user.get(f"{API}/admin/users").status_code == 403
    assert user.get(f"{API}/account/usage").json()["storage_mb"] == 0
    user.post(P, json={"title": "S"})
    wrong = {"password": "not the password"}
    assert user.post(f"{API}/account/delete", json=wrong).status_code == 403
    right = {"password": "a long test password"}
    assert user.post(f"{API}/account/delete", json=right).status_code == 204
    assert user.get(f"{URL}/me").status_code == 401
    login = {"email": "u@example.com", **right}
    assert user.post(f"{URL}/login", json=login).status_code == 403
