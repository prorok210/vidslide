# pyright: reportMissingImports=false, reportUnknownVariableType=false, reportUntypedBaseClass=false, reportUnknownParameterType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
from __future__ import annotations

import logging
import uuid
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

import arq
from arq.connections import RedisSettings
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request as StarletteRequest
from starlette.responses import Response as StarletteResponse

from app.api.routes import router
from app.config import settings

logger = logging.getLogger(__name__)

upload_dir = Path(settings.upload_dir)
output_dir = Path(settings.output_dir)


class SessionMiddleware(BaseHTTPMiddleware):
    """Middleware to manage session cookies and attach session_id to request state."""

    async def dispatch(
        self,
        request: StarletteRequest,
        call_next: Callable[[StarletteRequest], Awaitable[StarletteResponse]],
    ) -> StarletteResponse:
        # Read session cookie
        session_id = request.cookies.get(settings.session_cookie_name)
        if not session_id:
            session_id = str(uuid.uuid4())

        # Store session_id on request state for routes to access
        request.state.session_id = session_id

        response = await call_next(request)

        # Always set/refresh cookie
        response.set_cookie(
            key=settings.session_cookie_name,
            value=session_id,
            max_age=86400,
            samesite="lax",
            httponly=False,
            path="/",
        )
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan: create directories and Redis pool."""
    logger.info("Application startup: creating directories and Redis pool")

    # Create directories
    upload_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Directories created: upload_dir={upload_dir}, output_dir={output_dir}")

    # Parse Redis URL and create pool
    redis_url = settings.redis_url
    # redis://host:port/db
    parts = redis_url.replace("redis://", "").split("/")
    host_port = parts[0].split(":")
    host = host_port[0]
    port = int(host_port[1]) if len(host_port) > 1 else 6379
    database = int(parts[1]) if len(parts) > 1 else 0

    redis_pool = await arq.create_pool(RedisSettings(host=host, port=port, database=database))
    app.state.redis_pool = redis_pool
    logger.info(f"Redis pool created: host={host}, port={port}, database={database}")

    yield

    # Shutdown
    logger.info("Application shutdown: closing Redis pool")
    await redis_pool.close()


app = FastAPI(
    title="VidSlide",
    version="0.1.0",
    description="Video to Presentation & Summary",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(SessionMiddleware)

logger.info("FastAPI application initialized with CORS middleware")

app.include_router(router, prefix="/api")
