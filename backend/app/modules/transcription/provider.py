"""Speech provider adapter (SRS 10.3). Provider formats stop here."""

import uuid
from dataclasses import dataclass
from typing import Literal, Protocol


class TemporaryProviderError(Exception):
    pass


@dataclass
class Segment:
    start_ms: int
    end_ms: int
    speaker: str
    text: str
    confidence: float | None = None


class Provider(Protocol):
    name: str
    model: str
    location: str

    def submit(self, audio_path: str, language: str, speakers: int) -> str: ...
    def status(self, job_id: str) -> Literal["processing", "completed", "failed"]: ...
    def result(self, job_id: str) -> list[Segment]: ...


class SampleProvider:
    """Stand-in until the provider trial. Sends nothing anywhere."""

    name, model, location = "Sample provider", "sample-1", "This computer"

    def submit(self, audio_path: str, language: str, speakers: int) -> str:
        return f"sample-{uuid.uuid4()}"

    def status(self, job_id: str) -> Literal["processing", "completed", "failed"]:
        return "completed"

    def result(self, job_id: str) -> list[Segment]:
        note = "Sample text, not a transcription of your audio."
        return [Segment(0, 4000, "Speaker 1", note), Segment(4000, 8000, "Speaker 2", note)]


provider: Provider = SampleProvider()
