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
- `backend/app/services/themes.py`: PPTX theme definitions (`ThemeConfig` frozen dataclass, 5 presets: corporate/creative/minimal/dark/academic)
- `backend/app/services/unsplash.py`: Unsplash API client (`UnsplashClient`) and `fetch_slide_images()` helper
- `backend/app/tasks/`: arq task definitions (pipeline orchestration)
- `backend/app/config.py`: Settings class with `VIDSLIDE_` env vars
- `backend/app/models.py`: Pydantic models for API I/O
- `frontend/src/components/ThemeSelector.tsx`: Theme picker component — renders 5 theme options with preview swatches
- `frontend/src/hooks/useSession.ts`: Session auto-resume hook — calls `/api/tasks/session` on mount and restores active task

## Data Flow

### Complete Pipeline
1. **Upload/URL**: User uploads video file OR provides YouTube URL; selects theme (`?theme=<name>` param)
2. **Session Cookie**: Middleware assigns/reads `vidslide_session` cookie; task_id added to session in Redis
3. **Redis Queue**: Task enqueued as `arq:task:{task_id}` with metadata including `theme` kwarg
4. **arq Worker**: Long-running task picked up (2 concurrent jobs)
5. **Download** (if YouTube): `yt-dlp` → `/tmp/vidslide/uploads/`
6. **Extract Audio**: `ffmpeg-python` → `.wav` file
7. **Transcribe**: Google Gemini multimodal audio input → full transcript text
8. **Summarize**: Gemini with system instruction → executive summary + structured slide content
9. **Unsplash Images**: `fetch_slide_images()` fetches images per slide title (skipped if no API key)
10. **Generate PPTX**: Theme-aware generator applies `ThemeConfig` colors/fonts; embeds images if present
11. **Redis Progress**: Worker writes to `vidslide:task:{task_id}` with `stage`, `sub_stage`, `detail` fields
12. **Frontend Polling**: `useTaskStatus` polls every 2s via `GET /api/tasks/{task_id}/status`
13. **PPTX Download**: User downloads from `/api/tasks/{task_id}/download`

### Progress Tracking (Redis)
- **Key**: `vidslide:task:{task_id}`
- **Value**: JSON with `{"stage": "TRANSCRIBING", "progress": 50, "sub_stage": "chunk_3_of_8", "detail": "Processing audio chunk 3", "error": null}`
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
- **Unsplash API**: Slide background image search; optional — disabled when `VIDSLIDE_UNSPLASH_ACCESS_KEY` is empty
- **Unsplash tier**: Free Demo app — 50 requests/hour; `Client-ID` auth header
- **Unsplash key**: `VIDSLIDE_UNSPLASH_ACCESS_KEY` (optional, default empty string)

### System Tools
- **ffmpeg**: Audio/video extraction (installed in Docker image)
- **yt-dlp**: YouTube downloading (Python package, no external service)

### Environment Variables
| Variable | Default | Description |
|---|---|---|
| `VIDSLIDE_GEMINI_API_KEY` | *(required)* | Google Gemini API key |
| `VIDSLIDE_GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model name |
| `VIDSLIDE_REDIS_URL` | `redis://redis:6379/0` | Redis connection URL |
| `VIDSLIDE_UPLOAD_DIR` | `/tmp/vidslide/uploads` | Upload/download staging directory |
| `VIDSLIDE_OUTPUT_DIR` | `/tmp/vidslide/outputs` | Generated PPTX output directory |
| `VIDSLIDE_UNSPLASH_ACCESS_KEY` | *(empty)* | Unsplash API key; empty = no slide images |
| `VIDSLIDE_SESSION_COOKIE_NAME` | `vidslide_session` | Cookie name for session tracking |
| `VIDSLIDE_SESSION_MAX_TASKS` | `5` | Max task IDs retained per session |

## Development Notes

- **No logging yet** (BUG-7, to fix in T2): Add structured logging per service
- **Temp file cleanup** (BUG-11): Addressed in T6 task
- **12 pre-existing bugs**: Documented in `.sisyphus/notepads/vidslide-mvp/issues.md`, fixed in T2
- **TDD for new modules**: Pipeline, PPTX generator, routes use RED→GREEN→REFACTOR
- **Tests-after** for existing services: Will be refactored in T2

