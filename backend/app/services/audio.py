"""Audio extraction and chunking service using ffmpeg and pydub."""

from __future__ import annotations

import logging
import math
import subprocess
from pathlib import Path

from pydub import AudioSegment

logger = logging.getLogger(__name__)

# Overlap for audio chunking (used in transcription.py as well)
OVERLAP_SECONDS = 5.0


def extract_audio(video_path: str, output_path: str) -> str:
    """Extract audio from video file as mono mp3 at 64kbps, 16kHz.

    Optimized for Whisper API: mono, 16kHz sample rate, low bitrate to minimize file size.
    """
    logger.info(f"Starting audio extraction: video_path={video_path}, output_path={output_path}")
    
    cmd = [
        "ffmpeg",
        "-i", video_path,
        "-vn",
        "-c:a", "libmp3lame",
        "-b:a", "64k",
        "-ar", "16000",
        "-ac", "1",
        "-y",
        output_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    
    if result.returncode != 0:
        logger.error(f"ffmpeg audio extraction failed: {result.stderr[:500]}")
        raise RuntimeError(f"ffmpeg audio extraction failed: {result.stderr[:500]}")
    
    if not Path(output_path).exists():
        logger.error(f"ffmpeg produced no output file: {output_path}")
        raise RuntimeError(f"ffmpeg produced no output file: {output_path}")
    
    file_size_mb = Path(output_path).stat().st_size / (1024 * 1024)
    logger.info(f"Audio extraction complete: output_path={output_path}, size_mb={file_size_mb:.2f}")
    
    return output_path


def get_audio_duration(audio_path: str) -> float:
    """Return audio duration in seconds using ffprobe."""
    logger.debug(f"Getting audio duration: audio_path={audio_path}")
    
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        audio_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    
    if result.returncode != 0:
        logger.error(f"ffprobe failed: {result.stderr[:500]}")
        raise RuntimeError(f"ffprobe failed: {result.stderr[:500]}")
    
    duration = float(result.stdout.strip())
    logger.debug(f"Audio duration: {duration:.2f}s")
    
    return duration


def split_audio_chunks(
    audio_path: str,
    max_chunk_size_mb: int = 24,
    overlap_seconds: float = OVERLAP_SECONDS,
) -> list[str]:
    """Split audio into chunks of max_chunk_size_mb with overlap.

    If the file is smaller than max_chunk_size_mb, returns [audio_path] unchanged.
    Chunks are written as mp3 files next to the original with _chunk_N suffix.
    """
    file_size_mb = Path(audio_path).stat().st_size / (1024 * 1024)
    logger.info(f"Checking audio chunking: audio_path={audio_path}, size_mb={file_size_mb:.2f}, max_chunk_size_mb={max_chunk_size_mb}")
    
    if file_size_mb <= max_chunk_size_mb:
        logger.info("Audio file within size limit, no chunking needed")
        return [audio_path]

    logger.info(f"Audio file exceeds {max_chunk_size_mb}MB, splitting into chunks with {overlap_seconds}s overlap")
    
    audio = AudioSegment.from_file(audio_path)
    total_duration_ms = len(audio)

    # Calculate chunk duration proportionally to file size
    num_chunks = math.ceil(file_size_mb / max_chunk_size_mb)
    chunk_duration_ms = total_duration_ms // num_chunks
    overlap_ms = int(overlap_seconds * 1000)
    
    logger.info(f"Calculated chunking: num_chunks={num_chunks}, chunk_duration_ms={chunk_duration_ms}, overlap_ms={overlap_ms}")

    chunks: list[str] = []
    stem = Path(audio_path).stem
    parent = Path(audio_path).parent

    start = 0
    idx = 0
    while start < total_duration_ms:
        end = min(start + chunk_duration_ms, total_duration_ms)
        chunk = audio[start:end]
        chunk_path = str(parent / f"{stem}_chunk_{idx}.mp3")
        chunk.export(chunk_path, format="mp3", bitrate="64k")
        chunks.append(chunk_path)
        logger.debug(f"Created chunk {idx}: {chunk_path}, start={start}ms, end={end}ms")
        idx += 1
        start = end - overlap_ms if end < total_duration_ms else total_duration_ms

    logger.info(f"Audio chunking complete: created {len(chunks)} chunks")
    return chunks
