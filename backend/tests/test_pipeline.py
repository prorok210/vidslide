from __future__ import annotations

import importlib
import json
from types import SimpleNamespace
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
@patch("app.tasks.pipeline.get_youtube_transcript", return_value=None)
async def test_process_video_happy_path_youtube(
    mock_get_transcript,
    mock_download,
    mock_extract,
    mock_transcribe,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    fake_redis,
):
    """Full audio pipeline runs when transcript fast-path returns None."""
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

    mock_get_transcript.assert_called_once_with(source)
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
@patch("app.tasks.pipeline.get_youtube_transcript", return_value=None)
async def test_process_video_progress_updates_all_stages(
    mock_get_transcript,
    mock_download,
    mock_extract,
    mock_transcribe,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    fake_redis,
):
    """Full audio-pipeline progress sequence when transcript fast-path returns None."""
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

    async def capture_update_progress(
        redis,
        captured_task_id,
        stage,
        progress,
        error=None,
        sub_stage=None,
        detail=None,
    ):
        await original_update_progress(redis, captured_task_id, stage, progress, error, sub_stage, detail)
        raw = await redis.get(f"vidslide:task:{captured_task_id}")
        observed.append(json.loads(raw))

    with patch("app.tasks.pipeline.update_progress", new=AsyncMock(side_effect=capture_update_progress)):
        await process_video(ctx, task_id, "youtube", "https://youtu.be/xyz")

    assert observed == [
        {"stage": TaskStage.DOWNLOADING, "progress": 5, "error": None, "sub_stage": "checking_transcript", "detail": "Checking for existing transcript"},
        {"stage": TaskStage.DOWNLOADING, "progress": 10, "error": None, "sub_stage": "connecting", "detail": "Connecting to YouTube"},
        {"stage": TaskStage.DOWNLOADING, "progress": 15, "error": None, "sub_stage": "downloading", "detail": "Downloading video"},
        {"stage": TaskStage.EXTRACTING_AUDIO, "progress": 20, "error": None, "sub_stage": "extracting", "detail": "Extracting audio track"},
        {"stage": TaskStage.EXTRACTING_AUDIO, "progress": 25, "error": None, "sub_stage": "converting", "detail": "Converting audio format"},
        {"stage": TaskStage.TRANSCRIBING, "progress": 30, "error": None, "sub_stage": "starting", "detail": "Starting transcription"},
        {"stage": TaskStage.TRANSCRIBING, "progress": 60, "error": None, "sub_stage": "complete", "detail": "Transcription complete"},
        {"stage": TaskStage.SUMMARIZING, "progress": 65, "error": None, "sub_stage": "generating_summary", "detail": "Generating summary"},
        {"stage": TaskStage.SUMMARIZING, "progress": 70, "error": None, "sub_stage": "generating_slides", "detail": "Generating slide content"},
        {"stage": TaskStage.GENERATING_PPTX, "progress": 75, "error": None, "sub_stage": "creating_slides", "detail": "Creating slide content"},
        {"stage": TaskStage.GENERATING_PPTX, "progress": 85, "error": None, "sub_stage": "generating_pptx", "detail": "Building presentation"},
        {"stage": TaskStage.GENERATING_PPTX, "progress": 95, "error": None, "sub_stage": "finalizing", "detail": "Finalizing presentation"},
        {"stage": TaskStage.COMPLETE, "progress": 100, "error": None, "sub_stage": None, "detail": None},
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
        "sub_stage": None,
        "detail": None,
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
        "sub_stage": None,
        "detail": None,
    }

    ttl = await fake_redis.ttl(f"vidslide:task:{task_id}")
    assert 3500 <= ttl <= 3600


@pytest.mark.asyncio
async def test_update_progress_with_sub_stage(fake_redis):
    task_id = "task-update-progress-sub-stage"

    await update_progress(
        fake_redis,
        task_id,
        TaskStage.SUMMARIZING,
        70,
        sub_stage="generating_slides",
        detail="Generating slide content",
    )

    raw = await fake_redis.get(f"vidslide:task:{task_id}")
    assert raw is not None
    payload = json.loads(raw)
    assert payload == {
        "stage": TaskStage.SUMMARIZING,
        "progress": 70,
        "error": None,
        "sub_stage": "generating_slides",
        "detail": "Generating slide content",
    }


