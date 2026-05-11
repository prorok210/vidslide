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

    Runs locally on CPU using the specified model size.
    Model is downloaded on first use and cached in ~/.cache/huggingface/.

    Args:
        audio_path: Path to audio file (mp3, wav, etc.)
        progress_callback: Optional callback (current_chunk, total_chunks)
        model_size: Whisper model size (tiny, base, small, medium, large-v3)
        device: cpu or cuda
        compute_type: int8, float16, float32

    Returns:
        TranscriptionResult with full text, empty segments and duration.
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

    segments, info = model.transcribe(audio_path, beam_size=5)

    detected_language = info.language if info is not None else "unknown"
    duration = info.duration if info is not None else 0.0
    logger.info(
        "Detected language: %s, duration: %.2fs",
        detected_language,
        duration,
    )

    text_parts: list[str] = []
    for segment in segments:
        text_parts.append(segment.text.strip())

    full_text = " ".join(text_parts)
    logger.info(
        "Transcription complete: text_length=%d chars, language=%s",
        len(full_text),
        detected_language,
    )

    if progress_callback is not None:
        progress_callback(1, 1)

    return TranscriptionResult(
        text=full_text,
        segments=[],
        duration=duration,
    )
