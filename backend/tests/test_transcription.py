"""Tests for faster-whisper transcription service."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from app.models import TranscriptionResult
from app.services.transcription import transcribe_audio


class TestTranscribeAudio:
    """Tests for transcribe_audio with mocked WhisperModel."""

    def _make_whisper_segments(self, texts: list[str]):
        """Simulate faster-whisper segment generator with timestamps."""
        for i, text in enumerate(texts):
            seg = MagicMock()
            seg.text = text
            seg.start = float(i * 5)      # 5s per segment
            seg.end = float((i + 1) * 5)
            yield seg

    @patch("app.services.transcription.WhisperModel")
    def test_single_chunk_returns_transcription_result(
        self, mock_whisper_model, tmp_audio_file,
    ):
        mock_model = MagicMock()
        mock_info = MagicMock()
        mock_info.language = "en"
        mock_info.duration = 10.0
        mock_model.transcribe.return_value = (
            self._make_whisper_segments(["Hello world"]),
            mock_info,
        )
        mock_whisper_model.return_value = mock_model

        result = transcribe_audio(tmp_audio_file)

        assert isinstance(result, TranscriptionResult)
        assert result.text == "Hello world"
        assert result.duration == 10.0
        assert len(result.segments) == 1
        assert result.segments[0]["start"] == 0.0
        assert result.segments[0]["text"] == "Hello world"
        mock_model.transcribe.assert_called_once()

    @patch("app.services.transcription.WhisperModel")
    def test_multiple_segments_concatenated(
        self, mock_whisper_model, tmp_audio_file,
    ):
        mock_model = MagicMock()
        mock_info = MagicMock()
        mock_info.language = "en"
        mock_info.duration = 15.0
        mock_model.transcribe.return_value = (
            self._make_whisper_segments(["Part one.", "Part two.", "Part three."]),
            mock_info,
        )
        mock_whisper_model.return_value = mock_model

        result = transcribe_audio(tmp_audio_file)

        assert result.text == "Part one. Part two. Part three."
        assert result.duration == 15.0

    @patch("app.services.transcription.WhisperModel")
    def test_empty_transcription_returns_empty_string(
        self, mock_whisper_model, tmp_audio_file,
    ):
        mock_model = MagicMock()
        mock_info = MagicMock()
        mock_info.language = "en"
        mock_info.duration = 0.0
        mock_model.transcribe.return_value = (
            self._make_whisper_segments([]),
            mock_info,
        )
        mock_whisper_model.return_value = mock_model

        result = transcribe_audio(tmp_audio_file)

        assert result.text == ""
        assert result.duration == 0.0

    @patch("app.services.transcription.WhisperModel")
    def test_invokes_progress_callback(
        self, mock_whisper_model, tmp_audio_file,
    ):
        mock_model = MagicMock()
        mock_info = MagicMock()
        mock_info.language = "en"
        mock_info.duration = 5.0
        mock_model.transcribe.return_value = (
            self._make_whisper_segments(["Test"]),
            mock_info,
        )
        mock_whisper_model.return_value = mock_model

        progress_calls = []

        result = transcribe_audio(
            tmp_audio_file,
            progress_callback=lambda current, total: progress_calls.append((current, total)),
        )

        assert result.text == "Test"
        assert progress_calls == [(1, 1)]

    def test_file_not_found_raises_error(self):
        with pytest.raises(FileNotFoundError, match="not found"):
            transcribe_audio("/nonexistent/file.mp3")
