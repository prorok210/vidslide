from __future__ import annotations

import json
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse

from app.config import settings
from app.models import HealthResponse, TaskResult, TaskStatusResponse, UploadResponse, YouTubeRequest
from app.services.youtube import validate_youtube_url

router = APIRouter()


def _loads(value: bytes | str | None) -> dict[str, object] | None:
    if value is None:
        return None
    if isinstance(value, bytes):
        value = value.decode("utf-8")
    return json.loads(value)


def _as_str(value: object, default: str = "") -> str:
    return value if isinstance(value, str) else default


def _as_int(value: object, default: int = 0) -> int:
    return value if isinstance(value, int) else default


def _as_optional_str(value: object) -> str | None:
    return value if isinstance(value, str) else None


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.post("/tasks/upload", response_model=UploadResponse, status_code=202)
async def upload_task(request: Request, file: UploadFile) -> UploadResponse:
    content = await file.read()
    max_size_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_size_bytes:
        raise HTTPException(status_code=413, detail="File too large")

    task_id = str(uuid.uuid4())
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(file.filename or "").suffix
    saved_path = upload_dir / f"{task_id}{ext}"
    saved_path.write_bytes(content)

    await request.app.state.redis_pool.enqueue_job(
        "process_video",
        task_id,
        "upload",
        str(saved_path),
        file.filename,
    )
    return UploadResponse(task_id=task_id)


@router.post("/tasks/youtube", response_model=UploadResponse, status_code=202)
async def youtube_task(request: Request, payload: YouTubeRequest) -> UploadResponse:
    if not validate_youtube_url(payload.url):
        raise HTTPException(status_code=422, detail="Invalid YouTube URL")

    task_id = str(uuid.uuid4())
    await request.app.state.redis_pool.enqueue_job(
        "process_video",
        task_id,
        "youtube",
        payload.url,
    )
    return UploadResponse(task_id=task_id)


@router.get("/tasks/{task_id}/status", response_model=TaskStatusResponse)
async def task_status(request: Request, task_id: str) -> TaskStatusResponse:
    pool = request.app.state.redis_pool

    progress = _loads(await pool.get(f"vidslide:task:{task_id}"))
    if progress is not None:
        stage = _as_str(progress.get("stage"), "PENDING")
        return TaskStatusResponse(
            task_id=task_id,
            status=stage,
            progress=_as_int(progress.get("progress"), 0),
            stage=stage,
            error=_as_optional_str(progress.get("error")),
            result=None,
        )

    result_data = _loads(await pool.get(f"vidslide:result:{task_id}"))
    if result_data is not None:
        return TaskStatusResponse(
            task_id=task_id,
            status="COMPLETE",
            progress=100,
            stage="COMPLETE",
            error=None,
            result=TaskResult(
                summary=_as_str(result_data.get("summary"), ""),
                pptx_download_url=f"/api/tasks/{task_id}/download",
                transcript=_as_str(result_data.get("transcript"), ""),
            ),
        )

    raise HTTPException(status_code=404, detail="Task not found")


@router.get("/tasks/{task_id}/download")
async def task_download(request: Request, task_id: str) -> FileResponse:
    pool = request.app.state.redis_pool
    result_data = _loads(await pool.get(f"vidslide:result:{task_id}"))
    if result_data is None:
        raise HTTPException(status_code=409, detail="Task is not complete")

    pptx_path = Path(_as_str(result_data.get("pptx_path"), ""))
    if not pptx_path.exists():
        raise HTTPException(status_code=404, detail="Output file not found")

    return FileResponse(path=str(pptx_path), media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation", filename=pptx_path.name)
