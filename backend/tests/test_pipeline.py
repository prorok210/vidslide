from __future__ import annotations

import importlib
import json
from unittest.mock import AsyncMock, patch

from app.models import DownloadResult, Slide, SlideContent, TaskStage, TranscriptionResult
from app.tasks.pipeline import process_video, update_progress

pytest = importlib.import_module("pytest")


@pytest.mark.asyncio
@patch("app.tasks.pipeline.generate_pptx")
@patch("app.tasks.pipeline.generate_slide_content")
@patch("app.tasks.pipeline.generate_summary")
@patch("app.tasks.pipeline.transcribe_audio")
@patch("app.tasks.pipeline.extract_audio")
@patch("app.tasks.pipeline.download_youtube_video")
async def test_process_video_happy_path_youtube(
    mock_download,
    mock_extract,
    mock_transcribe,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    fake_redis,
):
    task_id = "task-youtube-1"
    source = "https://youtube.com/watch?v=abc"
    ctx = {"redis": fake_redis}
    call_order: list[str] = []

    mock_download.side_effect = lambda *_: (
        call_order.append("download_youtube_video")
        or DownloadResult(video_path="/tmp/in.mp4", title="Video Title", duration=120.0)
    )
    mock_extract.side_effect = lambda *_: call_order.append("extract_audio")
    mock_transcribe.side_effect = lambda *_: (
        call_order.append("transcribe_audio")
        or TranscriptionResult(text="transcript text", segments=[], duration=10.0)
    )
    mock_summary.side_effect = lambda *_: call_order.append("generate_summary") or "short summary"
    mock_slide_content.side_effect = lambda *_: (
        call_order.append("generate_slide_content")
        or SlideContent(title="Deck", slides=[Slide(title="S1", bullet_points=["b1"])])
    )
    mock_generate_pptx.side_effect = lambda *_: call_order.append("generate_pptx") or "/tmp/out.pptx"

    await process_video(ctx, task_id, "youtube", source)

    assert call_order == [
        "download_youtube_video",
        "extract_audio",
        "transcribe_audio",
        "generate_summary",
        "generate_slide_content",
        "generate_pptx",
    ]

    raw = await fake_redis.get(f"vidslide:result:{task_id}")
    assert raw is not None
    data = json.loads(raw)
    assert data["summary"] == "short summary"
    assert data["transcript"] == "transcript text"
    assert data["title"] == "Video Title"
    assert data["pptx_path"].endswith(f"/{task_id}.pptx")


@pytest.mark.asyncio
@patch("app.tasks.pipeline.generate_pptx")
@patch("app.tasks.pipeline.generate_slide_content")
@patch("app.tasks.pipeline.generate_summary")
@patch("app.tasks.pipeline.transcribe_audio")
@patch("app.tasks.pipeline.extract_audio")
@patch("app.tasks.pipeline.download_youtube_video")
async def test_process_video_happy_path_upload_skips_download(
    mock_download,
    mock_extract,
    mock_transcribe,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    fake_redis,
):
    task_id = "task-upload-1"
    source = "/tmp/user-upload.mp4"
    ctx = {"redis": fake_redis}
    call_order: list[str] = []

    mock_extract.side_effect = lambda *_: call_order.append("extract_audio")
    mock_transcribe.side_effect = lambda *_: (
        call_order.append("transcribe_audio")
        or TranscriptionResult(text="upload transcript", segments=[], duration=11.0)
    )
    mock_summary.side_effect = lambda *_: call_order.append("generate_summary") or "upload summary"
    mock_slide_content.side_effect = lambda *_: (
        call_order.append("generate_slide_content")
        or SlideContent(title="Deck", slides=[Slide(title="S1", bullet_points=["b1"])])
    )
    mock_generate_pptx.side_effect = lambda *_: call_order.append("generate_pptx") or "/tmp/out-upload.pptx"

    await process_video(ctx, task_id, "upload", source)

    mock_download.assert_not_called()
    assert call_order == [
        "extract_audio",
        "transcribe_audio",
        "generate_summary",
        "generate_slide_content",
        "generate_pptx",
    ]

    raw = await fake_redis.get(f"vidslide:result:{task_id}")
    assert raw is not None
    data = json.loads(raw)
    assert data["title"] == "user-upload"
    assert data["summary"] == "upload summary"
    assert data["transcript"] == "upload transcript"


