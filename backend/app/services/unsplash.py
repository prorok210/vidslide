from __future__ import annotations

import logging
from io import BytesIO

import httpx

from app.models import Slide

logger = logging.getLogger(__name__)

_UNSPLASH_API = "https://api.unsplash.com/search/photos"


class UnsplashClient:
    """Unsplash API client with simple in-memory cache."""

    def __init__(self, access_key: str) -> None:
        self._access_key = access_key
        self._cache: dict[str, str | None] = {}

    def search_photo(self, query: str, orientation: str = "landscape") -> str | None:
        """Search for a photo. Returns URL of first result or None."""
        if not self._access_key:
            return None

        cache_key = f"{query}:{orientation}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        try:
            resp = httpx.get(
                _UNSPLASH_API,
                params={
                    "query": query,
                    "orientation": orientation,
                    "per_page": 1,
                    "utm_source": "vidslide",
                },
                headers={"Authorization": f"Client-ID {self._access_key}"},
                timeout=5.0,
            )
            resp.raise_for_status()
            data = resp.json()
            results = data.get("results", [])
            url = results[0]["urls"]["regular"] if results else None
        except Exception:
            logger.warning("Unsplash search failed for query=%s", query, exc_info=True)
            url = None

        # Cache (cap at 100 entries)
        if len(self._cache) < 100:
            self._cache[cache_key] = url

        return url

    def download_image(self, url: str) -> bytes | None:
        """Download image bytes from URL."""
        try:
            resp = httpx.get(url, timeout=10.0)
            resp.raise_for_status()
            return resp.content
        except Exception:
            logger.warning("Image download failed: url=%s", url, exc_info=True)
            return None


def _extract_keywords(title: str) -> str:
    """Extract keywords from slide title for image search."""
    # Simple heuristic: use the title as-is, stripped of very short words
    words = [w for w in title.split() if len(w) > 3]
    return " ".join(words[:3]) if words else title


def fetch_slide_images(slides: list[Slide], access_key: str) -> list[Slide]:
    """Fetch images from Unsplash for slides. Modifies slides in-place and returns them."""
    if not access_key:
        return slides

    client = UnsplashClient(access_key)

    for slide in slides:
        query = _extract_keywords(slide.title)
        url = client.search_photo(query)
        if url:
            slide.image_url = url
            image_bytes = client.download_image(url)
            if image_bytes:
                slide.image_bytes = image_bytes

    return slides
