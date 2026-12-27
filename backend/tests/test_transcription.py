from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_accounts import client  # noqa: F401  (fixture)
from test_permissions import P, signed_in
from test_uploads import API, META

from app.core.config import get_settings
from app.modules.transcription.provider import TemporaryProviderError, provider


def test_fail_retry_and_complete(client: TestClient, caplog: pytest.LogCaptureFixture,  # noqa: F811
                                 monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(get_settings(), "media_dir", str(tmp_path))
    monkeypatch.setattr(get_settings(), "run_jobs_inline", True)
    owner = signed_in("owner@example.com", caplog)
    pid = owner.post(P, json={"title": "S"}).json()["id"]
    rid = owner.post(f"{P}/{pid}/uploads", json={**META, "size": 8}).json()["id"]
    owner.put(f"{API}/uploads/{rid}/parts/0", content=b"OggS1234")
    owner.post(f"{API}/uploads/{rid}/complete")
    url = f"{API}/recordings/{rid}"

    def down(*_: object) -> str:
        raise TemporaryProviderError

    with monkeypatch.context() as patch:
        patch.setattr(provider, "submit", down)
        owner.post(f"{url}/transcriptions")
    assert owner.get(f"{url}/transcription").json()["status"] == "failed"
    assert owner.post(f"{url}/transcriptions").status_code == 202
    result = owner.get(f"{url}/transcription").json()
    assert result["status"] == "completed" and len(result["segments"]) == 2
    assert owner.post(f"{url}/transcriptions").status_code == 409
    seg = result["segments"][0]
    base = f"{API}/transcripts/{result['transcript_id']}"
    change = {"text": "Corrected words", "speaker": "P01", "version": 1}
    assert owner.patch(f"{base}/segments/{seg['id']}", json=change).json() == {"version": 2}
    assert owner.patch(f"{base}/segments/{seg['id']}", json=change).status_code == 409
    split = {"offset": 9, "version": 2}
    assert owner.post(f"{base}/segments/{seg['id']}/split", json=split).status_code == 204
    parts = owner.get(f"{url}/transcription").json()["segments"]
    merge = {"version": parts[0]["version"], "next_version": parts[1]["version"]}
    assert owner.post(f"{base}/segments/{seg['id']}/merge-next", json=merge).status_code == 204
    assert len(owner.get(f"{base}/segments/{seg['id']}/history").json()) == 3
    assert signed_in("x@example.com", caplog).get(f"{url}/transcription").status_code == 404
