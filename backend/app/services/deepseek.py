from __future__ import annotations

import logging
from functools import lru_cache

from openai import OpenAI

from app.config import settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_client() -> OpenAI:
    api_key = settings.deepseek_api_key
    if not api_key:
        raise RuntimeError("VIDSLIDE_DEEPSEEK_API_KEY is not set")
    return OpenAI(
        api_key=api_key,
        base_url=settings.deepseek_base_url,
    )
