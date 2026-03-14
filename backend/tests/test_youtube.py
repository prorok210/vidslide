"""Tests for YouTube download service."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from yt_dlp.utils import DownloadError

from app.models import DownloadResult
from app.services.youtube import (
    VideoTooLongError,
    VideoUnavailableError,
    YouTubeDownloadError,
    download_youtube_video,
    get_video_info,
    validate_youtube_url,
)


# ---------------------------------------------------------------------------
# validate_youtube_url
# ---------------------------------------------------------------------------


class TestValidateYoutubeUrl:
    """Tests for validate_youtube_url regex matching."""

    @pytest.mark.parametrize(
        "url",
        [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "http://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtu.be/dQw4w9WgXcQ",
            "https://www.youtube.com/shorts/abc123",
        ],
    )
    def test_valid_urls(self, url: str):
        assert validate_youtube_url(url) is True

    @pytest.mark.parametrize(
        "url",
        [
            "https://vimeo.com/123456",
            "https://example.com/video",
            "not-a-url",
            "",
            "https://youtube.com/playlist?list=PLrAXtmE",
            "https://youtube.com/channel/UC12345",
        ],
    )
    def test_invalid_urls(self, url: str):
        assert validate_youtube_url(url) is False


# ---------------------------------------------------------------------------
# get_video_info
# ---------------------------------------------------------------------------


class TestGetVideoInfo:
    """Tests for get_video_info metadata extraction."""

    @patch("app.services.youtube.yt_dlp.YoutubeDL")
    def test_success(self, mock_ydl_cls):
        mock_ydl = MagicMock()
        mock_ydl.extract_info.return_value = {
            "title": "Test Video",
            "duration": 120,
            "thumbnail": "https://img.youtube.com/thumb.jpg",
        }
        mock_ydl_cls.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_cls.return_value.__exit__ = MagicMock(return_value=False)

        result = get_video_info("https://youtube.com/watch?v=abc123")

        assert result["title"] == "Test Video"
        assert result["duration"] == 120
        assert result["thumbnail"] == "https://img.youtube.com/thumb.jpg"
        mock_ydl.extract_info.assert_called_once_with(
            "https://youtube.com/watch?v=abc123", download=False,
        )

    @patch("app.services.youtube.yt_dlp.YoutubeDL")
    def test_missing_fields_use_defaults(self, mock_ydl_cls):
        """When yt-dlp returns None/missing keys, defaults are used."""
        mock_ydl = MagicMock()
        mock_ydl.extract_info.return_value = {}
        mock_ydl_cls.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_cls.return_value.__exit__ = MagicMock(return_value=False)

        result = get_video_info("https://youtube.com/watch?v=abc123")

        assert result["title"] == "Untitled"
        assert result["duration"] == 0
        assert result["thumbnail"] is None

    @patch("app.services.youtube.yt_dlp.YoutubeDL")
    def test_download_error_raises_video_unavailable(self, mock_ydl_cls):
        mock_ydl = MagicMock()
        mock_ydl.extract_info.side_effect = DownloadError("Video is private")
        mock_ydl_cls.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_cls.return_value.__exit__ = MagicMock(return_value=False)

        with pytest.raises(VideoUnavailableError, match="Cannot access video"):
            get_video_info("https://youtube.com/watch?v=private")


# ---------------------------------------------------------------------------
# download_youtube_video
# ---------------------------------------------------------------------------


class TestDownloadYoutubeVideo:
    """Tests for download_youtube_video full flow."""

    @patch("app.services.youtube.yt_dlp.YoutubeDL")
    @patch("app.services.youtube.get_video_info")
    def test_success(self, mock_info, mock_ydl_cls):
        mock_info.return_value = {
            "title": "Test Video",
            "duration": 120,
            "thumbnail": "https://thumb.jpg",
        }

        mock_ydl = MagicMock()
        mock_ydl.extract_info.return_value = {"id": "abc123", "ext": "webm"}
        mock_ydl.prepare_filename.return_value = "/tmp/out/abc123.webm"
        mock_ydl_cls.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_cls.return_value.__exit__ = MagicMock(return_value=False)

        result = download_youtube_video(
            "https://youtube.com/watch?v=abc123", "/tmp/out",
        )

        assert isinstance(result, DownloadResult)
        assert result.video_path == "/tmp/out/abc123.mp3"
        assert result.title == "Test Video"
        assert result.duration == 120

    @patch("app.services.youtube.get_video_info")
    def test_video_too_long_raises(self, mock_info):
        """Videos exceeding max_video_duration_minutes are rejected."""
        mock_info.return_value = {
            "title": "Super Long Video",
            "duration": 99999,  # way over 60-min default
            "thumbnail": None,
        }

        with pytest.raises(VideoTooLongError):
            download_youtube_video(
                "https://youtube.com/watch?v=long", "/tmp/out",
            )

    @patch("app.services.youtube.yt_dlp.YoutubeDL")
    @patch("app.services.youtube.get_video_info")
    def test_download_error_raises_youtube_download_error(
        self, mock_info, mock_ydl_cls,
    ):
        mock_info.return_value = {
            "title": "Test Video",
            "duration": 120,
            "thumbnail": None,
        }

        mock_ydl = MagicMock()
        mock_ydl.extract_info.side_effect = DownloadError("Network failure")
        mock_ydl_cls.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_cls.return_value.__exit__ = MagicMock(return_value=False)

        with pytest.raises(YouTubeDownloadError, match="Download failed"):
            download_youtube_video(
                "https://youtube.com/watch?v=fail", "/tmp/out",
            )