@pytest.mark.asyncio
@patch("app.tasks.pipeline.generate_pptx")
@patch("app.tasks.pipeline.generate_slide_content")
@patch("app.tasks.pipeline.generate_summary")
@patch("app.tasks.pipeline.transcribe_audio")
@patch("app.tasks.pipeline.extract_audio")
async def test_process_video_passes_theme(
    mock_extract,
    mock_transcribe,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    fake_redis,
):
    task_id = "task-theme-1"
    ctx = {"redis": fake_redis}
    slide_content = SlideContent(title="Deck", slides=[Slide(title="S1", bullet_points=["b1"])])

    mock_extract.return_value = "/tmp/audio.mp3"
    mock_transcribe.return_value = TranscriptionResult(text="upload transcript", segments=[], duration=11.0)
    mock_summary.return_value = "upload summary"
    mock_slide_content.return_value = slide_content
    mock_generate_pptx.return_value = "/tmp/out-upload.pptx"

    await process_video(ctx, task_id, "upload", "/tmp/user-upload.mp4", theme="dark")

    assert slide_content.theme == "dark"
    mock_generate_pptx.assert_called_once()
    passed_content = mock_generate_pptx.call_args.args[0]
    assert passed_content.theme == "dark"


@pytest.mark.asyncio
@patch("app.tasks.pipeline.generate_pptx")
@patch("app.tasks.pipeline.generate_slide_content")
@patch("app.tasks.pipeline.generate_summary")
@patch("app.tasks.pipeline.transcribe_audio")
@patch("app.tasks.pipeline.extract_audio")
async def test_process_video_fetches_unsplash_images_when_configured(
    mock_extract,
    mock_transcribe,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    fake_redis,
    monkeypatch,
):
    task_id = "task-unsplash-1"
    ctx = {"redis": fake_redis}
    slide = Slide(title="S1", bullet_points=["b1"])
    slide_content = SlideContent(title="Deck", slides=[slide])
    fetched_slides = [Slide(title="S1", bullet_points=["b1"], image_url="https://img")]

    mock_extract.return_value = "/tmp/audio.mp3"
    mock_transcribe.return_value = TranscriptionResult(text="upload transcript", segments=[], duration=11.0)
    mock_summary.return_value = "upload summary"
    mock_slide_content.return_value = slide_content
    mock_generate_pptx.return_value = "/tmp/out-upload.pptx"

    monkeypatch.setattr("app.tasks.pipeline.settings.unsplash_access_key", "unsplash-key")

    fake_unsplash_module = SimpleNamespace(fetch_slide_images=lambda slides, key: fetched_slides)

    with patch.dict("sys.modules", {"app.services.unsplash": fake_unsplash_module}):
        await process_video(ctx, task_id, "upload", "/tmp/user-upload.mp4")

    assert slide_content.slides == fetched_slides

    raw = await fake_redis.get(f"vidslide:task:{task_id}")
    assert raw is not None
    payload = json.loads(raw)
    assert payload["stage"] == TaskStage.COMPLETE


@pytest.mark.asyncio
async def test_update_progress_with_sub_stage_and_detail(fake_redis):
    task_id = "task-sub-stage-detail"

    await update_progress(
        fake_redis,
        task_id,
        TaskStage.GENERATING_PPTX,
        85,
        sub_stage="generating_pptx",
        detail="Building presentation file",
    )

    raw = await fake_redis.get(f"vidslide:task:{task_id}")
    assert raw is not None
    payload = json.loads(raw)
    assert payload["sub_stage"] == "generating_pptx"
    assert payload["detail"] == "Building presentation file"
    assert payload["stage"] == TaskStage.GENERATING_PPTX
    assert payload["progress"] == 85


@pytest.mark.asyncio
@patch("app.tasks.pipeline.generate_pptx")
@patch("app.tasks.pipeline.generate_slide_content")
@patch("app.tasks.pipeline.generate_summary")
@patch("app.tasks.pipeline.transcribe_audio")
@patch("app.tasks.pipeline.extract_audio")
async def test_theme_flows_through_pipeline_to_generate_pptx(
    mock_extract,
    mock_transcribe,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    fake_redis,
):
    task_id = "task-theme-flow"
    ctx = {"redis": fake_redis}
    slide_content = SlideContent(title="Deck", slides=[Slide(title="S1", bullet_points=["b1"])])

    mock_extract.return_value = "/tmp/audio.mp3"
    mock_transcribe.return_value = TranscriptionResult(text="transcript", segments=[], duration=10.0)
    mock_summary.return_value = "summary"
    mock_slide_content.return_value = slide_content
    mock_generate_pptx.return_value = "/tmp/output.pptx"

    await process_video(ctx, task_id, "upload", "/tmp/video.mp4", theme="academic")

    assert slide_content.theme == "academic"
    mock_generate_pptx.assert_called_once()
    passed_content = mock_generate_pptx.call_args.args[0]
    assert passed_content.theme == "academic"


