from __future__ import annotations

import pytest

from app.models import (
    PresentationTheme,
    Slide,
    SlideContent,
    TaskStatusResponse,
    UploadResponse,
    YouTubeRequest,
    SessionData,
)


class TestPresentationTheme:
    """Tests for PresentationTheme enum."""

    def test_presentation_theme_has_five_values(self):
        """Assert PresentationTheme has exactly 5 values."""
        assert len(PresentationTheme) == 5

    def test_presentation_theme_values(self):
        """Assert each PresentationTheme value string matches expected."""
        assert PresentationTheme.CORPORATE.value == "corporate"
        assert PresentationTheme.CREATIVE.value == "creative"
        assert PresentationTheme.MINIMAL.value == "minimal"
        assert PresentationTheme.DARK.value == "dark"
        assert PresentationTheme.ACADEMIC.value == "academic"


class TestSlide:
    """Tests for Slide dataclass."""

    def test_slide_with_image_url(self):
        """Test Slide constructs with image_url."""
        slide = Slide(title="test", image_url="http://example.com/img.jpg")
        assert slide.title == "test"
        assert slide.image_url == "http://example.com/img.jpg"

    def test_slide_with_image_bytes(self):
        """Test Slide constructs with image_bytes."""
        slide = Slide(title="test", image_bytes=b"fake")
        assert slide.title == "test"
        assert slide.image_bytes == b"fake"

    def test_slide_with_notes(self):
        """Test Slide constructs with notes."""
        slide = Slide(title="test", notes="Speaker note")
        assert slide.title == "test"
        assert slide.notes == "Speaker note"


class TestSlideContent:
    """Tests for SlideContent dataclass."""

    def test_slide_content_with_theme(self):
        """Test SlideContent constructs with theme and theme value is correct."""
        content = SlideContent(title="test", theme="dark")
        assert content.title == "test"
        assert content.theme == "dark"

    def test_slide_content_default_theme(self):
        """Test SlideContent defaults to corporate theme."""
        content = SlideContent(title="test")
        assert content.theme == "corporate"


class TestTaskStatusResponse:
    """Tests for TaskStatusResponse model."""

    def test_task_status_response_sub_stage(self):
        """Test TaskStatusResponse with sub_stage and detail serializes correctly."""
        response = TaskStatusResponse(
            task_id="x", status="y", sub_stage="chunk_3", detail="3/5"
        )
        data = response.model_dump()
        assert data["task_id"] == "x"
        assert data["status"] == "y"
        assert data["sub_stage"] == "chunk_3"
        assert data["detail"] == "3/5"

    def test_task_status_response_sub_stage_defaults_none(self):
        """Test TaskStatusResponse sub_stage and detail default to None."""
        response = TaskStatusResponse(task_id="x", status="y")
        assert response.sub_stage is None
        assert response.detail is None


class TestUploadResponse:
    """Tests for UploadResponse model."""

    def test_upload_response_theme(self):
        """Test UploadResponse constructs with theme."""
        response = UploadResponse(task_id="x", theme="dark")
        assert response.task_id == "x"
        assert response.theme == "dark"


class TestYouTubeRequest:
    """Tests for YouTubeRequest model."""

    def test_youtube_request_theme(self):
        """Test YouTubeRequest constructs with theme."""
        request = YouTubeRequest(url="http://x.com", theme="creative")
        assert request.url == "http://x.com"
        assert request.theme == "creative"


class TestSessionData:
    """Tests for SessionData model."""

    def test_session_data(self):
        """Test SessionData constructs correctly."""
        session = SessionData(task_ids=["a", "b"], ip="1.2.3.4")
        assert session.task_ids == ["a", "b"]
        assert session.ip == "1.2.3.4"
