"""Rutube download service using yt-dlp Python API."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import yt_dlp
from yt_dlp.utils import DownloadError

from app.config import settings
from app.models import DownloadResult

logger = logging.getLogger(__name__)

RUTUBE_URL_PATTERN = re.compile(
    r"^(https?://)?(www\.)?rutube\.ru/video/[\w-]+",
)


class VideoTooLongError(Exception):
    pass


class VideoUnavailableError(Exception):
    pass


class RutubeDownloadError(Exception):
    pass


def validate_rutube_url(url: str) -> bool:
    """Check if URL matches Rutube video patterns."""
    is_valid = bool(RUTUBE_URL_PATTERN.match(url))
    logger.debug(f"Rutube URL validation: url={url}, valid={is_valid}")
    return is_valid


def _cookies_opt() -> dict:
    """Return cookiefile option if VIDSLIDE_COOKIES_FILE is set and the file exists."""
    path = settings.cookies_file
    if path and Path(path).is_file():
        logger.info(f"Using cookies file: {path}")
        return {"cookiefile": path}
    return {}


def _ydl_opts(extra: dict | None = None) -> dict:
    """Merge base options with cookies and JS runtime options."""
    base: dict = {
        "quiet": True,
        "no_warnings": True,
        "js_runtimes": {"node": {"path": "/usr/bin/node"}},
    }
    merged = {**base, **_cookies_opt(), **(extra or {})}

    return merged


def get_video_info(url: str) -> dict:
    """Extract metadata without downloading. Returns dict with title, duration, thumbnail."""
    logger.info(f"Fetching video info: url={url}")

    opts = _ydl_opts({"skip_download": True})
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
            result = {
                "title": info.get("title", "Untitled"),
                "duration": info.get("duration", 0),
                "thumbnail": info.get("thumbnail"),
            }
            logger.info(f"Video info retrieved: title={result['title']}, duration={result['duration']}s")
            return result
    except DownloadError as e:
        logger.error(f"Failed to fetch video info: {e}", exc_info=True)
        raise VideoUnavailableError(f"Cannot access video: {e}") from e


def download_rutube_video(url: str, output_dir: str) -> DownloadResult:
    """Download Rutube video audio. Returns DownloadResult dataclass.

    Validates duration before downloading. Raises VideoTooLongError if over limit.
    """
    logger.info(f"Starting Rutube download: url={url}, output_dir={output_dir}")

    info = get_video_info(url)
    duration = info.get("duration", 0)
    max_seconds = settings.max_video_duration_minutes * 60

    if duration > max_seconds:
        logger.warning(f"Video too long: duration={duration}s, max={max_seconds}s")
        raise VideoTooLongError(
            f"Video is {duration // 60}min, max allowed is {settings.max_video_duration_minutes}min"
        )

    outtmpl = f"{output_dir}/%(id)s.%(ext)s"
    opts = _ydl_opts({
        "format": "bestaudio/best",
        "outtmpl": outtmpl,
        "noplaylist": True,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
            }
        ],
    })

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            result = ydl.extract_info(url, download=True)

            # Use prepare_filename to get the actual output path
            prepared_filename = ydl.prepare_filename(result)
            output_path = str(Path(prepared_filename).with_suffix(".mp3"))

            logger.info(f"Rutube download complete: output_path={output_path}, title={info['title']}, duration={duration}s")

            return DownloadResult(
                video_path=output_path,
                title=info["title"],
                duration=duration,
            )
    except DownloadError as e:
        logger.error(f"Rutube download failed: {e}", exc_info=True)
        raise RutubeDownloadError(f"Download failed: {e}") from e