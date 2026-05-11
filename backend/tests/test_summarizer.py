"""Tests for DeepSeek-based summarization and slide content generation."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest
from tenacity import wait_none

from app.models import Slide, SlideContent
from app.services.summarizer import (
    SlideContentGenerationError,
    generate_slide_content,
    generate_summary,
)


def _make_deepseek_response(text: str):
    """Build a mock DeepSeek/OpenAI response with the given text."""
    resp = MagicMock()
    resp.choices = [MagicMock(message=MagicMock(content=text))]
    return resp


class TestGenerateSummary:
    """Tests for generate_summary function."""

    @patch("app.services.summarizer.get_client")
    def test_returns_summary_text(self, mock_get_client, sample_transcript):
        expected = "This is a concise summary of the ML tutorial."
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _make_deepseek_response(
            expected,
        )
        mock_get_client.return_value = mock_client

        result = generate_summary(sample_transcript)

        assert result == expected
        mock_client.chat.completions.create.assert_called_once()

    @patch("app.services.summarizer.get_client")
    def test_none_content_returns_empty_string(self, mock_get_client):
        """When DeepSeek returns None content, result is empty string."""
        mock_client = MagicMock()
        resp = MagicMock()
        resp.choices = [MagicMock(message=MagicMock(content=None))]
        mock_client.chat.completions.create.return_value = resp
        mock_get_client.return_value = mock_client

        result = generate_summary("Some transcript")

        assert result == ""

    @patch("app.services.summarizer.get_client")
    def test_retry_on_transient_failure(self, mock_get_client):
        """Retries on transient API errors."""
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = [
            Exception("rate limit exceeded"),
            _make_deepseek_response("Recovered summary"),
        ]
        mock_get_client.return_value = mock_client

        generate_summary.retry.wait = wait_none()
        try:
            result = generate_summary("transcript")
            assert result == "Recovered summary"
            assert mock_client.chat.completions.create.call_count == 2
        finally:
            from tenacity import wait_exponential
            generate_summary.retry.wait = wait_exponential(
                multiplier=1, min=2, max=30,
            )


class TestGenerateSlideContent:
    """Tests for generate_slide_content function."""

    @patch("app.services.summarizer.get_client")
    def test_valid_json_returns_slide_content(self, mock_get_client, sample_transcript):
        valid_json = json.dumps({
            "title": "ML Fundamentals",
            "slides": [
                {
                    "title": "Introduction",
                    "bullet_points": ["Point A", "Point B"],
                },
                {
                    "title": "Conclusion",
                    "bullet_points": ["Takeaway 1", "Takeaway 2", "Takeaway 3"],
                },
            ],
        })
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _make_deepseek_response(
            valid_json,
        )
        mock_get_client.return_value = mock_client

        result = generate_slide_content(sample_transcript, "A summary")

        assert isinstance(result, SlideContent)
        assert result.title == "ML Fundamentals"
        assert len(result.slides) == 2
        assert isinstance(result.slides[0], Slide)
        assert result.slides[0].title == "Introduction"
        assert result.slides[0].bullet_points == ["Point A", "Point B"]
        assert result.slides[1].bullet_points == [
            "Takeaway 1", "Takeaway 2", "Takeaway 3",
        ]

    @patch("app.services.summarizer.get_client")
    def test_missing_bullet_points_defaults_to_empty(self, mock_get_client):
        valid_json = json.dumps({
            "title": "Sparse Presentation",
            "slides": [
                {"title": "Only Title"},
            ],
        })
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _make_deepseek_response(
            valid_json,
        )
        mock_get_client.return_value = mock_client

        result = generate_slide_content("transcript", "summary")

        assert result.slides[0].title == "Only Title"
        assert result.slides[0].bullet_points == []

    @patch("app.services.summarizer.get_client")
    def test_missing_slide_title_defaults_to_untitled(self, mock_get_client):
        valid_json = json.dumps({
            "title": "Presentation",
            "slides": [
                {"bullet_points": ["A", "B"]},
            ],
        })
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _make_deepseek_response(
            valid_json,
        )
        mock_get_client.return_value = mock_client

        result = generate_slide_content("transcript", "summary")

        assert result.slides[0].title == "Untitled Slide"


class TestGenerateSlideContentErrors:
    """Tests for generate_slide_content error handling."""

    @patch("app.services.summarizer.get_client")
    def test_invalid_json_raises_error(self, mock_get_client):
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _make_deepseek_response(
            "This is not JSON at all {{{",
        )
        mock_get_client.return_value = mock_client

        generate_slide_content.retry.wait = wait_none()
        try:
            with pytest.raises(SlideContentGenerationError, match="invalid JSON"):
                generate_slide_content("transcript", "summary")
        finally:
            from tenacity import wait_exponential
            generate_slide_content.retry.wait = wait_exponential(
                multiplier=1, min=2, max=30,
            )

    @patch("app.services.summarizer.get_client")
    def test_missing_title_key_raises_error(self, mock_get_client):
        bad_json = json.dumps({"slides": [{"title": "A", "bullet_points": []}]})
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _make_deepseek_response(
            bad_json,
        )
        mock_get_client.return_value = mock_client

        generate_slide_content.retry.wait = wait_none()
        try:
            with pytest.raises(
                SlideContentGenerationError, match="missing required fields",
            ):
                generate_slide_content("transcript", "summary")
        finally:
            from tenacity import wait_exponential
            generate_slide_content.retry.wait = wait_exponential(
                multiplier=1, min=2, max=30,
            )

    @patch("app.services.summarizer.get_client")
    def test_missing_slides_key_raises_error(self, mock_get_client):
        bad_json = json.dumps({"title": "No Slides Here"})
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _make_deepseek_response(
            bad_json,
        )
        mock_get_client.return_value = mock_client

        generate_slide_content.retry.wait = wait_none()
        try:
            with pytest.raises(
                SlideContentGenerationError, match="missing required fields",
            ):
                generate_slide_content("transcript", "summary")
        finally:
            from tenacity import wait_exponential
            generate_slide_content.retry.wait = wait_exponential(
                multiplier=1, min=2, max=30,
            )
