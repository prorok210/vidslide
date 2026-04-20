"""YouTube download service using yt-dlp Python API."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import yt_dlp
from yt_dlp.utils import DownloadError

from app.config import settings
from app.models import DownloadResult, TranscriptionResult

try:
    from youtube_transcript_api import (  # type: ignore[import-untyped]
        CouldNotRetrieveTranscript,
        YouTubeTranscriptApi,
    )
    _TRANSCRIPT_API_AVAILABLE = True
except ImportError:
    _TRANSCRIPT_API_AVAILABLE = False

logger = logging.getLogger(__name__)

YOUTUBE_URL_PATTERN = re.compile(
    r"^(https?://)?(www\.)?(youtube\.com/(watch\?v=|shorts/)|youtu\.be/)[\w-]+",
)

# Ordered list of yt-dlp player clients to try for public videos.
# android_vr: no PO Token required, works cookieless for most public content.
# web_embedded: no PO Token required, works for most embeddable public content.
# Both are confirmed compatible with bgutil POT provider as of yt-dlp 2026.x.
_PLAYER_CLIENTS = ["android_vr", "web_embedded"]


class VideoTooLongError(Exception):
    pass


class VideoUnavailableError(Exception):
    pass


class YouTubeDownloadError(Exception):
    pass


class TranscriptUnavailableError(Exception):
    """Raised when no usable transcript/caption track exists for a video."""
    pass


def validate_youtube_url(url: str) -> bool:
    """Check if URL matches YouTube video patterns."""
    is_valid = bool(YOUTUBE_URL_PATTERN.match(url))
    logger.debug(f"YouTube URL validation: url={url}, valid={is_valid}")
    return is_valid


def _extract_video_id(url: str) -> str | None:
    """Extract the YouTube video ID from a URL. Returns None if not parseable."""
    # youtu.be/<id>
    short = re.search(r"youtu\.be/([\w-]+)", url)
    if short:
        return short.group(1)
    # youtube.com/watch?v=<id> or /shorts/<id>
    long = re.search(r"(?:watch\?v=|shorts/)([\w-]+)", url)
    if long:
        return long.group(1)
    return None


def _cookies_opt() -> dict:
    """Return cookiefile option if VIDSLIDE_COOKIES_FILE is set and the file exists."""
    path = settings.cookies_file
    if path and Path(path).is_file():
        logger.info(f"Using cookies file: {path}")
        return {"cookiefile": path}
    return {}


def _pot_opts() -> dict:
    """Return extractor_args for bgutil POT provider if VIDSLIDE_BGUTIL_URL is set."""
    url = settings.bgutil_url
    if url:
        logger.info(f"Using bgutil POT provider: {url}")
        return {"extractor_args": {"youtubepot-bgutilhttp": {"base_url": [url]}}}
    return {}


def _ydl_opts(extra: dict | None = None) -> dict:
    """Merge base options with cookies, JS runtime and POT provider options.

    Always explicitly sets player_client to android_vr + web_embedded so that
    yt-dlp never silently falls back to a client that requires auth or a PO Token
    that the bgutil sidecar cannot provide.
    """
    base: dict = {
        "quiet": True,
        "no_warnings": True,
        "js_runtimes": {"node": {"path": "/usr/bin/node"}},
    }
    merged = {**base, **_cookies_opt(), **(extra or {})}

    # Always inject our explicit player client list into extractor_args["youtube"]
    merged.setdefault("extractor_args", {}).setdefault("youtube", {})["player_client"] = (
        _PLAYER_CLIENTS
    )

    # Merge POT provider opts (adds youtubepot-bgutilhttp key)
    pot = _pot_opts()
    if pot:
        merged["extractor_args"].update(pot["extractor_args"])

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


def get_youtube_transcript(url: str) -> TranscriptionResult | None:
    """Attempt to fetch a pre-existing YouTube transcript (auto-generated or manual).

    Uses youtube-transcript-api which reads caption tracks directly — no audio
    download, no Gemini API call required.  Returns None (does NOT raise) when:
      - No transcript/caption track exists for the video
      - The request is blocked (YouTube blocks datacenter IPs for this endpoint)
      - The video ID cannot be parsed from the URL

    The caller should fall back to the full audio-download → Gemini pipeline when
    this function returns None.

    Args:
        url: A validated YouTube URL.

    Returns:
        TranscriptionResult with the stitched transcript text, or None.
    """
    if not _TRANSCRIPT_API_AVAILABLE:
        logger.warning("youtube-transcript-api not installed; skipping transcript fast-path")
        return None

    video_id = _extract_video_id(url)
    if not video_id:
        logger.warning(f"Could not extract video ID from URL: {url}")
        return None

    logger.info(f"Attempting transcript fast-path: video_id={video_id}")

    try:
        # youtube-transcript-api v2: instantiate the API, then call .list()
        ytt_api = YouTubeTranscriptApi()
        transcript_list = ytt_api.list(video_id)

        # Prefer manually-created transcript; fall back to auto-generated.
        # find_manually_created_transcript raises CouldNotRetrieveTranscript when none exists.
        try:
            transcript = transcript_list.find_manually_created_transcript(["en"])
            logger.info(f"Found manual transcript: video_id={video_id}")
        except Exception:
            transcript = transcript_list.find_generated_transcript(["en"])
            logger.info(f"Found auto-generated transcript: video_id={video_id}")

        fetched = transcript.fetch()
        # FetchedTranscript is iterable; each snippet has .text, .start, .duration
        full_text = " ".join(snippet.text for snippet in fetched if snippet.text)
        full_text = full_text.strip()

        if not full_text:
            logger.info(f"Transcript was empty: video_id={video_id}")
            return None

        logger.info(
            f"Transcript fast-path succeeded: video_id={video_id}, text_length={len(full_text)} chars"
        )
        return TranscriptionResult(text=full_text, segments=[], duration=0.0)

    except CouldNotRetrieveTranscript as e:
        logger.info(f"Transcript fast-path unavailable: video_id={video_id}, reason={e}")
        return None
    except Exception as e:
        # Catches network errors, IP blocks, unexpected API changes — all are
        # non-fatal; the caller will fall through to the full audio pipeline.
        logger.warning(
            f"Transcript fast-path failed (will fall back to audio pipeline): "
            f"video_id={video_id}, error={e}"
        )
        return None


def download_youtube_video(url: str, output_dir: str) -> DownloadResult:
    """Download YouTube video audio. Returns DownloadResult dataclass.

    Validates duration before downloading. Raises VideoTooLongError if over limit.
    """
    logger.info(f"Starting YouTube download: url={url}, output_dir={output_dir}")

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

            logger.info(f"YouTube download complete: output_path={output_path}, title={info['title']}, duration={duration}s")

            return DownloadResult(
                video_path=output_path,
                title=info["title"],
                duration=duration,
            )
    except DownloadError as e:
        logger.error(f"YouTube download failed: {e}", exc_info=True)
        raise YouTubeDownloadError(f"Download failed: {e}") from e
