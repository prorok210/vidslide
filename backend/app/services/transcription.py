"""Transcription service using faster-whisper (local, no API key needed)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from faster_whisper import WhisperModel

from app.models import TranscriptionResult

logger = logging.getLogger(__name__)


def transcribe_audio(
    audio_path: str,
    progress_callback: Callable[[int, int], None] | None = None,
    model_size: str = "base",
    device: str = "cpu",
    compute_type: str = "int8",
) -> TranscriptionResult:
    """Transcribe audio file using faster-whisper.

    Returns TranscriptionResult with full text AND timestamped segments.
    Segments are preserved so slide→video frame alignment can use
    exact speech timestamps.
    """
    if not Path(audio_path).exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    logger.info(
        "Starting transcription: audio_path=%s, model=%s, device=%s",
        audio_path,
        model_size,
        device,
    )

    model = WhisperModel(model_size, device=device, compute_type=compute_type)

    segments_generator, info = model.transcribe(audio_path, beam_size=5)

    detected_language = info.language if info is not None else "unknown"
    duration = info.duration if info is not None else 0.0
    logger.info(
        "Detected language: %s, duration: %.2fs",
        detected_language,
        duration,
    )

    text_parts: list[str] = []
    segments: list[dict] = []
    for seg in segments_generator:
        text_parts.append(seg.text.strip())
        segments.append({
            "start": round(seg.start, 2),
            "end": round(seg.end, 2),
            "text": seg.text.strip(),
        })

    full_text = " ".join(text_parts)
    logger.info(
        "Transcription complete: text_length=%d chars, segments=%d, language=%s",
        len(full_text),
        len(segments),
        detected_language,
    )

    if progress_callback is not None:
        progress_callback(1, 1)

    return TranscriptionResult(
        text=full_text,
        segments=segments,
        duration=duration,
    )
