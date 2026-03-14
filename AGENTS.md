# VidSlide — Agents Knowledge Base

## Project Name
**VidSlide** — Video to presentation and summary generator. Transforms YouTube videos or user uploads into PPTX presentations with transcripts, summaries, and speaker notes.

## Architecture Overview

### System Components
- **FastAPI Backend** (`backend/app/main.py`): REST API for uploads, polling, PPTX downloads
- **arq Worker** (`backend/app/worker.py`): Async task queue (no lifespan, simple run loop)
- **Redis** (`vidslide:*` namespace): Queue (tasks), progress tracking (`vidslide:task:{task_id}`), results caching
- **React Frontend** (`frontend/src`): Single-page app with progress polling via `useTaskStatus` hook
- **nginx**: Reverse proxy (production only, not in MVP)

### Technology Stack
- **Python 3.11+**: FastAPI, pydantic-settings, arq, tenacity, ffmpeg-python, yt-dlp
- **Node 20+**: React 18, Tailwind v4, Vite
- **Docker Compose**: Local dev environment (redis, backend, frontend)
- **External Services**: Google Gemini API (transcription via multimodal audio input + summarization)

## Key Conventions

### Python Code Style
- **Future imports**: Always include `from __future__ import annotations` in Python files
- **Environment variables**: Use `VIDSLIDE_` prefix (e.g., `VIDSLIDE_REDIS_URL`, `VIDSLIDE_UPLOAD_DIR`)
- **Pydantic settings**: `Settings` class with `model_config = ConfigDict(env_prefix="VIDSLIDE_")`
- **Custom exceptions**: Define per service (e.g., `YouTubeException`, `TranscriptionException`)
- **Retries**: Use `@tenacity.retry()` for Gemini API calls (3 retries, exponential backoff)
- **Data structures**:
  - **Dataclasses**: Internal data (processing state, intermediate results)
  - **Pydantic models**: API I/O (request/response validation)

### File Organization
- `backend/app/api/`: Endpoint routes, request/response schemas
- `backend/app/services/`: Business logic (YouTube, audio, transcription, summarization)
- `backend/app/tasks/`: arq task definitions (pipeline orchestration)
- `backend/app/config.py`: Settings class with `VIDSLIDE_` env vars
- `backend/app/models.py`: Pydantic models for API I/O

## Data Flow

### Complete Pipeline
1. **Upload/URL**: User uploads video file OR provides YouTube URL
2. **Redis Queue**: Task enqueued as `arq:task:{task_id}` with metadata
3. **arq Worker**: Long-running task picked up (2 concurrent jobs)
4. **Download** (if YouTube): `yt-dlp` → `/tmp/vidslide/uploads/`
5. **Extract Audio**: `ffmpeg-python` → `.wav` file
6. **Transcribe**: Google Gemini multimodal audio input → full transcript text
7. **Summarize**: Gemini with system instruction → executive summary
8. **Generate PPTX**: Custom generator creates slides from summary + speaker notes
9. **Redis Progress**: Worker writes to `vidslide:task:{task_id}:progress` (PENDING → COMPLETE)
10. **Frontend Polling**: `useTaskStatus` polls every 2s via `GET /api/status/{task_id}`
11. **PPTX Download**: User downloads from `/api/download/{task_id}`

### Progress Tracking (Redis)
- **Key**: `vidslide:task:{task_id}`
- **Value**: JSON with `{"status": "TRANSCRIBING", "progress": 50, "result_url": "/outputs/..."}`
- **TTL**: 24 hours (set after completion)

## Pipeline Stages

### Status Lifecycle
```
PENDING
  ↓
DOWNLOADING (YouTube only)
  ↓
EXTRACTING_AUDIO
  ↓
TRANSCRIBING
  ↓
SUMMARIZING
  ↓
GENERATING_PPTX
  ↓
COMPLETE (success)
  
--- or ---
FAILED (any stage)
```

### Failure Handling
- Exception caught → status set to FAILED + error message in Redis
- No retry within task (external errors assumed transient, retry via user re-upload)

## Key Architectural Decisions

### Why arq over Celery?
- **Lighter weight**: Minimal dependencies, async-native, 500 LOC vs 10k+ Celery
- **Sufficient for MVP**: No need for distributed scheduling, Redis queue enough
- **Direct async/await**: No actor framework overhead

### Why Redis-Direct Progress?
- **arq limitation**: No `update_state()` method like Celery
- **Solution**: Worker writes directly to `vidslide:task:{task_id}` keys
- **Benefit**: Simple, explicit, no custom arq monkey-patching

### Why Polling over SSE?
- **Simpler**: Stateless frontend, no websocket heartbeat
- **MVP timeline**: Easier to implement in 2-week sprint
- **Trade-off**: 2s latency acceptable for transcription (min 30s)

### Why asyncio.to_thread() for Services?
- **Existing services synchronous**: YouTube, audio extraction, transcription already blocking
- **Worker async-native**: arq requires async, so wrap sync calls with `asyncio.to_thread()`
- **Future migration**: Rewrite services to async in post-MVP refactor

### Why no Auth (MVP)?
- **Single-user focus**: Internal tool for demonstration
- **Scope reduction**: Auth adds 4+ days, post-MVP feature
- **Security model**: Network isolation + internal VPC in production

## External Dependencies

### APIs
- **Google Gemini API**: Multimodal audio transcription and text summarization/slide generation
- **Model**: `gemini-2.5-flash` (configurable via `VIDSLIDE_GEMINI_MODEL`)
- **SDK**: `google-genai` (new unified Python SDK)
- **Requires**: `VIDSLIDE_GEMINI_API_KEY` in `.env`

### System Tools
- **ffmpeg**: Audio/video extraction (installed in Docker image)
- **yt-dlp**: YouTube downloading (Python package, no external service)

## Development Notes

- **No logging yet** (BUG-7, to fix in T2): Add structured logging per service
- **Temp file cleanup** (BUG-11): Addressed in T6 task
- **12 pre-existing bugs**: Documented in `.sisyphus/notepads/vidslide-mvp/issues.md`, fixed in T2
- **TDD for new modules**: Pipeline, PPTX generator, routes use RED→GREEN→REFACTOR
- **Tests-after** for existing services: Will be refactored in T2
