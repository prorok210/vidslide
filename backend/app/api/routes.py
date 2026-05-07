# pyright: reportUnknownVariableType=false, reportAny=false, reportUnknownParameterType=false, reportMissingParameterType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportUnusedCallResult=false, reportUntypedFunctionDecorator=false
from __future__ import annotations

import json
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, UploadFile  # pyright: ignore[reportMissingImports]
from fastapi.responses import FileResponse  # pyright: ignore[reportMissingImports]

from app.config import settings
from app.models import HealthResponse, TaskResult, TaskStatusResponse, UploadResponse, RutubeRequest, YoutubeRequest
from app.services.rutube import validate_rutube_url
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


async def _add_task_to_session(redis, session_id: str, task_id: str, ip: str) -> None:
    """Add task_id to session, cap at max tasks (remove oldest if needed)."""
    key = f"vidslide:session:{session_id}"
    raw = await redis.get(key)
    if raw:
        data = json.loads(raw if isinstance(raw, str) else raw.decode())
        task_ids = data.get("task_ids", [])
    else:
        task_ids = []
    
    task_ids.append(task_id)
    # Cap at max tasks
    if len(task_ids) > settings.session_max_tasks:
        task_ids = task_ids[-settings.session_max_tasks:]
    
    session_data = json.dumps({"task_ids": task_ids, "ip": ip})
    await redis.set(key, session_data, ex=86400)


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.post("/cookies", status_code=200)
async def upload_cookies(file: UploadFile) -> dict[str, str]:
    """Accept a Netscape cookies.txt file and save it for yt-dlp use."""
    if not file.filename or not file.filename.endswith(".txt"):
        raise HTTPException(status_code=422, detail="File must be a .txt file (Netscape cookie format)")

    content = await file.read()
    if len(content) > 1 * 1024 * 1024:  # 1MB sanity limit
        raise HTTPException(status_code=413, detail="Cookies file too large (max 1MB)")

    cookies_path = Path(settings.cookies_file)
    cookies_path.parent.mkdir(parents=True, exist_ok=True)
    cookies_path.write_bytes(content)

    return {"status": "ok", "path": str(cookies_path)}


@router.get("/cookies/status", status_code=200)
async def cookies_status() -> dict[str, object]:
    """Check whether a cookies file is currently loaded."""
    if settings.cookies_file and Path(settings.cookies_file).is_file():
        stat = Path(settings.cookies_file).stat()
        if stat.st_size > 0:
            return {"active": True, "size_bytes": stat.st_size}
    return {"active": False}


@router.post("/tasks/upload", response_model=UploadResponse, status_code=202)
async def upload_task(request: Request, file: UploadFile, theme: str = "corporate") -> UploadResponse:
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
        theme=theme,
    )
    
    # Add task to session
    session_id = request.state.session_id
    await _add_task_to_session(
        request.app.state.redis_pool, 
        session_id, 
        task_id, 
        request.client.host if request.client else "unknown"
    )
    
    return UploadResponse(task_id=task_id, theme=theme)


@router.post("/tasks/rutube", response_model=UploadResponse, status_code=202)
async def rutube_task(request: Request, payload: RutubeRequest) -> UploadResponse:
    if not validate_rutube_url(payload.url):
        raise HTTPException(status_code=422, detail="Invalid Rutube URL")

    task_id = str(uuid.uuid4())
    await request.app.state.redis_pool.enqueue_job(
        "process_video",
        task_id,
        "rutube",
        payload.url,
        None,
        theme=payload.theme,
    )
    
    # Add task to session
    session_id = request.state.session_id
    await _add_task_to_session(
        request.app.state.redis_pool, 
        session_id, 
        task_id, 
        request.client.host if request.client else "unknown"
    )
    
    return UploadResponse(task_id=task_id, theme=payload.theme)


@router.post("/tasks/youtube", response_model=UploadResponse, status_code=202)
async def youtube_task(request: Request, payload: YoutubeRequest) -> UploadResponse:
    if not validate_youtube_url(payload.url):
        raise HTTPException(status_code=422, detail="Invalid YouTube URL")

    task_id = str(uuid.uuid4())
    await request.app.state.redis_pool.enqueue_job(
        "process_video",
        task_id,
        "youtube",
        payload.url,
        None,
        theme=payload.theme,
    )
    
    # Add task to session
    session_id = request.state.session_id
    await _add_task_to_session(
        request.app.state.redis_pool, 
        session_id, 
        task_id, 
        request.client.host if request.client else "unknown"
    )
    
    return UploadResponse(task_id=task_id, theme=payload.theme)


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
            sub_stage=_as_optional_str(progress.get("sub_stage")),
            detail=_as_optional_str(progress.get("detail")),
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


@router.get("/tasks/session", response_model=list[TaskStatusResponse])
async def session_tasks(request: Request) -> list[TaskStatusResponse]:
    """Return status of all tasks in the current session."""
    pool = request.app.state.redis_pool
    session_id = request.state.session_id
    
    key = f"vidslide:session:{session_id}"
    raw = await pool.get(key)
    if not raw:
        return []
    
    data = json.loads(raw if isinstance(raw, str) else raw.decode())
    task_ids = data.get("task_ids", [])
    
    results = []
    for tid in task_ids:
        progress = _loads(await pool.get(f"vidslide:task:{tid}"))
        if progress is not None:
            stage = _as_str(progress.get("stage"), "PENDING")
            results.append(TaskStatusResponse(
                task_id=tid,
                status=stage,
                progress=_as_int(progress.get("progress"), 0),
                stage=stage,
                error=_as_optional_str(progress.get("error")),
                sub_stage=_as_optional_str(progress.get("sub_stage")),
                detail=_as_optional_str(progress.get("detail")),
            ))
            continue
        
        result_data = _loads(await pool.get(f"vidslide:result:{tid}"))
        if result_data is not None:
            results.append(TaskStatusResponse(
                task_id=tid,
                status="COMPLETE",
                progress=100,
                stage="COMPLETE",
                result=TaskResult(
                    summary=_as_str(result_data.get("summary"), ""),
                    pptx_download_url=f"/api/tasks/{tid}/download",
                    transcript=_as_str(result_data.get("transcript"), ""),
                ),
            ))
            continue
        
        # Task exists in session but no status in Redis — likely expired
        results.append(TaskStatusResponse(task_id=tid, status="UNKNOWN", stage="UNKNOWN"))
    
    return results
