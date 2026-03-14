"""E2E integration smoke test — exercises the full API flow with mocked services.

Tests the complete lifecycle: upload → enqueue → pipeline → status → download
using the real FastAPI app, fake Redis, and mocked external services.
"""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models import DownloadResult, Slide, SlideContent, TranscriptionResult


@pytest.fixture
async def e2e_client(tmp_path, fake_redis):
    """Full E2E client with fake Redis wired into the app."""
    # Add arq-compatible enqueue_job mock (FakeRedis lacks arq methods)
    fake_redis.enqueue_job = AsyncMock(return_value=MagicMock(job_id="mock-job"))

    app.state.redis_pool = fake_redis

    from app.config import settings

    old_upload = settings.upload_dir
    old_output = settings.output_dir
    settings.upload_dir = str(tmp_path / "uploads")
    settings.output_dir = str(tmp_path / "outputs")
    Path(settings.upload_dir).mkdir(parents=True)
    Path(settings.output_dir).mkdir(parents=True)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac, fake_redis, tmp_path

    settings.upload_dir = old_upload
    settings.output_dir = old_output


@pytest.mark.asyncio
@patch("app.tasks.pipeline.generate_pptx")
@patch("app.tasks.pipeline.generate_slide_content")
@patch("app.tasks.pipeline.generate_summary")
@patch("app.tasks.pipeline.transcribe_audio")
@patch("app.tasks.pipeline.extract_audio")
async def test_e2e_upload_status_download(
    mock_extract,
    mock_transcribe,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    e2e_client,
    tmp_path,
):
    """Full lifecycle: upload file → check status (pending) → simulate pipeline → check complete → download."""
    ac, fake_redis, _ = e2e_client

    # ── Step 1: Upload a video file ──
    response = await ac.post(
        "/api/tasks/upload",
        files={"file": ("demo.mp4", b"fake-video-data", "video/mp4")},
    )
    assert response.status_code == 202
    task_id = response.json()["task_id"]
    assert task_id

    # ── Step 2: Check status — task not yet processed, should 404 (no progress key yet) ──
    status_resp = await ac.get(f"/api/tasks/{task_id}/status")
    assert status_resp.status_code == 404

    # ── Step 3: Simulate pipeline execution by writing results to Redis ──
    pptx_path = tmp_path / "outputs" / f"{task_id}.pptx"
    pptx_path.parent.mkdir(parents=True, exist_ok=True)
    pptx_path.write_bytes(b"PK\x03\x04fake-pptx-content")

    result_data = {
        "summary": "This video covers machine learning fundamentals.",
        "transcript": "Welcome to this tutorial on machine learning.",
        "title": "ML Fundamentals",
        "pptx_path": str(pptx_path),
    }
    await fake_redis.set(f"vidslide:result:{task_id}", json.dumps(result_data))

    # ── Step 4: Check status — should now be COMPLETE ──
    status_resp = await ac.get(f"/api/tasks/{task_id}/status")
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["status"] == "COMPLETE"
    assert status_data["progress"] == 100
    assert status_data["stage"] == "COMPLETE"
    assert status_data["error"] is None
    assert status_data["result"]["summary"] == "This video covers machine learning fundamentals."
    assert status_data["result"]["transcript"] == "Welcome to this tutorial on machine learning."
    assert status_data["result"]["pptx_download_url"] == f"/api/tasks/{task_id}/download"

    # ── Step 5: Download the PPTX ──
    download_resp = await ac.get(f"/api/tasks/{task_id}/download")
    assert download_resp.status_code == 200
    assert download_resp.content == b"PK\x03\x04fake-pptx-content"


@pytest.mark.asyncio
async def test_e2e_youtube_submit_and_progress_tracking(e2e_client):
    """Submit YouTube URL → simulate progress stages → verify status transitions."""
    ac, fake_redis, _ = e2e_client

    # ── Step 1: Submit YouTube URL ──
    response = await ac.post(
        "/api/tasks/youtube",
        json={"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
    )
    assert response.status_code == 202
    task_id = response.json()["task_id"]

    # ── Step 2: Simulate progress through pipeline stages ──
    stages = [
        ("DOWNLOADING", 10),
        ("EXTRACTING_AUDIO", 20),
        ("TRANSCRIBING", 40),
        ("SUMMARIZING", 65),
        ("GENERATING_PPTX", 85),
    ]

    for stage, progress in stages:
        progress_data = {"stage": stage, "progress": progress, "error": None}
        await fake_redis.set(f"vidslide:task:{task_id}", json.dumps(progress_data))

        status_resp = await ac.get(f"/api/tasks/{task_id}/status")
        assert status_resp.status_code == 200
        data = status_resp.json()
        assert data["stage"] == stage
        assert data["progress"] == progress
        assert data["error"] is None
        assert data["result"] is None

    # ── Step 3: Clear progress, set result (simulates pipeline completion) ──
    await fake_redis.delete(f"vidslide:task:{task_id}")
    result_data = {
        "summary": "Never gonna give you up.",
        "transcript": "Never gonna give you up, never gonna let you down.",
        "title": "Rick Astley",
        "pptx_path": "/tmp/nonexistent.pptx",
    }
    await fake_redis.set(f"vidslide:result:{task_id}", json.dumps(result_data))

    status_resp = await ac.get(f"/api/tasks/{task_id}/status")
    assert status_resp.status_code == 200
    data = status_resp.json()
    assert data["status"] == "COMPLETE"
    assert data["result"]["summary"] == "Never gonna give you up."


@pytest.mark.asyncio
async def test_e2e_failed_task_shows_error(e2e_client):
    """Simulate a failed task and verify error is returned in status."""
    ac, fake_redis, _ = e2e_client

    task_id = "e2e-fail-task"
    error_data = {"stage": "FAILED", "progress": 0, "error": "Transcription service unavailable"}
    await fake_redis.set(f"vidslide:task:{task_id}", json.dumps(error_data))

    status_resp = await ac.get(f"/api/tasks/{task_id}/status")
    assert status_resp.status_code == 200
    data = status_resp.json()
    assert data["status"] == "FAILED"
    assert data["stage"] == "FAILED"
    assert data["error"] == "Transcription service unavailable"
    assert data["result"] is None


@pytest.mark.asyncio
async def test_e2e_invalid_youtube_url_rejected(e2e_client):
    """Invalid YouTube URL is rejected at the API level."""
    ac, _, _ = e2e_client

    response = await ac.post(
        "/api/tasks/youtube",
        json={"url": "https://vimeo.com/12345"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_e2e_download_incomplete_task_returns_409(e2e_client):
    """Attempting to download a task that hasn't completed returns 409."""
    ac, _, _ = e2e_client

    response = await ac.get("/api/tasks/not-done-yet/download")
    assert response.status_code == 409
