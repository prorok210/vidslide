"""Transcription service using OpenAI Whisper API with chunking support."""

from __future__ import annotations

from pathlib import Path

from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import settings
from app.models import TranscriptionResult
from app.services.audio import split_audio_chunks


def _get_client() -> OpenAI:
    return OpenAI(api_key=settings.openai_api_key)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    reraise=True,
)
def _transcribe_single(client: OpenAI, audio_path: str) -> dict:
    """Transcribe a single audio file via Whisper API. Retries on rate limit."""
    with open(audio_path, "rb") as f:
        response = client.audio.transcriptions.create(
            model="whisper-1",
            file=f,
            response_format="verbose_json",
        )
    return {
        "text": response.text,
        "segments": [
            {"start": s.start, "end": s.end, "text": s.text}
            for s in (response.segments or [])
        ],
        "duration": response.duration or 0.0,
    }


def transcribe_audio(audio_path: str) -> TranscriptionResult:
    """Transcribe audio file. Automatically chunks if file exceeds 24MB.

    Returns TranscriptionResult with full stitched text and segments.
    """
    client = _get_client()
    chunks = split_audio_chunks(audio_path, max_chunk_size_mb=settings.whisper_chunk_size_mb)

    if len(chunks) == 1:
        result = _transcribe_single(client, chunks[0])
        return TranscriptionResult(
            text=result["text"],
            segments=result["segments"],
            duration=result["duration"],
        )

    # Multi-chunk: transcribe each, stitch together
    all_text: list[str] = []
    all_segments: list[dict] = []
    total_duration = 0.0
    time_offset = 0.0

    for i, chunk_path in enumerate(chunks):
        result = _transcribe_single(client, chunk_path)
        chunk_text = result["text"]

        # Skip overlap region for non-first chunks (first ~5 seconds)
        if i > 0 and result["segments"]:
            # Remove segments that fall within overlap window
            filtered_segments = [
                s for s in result["segments"] if s["start"] >= 5.0
            ]
            if filtered_segments:
                chunk_text = " ".join(s["text"] for s in filtered_segments)
                for seg in filtered_segments:
                    all_segments.append({
                        "start": seg["start"] + time_offset,
                        "end": seg["end"] + time_offset,
                        "text": seg["text"],
                    })
        else:
            for seg in result["segments"]:
                all_segments.append({
                    "start": seg["start"] + time_offset,
                    "end": seg["end"] + time_offset,
                    "text": seg["text"],
                })

        all_text.append(chunk_text)
        chunk_duration = result["duration"]
        # Offset next chunk's timestamps (subtract overlap)
        time_offset += chunk_duration - 5.0 if i < len(chunks) - 1 else chunk_duration
        total_duration += chunk_duration

    return TranscriptionResult(
        text=" ".join(all_text),
        segments=all_segments,
        duration=total_duration,
    )
