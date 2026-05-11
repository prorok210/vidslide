from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from pydantic import BaseModel


class TaskStage(StrEnum):
    PENDING = "PENDING"
    DOWNLOADING = "DOWNLOADING"
    EXTRACTING_AUDIO = "EXTRACTING_AUDIO"
    TRANSCRIBING = "TRANSCRIBING"
    SUMMARIZING = "SUMMARIZING"
    GENERATING_PPTX = "GENERATING_PPTX"
    COMPLETE = "COMPLETE"
    FAILED = "FAILED"


class PresentationTheme(StrEnum):
    CORPORATE = "corporate"
    CREATIVE = "creative"
    MINIMAL = "minimal"
    DARK = "dark"
    ACADEMIC = "academic"


class UploadResponse(BaseModel):
    task_id: str
    theme: str = "corporate"


class RutubeRequest(BaseModel):
    url: str
    theme: str = "corporate"


class YoutubeRequest(BaseModel):
    url: str
    theme: str = "corporate"


class TaskResult(BaseModel):
    summary: str
    pptx_download_url: str
    transcript: str


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    progress: int = 0
    stage: str = "PENDING"
    error: str | None = None
    result: TaskResult | None = None
    sub_stage: str | None = None
    detail: str | None = None


class HealthResponse(BaseModel):
    status: str = "ok"


@dataclass
class Slide:
    title: str
    bullet_points: list[str] = field(default_factory=list)
    image_url: str | None = None
    image_bytes: bytes | None = None
    notes: str | None = None
    image_prompt: str | None = None


@dataclass
class SlideContent:
    title: str
    slides: list[Slide] = field(default_factory=list)
    theme: str = "corporate"


@dataclass
class DownloadResult:
    video_path: str
    title: str
    duration: float


@dataclass
class TranscriptionResult:
    text: str
    segments: list[dict] = field(default_factory=list)
    duration: float = 0.0


class SessionData(BaseModel):
    task_ids: list[str]
    ip: str
