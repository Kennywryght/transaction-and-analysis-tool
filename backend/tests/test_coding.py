from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_accounts import client  # noqa: F401  (fixture)
from test_permissions import P, signed_in
from test_uploads import API, META

from app.core.config import get_settings


def test_coding_follows_edits(client: TestClient, caplog: pytest.LogCaptureFixture,  # noqa: F811
                              monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(get_settings(), "media_dir", str(tmp_path))
    monkeypatch.setattr(get_settings(), "run_jobs_inline", True)
    owner = signed_in("owner@example.com", caplog)
    pid = owner.post(P, json={"title": "S"}).json()["id"]
    rid = owner.post(f"{P}/{pid}/uploads", json={**META, "size": 8}).json()["id"]
    owner.put(f"{API}/uploads/{rid}/parts/0", content=b"OggS1234")
    owner.post(f"{API}/uploads/{rid}/complete")
    owner.post(f"{API}/recordings/{rid}/transcriptions")
    result = owner.get(f"{API}/recordings/{rid}/transcription").json()
    tid, sid = result["transcript_id"], result["segments"][0]["id"]
    codes = f"{P}/{pid}/codes"
    cost = owner.post(codes, json={"name": "Cost"}).json()["id"]
    other = owner.post(codes, json={"name": "Money"}).json()["id"]
    segment = f"{API}/transcripts/{tid}/segments/{sid}"
    owner.patch(segment, json={"text": "we lack bus fare", "speaker": "P01", "version": 1})
    ref = {"transcript_id": tid, "segment_id": sid, "code_id": cost, "start": 8, "end": 16}
    assert owner.post(f"{API}/coding-references", json=ref).status_code == 201

    def current() -> dict[str, object]:
        return owner.get(f"{API}/transcripts/{tid}/references").json()["references"][0]

    owner.patch(segment, json={"text": "Often we lack bus fare", "speaker": "P01", "version": 2})
    assert (current()["start"], current()["flagged"]) == (14, False)
    owner.post(f"{segment}/split", json={"offset": 14, "version": 3})
    assert current()["segment_id"] != sid and not current()["flagged"]
    assert owner.post(f"{codes}/{cost}/merge/{other}").status_code == 204
    assert current()["code_id"] == other
    owner.post(f"{codes}/{cost}/restore")
    assert current()["code_id"] == cost
    part = owner.get(f"{API}/recordings/{rid}/transcription").json()["segments"][1]
    owner.patch(f"{API}/transcripts/{tid}/segments/{part['id']}",
                json={"text": "removed", "speaker": "P01", "version": part["version"]})
    assert current()["flagged"]
    project = f"{P}/{pid}"
    theme = owner.post(f"{project}/themes", json={"name": "Barriers", "code_ids": [cost]}).json()
    assert len(owner.get(f"{project}/themes/{theme['id']}/passages").json()) == 1
    memo = {"target_type": "theme", "target_id": theme["id"], "body": "Rainy season"}
    assert owner.post(f"{project}/memos", json=memo).status_code == 201
    assert owner.post(f"{project}/memos", json={**memo, "target_id": pid}).status_code == 404
    assert len(owner.get(f"{project}/search", params={"q": "often"}).json()) == 1
    assert owner.get(f"{project}/search", params={"q": "%%"}).json() == []
    report = owner.post(f"{project}/reports", json={"title": "Findings"}).json()["id"]
    url = f"{project}/reports/{report}"
    quote = owner.get(f"{project}/themes/{theme['id']}/passages").json()[0]
    body = {"title": "Findings", "version": 1,
            "sections": [{"heading": "Results", "quotes": [quote["id"]]}]}
    assert owner.put(url, json=body).status_code == 204
    assert owner.post(f"{url}/approve").status_code == 409  # quotation needs review
    body = {**body, "version": 2, "sections": [{"heading": "Results", "quotes": []}]}
    owner.put(url, json=body)
    owner.post(f"{project}/members", json={"email": "v@example.com", "role": "viewer"})
    viewer = signed_in("v@example.com", caplog)
    assert viewer.get(url).status_code == 404
    assert owner.post(f"{url}/approve").status_code == 204
    assert viewer.get(url).json()["content"]["title"] == "Findings"
    assert viewer.get(f"{url}/export.docx").status_code == 403
    assert owner.get(f"{url}/export.docx").content.startswith(b"PK")
    case = {"pseudonym": "P01", "attributes": {"district": "Lilongwe"},
            "links": [{"recording_id": rid}]}
    assert owner.post(f"{project}/cases", json=case).status_code == 201
    assert owner.post(f"{project}/cases", json=case).status_code == 409
    assert owner.get(f"{project}/frequency").json()[0]["cases"] == 1
    exported = owner.get(f"{url}/export.pdf")  # 503 where Pango is not installed
    assert exported.status_code == 503 or exported.content.startswith(b"%PDF")
    assert owner.get(f"{project}/frequency").json()[0]["references"] == 1
    assert signed_in("x@example.com", caplog).get(codes).status_code == 404
