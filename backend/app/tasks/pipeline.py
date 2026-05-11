from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from typing import Any

from app.config import settings
from app.models import TaskStage
from app.services.audio import extract_audio
from app.services.pptx_gen import generate_pptx
from app.services.summarizer import generate_slide_content, generate_summary, generate_unsplash_queries
from app.services.transcription import transcribe_audio
from app.services.rutube import download_rutube_video
from app.services.youtube import download_youtube_video
from app.services.unsplash import fetch_slide_images
from app.services.video_frames import extract_frames_at_timestamps

logger = logging.getLogger(__name__)

PROGRESS_TTL = 3600
RESULT_TTL = 86400


async def update_progress(
    redis: Any,
    task_id: str,
    stage: str,
    progress: int,
    error: str | None = None,
    sub_stage: str | None = None,
    detail: str | None = None,
) -> None:
    key = f"vidslide:task:{task_id}"
    data = json.dumps({
        "stage": stage,
        "progress": progress,
        "error": error,
        "sub_stage": sub_stage,
        "detail": detail,
    })
    await redis.set(key, data, ex=PROGRESS_TTL)
    logger.info(
        "Progress update: task_id=%s, stage=%s, progress=%s, sub_stage=%s, detail=%s",
        task_id,
        stage,
        progress,
        sub_stage,
        detail,
    )