@pytest.mark.asyncio
@patch("app.tasks.pipeline.generate_pptx")
@patch("app.tasks.pipeline.generate_slide_content")
@patch("app.tasks.pipeline.generate_summary")
@patch("app.tasks.pipeline.transcribe_audio")
@patch("app.tasks.pipeline.extract_audio")
async def test_fetch_slide_images_called_when_unsplash_key_set(
    mock_extract,
    mock_transcribe,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    fake_redis,
    monkeypatch,
):
    task_id = "task-unsplash-key-set"
    ctx = {"redis": fake_redis}
    slide_content = SlideContent(title="Deck", slides=[Slide(title="S1", bullet_points=["b1"])])

    mock_extract.return_value = "/tmp/audio.mp3"
    mock_transcribe.return_value = TranscriptionResult(text="transcript", segments=[], duration=10.0)
    mock_summary.return_value = "summary"
    mock_slide_content.return_value = slide_content
    mock_generate_pptx.return_value = "/tmp/output.pptx"

    monkeypatch.setattr("app.tasks.pipeline.settings.unsplash_access_key", "test-key")

    mock_fetch = AsyncMock(return_value=[Slide(title="S1", bullet_points=["b1"], image_url="https://img")])

    with patch("app.services.unsplash.fetch_slide_images", mock_fetch):
        await process_video(ctx, task_id, "upload", "/tmp/video.mp4")

    raw = await fake_redis.get(f"vidslide:task:{task_id}")
    assert raw is not None
    payload = json.loads(raw)
    assert payload["stage"] == TaskStage.COMPLETE


@pytest.mark.asyncio
@patch("app.tasks.pipeline.generate_pptx")
@patch("app.tasks.pipeline.generate_slide_content")
@patch("app.tasks.pipeline.generate_summary")
@patch("app.tasks.pipeline.transcribe_audio")
@patch("app.tasks.pipeline.extract_audio")
async def test_fetch_slide_images_not_called_when_unsplash_key_empty(
    mock_extract,
    mock_transcribe,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    fake_redis,
    monkeypatch,
):
    task_id = "task-unsplash-key-empty"
    ctx = {"redis": fake_redis}
    slide_content = SlideContent(title="Deck", slides=[Slide(title="S1", bullet_points=["b1"])])

    mock_extract.return_value = "/tmp/audio.mp3"
    mock_transcribe.return_value = TranscriptionResult(text="transcript", segments=[], duration=10.0)
    mock_summary.return_value = "summary"
    mock_slide_content.return_value = slide_content
    mock_generate_pptx.return_value = "/tmp/output.pptx"

    monkeypatch.setattr("app.tasks.pipeline.settings.unsplash_access_key", "")

    mock_fetch = AsyncMock()

    with patch("app.services.unsplash.fetch_slide_images", mock_fetch):
        await process_video(ctx, task_id, "upload", "/tmp/video.mp4")

    mock_fetch.assert_not_called()

    raw = await fake_redis.get(f"vidslide:task:{task_id}")
    assert raw is not None
    payload = json.loads(raw)
    assert payload["stage"] == TaskStage.COMPLETE


# ---------------------------------------------------------------------------
# Transcript fast-path tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@patch("app.tasks.pipeline.generate_pptx")
@patch("app.tasks.pipeline.generate_slide_content")
@patch("app.tasks.pipeline.generate_summary")
@patch("app.tasks.pipeline.extract_audio")
@patch("app.tasks.pipeline.download_youtube_video")
@patch(
    "app.tasks.pipeline.get_youtube_transcript",
    return_value=TranscriptionResult(text="caption transcript", segments=[], duration=0.0),
)
async def test_process_video_youtube_transcript_fast_path_skips_download_and_audio(
    mock_get_transcript,
    mock_download,
    mock_extract,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    fake_redis,
):
    """When transcript fast-path succeeds, download and audio extraction are skipped."""
    task_id = "task-transcript-fastpath-1"
    source = "https://youtube.com/watch?v=fast"
    ctx = {"redis": fake_redis}

    mock_summary.return_value = "fast summary"
    mock_slide_content.return_value = SlideContent(
        title="Deck", slides=[Slide(title="S1", bullet_points=["b1"])]
    )
    mock_generate_pptx.return_value = "/tmp/fast.pptx"

    with patch("app.tasks.pipeline.get_video_info", return_value={"title": "Fast Video", "duration": 60, "thumbnail": None}):
        await process_video(ctx, task_id, "youtube", source)

    mock_get_transcript.assert_called_once_with(source)
    mock_download.assert_not_called()
    mock_extract.assert_not_called()

    raw = await fake_redis.get(f"vidslide:result:{task_id}")
    assert raw is not None
    data = json.loads(raw)
    assert data["transcript"] == "caption transcript"
    assert data["title"] == "Fast Video"
    assert data["summary"] == "fast summary"


