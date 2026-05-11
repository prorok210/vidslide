from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from app.models import Slide
from app.services.unsplash import UnsplashClient, fetch_slide_images, _extract_keywords


class TestUnsplashClient:
    def test_search_photo_no_key_returns_none(self):
        """Empty API key → returns None immediately."""
        client = UnsplashClient("")
        assert client.search_photo("mountains") is None

    def test_search_photo_returns_url(self):
        """With mocked Unsplash response, returns photo URL."""
        # Mock httpx.get to return a response with results
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "results": [{"urls": {"regular": "https://images.unsplash.com/photo-123"}}]
        }
        mock_response.raise_for_status = MagicMock()
        with patch("app.services.unsplash.httpx.get", return_value=mock_response) as mock_get:
            client = UnsplashClient("test-key")
            url = client.search_photo("mountains")
            assert url == "https://images.unsplash.com/photo-123"
            mock_get.assert_called_once()

    def test_search_photo_cache_hit(self):
        """Second call with same query uses cache (no HTTP request)."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "results": [{"urls": {"regular": "https://images.unsplash.com/photo-123"}}]
        }
        mock_response.raise_for_status = MagicMock()
        with patch("app.services.unsplash.httpx.get", return_value=mock_response) as mock_get:
            client = UnsplashClient("test-key")
            url1 = client.search_photo("mountains")
            url2 = client.search_photo("mountains")
            assert url1 == url2
            assert mock_get.call_count == 1  # Only 1 HTTP call, 2nd was cache hit

    def test_search_photo_no_results(self):
        """Empty results → returns None."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"results": []}
        mock_response.raise_for_status = MagicMock()
        with patch("app.services.unsplash.httpx.get", return_value=mock_response):
            client = UnsplashClient("test-key")
            assert client.search_photo("xyznonexistent") is None

    def test_search_photo_network_error(self):
        """Network error → returns None (no exception raised)."""
        with patch("app.services.unsplash.httpx.get", side_effect=Exception("Connection error")):
            client = UnsplashClient("test-key")
            assert client.search_photo("mountains") is None

    def test_download_image_success(self):
        """Download returns image bytes."""
        mock_response = MagicMock()
        mock_response.content = b"fake-image-bytes"
        mock_response.raise_for_status = MagicMock()
        with patch("app.services.unsplash.httpx.get", return_value=mock_response):
            client = UnsplashClient("test-key")
            data = client.download_image("https://example.com/img.jpg")
            assert data == b"fake-image-bytes"

    def test_download_image_failure(self):
        """Download failure → returns None."""
        with patch("app.services.unsplash.httpx.get", side_effect=Exception("timeout")):
            client = UnsplashClient("test-key")
            assert client.download_image("https://example.com/img.jpg") is None


class TestExtractKeywords:
    def test_extracts_long_words(self):
        keywords = _extract_keywords("Introduction to Machine Learning Basics")
        assert len(keywords) >= 1
        first_query = keywords[0]
        assert "Introduction" in first_query

    def test_short_title_returns_title(self):
        keywords = _extract_keywords("AI")
        assert keywords == ["AI"]


class TestFetchSlideImages:
    def test_no_key_returns_slides_unchanged(self):
        """Without API key, slides are returned as-is."""
        slides = [Slide(title="Test Slide")]
        result = fetch_slide_images(slides, "")
        assert result[0].image_url is None

    def test_fetches_images_for_slides(self):
        """With mocked client, slides get image_url set."""
        mock_response_search = MagicMock()
        mock_response_search.json.return_value = {
            "results": [{"urls": {"regular": "https://images.unsplash.com/photo-123"}}]
        }
        mock_response_search.raise_for_status = MagicMock()

        mock_response_download = MagicMock()
        mock_response_download.content = b"image-data"
        mock_response_download.raise_for_status = MagicMock()

        def side_effect(url, **kwargs):
            if "unsplash.com/search" in url:
                return mock_response_search
            return mock_response_download

        with patch("app.services.unsplash.httpx.get", side_effect=side_effect):
            slides = [Slide(title="Machine Learning Overview")]
            result = fetch_slide_images(slides, "test-key")
            assert result[0].image_url == "https://images.unsplash.com/photo-123"
            assert result[0].image_bytes == b"image-data"
