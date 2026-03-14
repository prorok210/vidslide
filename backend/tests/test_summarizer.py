"""Tests for summarization and slide content generation service."""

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


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_chat_response(content: str):
    """Build a mock ChatCompletion response with the given content string."""
    resp = MagicMock()
    resp.choices = [MagicMock(message=MagicMock(content=content))]
    return resp


# ---------------------------------------------------------------------------
# generate_summary
# ---------------------------------------------------------------------------


class TestGenerateSummary:
    """Tests for generate_summary function."""

    @patch("app.services.summarizer._get_client")
    def test_returns_summary_text(self, mock_get_client, sample_transcript):
        expected = "This is a concise summary of the ML tutorial."
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _make_chat_response(
            expected,
        )
        mock_get_client.return_value = mock_client

        result = generate_summary(sample_transcript)

        assert result == expected
        mock_client.chat.completions.create.assert_called_once()
        call_kwargs = mock_client.chat.completions.create.call_args.kwargs
        assert call_kwargs["model"] == "gpt-4o"
        assert call_kwargs["temperature"] == 0.3

    @patch("app.services.summarizer._get_client")
    def test_empty_content_returns_empty_string(self, mock_get_client):
        """When GPT-4o returns None content, result is empty string."""
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _make_chat_response(None)
        mock_get_client.return_value = mock_client

        result = generate_summary("Some transcript")

        # The code does `response.choices[0].message.content or ""`
        assert result == ""

    @patch("app.services.summarizer._get_client")
    def test_retry_on_transient_failure(self, mock_get_client):
        """Retries on transient API errors."""
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = [
            Exception("rate limit exceeded"),
            _make_chat_response("Recovered summary"),
        ]
        mock_get_client.return_value = mock_client

        # Disable retry wait to speed up test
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


# ---------------------------------------------------------------------------
# generate_slide_content — success
# ---------------------------------------------------------------------------


class TestGenerateSlideContent:
    """Tests for generate_slide_content function."""

    @patch("app.services.summarizer._get_client")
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
        mock_client.chat.completions.create.return_value = _make_chat_response(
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

        # Verify json_object response_format was requested
        call_kwargs = mock_client.chat.completions.create.call_args.kwargs
        assert call_kwargs["response_format"] == {"type": "json_object"}

    @patch("app.services.summarizer._get_client")
    def test_missing_bullet_points_defaults_to_empty(self, mock_get_client):
        """Slides without bullet_points key get empty list."""
        valid_json = json.dumps({
            "title": "Sparse Presentation",
            "slides": [
                {"title": "Only Title"},  # no bullet_points key
            ],
        })
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _make_chat_response(
            valid_json,
        )
        mock_get_client.return_value = mock_client

        result = generate_slide_content("transcript", "summary")

        assert result.slides[0].title == "Only Title"
        assert result.slides[0].bullet_points == []

    @patch("app.services.summarizer._get_client")
    def test_missing_slide_title_defaults_to_untitled(self, mock_get_client):
        """Slides without title key get 'Untitled Slide'."""
        valid_json = json.dumps({
            "title": "Presentation",
            "slides": [
                {"bullet_points": ["A", "B"]},  # no title key
            ],
        })
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _make_chat_response(
            valid_json,
        )
        mock_get_client.return_value = mock_client

        result = generate_slide_content("transcript", "summary")

        assert result.slides[0].title == "Untitled Slide"


# ---------------------------------------------------------------------------
# generate_slide_content — error paths
# ---------------------------------------------------------------------------


class TestGenerateSlideContentErrors:
    """Tests for generate_slide_content error handling."""

    @patch("app.services.summarizer._get_client")
    def test_invalid_json_raises_error(self, mock_get_client):
        """Non-JSON response raises SlideContentGenerationError."""
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _make_chat_response(
            "This is not JSON at all {{{",
        )
        mock_get_client.return_value = mock_client

        # Disable retry wait
        generate_slide_content.retry.wait = wait_none()
        try:
            with pytest.raises(SlideContentGenerationError, match="invalid JSON"):
                generate_slide_content("transcript", "summary")
        finally:
            from tenacity import wait_exponential
            generate_slide_content.retry.wait = wait_exponential(
                multiplier=1, min=2, max=30,
            )

    @patch("app.services.summarizer._get_client")
    def test_missing_title_key_raises_error(self, mock_get_client):
        """JSON without 'title' key raises SlideContentGenerationError."""
        bad_json = json.dumps({"slides": [{"title": "A", "bullet_points": []}]})
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _make_chat_response(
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

    @patch("app.services.summarizer._get_client")
    def test_missing_slides_key_raises_error(self, mock_get_client):
        """JSON without 'slides' key raises SlideContentGenerationError."""
        bad_json = json.dumps({"title": "No Slides Here"})
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = _make_chat_response(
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
