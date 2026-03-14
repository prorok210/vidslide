"""Tests for transcription service."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from tenacity import wait_none

from app.models import TranscriptionResult
from app.services.audio import OVERLAP_SECONDS
from app.services.transcription import _transcribe_single, transcribe_audio


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_whisper_response(text: str, segments: list[dict], duration: float):
    """Build a mock Whisper API response object."""
    resp = MagicMock()
    resp.text = text
    seg_mocks = []
    for s in segments:
        m = MagicMock()
        m.start = s["start"]
        m.end = s["end"]
        m.text = s["text"]
        seg_mocks.append(m)
    resp.segments = seg_mocks
    resp.duration = duration
    return resp


# ---------------------------------------------------------------------------
# _transcribe_single
# ---------------------------------------------------------------------------


class TestTranscribeSingle:
    """Tests for _transcribe_single retry-decorated function."""

    def test_success(self, tmp_audio_file, mock_openai_client):
        """Single transcription call returns expected dict."""
        whisper_resp = _make_whisper_response(
            text="Hello world",
            segments=[
                {"start": 0.0, "end": 1.0, "text": "Hello"},
                {"start": 1.0, "end": 2.0, "text": "world"},
            ],
            duration=2.0,
        )
        mock_openai_client.audio.transcriptions.create.return_value = whisper_resp

        result = _transcribe_single(mock_openai_client, tmp_audio_file)

        assert result["text"] == "Hello world"
        assert len(result["segments"]) == 2
        assert result["duration"] == 2.0
        assert result["segments"][0] == {"start": 0.0, "end": 1.0, "text": "Hello"}

    def test_retry_on_failure(self, tmp_audio_file, mock_openai_client):
        """Retries on transient errors (up to 3 attempts)."""
        whisper_resp = _make_whisper_response(
            text="recovered", segments=[], duration=1.0,
        )
        mock_openai_client.audio.transcriptions.create.side_effect = [
            Exception("rate limit"),
            whisper_resp,
        ]

        # Disable retry wait to speed up test
        _transcribe_single.retry.wait = wait_none()
        try:
            result = _transcribe_single(mock_openai_client, tmp_audio_file)
            assert result["text"] == "recovered"
            assert mock_openai_client.audio.transcriptions.create.call_count == 2
        finally:
            # Restore original wait strategy
            from tenacity import wait_exponential
            _transcribe_single.retry.wait = wait_exponential(
                multiplier=1, min=2, max=30,
            )


# ---------------------------------------------------------------------------
# transcribe_audio — single chunk
# ---------------------------------------------------------------------------


class TestTranscribeAudioSingleChunk:
    """Tests for transcribe_audio when audio fits in one chunk."""

    @patch("app.services.transcription._get_client")
    @patch("app.services.transcription.split_audio_chunks")
    def test_single_chunk_returns_transcription_result(
        self, mock_split, mock_get_client, tmp_audio_file,
    ):
        mock_split.return_value = [tmp_audio_file]

        whisper_resp = _make_whisper_response(
            text="Single chunk result",
            segments=[{"start": 0.0, "end": 3.0, "text": "Single chunk result"}],
            duration=3.0,
        )
        mock_client = MagicMock()
        mock_client.audio.transcriptions.create.return_value = whisper_resp
        mock_get_client.return_value = mock_client

        result = transcribe_audio(tmp_audio_file)

        assert isinstance(result, TranscriptionResult)
        assert result.text == "Single chunk result"
        assert result.duration == 3.0
        assert len(result.segments) == 1


# ---------------------------------------------------------------------------
# transcribe_audio — multi-chunk with overlap dedup
# ---------------------------------------------------------------------------


class TestTranscribeAudioMultiChunk:
    """Tests for transcribe_audio with multiple chunks and overlap dedup."""

    @patch("app.services.transcription._get_client")
    @patch("app.services.transcription.split_audio_chunks")
    def test_multi_chunk_overlap_dedup(
        self, mock_split, mock_get_client, tmp_audio_file,
    ):
        """Multi-chunk stitching filters overlap segments and offsets timestamps."""
        mock_split.return_value = [tmp_audio_file, tmp_audio_file]

        # Chunk 1: 10s audio
        resp1 = _make_whisper_response(
            text="First chunk content",
            segments=[
                {"start": 0.0, "end": 5.0, "text": "First chunk"},
                {"start": 5.0, "end": 10.0, "text": "content"},
            ],
            duration=10.0,
        )
        # Chunk 2: 8s audio (first OVERLAP_SECONDS filtered out)
        resp2 = _make_whisper_response(
            text="overlap text then new material",
            segments=[
                # This segment falls in overlap window — should be filtered
                {"start": 0.0, "end": OVERLAP_SECONDS - 1, "text": "overlap text"},
                # These segments are kept
                {"start": OVERLAP_SECONDS, "end": OVERLAP_SECONDS + 3, "text": "then new"},
                {"start": OVERLAP_SECONDS + 3, "end": 8.0, "text": "material"},
            ],
            duration=8.0,
        )

        mock_client = MagicMock()
        mock_client.audio.transcriptions.create.side_effect = [resp1, resp2]
        mock_get_client.return_value = mock_client

        result = transcribe_audio(tmp_audio_file)

        assert isinstance(result, TranscriptionResult)
        # Total duration = 10.0 + 8.0
        assert result.duration == 18.0
        # Text from chunk1 + filtered chunk2
        assert "First chunk content" in result.text
        assert "then new" in result.text
        assert "material" in result.text

        # Verify second-chunk segments are time-offset
        # time_offset after chunk1 = 10.0 - OVERLAP_SECONDS = 5.0
        time_offset = 10.0 - OVERLAP_SECONDS
        kept_segs = [s for s in result.segments if s["text"] in ("then new", "material")]
        assert len(kept_segs) == 2
        assert kept_segs[0]["start"] == pytest.approx(OVERLAP_SECONDS + time_offset)
        assert kept_segs[1]["start"] == pytest.approx(OVERLAP_SECONDS + 3 + time_offset)

    @patch("app.services.transcription._get_client")
    @patch("app.services.transcription.split_audio_chunks")
    def test_first_chunk_segments_not_filtered(
        self, mock_split, mock_get_client, tmp_audio_file,
    ):
        """First chunk segments are NOT subject to overlap filtering."""
        mock_split.return_value = [tmp_audio_file, tmp_audio_file]

        resp1 = _make_whisper_response(
            text="All kept",
            segments=[
                {"start": 0.0, "end": 2.0, "text": "All"},
                {"start": 2.0, "end": 4.0, "text": "kept"},
            ],
            duration=5.0,
        )
        resp2 = _make_whisper_response(
            text="Second",
            segments=[
                {"start": OVERLAP_SECONDS + 1, "end": OVERLAP_SECONDS + 3, "text": "Second"},
            ],
            duration=4.0,
        )

        mock_client = MagicMock()
        mock_client.audio.transcriptions.create.side_effect = [resp1, resp2]
        mock_get_client.return_value = mock_client

        result = transcribe_audio(tmp_audio_file)

        # First chunk contributes 2 segments, second chunk contributes 1
        assert len(result.segments) == 3
        # First two segments have zero time_offset
        assert result.segments[0]["start"] == 0.0
        assert result.segments[1]["start"] == 2.0
