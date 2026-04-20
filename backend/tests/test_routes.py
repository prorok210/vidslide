from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest  # pyright: ignore[reportMissingImports]
from httpx import ASGITransport, AsyncClient  # pyright: ignore[reportMissingImports]

from app.main import app


@pytest.fixture
async def client(tmp_path):
    mock_pool = AsyncMock()
    mock_pool.enqueue_job = AsyncMock(return_value=MagicMock())
    mock_pool.get = AsyncMock(return_value=None)
    mock_pool.set = AsyncMock()

    app.state.redis_pool = mock_pool

    from app.config import settings

    old_upload_dir = settings.upload_dir
    settings.upload_dir = str(tmp_path / "uploads")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac, mock_pool, Path(settings.upload_dir)

    settings.upload_dir = old_upload_dir


@pytest.mark.asyncio
async def test_health_ok(client):
    ac, _, _ = client

    response = await ac.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_upload_valid_file_enqueues_job(client):
    ac, mock_pool, upload_dir = client

    response = await ac.post(
        "/api/tasks/upload?theme=dark",
        files={"file": ("sample.mp4", b"video-bytes", "video/mp4")},
    )

    assert response.status_code == 202
    payload = response.json()
    assert "task_id" in payload
    assert payload["theme"] == "dark"

    task_id = payload["task_id"]
    assert task_id

    mock_pool.enqueue_job.assert_awaited_once()
    args = mock_pool.enqueue_job.await_args.args
    kwargs = mock_pool.enqueue_job.await_args.kwargs
    assert args[0] == "process_video"
    assert args[1] == task_id
    assert args[2] == "upload"
    file_path = args[3]
    assert args[4] == "sample.mp4"
    assert kwargs == {"theme": "dark"}
    assert Path(file_path).exists()
    assert Path(file_path).read_bytes() == b"video-bytes"
    assert Path(file_path).parent == upload_dir


@pytest.mark.asyncio
async def test_upload_without_file_returns_422(client):
    ac, _, _ = client

    response = await ac.post("/api/tasks/upload")

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_upload_too_large_returns_413(client, monkeypatch):
    ac, _, _ = client

    import app.api.routes as routes

    monkeypatch.setattr(routes.settings, "max_upload_size_mb", 0)

    response = await ac.post(
        "/api/tasks/upload",
        files={"file": ("huge.mp4", b"x", "video/mp4")},
    )

    assert response.status_code == 413


@pytest.mark.asyncio
async def test_youtube_valid_url_enqueues_job(client):
    ac, mock_pool, _ = client

    response = await ac.post(
        "/api/tasks/youtube",
        json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "theme": "creative"},
    )

    assert response.status_code == 202
    payload = response.json()
    assert "task_id" in payload
    assert payload["theme"] == "creative"

    task_id = payload["task_id"]
    mock_pool.enqueue_job.assert_awaited_once()
    assert mock_pool.enqueue_job.await_args.args == (
        "process_video",
        task_id,
        "youtube",
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        None,
    )
    assert mock_pool.enqueue_job.await_args.kwargs == {"theme": "creative"}


@pytest.mark.asyncio
async def test_youtube_invalid_url_returns_422(client):
    ac, _, _ = client

    response = await ac.post("/api/tasks/youtube", json={"url": "https://example.com/video"})

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_task_status_from_progress_key(client):
    ac, mock_pool, _ = client
    task_id = "task-progress-123"
    progress_key = f"vidslide:task:{task_id}"

    progress_payload = {
        "stage": "TRANSCRIBING",
        "progress": 40,
        "error": None,
        "sub_stage": "chunk_2/4",
        "detail": "Processing audio chunk 2 of 4",
    }

    async def get_side_effect(key: str):
        if key == progress_key:
            return json.dumps(progress_payload)
        return None

    mock_pool.get = AsyncMock(side_effect=get_side_effect)

    response = await ac.get(f"/api/tasks/{task_id}/status")

    assert response.status_code == 200
    assert response.json() == {
        "task_id": task_id,
        "status": "TRANSCRIBING",
        "progress": 40,
        "stage": "TRANSCRIBING",
        "error": None,
        "result": None,
        "sub_stage": "chunk_2/4",
        "detail": "Processing audio chunk 2 of 4",
    }


