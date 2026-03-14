"""YouTube download service using yt-dlp Python API."""

from __future__ import annotations

import re
from dataclasses import dataclass

import yt_dlp
from yt_dlp.utils import DownloadError

from app.config import settings

YOUTUBE_URL_PATTERN = re.compile(
    r"^(https?://)?(www\.)?(youtube\.com/(watch\?v=|shorts/)|youtu\.be/)[\w-]+",
)


class VideoTooLongError(Exception):
    pass


class VideoUnavailableError(Exception):
    pass


class YouTubeDownloadError(Exception):
    pass


def validate_youtube_url(url: str) -> bool:
    """Check if URL matches YouTube video patterns."""
    return bool(YOUTUBE_URL_PATTERN.match(url))


def get_video_info(url: str) -> dict:
    """Extract metadata without downloading. Returns dict with title, duration, thumbnail."""
    opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                "title": info.get("title", "Untitled"),
                "duration": info.get("duration", 0),
                "thumbnail": info.get("thumbnail"),
            }
    except DownloadError as e:
        raise VideoUnavailableError(f"Cannot access video: {e}") from e


def download_youtube_video(url: str, output_dir: str) -> dict:
    """Download YouTube video audio. Returns dict with video_path, title, duration.

    Validates duration before downloading. Raises VideoTooLongError if over limit.
    """
    info = get_video_info(url)
    duration = info.get("duration", 0)
    max_seconds = settings.max_video_duration_minutes * 60

    if duration > max_seconds:
        raise VideoTooLongError(
            f"Video is {duration // 60}min, max allowed is {settings.max_video_duration_minutes}min"
        )

    outtmpl = f"{output_dir}/%(id)s.%(ext)s"
    opts = {
        "format": "bestaudio/best",
        "outtmpl": outtmpl,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
            }
        ],
    }

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            result = ydl.extract_info(url, download=True)
            # After FFmpegExtractAudio, extension changes to mp3
            video_id = result.get("id", "unknown")
            video_path = f"{output_dir}/{video_id}.mp3"
            return {
                "video_path": video_path,
                "title": info["title"],
                "duration": duration,
            }
    except DownloadError as e:
        raise YouTubeDownloadError(f"Download failed: {e}") from e
