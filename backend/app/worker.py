from arq.connections import RedisSettings

from app.config import settings
from app.tasks.pipeline import process_video


def get_redis_settings() -> RedisSettings:
    """Parse redis URL into RedisSettings."""
    url = settings.redis_url
    # redis://host:port/db
    parts = url.replace("redis://", "").split("/")
    host_port = parts[0].split(":")
    host = host_port[0]
    port = int(host_port[1]) if len(host_port) > 1 else 6379
    database = int(parts[1]) if len(parts) > 1 else 0
    return RedisSettings(host=host, port=port, database=database)


class WorkerSettings:
    functions = [process_video]
    redis_settings = get_redis_settings()
    max_jobs = 4
    job_timeout = 1800  # 30 minutes max per video
    max_tries = 1  # No auto-retry at task level; retries are per-API-call inside services