@pytest.mark.asyncio
async def test_task_status_unknown_task_returns_404(client):
    ac, mock_pool, _ = client
    task_id = "missing-task"

    mock_pool.get = AsyncMock(return_value=None)

    response = await ac.get(f"/api/tasks/{task_id}/status")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_task_status_from_result_key_returns_complete(client):
    ac, mock_pool, _ = client
    task_id = "task-complete-123"
    progress_key = f"vidslide:task:{task_id}"
    result_key = f"vidslide:result:{task_id}"

    result_payload = {
        "summary": "summary text",
        "pptx_path": "/tmp/outputs/task-complete-123.pptx",
        "transcript": "transcript text",
        "title": "Demo",
    }

    async def get_side_effect(key: str):
        if key == progress_key:
            return None
        if key == result_key:
            return json.dumps(result_payload)
        return None

    mock_pool.get = AsyncMock(side_effect=get_side_effect)

    response = await ac.get(f"/api/tasks/{task_id}/status")

    assert response.status_code == 200
    assert response.json() == {
        "task_id": task_id,
        "status": "COMPLETE",
        "progress": 100,
        "stage": "COMPLETE",
        "error": None,
        "result": {
            "summary": "summary text",
            "pptx_download_url": f"/api/tasks/{task_id}/download",
            "transcript": "transcript text",
        },
        "sub_stage": None,
        "detail": None,
    }


@pytest.mark.asyncio
async def test_download_complete_task_returns_file(client, tmp_path):
    ac, mock_pool, _ = client
    task_id = "task-download-123"
    result_key = f"vidslide:result:{task_id}"

    pptx_path = tmp_path / "deck.pptx"
    pptx_path.write_bytes(b"fake-pptx-content")

    result_payload = {
        "summary": "summary",
        "pptx_path": str(pptx_path),
        "transcript": "transcript",
        "title": "Title",
    }

    async def get_side_effect(key: str):
        if key == result_key:
            return json.dumps(result_payload)
        return None

    mock_pool.get = AsyncMock(side_effect=get_side_effect)

    response = await ac.get(f"/api/tasks/{task_id}/download")

    assert response.status_code == 200
    assert response.content == b"fake-pptx-content"


@pytest.mark.asyncio
async def test_download_incomplete_task_returns_409(client):
    ac, mock_pool, _ = client
    task_id = "task-incomplete-123"

    mock_pool.get = AsyncMock(return_value=None)

    response = await ac.get(f"/api/tasks/{task_id}/download")

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_youtube_with_theme_parameter_includes_theme_in_response(client):
    ac, mock_pool, _ = client

    response = await ac.post(
        "/api/tasks/youtube",
        json={"url": "https://www.youtube.com/watch?v=test123", "theme": "minimal"},
    )

    assert response.status_code == 202
    payload = response.json()
    assert "task_id" in payload
    assert payload["theme"] == "minimal"
    
    task_id = payload["task_id"]
    mock_pool.enqueue_job.assert_awaited_once()
    assert mock_pool.enqueue_job.await_args.kwargs == {"theme": "minimal"}


@pytest.mark.asyncio
async def test_upload_with_theme_query_param_flows_through(client):
    ac, mock_pool, upload_dir = client

    response = await ac.post(
        "/api/tasks/upload?theme=creative",
        files={"file": ("upload.mp4", b"video-data", "video/mp4")},
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["theme"] == "creative"

    mock_pool.enqueue_job.assert_awaited_once()
    assert mock_pool.enqueue_job.await_args.kwargs == {"theme": "creative"}


@pytest.mark.asyncio
async def test_task_status_returns_sub_stage_and_detail_fields(client):
    ac, mock_pool, _ = client
    task_id = "task-substage-detail-123"
    progress_key = f"vidslide:task:{task_id}"

    progress_payload = {
        "stage": "GENERATING_PPTX",
        "progress": 85,
        "error": None,
        "sub_stage": "generating_pptx",
        "detail": "Building presentation file",
    }

    async def get_side_effect(key: str):
        if key == progress_key:
            return json.dumps(progress_payload)
        return None

    mock_pool.get = AsyncMock(side_effect=get_side_effect)

    response = await ac.get(f"/api/tasks/{task_id}/status")

    assert response.status_code == 200
    data = response.json()
    assert data["sub_stage"] == "generating_pptx"
    assert data["detail"] == "Building presentation file"
    assert data["stage"] == "GENERATING_PPTX"
    assert data["progress"] == 85
