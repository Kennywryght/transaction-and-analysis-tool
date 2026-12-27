import io
import zipfile
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from test_accounts import client  # noqa: F401  (fixture)
from test_permissions import P, signed_in
from test_uploads import API, META

from app.core.config import get_settings
from app.modules.audit.service import action_for


def test_export_is_redacted(client: TestClient, caplog: pytest.LogCaptureFixture,  # noqa: F811
                            monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(get_settings(), "media_dir", str(tmp_path))
    monkeypatch.setattr(get_settings(), "run_jobs_inline", True)
    monkeypatch.setattr(get_settings(), "redaction_key", Fernet.generate_key().decode())
    owner = signed_in("owner@example.com", caplog)
    pid = owner.post(P, json={"title": "S"}).json()["id"]
    meta = {**META, "title": "Talk with Chikondi", "size": 8}
    rid = owner.post(f"{P}/{pid}/uploads", json=meta).json()["id"]
    owner.put(f"{API}/uploads/{rid}/parts/0", content=b"OggS1234")
    owner.post(f"{API}/uploads/{rid}/complete")
    owner.post(f"{API}/recordings/{rid}/transcriptions")
    result = owner.get(f"{API}/recordings/{rid}/transcription").json()
    base = f"{API}/transcripts/{result['transcript_id']}"
    first = result["segments"][0]
    owner.patch(f"{base}/segments/{first['id']}",
                json={"text": "CHIKONDI said hello", "speaker": "Chikondi", "version": 1})
    owner.post(f"{P}/{pid}/members", json={"email": "a@example.com", "role": "analyst"})
    analyst = signed_in("a@example.com", caplog)
    swap = {"original": "Chikondi", "replacement": "P01"}
    assert analyst.post(f"{base}/redactions", json=swap).status_code == 204
    assert analyst.get(f"{base}/redactions").status_code == 403
    exported = analyst.get(f"{base}/export.txt").text
    assert "chikondi" not in exported.lower() and "P01 said hello" in exported
    assert owner.get(f"{base}/redactions").json()[0]["original"] == "Chikondi"

    zipped = owner.get(f"{P}/{pid}/export.zip")
    with zipfile.ZipFile(io.BytesIO(zipped.content)) as archive:
        assert "chikondi" not in archive.read("project.json").decode().lower()
        assert any(n.startswith("audio/") for n in archive.namelist())
    assert analyst.get(f"{P}/{pid}/export.zip").status_code == 403
    assert owner.get(f"{API}/admin/audit").status_code == 403
    actions = [action_for("GET", f"{base}/export.txt"), action_for("POST", f"{API}/auth/login")]
    assert actions == ["export", "sign_in"]
