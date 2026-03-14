from __future__ import annotations

import logging
import importlib
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from app.config import settings
from app.tasks.pipeline import process_video

RedisSettings = importlib.import_module("arq.connections").RedisSettings

logger = logging.getLogger(__name__)


def get_redis_settings() -> Any:
    """Parse redis URL into RedisSettings using urllib.parse.urlparse."""
    redis_url = settings.redis_url
    parsed = urlparse(redis_url)
    
    host = parsed.hostname or "localhost"
    port = parsed.port or 6379
    database = int(parsed.path.strip("/")) if parsed.path and parsed.path != "/" else 0
    password = parsed.password
    
    logger.info(f"Redis settings parsed: host={host}, port={port}, database={database}, has_password={bool(password)}")
    
    return RedisSettings(host=host, port=port, database=database, password=password)


async def on_startup(ctx: dict[str, Any]) -> None:
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.output_dir).mkdir(parents=True, exist_ok=True)
    logger.info("Worker started")


async def on_shutdown(ctx: dict[str, Any]) -> None:
    redis = ctx.get("redis")
    if redis is not None and hasattr(redis, "aclose"):
        await redis.aclose()
    logger.info("Worker shutting down")


class WorkerSettings:
    functions: list[Any] = [process_video]
    redis_settings: Any = get_redis_settings()
    max_jobs: int = 2
    job_timeout: int = 1800  # 30 minutes max per video
    max_tries: int = 1  # No auto-retry at task level; retries are per-API-call inside services
    on_startup: Any = on_startup
    on_shutdown: Any = on_shutdown
