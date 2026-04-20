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


# ---------------------------------------------------------------------------
# _extract_video_id
# ---------------------------------------------------------------------------


class TestExtractVideoId:
    """Tests for _extract_video_id helper."""

    from app.services.youtube import _extract_video_id  # noqa: PLC0415

    @pytest.mark.parametrize(
        "url, expected_id",
        [
            ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://www.youtube.com/shorts/abc123xyz", "abc123xyz"),
            ("http://youtube.com/watch?v=XYZ-abc_123", "XYZ-abc_123"),
        ],
    )
    def test_extracts_known_ids(self, url: str, expected_id: str):
        from app.services.youtube import _extract_video_id
        assert _extract_video_id(url) == expected_id

    @pytest.mark.parametrize(
        "url",
        [
            "https://vimeo.com/123456",
            "https://example.com/video",
            "not-a-url",
            "",
        ],
    )
    def test_returns_none_for_non_youtube(self, url: str):
        from app.services.youtube import _extract_video_id
        assert _extract_video_id(url) is None


# ---------------------------------------------------------------------------
# get_youtube_transcript
# ---------------------------------------------------------------------------


class TestGetYoutubeTranscript:
    """Tests for the transcript fast-path (youtube-transcript-api v2).

    v2 API changes vs v1:
      - YouTubeTranscriptApi is instantiated: api = YouTubeTranscriptApi()
      - api.list(video_id) replaces YouTubeTranscriptApi.list_transcripts(video_id)
      - FetchedTranscript is iterable of FetchedTranscriptSnippet objects with .text attr
      - CouldNotRetrieveTranscript is the unified base exception for all failure modes
    """

    @staticmethod
    def _make_snippet(text, start=0.0, duration=1.0):
        """Create a mock FetchedTranscriptSnippet with .text attribute."""
        s = MagicMock()
        s.text = text
        s.start = start
        s.duration = duration
        return s

    def _make_api_mock(self, fake_list):
        """Return a mock YouTubeTranscriptApi instance whose .list() returns fake_list."""
        mock_instance = MagicMock()
        mock_instance.list.return_value = fake_list
        return mock_instance

    @patch("app.services.youtube._extract_video_id", return_value="dQw4w9WgXcQ")
    def test_returns_transcription_result_on_success(self, _mock_id):
        """Happy path: transcript API returns snippets, result is stitched."""
        snippets = [self._make_snippet("Hello"), self._make_snippet("world", start=1.0)]
        fake_transcript = MagicMock()
        fake_transcript.fetch.return_value = snippets

        fake_list = MagicMock()
        fake_list.find_manually_created_transcript.side_effect = Exception("no manual")
        fake_list.find_generated_transcript.return_value = fake_transcript

        mock_instance = self._make_api_mock(fake_list)
        with patch("app.services.youtube.YouTubeTranscriptApi", return_value=mock_instance):
            from app.services.youtube import get_youtube_transcript
            result = get_youtube_transcript("https://youtube.com/watch?v=dQw4w9WgXcQ")

        assert result is not None
        assert result.text == "Hello world"
        assert result.segments == []
        assert result.duration == 0.0

    @patch("app.services.youtube._extract_video_id", return_value="dQw4w9WgXcQ")
    def test_prefers_manual_transcript_over_generated(self, _mock_id):
        """Manual transcript is chosen before auto-generated when both exist."""
        snippets = [self._make_snippet("Manual caption")]
        fake_transcript = MagicMock()
        fake_transcript.fetch.return_value = snippets

        fake_list = MagicMock()
        fake_list.find_manually_created_transcript.return_value = fake_transcript

        mock_instance = self._make_api_mock(fake_list)
        with patch("app.services.youtube.YouTubeTranscriptApi", return_value=mock_instance):
            from app.services.youtube import get_youtube_transcript
            result = get_youtube_transcript("https://youtube.com/watch?v=dQw4w9WgXcQ")

        assert result is not None
        assert result.text == "Manual caption"
        fake_list.find_generated_transcript.assert_not_called()

    def test_returns_none_when_video_id_unparseable(self):
        from app.services.youtube import get_youtube_transcript
        result = get_youtube_transcript("https://vimeo.com/12345")
        assert result is None

    @patch("app.services.youtube._extract_video_id", return_value="abc123")
    def test_returns_none_on_could_not_retrieve_transcript(self, _mock_id):
        """CouldNotRetrieveTranscript (covers disabled, not found, unavailable) returns None."""
        from youtube_transcript_api import CouldNotRetrieveTranscript  # type: ignore[import-untyped]

        mock_instance = MagicMock()
        mock_instance.list.side_effect = CouldNotRetrieveTranscript("abc123")
        with patch("app.services.youtube.YouTubeTranscriptApi", return_value=mock_instance):
            from app.services.youtube import get_youtube_transcript
            result = get_youtube_transcript("https://youtube.com/watch?v=abc123")

        assert result is None

    @patch("app.services.youtube._extract_video_id", return_value="abc123")
    def test_returns_none_on_network_error(self, _mock_id):
        """Network errors / IP blocks are caught and return None (non-fatal)."""
        mock_instance = MagicMock()
        mock_instance.list.side_effect = ConnectionError("datacenter IP blocked")
        with patch("app.services.youtube.YouTubeTranscriptApi", return_value=mock_instance):
            from app.services.youtube import get_youtube_transcript
            result = get_youtube_transcript("https://youtube.com/watch?v=abc123")

        assert result is None

    @patch("app.services.youtube._extract_video_id", return_value="abc123")
    def test_returns_none_when_transcript_text_is_empty(self, _mock_id):
        """Transcripts consisting only of empty/whitespace snippets return None."""
        snippets = [self._make_snippet("   "), self._make_snippet("", start=1.0)]
        fake_transcript = MagicMock()
        fake_transcript.fetch.return_value = snippets

        fake_list = MagicMock()
        fake_list.find_manually_created_transcript.side_effect = Exception("no manual")
        fake_list.find_generated_transcript.return_value = fake_transcript

        mock_instance = self._make_api_mock(fake_list)
        with patch("app.services.youtube.YouTubeTranscriptApi", return_value=mock_instance):
            from app.services.youtube import get_youtube_transcript
            result = get_youtube_transcript("https://youtube.com/watch?v=abc123")

        assert result is None