@pytest.mark.asyncio
@patch("app.tasks.pipeline.generate_pptx")
@patch("app.tasks.pipeline.generate_slide_content")
@patch("app.tasks.pipeline.generate_summary")
@patch("app.tasks.pipeline.transcribe_audio")
@patch("app.tasks.pipeline.extract_audio")
@patch("app.tasks.pipeline.download_youtube_video")
async def test_process_video_progress_updates_all_stages(
    mock_download,
    mock_extract,
    mock_transcribe,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    fake_redis,
):
    task_id = "task-progress-1"
    ctx = {"redis": fake_redis}

    mock_download.return_value = DownloadResult(video_path="/tmp/in.mp4", title="Progress Video", duration=50.0)
    mock_extract.return_value = "/tmp/audio.mp3"
    mock_transcribe.return_value = TranscriptionResult(text="t", segments=[], duration=5.0)
    mock_summary.return_value = "s"
    mock_slide_content.return_value = SlideContent(title="Deck", slides=[Slide(title="S", bullet_points=["b"])])
    mock_generate_pptx.return_value = "/tmp/deck.pptx"

    observed: list[dict[str, object | None]] = []
    original_update_progress = update_progress

    async def capture_update_progress(redis, captured_task_id, stage, progress, error=None):
        await original_update_progress(redis, captured_task_id, stage, progress, error)
        raw = await redis.get(f"vidslide:task:{captured_task_id}")
        observed.append(json.loads(raw))

    with patch("app.tasks.pipeline.update_progress", new=AsyncMock(side_effect=capture_update_progress)):
        await process_video(ctx, task_id, "youtube", "https://youtu.be/xyz")

    assert observed == [
        {"stage": TaskStage.DOWNLOADING, "progress": 10, "error": None},
        {"stage": TaskStage.EXTRACTING_AUDIO, "progress": 20, "error": None},
        {"stage": TaskStage.TRANSCRIBING, "progress": 40, "error": None},
        {"stage": TaskStage.SUMMARIZING, "progress": 65, "error": None},
        {"stage": TaskStage.GENERATING_PPTX, "progress": 85, "error": None},
        {"stage": TaskStage.COMPLETE, "progress": 100, "error": None},
    ]


@pytest.mark.asyncio
@patch("app.tasks.pipeline.generate_pptx")
@patch("app.tasks.pipeline.generate_slide_content")
@patch("app.tasks.pipeline.generate_summary")
@patch("app.tasks.pipeline.transcribe_audio")
@patch("app.tasks.pipeline.extract_audio")
@patch("app.tasks.pipeline.download_youtube_video")
async def test_process_video_error_sets_failed_and_reraises(
    mock_download,
    mock_extract,
    mock_transcribe,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    fake_redis,
):
    task_id = "task-fail-1"
    ctx = {"redis": fake_redis}

    mock_download.return_value = DownloadResult(video_path="/tmp/in.mp4", title="Broken Video", duration=10.0)
    mock_extract.return_value = "/tmp/audio.mp3"
    mock_transcribe.side_effect = RuntimeError("transcription exploded")

    with pytest.raises(RuntimeError, match="transcription exploded"):
        await process_video(ctx, task_id, "youtube", "https://youtu.be/fail")

    raw = await fake_redis.get(f"vidslide:task:{task_id}")
    assert raw is not None
    data = json.loads(raw)
    assert data == {
        "stage": TaskStage.FAILED,
        "progress": 0,
        "error": "transcription exploded",
    }

    assert await fake_redis.get(f"vidslide:result:{task_id}") is None
    mock_summary.assert_not_called()
    mock_slide_content.assert_not_called()
    mock_generate_pptx.assert_not_called()


@pytest.mark.asyncio
async def test_update_progress_sets_expected_key_json_and_ttl(fake_redis):
    task_id = "task-update-progress"

    await update_progress(fake_redis, task_id, TaskStage.TRANSCRIBING, 40)

    raw = await fake_redis.get(f"vidslide:task:{task_id}")
    assert raw is not None
    payload = json.loads(raw)
    assert payload == {
        "stage": TaskStage.TRANSCRIBING,
        "progress": 40,
        "error": None,
    }

    ttl = await fake_redis.ttl(f"vidslide:task:{task_id}")
    assert 3500 <= ttl <= 3600
