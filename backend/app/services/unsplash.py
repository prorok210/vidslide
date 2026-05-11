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


def _extract_keywords(title: str, bullet_points: list[str] | None = None) -> list[str]:
    """Extract keyword queries from slide title and bullet points for image search.

    Returns up to 3 query variations to try, most specific first.
    """
    queries: list[str] = []

    words = [w for w in title.split() if len(w) > 3]
    if words:
        queries.append(" ".join(words[:4]))

    if bullet_points:
        topic_words: set[str] = set()
        for bp in bullet_points:
            for w in bp.split():
                w_clean = w.strip(".,;:!?()")
                if len(w_clean) > 4 and w_clean[0].isupper():
                    topic_words.add(w_clean)
        if topic_words:
            queries.append(" ".join(sorted(topic_words)[:4]))
        for bp in bullet_points:
            words_bp = [w for w in bp.split() if len(w) > 3]
            if words_bp:
                queries.append(" ".join(words_bp[:3]))
                break

    if not queries:
        queries.append(title)

    return queries


def fetch_slide_images(
    slides: list[Slide],
    access_key: str,
    orientation: str = "landscape",
    queries: list[str] | None = None,
) -> list[Slide]:
    """Fetch images from Unsplash for slides. Modifies slides in-place.

    If `queries` is provided (one per slide), uses those as primary search
    terms (typically AI-generated English queries from DeepSeek).
    Falls back to keyword extraction from slide title + bullet points.
    Skips slides that already have image_bytes.
    """
    if not access_key:
        return slides

    client = UnsplashClient(access_key)

    for i, slide in enumerate(slides):
        if slide.image_bytes is not None:
            continue

        primary_query: str | None = None
        if queries and i < len(queries) and queries[i]:
            primary_query = queries[i]

        fallback_queries = _extract_keywords(slide.title, slide.bullet_points)

        url: str | None = None
        if primary_query:
            url = client.search_photo(primary_query, orientation=orientation)
        if not url:
            for query in fallback_queries:
                url = client.search_photo(query, orientation=orientation)
                if url:
                    break

        if url:
            slide.image_url = url
            image_bytes = client.download_image(url)
            if image_bytes:
                slide.image_bytes = image_bytes

    return slides
