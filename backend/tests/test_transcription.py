"""Tests for transcription service."""

from __future__ import annotations

from unittest.mock import MagicMock, mock_open, patch

import pytest  # pyright: ignore[reportMissingImports]
from tenacity import wait_none  # pyright: ignore[reportMissingImports]

from app.models import TranscriptionResult
from app.services.transcription import _transcribe_single, transcribe_audio

retryable_transcribe_single = _transcribe_single  # pyright: ignore[reportPrivateUsage]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_gemini_response(text: str):
    """Build a mock Gemini API response object."""
    resp = MagicMock()
    resp.text = text
    return resp


# ---------------------------------------------------------------------------
# _transcribe_single
# ---------------------------------------------------------------------------


class TestTranscribeSingle:
    """Tests for _transcribe_single retry-decorated function."""

    @patch("builtins.open", mock_open(read_data=b"fake audio bytes"))
    def test_success(self, tmp_audio_file, mock_gemini_client):
        """Single transcription call returns expected dict."""
        mock_gemini_client.models.generate_content.return_value = (
            _make_gemini_response("Hello world")
        )

        result = _transcribe_single(mock_gemini_client, tmp_audio_file)

        assert result["text"] == "Hello world"
        assert result["segments"] == []
        assert result["duration"] == 0.0
        mock_gemini_client.models.generate_content.assert_called_once()

    @patch("builtins.open", mock_open(read_data=b"fake audio bytes"))
    def test_retry_on_failure(self, tmp_audio_file, mock_gemini_client):
        """Retries on transient errors (up to 3 attempts)."""
        mock_gemini_client.models.generate_content.side_effect = [
            Exception("rate limit"),
            _make_gemini_response("recovered"),
        ]

        # Disable retry wait to speed up test
        retryable_transcribe_single.retry.wait = wait_none()  # pyright: ignore[reportFunctionMemberAccess]
        try:
            result = _transcribe_single(mock_gemini_client, tmp_audio_file)
            assert result["text"] == "recovered"
            assert mock_gemini_client.models.generate_content.call_count == 2
        finally:
            # Restore original wait strategy
            from tenacity import wait_exponential  # pyright: ignore[reportMissingImports]
            retryable_transcribe_single.retry.wait = wait_exponential(  # pyright: ignore[reportFunctionMemberAccess]
                multiplier=1, min=2, max=30,
            )


# ---------------------------------------------------------------------------
# transcribe_audio — single chunk
# ---------------------------------------------------------------------------


class TestTranscribeAudioSingleChunk:
    """Tests for transcribe_audio when audio fits in one chunk."""

    @patch("builtins.open", mock_open(read_data=b"fake audio bytes"))
    @patch("app.services.transcription._get_client")
    @patch("app.services.transcription.split_audio_chunks")
    def test_single_chunk_returns_transcription_result(
        self, mock_split, mock_get_client, tmp_audio_file,
    ):
        mock_split.return_value = [tmp_audio_file]

        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = (
            _make_gemini_response("Single chunk result")
        )
        mock_get_client.return_value = mock_client

        result = transcribe_audio(tmp_audio_file)

        assert isinstance(result, TranscriptionResult)
        assert result.text == "Single chunk result"
        assert result.segments == []
        assert result.duration == 0.0

    @patch("builtins.open", mock_open(read_data=b"fake audio bytes"))
    @patch("app.services.transcription._get_client")
    @patch("app.services.transcription.split_audio_chunks")
    def test_single_chunk_invokes_progress_callback(
        self, mock_split, mock_get_client, tmp_audio_file,
    ):
        mock_split.return_value = [tmp_audio_file]

        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = (
            _make_gemini_response("Single chunk result")
        )
        mock_get_client.return_value = mock_client

        progress_calls = []

        result = transcribe_audio(
            tmp_audio_file,
            progress_callback=lambda current, total: progress_calls.append((current, total)),
        )

        assert result.text == "Single chunk result"
        assert progress_calls == [(1, 1)]


# ---------------------------------------------------------------------------
# transcribe_audio — multi-chunk stitching
# ---------------------------------------------------------------------------


class TestTranscribeAudioMultiChunk:
    """Tests for transcribe_audio with multiple chunks (text stitching)."""

    @patch("builtins.open", mock_open(read_data=b"fake audio bytes"))
    @patch("app.services.transcription._get_client")
    @patch("app.services.transcription.split_audio_chunks")
    def test_multi_chunk_text_stitching(
        self, mock_split, mock_get_client, tmp_audio_file,
    ):
        """Multi-chunk transcription stitches text from all chunks."""
        mock_split.return_value = [tmp_audio_file, tmp_audio_file]

        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = [
            _make_gemini_response("First chunk content"),
            _make_gemini_response("Second chunk content"),
        ]
        mock_get_client.return_value = mock_client

        result = transcribe_audio(tmp_audio_file)

        assert isinstance(result, TranscriptionResult)
        assert result.text == "First chunk content Second chunk content"
        assert result.segments == []
        assert result.duration == 0.0
        assert mock_client.models.generate_content.call_count == 2

    @patch("builtins.open", mock_open(read_data=b"fake audio bytes"))
    @patch("app.services.transcription._get_client")
    @patch("app.services.transcription.split_audio_chunks")
    def test_three_chunks_stitched_in_order(
        self, mock_split, mock_get_client, tmp_audio_file,
    ):
        """Three chunks stitched in correct order."""
        mock_split.return_value = [tmp_audio_file, tmp_audio_file, tmp_audio_file]

        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = [
            _make_gemini_response("Part one"),
            _make_gemini_response("Part two"),
            _make_gemini_response("Part three"),
        ]
        mock_get_client.return_value = mock_client

        result = transcribe_audio(tmp_audio_file)

        assert result.text == "Part one Part two Part three"
        assert mock_client.models.generate_content.call_count == 3

    @patch("builtins.open", mock_open(read_data=b"fake audio bytes"))
    @patch("app.services.transcription._get_client")
    @patch("app.services.transcription.split_audio_chunks")
    def test_multi_chunk_invokes_progress_callback_for_each_chunk(
        self, mock_split, mock_get_client, tmp_audio_file,
    ):
        mock_split.return_value = [tmp_audio_file, tmp_audio_file, tmp_audio_file]

        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = [
            _make_gemini_response("Part one"),
            _make_gemini_response("Part two"),
            _make_gemini_response("Part three"),
        ]
        mock_get_client.return_value = mock_client

        progress_calls = []

        result = transcribe_audio(
            tmp_audio_file,
            progress_callback=lambda current, total: progress_calls.append((current, total)),
        )

        assert result.text == "Part one Part two Part three"
        assert progress_calls == [(1, 3), (2, 3), (3, 3)]
