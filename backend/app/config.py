import logging

from pydantic_settings import BaseSettings

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    gemini_api_key: str
    gemini_model: str = "gemini-2.5-flash"
    redis_url: str = "redis://redis:6379/0"
    upload_dir: str = "/tmp/vidslide/uploads"
    output_dir: str = "/tmp/vidslide/outputs"
    max_video_duration_minutes: int = 60
    max_upload_size_mb: int = 500
    whisper_chunk_size_mb: int = 24
    allowed_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    unsplash_access_key: str = ""
    cookies_file: str = "/data/cookies.txt"  # Path to Netscape cookies file for yt-dlp
    bgutil_url: str = "http://bgutil-provider:4416"  # bgutil POT provider HTTP server URL
    session_cookie_name: str = "vidslide_session"
    session_max_tasks: int = 5

    model_config = {"env_prefix": "VIDSLIDE_", "env_file": ".env"}


settings = Settings()
logger.info(f"Settings loaded: redis_url={settings.redis_url}, upload_dir={settings.upload_dir}, output_dir={settings.output_dir}")