# ---------------------------------------------------------------------------
# _ydl_opts player_client hardening
# ---------------------------------------------------------------------------


class TestYdlOptsPlayerClientHardening:
    """Verify that _ydl_opts always injects the explicit player_client list."""

    def test_player_client_always_present(self):
        from app.services.youtube import _PLAYER_CLIENTS, _ydl_opts
        opts = _ydl_opts()
        assert "extractor_args" in opts
        assert opts["extractor_args"]["youtube"]["player_client"] == _PLAYER_CLIENTS

    def test_player_client_not_overwritten_by_extra(self):
        """Extra dict cannot accidentally stomp the player_client list."""
        from app.services.youtube import _PLAYER_CLIENTS, _ydl_opts
        opts = _ydl_opts({"extractor_args": {"youtube": {"player_client": ["web"]}}})
        # Our code sets it last so it wins over the extra dict
        assert opts["extractor_args"]["youtube"]["player_client"] == _PLAYER_CLIENTS

    def test_pot_provider_coexists_with_player_client(self):
        """bgutil POT key is merged alongside player_client without collision."""
        from app.services.youtube import _ydl_opts
        with patch("app.services.youtube.settings") as mock_settings:
            mock_settings.cookies_file = ""
            mock_settings.bgutil_url = "http://bgutil-provider:4416"
            opts = _ydl_opts()
        assert "youtubepot-bgutilhttp" in opts["extractor_args"]
        assert "youtube" in opts["extractor_args"]