@pytest.mark.asyncio
@patch("app.tasks.pipeline.generate_pptx")
@patch("app.tasks.pipeline.generate_slide_content")
@patch("app.tasks.pipeline.generate_summary")
@patch("app.tasks.pipeline.transcribe_audio")
@patch("app.tasks.pipeline.extract_audio")
@patch("app.tasks.pipeline.download_youtube_video")
@patch(
    "app.tasks.pipeline.get_youtube_transcript",
    return_value=TranscriptionResult(text="caption transcript", segments=[], duration=0.0),
)
async def test_process_video_youtube_transcript_fast_path_progress_sequence(
    mock_get_transcript,
    mock_download,
    mock_extract,
    mock_transcribe,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    fake_redis,
):
    """Progress events for transcript fast-path skip DOWNLOADING/15 and EXTRACTING_AUDIO."""
    task_id = "task-transcript-progress"
    ctx = {"redis": fake_redis}

    mock_summary.return_value = "s"
    mock_slide_content.return_value = SlideContent(title="Deck", slides=[Slide(title="S", bullet_points=["b"])])
    mock_generate_pptx.return_value = "/tmp/deck.pptx"

    observed: list[dict] = []
    original_update_progress = update_progress

    async def capture(redis, tid, stage, progress, error=None, sub_stage=None, detail=None):
        await original_update_progress(redis, tid, stage, progress, error, sub_stage, detail)
        raw = await redis.get(f"vidslide:task:{tid}")
        observed.append(json.loads(raw))

    with patch("app.tasks.pipeline.update_progress", new=AsyncMock(side_effect=capture)), \
         patch("app.tasks.pipeline.get_video_info", return_value={"title": "T", "duration": 30, "thumbnail": None}):
        await process_video(ctx, task_id, "youtube", "https://youtu.be/fast")

    stages = [(e["stage"], e["progress"], e["sub_stage"]) for e in observed]

    # Must start with transcript check
    assert stages[0] == (TaskStage.DOWNLOADING, 5, "checking_transcript")
    # Must jump straight to TRANSCRIBING/30/complete after metadata fetch (no DOWNLOADING/15)
    assert (TaskStage.DOWNLOADING, 15, "downloading") not in stages
    assert (TaskStage.EXTRACTING_AUDIO, 20, "extracting") not in stages
    assert (TaskStage.TRANSCRIBING, 30, "complete") in stages
    # Must finish with COMPLETE
    assert stages[-1] == (TaskStage.COMPLETE, 100, None)

    mock_transcribe.assert_not_called()


@pytest.mark.asyncio
@patch("app.tasks.pipeline.generate_pptx")
@patch("app.tasks.pipeline.generate_slide_content")
@patch("app.tasks.pipeline.generate_summary")
@patch("app.tasks.pipeline.transcribe_audio")
@patch("app.tasks.pipeline.extract_audio")
@patch("app.tasks.pipeline.download_youtube_video")
@patch("app.tasks.pipeline.get_youtube_transcript", return_value=None)
async def test_process_video_youtube_falls_back_to_audio_pipeline_when_transcript_none(
    mock_get_transcript,
    mock_download,
    mock_extract,
    mock_transcribe,
    mock_summary,
    mock_slide_content,
    mock_generate_pptx,
    fake_redis,
):
    """When transcript fast-path returns None, full audio pipeline runs."""
    task_id = "task-fallback-1"
    source = "https://youtube.com/watch?v=fallback"
    ctx = {"redis": fake_redis}

    mock_download.return_value = DownloadResult(video_path="/tmp/in.mp4", title="Fallback Video", duration=30.0)
    mock_extract.return_value = "/tmp/audio.mp3"
    mock_transcribe.return_value = TranscriptionResult(text="audio transcript", segments=[], duration=5.0)
    mock_summary.return_value = "fallback summary"
    mock_slide_content.return_value = SlideContent(
        title="Deck", slides=[Slide(title="S1", bullet_points=["b1"])]
    )
    mock_generate_pptx.return_value = "/tmp/fallback.pptx"

    await process_video(ctx, task_id, "youtube", source)

    mock_get_transcript.assert_called_once_with(source)
    mock_download.assert_called_once()
    mock_extract.assert_called_once()
    mock_transcribe.assert_called_once()

    raw = await fake_redis.get(f"vidslide:result:{task_id}")
    assert raw is not None
    data = json.loads(raw)
    assert data["transcript"] == "audio transcript"
    assert data["title"] == "Fallback Video"