## UX Overhaul

### Glassmorphism Design Pattern
- **CSS utility**: `glass-card` class — `backdrop-blur`, semi-transparent `bg-white/10` background, `border-white/20` border
- **Gradient background**: `from-purple-900 via-blue-900 to-indigo-900` (full-viewport, fixed)
- **Animated blobs**: Absolutely-positioned `blur-3xl` divs with CSS `animate-blob` keyframes create ambient depth effect
- **Translucent components**: All cards, modals, and progress panels use `glass-card`; no solid background panels

### PPTX Theme System
- **5 presets**: `corporate`, `creative`, `minimal`, `dark`, `academic`
- **ThemeConfig dataclass**: `backend/app/services/themes.py` — frozen dataclass with `primary_color`, `secondary_color`, `accent_color`, `text_color`, `text_light_color`, `background_color`, `title_font`, `body_font`, `title_size_pt`, `body_size_pt`, `bullet_size_pt` (all RGB tuples / strings / ints)
- **API**: `get_theme(name: str) -> ThemeConfig` (falls back to `corporate`), `list_themes() -> list[str]`
- **Code-based only**: No `.pptx` template files — all theme application is programmatic via `python-pptx`
- **Theme param**: Passed as query param `theme=<name>` on `POST /api/tasks/upload` and in request body for `POST /api/tasks/youtube`; forwarded to arq job kwargs

### Unsplash Integration
- **Optional**: Feature is no-op when `VIDSLIDE_UNSPLASH_ACCESS_KEY` is empty; presentations generate without images
- **UnsplashClient** (`backend/app/services/unsplash.py`): Wraps `httpx.get` against `https://api.unsplash.com/search/photos`; `Authorization: Client-ID <key>` header
- **`fetch_slide_images(slides, access_key)`**: Called in pipeline after summarization; populates `slide.image_url` and `slide.image_bytes` in-place
- **In-memory cache**: Dict capped at 100 entries; key is `f"{query}:{orientation}"`; prevents repeat API hits within a worker process lifetime
- **Free tier**: 50 requests/hour on Unsplash Demo app credentials; sufficient for low-volume use

### Cookie-Based Sessions
- **Mechanism**: Middleware reads `vidslide_session` cookie on every request; generates a new UUID if absent; sets cookie in response
- **Redis storage**: Session data stored at `vidslide:session:{session_id}` as JSON `{"task_ids": [...], "ip": "..."}`; TTL 86400s (24h)
- **Max tasks**: Oldest task IDs pruned when `len(task_ids) > settings.session_max_tasks` (default 5)
- **No auth**: Session is identity-free — only used for task grouping; IP logged for diagnostics only
- **Session endpoint**: `GET /api/tasks/session` returns status of all tasks in the current session cookie

### Granular Progress Tracking
- **Extended progress JSON**: `{"stage": "TRANSCRIBING", "progress": 50, "sub_stage": "chunk_3_of_8", "detail": "Processing audio chunk 3"}`
- **`sub_stage` field**: Machine-readable sub-step identifier (e.g., `chunk_3_of_8`, `generating_slide_2`)
- **`detail` field**: Human-readable description surfaced in UI progress bar tooltip
- **Stage sequence**: `PENDING` → `DOWNLOADING` → `EXTRACTING_AUDIO` → `TRANSCRIBING` → `SUMMARIZING` → `GENERATING_PPTX` → `COMPLETE`
- **API**: `TaskStatusResponse` includes optional `sub_stage: str | None` and `detail: str | None` fields

### Frontend Session Auto-Resume
- **`useSession` hook** (`frontend/src/hooks/useSession.ts`): On mount, calls `GET /api/tasks/session`; restores any in-progress task into app state
- **Resume logic**: If a task in session has status not in `{COMPLETE, FAILED}`, hook resumes polling via `useTaskStatus` with that `task_id`
- **Cookie transparent**: Browser sends cookie automatically; no explicit session ID management in frontend code
