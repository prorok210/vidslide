"""Transcription service using Google Gemini multimodal audio input."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from google import genai  # pyright: ignore[reportAttributeAccessIssue, reportMissingImports]
from google.genai import types  # pyright: ignore[reportMissingImports]
from tenacity import retry, stop_after_attempt, wait_exponential  # pyright: ignore[reportMissingImports]

from app.config import settings
from app.models import TranscriptionResult
from app.services.audio import OVERLAP_SECONDS, split_audio_chunks

logger = logging.getLogger(__name__)

TRANSCRIPTION_PROMPT = (
    "Transcribe this audio file verbatim. "
    "Return ONLY the transcription text, nothing else. "
    "Preserve the original language of the audio."
)


def _get_client() -> genai.Client:
    return genai.Client(api_key=settings.gemini_api_key)


def _get_mime_type(audio_path: str) -> str:
    """Determine MIME type from file extension."""
    ext = Path(audio_path).suffix.lower()
    mime_map = {
        ".mp3": "audio/mpeg",
        ".wav": "audio/wav",
        ".ogg": "audio/ogg",
        ".flac": "audio/flac",
        ".aac": "audio/aac",
        ".m4a": "audio/mp4",
        ".webm": "audio/webm",
    }
    return mime_map.get(ext, "audio/mpeg")


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    reraise=True,
)
def _transcribe_single(client: genai.Client, audio_path: str) -> dict[str, Any]:
    """Transcribe a single audio file via Gemini multimodal. Retries on failure."""
    logger.info(f"Calling Gemini API for transcription: audio_path={audio_path}")

    mime_type = _get_mime_type(audio_path)

    with open(audio_path, "rb") as f:
        audio_bytes = f.read()

    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=[
            types.Content(
                role="user",
                parts=[
                    types.Part.from_bytes(data=audio_bytes, mime_type=mime_type),
                    types.Part.from_text(text=TRANSCRIPTION_PROMPT),
                ],
            ),
        ],
    )

    text = response.text or ""

    result = {
        "text": text.strip(),
        "segments": [],
        "duration": 0.0,
    }

    logger.info(f"Gemini transcription response: text_length={len(str(result['text']))} chars")

    return result


def transcribe_audio(
    audio_path: str,
    progress_callback: Callable[[int, int], None] | None = None,
) -> TranscriptionResult:
    """Transcribe audio file. Automatically chunks if file exceeds size limit.

    Returns TranscriptionResult with full stitched text.
    Note: Gemini does not return segment-level timestamps like Whisper.
    """
    logger.info(f"Starting transcription: audio_path={audio_path}")

    client = _get_client()
    chunks = split_audio_chunks(audio_path, max_chunk_size_mb=settings.whisper_chunk_size_mb)

    if len(chunks) == 1:
        logger.info("Single chunk transcription")
        result = _transcribe_single(client, chunks[0])
        if progress_callback is not None:
            progress_callback(1, 1)
        return TranscriptionResult(
            text=result["text"],
            segments=result["segments"],
            duration=result["duration"],
        )

    # Multi-chunk: transcribe each, stitch together
    logger.info(f"Multi-chunk transcription: {len(chunks)} chunks")
    all_text: list[str] = []

    for i, chunk_path in enumerate(chunks):
        logger.info(f"Transcribing chunk {i+1}/{len(chunks)}: {chunk_path}")
        result = _transcribe_single(client, chunk_path)
        all_text.append(result["text"])
        if progress_callback is not None:
            progress_callback(i + 1, len(chunks))

    final_result = TranscriptionResult(
        text=" ".join(all_text),
        segments=[],
        duration=0.0,
    )

    logger.info(f"Transcription complete: text_length={len(final_result.text)} chars")

    return final_result