async def process_video(
    ctx: dict[str, Any],
    task_id: str,
    source_type: str,
    source: str,
    title: str | None = None,
    theme: str = "corporate",
) -> None:
    redis = ctx["redis"]
    upload_dir = settings.upload_dir
    output_dir = settings.output_dir

    Path(upload_dir).mkdir(parents=True, exist_ok=True)
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    audio_path: str | None = None

    try:
        if source_type == "rutube":
            await update_progress(
                redis, task_id, TaskStage.DOWNLOADING, 10,
                sub_stage="connecting",
                detail="Connecting to Rutube",
            )
            await update_progress(
                redis, task_id, TaskStage.DOWNLOADING, 15,
                sub_stage="downloading",
                detail="Downloading video",
            )
            download_result = await asyncio.to_thread(download_rutube_video, source, upload_dir)
            video_path = download_result.video_path
            title = title or download_result.title

            await update_progress(
                redis, task_id, TaskStage.EXTRACTING_AUDIO, 20,
                sub_stage="extracting",
                detail="Extracting audio track",
            )
            audio_path = str(Path(upload_dir) / f"{task_id}.mp3")
            _ = await asyncio.to_thread(extract_audio, video_path, audio_path)
            await update_progress(
                redis, task_id, TaskStage.EXTRACTING_AUDIO, 25,
                sub_stage="converting",
                detail="Converting audio format",
            )

            await update_progress(
                redis, task_id, TaskStage.TRANSCRIBING, 30,
                sub_stage="starting",
                detail="Starting transcription",
            )
            transcription = await asyncio.to_thread(transcribe_audio, audio_path)
            await update_progress(
                redis, task_id, TaskStage.TRANSCRIBING, 60,
                sub_stage="complete",
                detail="Transcription complete",
            )
        elif source_type == "youtube":
            await update_progress(
                redis, task_id, TaskStage.DOWNLOADING, 10,
                sub_stage="connecting",
                detail="Connecting to YouTube",
            )
            await update_progress(
                redis, task_id, TaskStage.DOWNLOADING, 15,
                sub_stage="downloading",
                detail="Downloading video",
            )
            download_result = await asyncio.to_thread(download_youtube_video, source, upload_dir)
            video_path = download_result.video_path
            title = title or download_result.title

            await update_progress(
                redis, task_id, TaskStage.EXTRACTING_AUDIO, 20,
                sub_stage="extracting",
                detail="Extracting audio track",
            )
            audio_path = str(Path(upload_dir) / f"{task_id}.mp3")
            _ = await asyncio.to_thread(extract_audio, video_path, audio_path)
            await update_progress(
                redis, task_id, TaskStage.EXTRACTING_AUDIO, 25,
                sub_stage="converting",
                detail="Converting audio format",
            )

            await update_progress(
                redis, task_id, TaskStage.TRANSCRIBING, 30,
                sub_stage="starting",
                detail="Starting transcription",
            )
            transcription = await asyncio.to_thread(transcribe_audio, audio_path)
            await update_progress(
                redis, task_id, TaskStage.TRANSCRIBING, 60,
                sub_stage="complete",
                detail="Transcription complete",
            )
        else:
            video_path = source
            title = title or Path(source).stem

            await update_progress(
                redis, task_id, TaskStage.EXTRACTING_AUDIO, 20,
                sub_stage="extracting",
                detail="Extracting audio track",
            )
            audio_path = str(Path(upload_dir) / f"{task_id}.mp3")
            _ = await asyncio.to_thread(extract_audio, video_path, audio_path)
            await update_progress(
                redis, task_id, TaskStage.EXTRACTING_AUDIO, 25,
                sub_stage="converting",
                detail="Converting audio format",
            )

            await update_progress(
                redis, task_id, TaskStage.TRANSCRIBING, 30,
                sub_stage="starting",
                detail="Starting transcription",
            )
            transcription = await asyncio.to_thread(transcribe_audio, audio_path)
            await update_progress(
                redis, task_id, TaskStage.TRANSCRIBING, 60,
                sub_stage="complete",
                detail="Transcription complete",
            )

        await update_progress(
            redis, task_id, TaskStage.SUMMARIZING, 65,
            sub_stage="generating_summary",
            detail="Generating summary",
        )
        summary = await asyncio.to_thread(generate_summary, transcription.text)

        await update_progress(
            redis, task_id, TaskStage.SUMMARIZING, 70,
            sub_stage="generating_slides",
            detail="Generating slide content",
        )
        slide_content = await asyncio.to_thread(generate_slide_content, transcription.text, summary)

        slide_content.theme = theme

        await update_progress(
            redis, task_id, TaskStage.GENERATING_PPTX, 75,
            sub_stage="creating_slides",
            detail="Creating slide content",
        )

        # --- Image pipeline: Video frames at transcript timestamps -> Unsplash fallback ---
        if video_path and Path(video_path).exists():
            await update_progress(
                redis, task_id, TaskStage.GENERATING_PPTX, 78,
                sub_stage="extracting_frames",
                detail="Extracting frames at transcript timestamps",
            )
            try:
                segments = transcription.segments
                num_slides = len(slide_content.slides)
                if segments and len(segments) >= num_slides:
                    # Map each slide to a speech-aligned timestamp
                    m = len(segments)
                    timestamps = [
                        float(segments[i * m // num_slides].get("start", 0.0))
                        for i in range(num_slides)
                    ]
                elif transcription.duration > 0:
                    dur = transcription.duration
                    timestamps = [dur * (i + 0.5) / num_slides for i in range(num_slides)]
                else:
                    timestamps = [0.0] * num_slides

                frames = await asyncio.to_thread(
                    extract_frames_at_timestamps, video_path, timestamps, upload_dir,
                )
                for i, slide in enumerate(slide_content.slides):
                    if i < len(frames) and frames[i]:
                        slide.image_bytes = frames[i]
            except Exception:
                logger.warning("Timestamped frame extraction failed", exc_info=True)

        slides_without_images = [s for s in slide_content.slides if s.image_bytes is None]
        unsplash_key = settings.unsplash_access_key
        if unsplash_key and slides_without_images:
            await update_progress(
                redis, task_id, TaskStage.GENERATING_PPTX, 80,
                sub_stage="generating_queries",
                detail="Generating image search queries for remaining slides",
            )
            unsplash_queries = await asyncio.to_thread(
                generate_unsplash_queries, slides_without_images,
            )

            await update_progress(
                redis, task_id, TaskStage.GENERATING_PPTX, 83,
                sub_stage="fetching_unsplash",
                detail="Fetching images from Unsplash",
            )
            await asyncio.to_thread(
                fetch_slide_images, slides_without_images, unsplash_key, "landscape", unsplash_queries,
            )

        await update_progress(
            redis, task_id, TaskStage.GENERATING_PPTX, 85,
            sub_stage="generating_pptx",
            detail="Building presentation",
        )
        pptx_path = str(Path(output_dir) / f"{task_id}.pptx")
        _ = await asyncio.to_thread(generate_pptx, slide_content, pptx_path)

        await update_progress(
            redis, task_id, TaskStage.GENERATING_PPTX, 95,
            sub_stage="finalizing",
            detail="Finalizing presentation",
        )

        await update_progress(redis, task_id, TaskStage.COMPLETE, 100)

        result_key = f"vidslide:result:{task_id}"
        result_data = json.dumps(
            {
                "summary": summary,
                "pptx_path": pptx_path,
                "transcript": transcription.text,
                "title": title,
            }
        )
        await redis.set(result_key, result_data, ex=RESULT_TTL)

        logger.info("Pipeline complete: task_id=%s", task_id)
    except Exception as exc:
        logger.error("Pipeline failed: task_id=%s, error=%s", task_id, exc, exc_info=True)
        await update_progress(redis, task_id, TaskStage.FAILED, 0, error=str(exc))
        raise
    finally:
        if audio_path:
            Path(audio_path).unlink(missing_ok=True)
