from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_accounts import client  # noqa: F401  (fixture)
from test_permissions import P, signed_in

from app.core.config import get_settings
from app.modules.media import service

API = "/api/v1"
META = {"title": "Interview", "recorded_on": "2026-12-01", "language": "Chichewa",
        "speakers": 2, "consent": True}


@pytest.fixture(autouse=True)
def small_parts(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(service, "PART_SIZE", 8)
    monkeypatch.setattr(get_settings(), "media_dir", str(tmp_path))


def test_resume_complete_and_access(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:  # noqa: F811
    owner = signed_in("owner@example.com", caplog)
    pid = owner.post(P, json={"title": "S"}).json()["id"]
    audio = b"OggS" + b"0123456789"
    body = {**META, "size": len(audio)}
    start = f"{P}/{pid}/uploads"
    assert owner.post(start, json={**body, "consent": False}).status_code == 422
    rid = owner.post(start, json=body).json()["id"]
    url = f"{API}/uploads/{rid}"

    assert owner.put(f"{url}/parts/0", content=audio[:8]).status_code == 204
    assert owner.post(f"{url}/complete").status_code == 409
    assert owner.get(url).json()["received"] == [0]
    assert owner.put(f"{url}/parts/1", content=audio[8:]).status_code == 204
    assert owner.post(f"{url}/complete").json()["ready"]
    assert owner.post(f"{url}/complete").status_code == 200
    assert owner.get(f"{API}/recordings/{rid}/playback").content == audio

    other = signed_in("other@example.com", caplog)
    assert other.get(f"{API}/recordings/{rid}/playback").status_code == 404
    owner.post(f"{P}/{pid}/members", json={"email": "other@example.com", "role": "viewer"})
    assert other.get(f"{API}/recordings/{rid}/playback").status_code == 403


def test_non_audio_is_rejected(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:  # noqa: F811
    owner = signed_in("owner@example.com", caplog)
    pid = owner.post(P, json={"title": "S"}).json()["id"]
    rid = owner.post(f"{P}/{pid}/uploads", json={**META, "size": 5}).json()["id"]
    owner.put(f"{API}/uploads/{rid}/parts/0", content=b"hello")
    assert owner.post(f"{API}/uploads/{rid}/complete").status_code == 415
