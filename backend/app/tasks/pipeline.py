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
from app.services.summarizer import generate_slide_content, generate_summary
from app.services.transcription import transcribe_audio
from app.services.youtube import download_youtube_video

logger = logging.getLogger(__name__)

PROGRESS_TTL = 3600
RESULT_TTL = 86400


async def update_progress(
    redis: Any,
    task_id: str,
    stage: str,
    progress: int,
    error: str | None = None,
) -> None:
    key = f"vidslide:task:{task_id}"
    data = json.dumps({"stage": stage, "progress": progress, "error": error})
    await redis.set(key, data, ex=PROGRESS_TTL)
    logger.info(
        "Progress update: task_id=%s, stage=%s, progress=%s",
        task_id,
        stage,
        progress,
    )


async def process_video(
    ctx: dict[str, Any],
    task_id: str,
    source_type: str,
    source: str,
    title: str | None = None,
) -> None:
    redis = ctx["redis"]
    upload_dir = settings.upload_dir
    output_dir = settings.output_dir

    Path(upload_dir).mkdir(parents=True, exist_ok=True)
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    audio_path: str | None = None

    try:
        if source_type == "youtube":
            await update_progress(redis, task_id, TaskStage.DOWNLOADING, 10)
            download_result = await asyncio.to_thread(download_youtube_video, source, upload_dir)
            video_path = download_result.video_path
            title = title or download_result.title
        else:
            video_path = source
            title = title or Path(source).stem

        await update_progress(redis, task_id, TaskStage.EXTRACTING_AUDIO, 20)
        audio_path = str(Path(upload_dir) / f"{task_id}.mp3")
        _ = await asyncio.to_thread(extract_audio, video_path, audio_path)

        await update_progress(redis, task_id, TaskStage.TRANSCRIBING, 40)
        transcription = await asyncio.to_thread(transcribe_audio, audio_path)

        await update_progress(redis, task_id, TaskStage.SUMMARIZING, 65)
        summary = await asyncio.to_thread(generate_summary, transcription.text)

        slide_content = await asyncio.to_thread(generate_slide_content, transcription.text, summary)

        await update_progress(redis, task_id, TaskStage.GENERATING_PPTX, 85)
        pptx_path = str(Path(output_dir) / f"{task_id}.pptx")
        _ = await asyncio.to_thread(generate_pptx, slide_content, pptx_path)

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
