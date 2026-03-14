# VidSlide MVP — Full Implementation Plan

## TL;DR

> **Quick Summary**: Complete the VidSlide MVP — a web app where users upload video or paste YouTube URL and receive a PPTX presentation + text summary. Backend services (audio, youtube, transcription, summarizer) already exist (~530 lines). Need to fix 12 bugs, add PPTX generator + pipeline + API routes + tests, build React frontend, and Docker infrastructure for single `docker compose up` deployment.
> 
> **Deliverables**:
> - Bug-free backend with 7 services, arq pipeline, REST API
> - React + Vite + TypeScript frontend with upload/progress/results UI
> - Docker Compose stack (4 services: nginx+frontend, backend, worker, redis)
> - Unit tests for all services + integration test for pipeline + API
> - AGENTS.md project context file
> - README.md with setup instructions
> 
> **Estimated Effort**: Large (20-25 tasks across 5 waves)
> **Parallel Execution**: YES — 5 waves, up to 7 tasks per wave
> **Critical Path**: T1 (git init) → T2 (bug fixes) → T5 (pptx) → T6 (pipeline) → T7 (routes) → T11 (docker) → T13 (integration QA)

---

## Context

### Original Request
User wants a video-to-presentation web service. Upload a video file or YouTube URL → get PPTX + summary. Key constraints: fast MVP development, simple deployment via `docker compose up`.

### Interview Summary
**Key Discussions**:
- **Stack**: FastAPI + arq + Redis (backend), React + Vite + TypeScript (frontend), Docker Compose
- **LLM**: OpenAI GPT-4o with `response_format=json_object`
- **STT**: OpenAI Whisper API (not local model)
- **Auth**: None for MVP
- **Video sources**: YouTube + file upload only
- **Limits**: Max 60min video, 500MB upload
- **Progress**: Polling every 2s (not SSE/WebSocket)

**Research Findings**:
- arq has NO built-in `update_state()` — must use Redis-direct progress tracking
- All existing services are synchronous — pipeline must wrap with `asyncio.to_thread()`
- python-pptx default layouts: index 0 = Title Slide, index 1 = Title + Content
- yt-dlp `prepare_filename()` solves the output filename prediction problem

### Metis Review
**Identified Gaps** (addressed):
- **12 bugs found** in existing code (6 from original analysis + 6 new) — all addressed in Task 2
- **Missing logging** across entire codebase — added to Task 2
- **Sync-in-async wrapping** needed for pipeline — addressed in Task 6
- **arq `on_startup` hook missing** — addressed in Tasks 2+6
- **No temp file cleanup** — addressed in Task 6 (pipeline finally block)
- **`download_youtube_video` returns dict not dataclass** — addressed in Task 2
- **Worker `max_jobs=4` too high** — reduced to 2 in Task 2
- **Scope creep risks** locked down (see Guardrails below)

---

## Work Objectives

### Core Objective
Complete VidSlide MVP: fix existing bugs, implement remaining backend services (pptx_gen, pipeline, routes), build frontend, add tests, containerize with Docker Compose.

### Concrete Deliverables
- `backend/app/services/pptx_gen.py` — PPTX generation from SlideContent
- `backend/app/tasks/pipeline.py` — arq task orchestrating full video→PPTX pipeline
- `backend/app/api/routes.py` — REST API (upload, youtube, status, download, health)
- `backend/tests/` — Full test suite (conftest, 7 test files)
- `frontend/` — Complete React app (package.json, vite.config.ts, 3 components, API client, hooks)
- `backend/Dockerfile` — Multi-stage Python image with ffmpeg
- `frontend/Dockerfile` — Node build → nginx serving
- `frontend/nginx/default.conf` — Reverse proxy config
- `docker-compose.yml` — 4 services orchestration
- `AGENTS.md` — Project context
- `README.md` — Setup & usage docs

### Definition of Done
- [ ] `docker compose up --build -d` starts all 4 services without errors
- [ ] `curl http://localhost/api/health` returns `{"status":"ok"}`
- [ ] `curl http://localhost/` serves frontend HTML containing "VidSlide"
- [ ] File upload through frontend creates task and shows progress
- [ ] YouTube URL submission creates task and shows progress
- [ ] Completed tasks produce downloadable PPTX with 5-15 slides
- [ ] `pytest tests/ -v` passes with 0 failures
- [ ] `ruff check backend/` passes with 0 errors

### Must Have
- Working video upload (file + YouTube URL)
- Async pipeline with progress tracking via Redis
- PPTX generation with title slide + content slides
- Text summary displayed in results
- Status polling with stage names + progress percentage
- Error handling with user-friendly error messages
- Docker Compose single-command deployment
- Unit tests for all services

### Must NOT Have (Guardrails)
- ❌ User authentication or accounts
- ❌ Database (PostgreSQL, SQLite, etc.) — Redis only
- ❌ SSE or WebSocket — polling only
- ❌ Custom slide templates or themes — python-pptx defaults only
- ❌ Non-YouTube video URLs (Vimeo, etc.)
- ❌ Transcript editing or human-in-the-loop
- ❌ PDF export — PPTX only
- ❌ React Router or state management library
- ❌ Component library (MUI, Chakra) — Tailwind CSS or plain CSS only
- ❌ Drag-and-drop file upload — standard `<input type="file">`
- ❌ Rate limiting
- ❌ SSL/TLS — HTTP only for MVP
- ❌ Slide images, charts, or custom shapes — text-only slides
- ❌ `aiofiles` dependency — use `asyncio.to_thread()` for file I/O
- ❌ Frontend animations or transitions
- ❌ Per-chunk progress within transcription — per-stage only

---

## Verification Strategy

> **ZERO HUMAN INTERVENTION** — ALL verification is agent-executed. No exceptions.

### Test Decision
- **Infrastructure exists**: YES (pyproject.toml has pytest config, tests/ dir exists, fakeredis in dev deps)
- **Automated tests**: TDD for new backend modules (pptx_gen, pipeline, routes); tests-after for existing services
- **Framework**: pytest + pytest-asyncio + fakeredis
- **TDD flow**: RED (failing test) → GREEN (minimal impl) → REFACTOR

### QA Policy
Every task MUST include agent-executed QA scenarios.
Evidence saved to `.sisyphus/evidence/task-{N}-{scenario-slug}.{ext}`.

- **Backend API**: Use Bash (curl) — Send requests, assert status + response fields
- **Frontend/UI**: Use Playwright (playwright skill) — Navigate, interact, assert DOM, screenshot
- **Unit Tests**: Use Bash (pytest) — Run test suite, assert pass count
- **Docker**: Use Bash (docker compose) — Build, start, health check

---

## Execution Strategy

### Parallel Execution Waves

```
Wave 1 (Start Immediately — foundation):
├── Task 1: Git init + AGENTS.md + README stub [quick]
├── Task 2: Fix 12 bugs in existing backend code [unspecified-high]
└── Task 3: Add conftest.py + tests for existing services [unspecified-high]

Wave 2 (After Wave 1 — core new modules, MAX PARALLEL):
├── Task 4: Tests for existing services (youtube, transcription, summarizer) [unspecified-high]
├── Task 5: PPTX generation service + tests (TDD) [unspecified-high]
├── Task 6: arq pipeline + Redis progress tracking + tests (TDD) [deep]
└── Task 7: REST API routes + tests (TDD) [deep]

Wave 3 (After Wave 2 — frontend + Docker):
├── Task 8: Frontend scaffolding (Vite + React + TS + Tailwind) [quick]
├── Task 9: Frontend components (UploadForm + ProgressTracker + ResultView) [visual-engineering]
├── Task 10: Frontend API client + useTaskStatus hook [quick]
└── Task 11: Docker infrastructure (Dockerfiles + nginx + compose) [unspecified-high]

Wave 4 (After Wave 3 — integration + docs):
├── Task 12: Complete README.md [writing]
└── Task 13: End-to-end integration smoke test [deep]

Wave FINAL (After ALL tasks — independent review, 4 parallel):
├── Task F1: Plan compliance audit [oracle]
├── Task F2: Code quality review [unspecified-high]
├── Task F3: Real manual QA [unspecified-high]
└── Task F4: Scope fidelity check [deep]

Critical Path: T1 → T2 → T5 → T6 → T7 → T11 → T13 → F1-F4
Parallel Speedup: ~60% faster than sequential
Max Concurrent: 4 (Waves 2 & 3)
```

### Dependency Matrix

| Task | Depends On | Blocks | Wave |
|------|-----------|--------|------|
| T1 | — | T2, T3 | 1 |
| T2 | T1 | T4, T5, T6, T7 | 1 |
| T3 | T1, T2 | — | 1 |
| T4 | T2 | — | 2 |
| T5 | T2 | T6 | 2 |
| T6 | T2, T5 | T7 | 2 |
| T7 | T2, T6 | T11, T13 | 2 |
| T8 | — | T9, T10 | 3 |
| T9 | T8 | T13 | 3 |
| T10 | T8, T7 | T9, T13 | 3 |
| T11 | T7 | T13 | 3 |
| T12 | T11 | — | 4 |
| T13 | T7, T9, T10, T11 | F1-F4 | 4 |
| F1-F4 | T13 | — | FINAL |

### Agent Dispatch Summary

- **Wave 1** (3 tasks): T1 → `quick`, T2 → `unspecified-high`, T3 → `unspecified-high`
- **Wave 2** (4 tasks): T4 → `unspecified-high`, T5 → `unspecified-high`, T6 → `deep`, T7 → `deep`
- **Wave 3** (4 tasks): T8 → `quick`, T9 → `visual-engineering`, T10 → `quick`, T11 → `unspecified-high`
- **Wave 4** (2 tasks): T12 → `writing`, T13 → `deep`
- **FINAL** (4 tasks): F1 → `oracle`, F2 → `unspecified-high`, F3 → `unspecified-high`, F4 → `deep`

---

## TODOs

- [ ] 1. Git Init + AGENTS.md + README Stub

  **What to do**:
  - Initialize git repository in `/home/vladislav/projects/vidslide/`
  - Create `AGENTS.md` with complete project context (architecture, stack, conventions, file map, data flow, key decisions)
  - Create `README.md` stub with title, one-line description, and "Setup" / "Usage" / "Architecture" section headers (content to be filled in Task 12)
  - Ensure `.gitignore` and `.env.example` are tracked
  - Make initial commit with all existing files

  **Must NOT do**:
  - Don't modify any existing source code
  - Don't install dependencies
  - Don't fill in README content beyond stubs

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Simple file creation + git init — no complex logic
  - **Skills**: [`git-master`]
    - `git-master`: Git initialization and first commit
  - **Skills Evaluated but Omitted**:
    - `typescript-expert`: No TypeScript involved

  **Parallelization**:
  - **Can Run In Parallel**: NO (must be first)
  - **Parallel Group**: Wave 1 (sequential start)
  - **Blocks**: T2, T3
  - **Blocked By**: None

  **References**:

  **Pattern References**:
  - `/home/vladislav/projects/vidslide/.gitignore` — Already created, includes Python, Node, temp files
  - `/home/vladislav/projects/vidslide/.env.example` — Already created (has BUG-1, will be fixed in T2)

  **Content for AGENTS.md** (must include):
  - Project name: VidSlide
  - Architecture: FastAPI (API) + arq (worker) + Redis (queue + progress) + React (frontend) + nginx (proxy)
  - Stack: Python 3.11+, Node 20+, Docker Compose
  - Key conventions: `from __future__ import annotations`, pydantic-settings with `VIDSLIDE_` prefix, custom exceptions per service, tenacity retry on API calls, dataclasses for internal data / Pydantic for API I/O
  - File structure with descriptions
  - Data flow: Upload/URL → Redis queue → arq worker → (download → extract audio → transcribe → summarize → generate PPTX) → Redis progress → API polling → frontend display → PPTX download
  - Pipeline stages: PENDING → DOWNLOADING → EXTRACTING_AUDIO → TRANSCRIBING → SUMMARIZING → GENERATING_PPTX → COMPLETE / FAILED
  - Key decisions: arq over Celery, Whisper API over local, polling over SSE, no auth for MVP
  - External dependencies: OpenAI API (Whisper + GPT-4o), ffmpeg, yt-dlp

  **WHY Each Reference Matters**:
  - `.gitignore` — Must be included in initial commit to prevent tracking node_modules, __pycache__, .env
  - `.env.example` — Documents required environment variables for new developers

  **Acceptance Criteria**:

  **QA Scenarios (MANDATORY):**

  ```
  Scenario: Git repository initialized with all existing files
    Tool: Bash
    Preconditions: /home/vladislav/projects/vidslide/ exists with current files
    Steps:
      1. Run `git -C /home/vladislav/projects/vidslide rev-parse --is-inside-work-tree`
      2. Run `git -C /home/vladislav/projects/vidslide log --oneline -1`
      3. Run `git -C /home/vladislav/projects/vidslide status --porcelain`
    Expected Result: Step 1 returns "true", step 2 shows initial commit, step 3 shows clean working tree
    Failure Indicators: "not a git repository" error, untracked files remaining
    Evidence: .sisyphus/evidence/task-1-git-init.txt

  Scenario: AGENTS.md contains required sections
    Tool: Bash
    Preconditions: AGENTS.md created
    Steps:
      1. Run `grep -c "Architecture\|Stack\|Data flow\|Pipeline\|conventions" /home/vladislav/projects/vidslide/AGENTS.md`
      2. Run `wc -l /home/vladislav/projects/vidslide/AGENTS.md`
    Expected Result: Step 1 returns 5+ matches, step 2 shows 50+ lines
    Failure Indicators: File missing, fewer than 50 lines, missing sections
    Evidence: .sisyphus/evidence/task-1-agents-md.txt

  Scenario: README.md stub exists with section headers
    Tool: Bash
    Preconditions: README.md created
    Steps:
      1. Run `grep -c "## Setup\|## Usage\|## Architecture" /home/vladislav/projects/vidslide/README.md`
    Expected Result: Returns 3 (all three section headers present)
    Failure Indicators: Missing sections
    Evidence: .sisyphus/evidence/task-1-readme-stub.txt
  ```

  **Commit**: YES
  - Message: `init: project scaffolding with AGENTS.md and README stub`
  - Files: All existing files + `AGENTS.md` + `README.md`
  - Pre-commit: `test -f AGENTS.md && test -f README.md`

- [ ] 2. Fix 12 Bugs in Existing Backend Code + Add Logging

  **What to do**:
  - **BUG-1**: Fix `.env.example` line 1: change `OPENAI_API_KEY=sk-your-key-here` to `VIDSLIDE_OPENAI_API_KEY=sk-your-key-here`
  - **BUG-2**: Remove unused `from fastapi.staticfiles import StaticFiles` from `main.py:5`
  - **BUG-3**: Replace `@app.on_event("startup")` in `main.py:23-26` with `lifespan` context manager pattern. Create async generator `lifespan(app)` that does `os.makedirs` on enter, yields, and optionally cleans up on exit. Pass `lifespan=lifespan` to `FastAPI()` constructor.
  - **BUG-4**: Replace fragile Redis URL parsing in `worker.py:11-15` with `urllib.parse.urlparse`. Handle auth, missing port, missing db.
  - **BUG-5**: Fix `youtube.py:84` to use `ydl.prepare_filename(result)` then `Path(prepared).with_suffix('.mp3')` instead of hardcoded `{video_id}.mp3`
  - **BUG-6**: Extract `OVERLAP_SECONDS = 5.0` as constant in `audio.py` (top of file), import it in `transcription.py:72` instead of hardcoded `5.0`
  - **BUG-7**: Add `import logging; logger = logging.getLogger(__name__)` to ALL Python modules. Add strategic `logger.info()` / `logger.error()` / `logger.warning()` calls at key points (function entry, API calls, errors, completion)
  - **BUG-8**: Change `config.py:5` from `openai_api_key: str = ""` to `openai_api_key: str` (no default — fail at startup if not set)
  - **BUG-9**: Remove `import os` from `main.py:1` after lifespan migration (use `Path.mkdir()` instead or keep `os` only if needed)
  - **BUG-10**: Change `worker.py:22` from `max_jobs = 4` to `max_jobs = 2`
  - **BUG-11**: (Addressed in Task 6 — pipeline finally block for temp cleanup)
  - **BUG-12**: Change `youtube.py:download_youtube_video` to return `DownloadResult` dataclass instead of plain dict. Import `DownloadResult` from `app.models`.
  - Add `from __future__ import annotations` to `main.py` and `worker.py` (missing, but other files have it)
  - Also add lifespan: create `arq.ArqRedis` pool in lifespan, store on `app.state.redis_pool` — needed later by routes for job submission and status queries

  **Must NOT do**:
  - Don't create new service files (pptx_gen, pipeline, routes) — those are separate tasks
  - Don't add tests — that's Tasks 3-4
  - Don't change the API surface of existing services beyond the DownloadResult fix

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Multi-file bug fixes requiring careful analysis of each issue
  - **Skills**: [`typescript-expert`]
    - `typescript-expert`: Despite being Python, the skill's code analysis patterns apply — understanding type contracts, import graphs
  - **Skills Evaluated but Omitted**:
    - `docker-expert`: No Docker changes in this task

  **Parallelization**:
  - **Can Run In Parallel**: NO (must follow T1 for git)
  - **Parallel Group**: Wave 1 (sequential after T1)
  - **Blocks**: T3, T4, T5, T6, T7
  - **Blocked By**: T1

  **References**:

  **Pattern References**:
  - `backend/app/services/audio.py:1-3` — Example of `from __future__ import annotations` pattern to follow
  - `backend/app/services/youtube.py:18-28` — Custom exception pattern to follow for error classes
  - `backend/app/services/transcription.py:15-16` — `_get_client()` factory pattern
  - `backend/app/services/audio.py:54` — The `overlap_seconds=5.0` parameter that needs constant extraction

  **API/Type References**:
  - `backend/app/models.py:60-63` — `DownloadResult` dataclass that `youtube.py` should return
  - `backend/app/config.py:14` — `env_prefix = "VIDSLIDE_"` that `.env.example` must match

  **External References**:
  - FastAPI lifespan docs: `https://fastapi.tiangolo.com/advanced/events/#lifespan` — `@asynccontextmanager` pattern
  - arq connection: `arq.create_pool(RedisSettings(...))` returns `ArqRedis` — store on `app.state`
  - `urllib.parse.urlparse` — Standard library, replaces manual URL splitting

  **WHY Each Reference Matters**:
  - `models.py:60-63` — `DownloadResult` already exists but isn't used; youtube.py must return it
  - `config.py:14` — env_prefix is the root cause of BUG-1; .env.example must match
  - FastAPI lifespan docs — Exact pattern for replacing deprecated `@app.on_event`
  - `audio.py:54` — Source of the overlap constant; extract here, import in transcription.py

  **Acceptance Criteria**:

  - [ ] `ruff check backend/` passes with 0 errors

  **QA Scenarios (MANDATORY):**

  ```
  Scenario: All bugs fixed — lint passes
    Tool: Bash
    Preconditions: All bug fixes applied, venv with ruff installed
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/backend && pip install -e ".[dev]" && ruff check .`
      2. Run `python -c "from app.config import settings; print(settings.model_fields.keys())"`
      3. Run `grep "VIDSLIDE_OPENAI_API_KEY" /home/vladislav/projects/vidslide/.env.example`
    Expected Result: Step 1 exit code 0, step 2 shows field names, step 3 finds the corrected env var
    Failure Indicators: Ruff errors, import errors, env var not found
    Evidence: .sisyphus/evidence/task-2-lint-pass.txt

  Scenario: Lifespan pattern works — app starts without deprecated warnings
    Tool: Bash
    Preconditions: Bug fixes applied, deps installed
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/backend && python -c "from app.main import app; print(app.router.lifespan_context)"`
      2. Run `grep -c "on_event" /home/vladislav/projects/vidslide/backend/app/main.py`
    Expected Result: Step 1 prints lifespan context object (not None), step 2 returns 0 (no on_event)
    Failure Indicators: lifespan is None, on_event still present
    Evidence: .sisyphus/evidence/task-2-lifespan.txt

  Scenario: Logging added to all modules
    Tool: Bash
    Preconditions: Bug fixes applied
    Steps:
      1. Run `grep -rl "logger = logging.getLogger" /home/vladislav/projects/vidslide/backend/app/ | wc -l`
    Expected Result: Returns 7+ (all Python modules with logger)
    Failure Indicators: Fewer than 7 files with logging
    Evidence: .sisyphus/evidence/task-2-logging.txt

  Scenario: youtube.py returns DownloadResult not dict
    Tool: Bash
    Preconditions: Bug fixes applied
    Steps:
      1. Run `grep "DownloadResult" /home/vladislav/projects/vidslide/backend/app/services/youtube.py`
      2. Run `grep -c "return {" /home/vladislav/projects/vidslide/backend/app/services/youtube.py`
    Expected Result: Step 1 shows import + return usage, step 2 returns 1 (only get_video_info returns dict)
    Failure Indicators: No DownloadResult import, download_youtube_video still returns dict
    Evidence: .sisyphus/evidence/task-2-download-result.txt

  Scenario: Worker max_jobs reduced
    Tool: Bash
    Preconditions: Bug fixes applied
    Steps:
      1. Run `grep "max_jobs" /home/vladislav/projects/vidslide/backend/app/worker.py`
    Expected Result: Shows `max_jobs = 2`
    Failure Indicators: Still shows 4
    Evidence: .sisyphus/evidence/task-2-max-jobs.txt
  ```

  **Commit**: YES
  - Message: `fix: resolve 12 bugs in existing backend services and add logging`
  - Files: `config.py`, `main.py`, `worker.py`, `youtube.py`, `audio.py`, `transcription.py`, `summarizer.py`, `.env.example`
  - Pre-commit: `cd backend && ruff check .`

- [ ] 3. Add conftest.py + Tests for Audio Service

  **What to do**:
  - Create `backend/tests/conftest.py` with shared fixtures:
    - `fake_redis` — `fakeredis.aioredis.FakeRedis()` instance
    - `mock_openai_client` — patched `OpenAI` returning mock completions/transcriptions
    - `sample_transcript` — realistic transcript text (~500 words)
    - `sample_slide_content` — `SlideContent` with 5 slides, each with 3-4 bullet points
    - `tmp_audio_file` — creates a tiny valid mp3 file using `pydub.AudioSegment.silent(duration=1000).export()`
    - `tmp_video_file` — creates a minimal file (can be any bytes, since ffmpeg is mocked)
  - Create `backend/tests/test_audio.py`:
    - Test `extract_audio()` — mock `subprocess.run`, verify ffmpeg command args, verify error on non-zero return
    - Test `get_audio_duration()` — mock `subprocess.run`, verify ffprobe args, verify float return
    - Test `split_audio_chunks()` — use real pydub with `AudioSegment.silent()`, verify chunk count for large file, verify single-file return for small file, verify overlap
    - Test `OVERLAP_SECONDS` constant exists and equals `5.0`

  **Must NOT do**:
  - Don't test youtube/transcription/summarizer here — that's Task 4
  - Don't require ffmpeg binary installed — mock subprocess.run
  - Don't create integration tests — unit tests only

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Test setup requires understanding async patterns, mock strategies, and fixture design
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `typescript-expert`: Python testing, not TypeScript

  **Parallelization**:
  - **Can Run In Parallel**: YES (with T2, but logically after since T2 fixes bugs that affect test expectations)
  - **Parallel Group**: Wave 1 (after T2)
  - **Blocks**: None
  - **Blocked By**: T1, T2

  **References**:

  **Pattern References**:
  - `backend/app/services/audio.py:12-33` — `extract_audio()` function to test — verify ffmpeg command construction
  - `backend/app/services/audio.py:36-48` — `get_audio_duration()` — verify ffprobe parsing
  - `backend/app/services/audio.py:51-88` — `split_audio_chunks()` — verify chunking logic with overlap
  - `backend/app/models.py:47-69` — Dataclasses used as fixtures (Slide, SlideContent, TranscriptionResult)

  **API/Type References**:
  - `backend/pyproject.toml:34-38` — pytest config: `asyncio_mode = "auto"`, testpaths = ["tests"]
  - `backend/pyproject.toml:27` — `fakeredis>=2.25.0` available as dev dep

  **External References**:
  - `pydub.AudioSegment.silent(duration=1000)` — creates 1-second silent audio for testing
  - `fakeredis.aioredis.FakeRedis` — async Redis mock for pipeline tests

  **WHY Each Reference Matters**:
  - `audio.py:17-27` — Exact ffmpeg command args that tests must assert against
  - `pyproject.toml:34-38` — Confirms `asyncio_mode = "auto"` so no need for `@pytest.mark.asyncio`
  - `models.py:47-69` — Fixture data shapes must match these dataclasses

  **Acceptance Criteria**:

  - [ ] `pytest tests/test_audio.py -v` passes with 6+ tests, 0 failures

  **QA Scenarios (MANDATORY):**

  ```
  Scenario: Audio tests pass
    Tool: Bash
    Preconditions: Backend deps installed with dev extras
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/backend && pytest tests/test_audio.py -v --tb=short 2>&1`
      2. Count PASSED lines in output
    Expected Result: Exit code 0, 6+ tests passed, 0 failed
    Failure Indicators: Any FAILED test, import errors, fixture not found
    Evidence: .sisyphus/evidence/task-3-audio-tests.txt

  Scenario: conftest.py fixtures are importable
    Tool: Bash
    Preconditions: conftest.py created
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/backend && python -c "from tests.conftest import *; print('OK')"`
    Expected Result: Prints "OK" without errors
    Failure Indicators: ImportError, missing fixtures
    Evidence: .sisyphus/evidence/task-3-conftest.txt
  ```

  **Commit**: YES
  - Message: `test(backend): add conftest fixtures and audio service tests`
  - Files: `tests/conftest.py`, `tests/test_audio.py`
  - Pre-commit: `cd backend && pytest tests/test_audio.py -v`

- [ ] 4. Add Tests for YouTube, Transcription, and Summarizer Services

  **What to do**:
  - Create `backend/tests/test_youtube.py`:
    - Test `validate_youtube_url()` — valid URLs (watch, shorts, youtu.be), invalid URLs
    - Test `get_video_info()` — mock `yt_dlp.YoutubeDL`, verify returned dict structure
    - Test `download_youtube_video()` — mock yt_dlp, verify it returns `DownloadResult` dataclass, verify `VideoTooLongError` raised for videos exceeding limit
    - Test `validate_youtube_url()` edge cases: empty string, None-like, non-YouTube video hosting URLs
  - Create `backend/tests/test_transcription.py`:
    - Test `transcribe_audio()` single chunk path — mock `_get_client`, verify `TranscriptionResult` return
    - Test `transcribe_audio()` multi-chunk path — mock both `split_audio_chunks` and `_get_client`, verify text stitching and overlap dedup
    - Test retry behavior — mock `_get_client` to fail twice then succeed, verify 3 attempts
  - Create `backend/tests/test_summarizer.py`:
    - Test `generate_summary()` — mock OpenAI, verify prompt construction, verify string return
    - Test `generate_slide_content()` — mock OpenAI returning valid JSON, verify `SlideContent` return with correct slide count
    - Test `generate_slide_content()` error — mock OpenAI returning invalid JSON, verify `SlideContentGenerationError`

  **Must NOT do**:
  - Don't test pptx_gen (Task 5) or pipeline (Task 6)
  - Don't make real API calls to OpenAI or YouTube
  - Don't require network access

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Multiple test files with complex mocking strategies
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `typescript-expert`: Python testing

  **Parallelization**:
  - **Can Run In Parallel**: YES (with T5, T6, T7)
  - **Parallel Group**: Wave 2
  - **Blocks**: None
  - **Blocked By**: T2

  **References**:

  **Pattern References**:
  - `backend/app/services/youtube.py:30-91` — All functions to test, including exceptions at lines 18-28
  - `backend/app/services/transcription.py:42-100` — `transcribe_audio()` with single/multi-chunk paths
  - `backend/app/services/summarizer.py:50-114` — `generate_summary()` and `generate_slide_content()` with JSON parsing
  - `backend/app/services/transcription.py:15-16` — `_get_client()` factory — this is the mock target

  **API/Type References**:
  - `backend/app/models.py:60-63` — `DownloadResult` returned by `download_youtube_video` (after T2 fix)
  - `backend/app/models.py:67-70` — `TranscriptionResult` returned by `transcribe_audio`
  - `backend/app/models.py:53-56` — `SlideContent` returned by `generate_slide_content`

  **Test References**:
  - `backend/tests/test_audio.py` — Follow same structure from Task 3 (mock patterns, fixture usage)
  - `backend/tests/conftest.py` — Use `mock_openai_client`, `sample_transcript` fixtures from Task 3

  **WHY Each Reference Matters**:
  - `youtube.py:64-89` — The download function's yt-dlp options dict must be verified in tests
  - `transcription.py:68-93` — Multi-chunk stitching logic with overlap dedup is the most complex path to test
  - `summarizer.py:89-114` — JSON parsing + error handling is critical; tests must cover malformed JSON
  - `conftest.py` — Reuse fixtures to avoid duplication across test files

  **Acceptance Criteria**:

  - [ ] `pytest tests/test_youtube.py tests/test_transcription.py tests/test_summarizer.py -v` passes with 12+ tests, 0 failures

  **QA Scenarios (MANDATORY):**

  ```
  Scenario: All service tests pass
    Tool: Bash
    Preconditions: Backend deps installed, conftest from T3 exists
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/backend && pytest tests/test_youtube.py tests/test_transcription.py tests/test_summarizer.py -v --tb=short 2>&1`
      2. Count PASSED vs FAILED
    Expected Result: Exit code 0, 12+ tests passed, 0 failed
    Failure Indicators: FAILED tests, missing mock, fixture error
    Evidence: .sisyphus/evidence/task-4-service-tests.txt

  Scenario: No real API calls made during tests
    Tool: Bash
    Preconditions: Tests run successfully
    Steps:
      1. Run `grep -rn "OPENAI_API_KEY\|openai.api_key" /home/vladislav/projects/vidslide/backend/tests/`
      2. Verify no test imports `openai` directly without mocking
    Expected Result: No real API key references in test files
    Failure Indicators: Tests contain hardcoded API keys or unmocked imports
    Evidence: .sisyphus/evidence/task-4-no-api-calls.txt
  ```

  **Commit**: YES
  - Message: `test(backend): add tests for youtube, transcription, and summarizer services`
  - Files: `tests/test_youtube.py`, `tests/test_transcription.py`, `tests/test_summarizer.py`
  - Pre-commit: `cd backend && pytest tests/ -v`

- [ ] 5. PPTX Generation Service + Tests (TDD)

  **What to do**:
  - **TDD: Write tests first** in `backend/tests/test_pptx_gen.py`:
    - Test `generate_pptx()` accepts `SlideContent` and output path, returns path string
    - Test title slide: first slide has presentation title, no bullet points
    - Test content slides: each has title + bullet points as paragraphs
    - Test slide count matches `SlideContent.slides` length + 1 (title slide)
    - Test 16:9 aspect ratio (width=13333333 EMU ≈ 13.333", height=7500000 EMU = 7.5")
    - Test empty bullet_points list — slide has title only, no crash
    - Test output file is valid PPTX (can be opened by `python-pptx.Presentation()`)
  - **Then implement** `backend/app/services/pptx_gen.py`:
    - Function `generate_pptx(content: SlideContent, output_path: str) -> str`
    - Create `Presentation()` with 16:9 dimensions
    - Title slide: layout index 0, set title placeholder text
    - Content slides: layout index 1, set title + add bullet points via `text_frame.add_paragraph()`
    - Save to `output_path`, return path
    - Add `from __future__ import annotations`, logging, docstrings
    - Add custom exception `PptxGenerationError` for failures

  **Must NOT do**:
  - Don't add images, charts, or custom shapes — text-only
  - Don't use external template files — python-pptx defaults
  - Don't add slide transitions or animations
  - Don't add custom fonts or colors — default theme

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: TDD workflow with specific python-pptx API knowledge needed
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `frontend-design`: No frontend in this task

  **Parallelization**:
  - **Can Run In Parallel**: YES (with T4, but T6 depends on T5)
  - **Parallel Group**: Wave 2
  - **Blocks**: T6
  - **Blocked By**: T2

  **References**:

  **Pattern References**:
  - `backend/app/services/summarizer.py:37-38` — Custom exception class pattern (`SlideContentGenerationError`)
  - `backend/app/services/audio.py:1-3` — `from __future__ import annotations` + imports pattern
  - `backend/app/services/summarizer.py:41-42` — `_get_client()` factory (for consistent service style)

  **API/Type References**:
  - `backend/app/models.py:47-56` — `Slide` (title + bullet_points) and `SlideContent` (title + slides list) — input types
  - `backend/tests/conftest.py` — `sample_slide_content` fixture (created in T3)

  **External References**:
  - python-pptx layout indices: `prs.slide_layouts[0]` = Title Slide, `prs.slide_layouts[1]` = Title and Content
  - python-pptx 16:9: `prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)`
  - python-pptx text: `slide.placeholders[1].text_frame.add_paragraph().text = "bullet"`
  - python-pptx EMU: `Inches(13.333)` = 12191988 EMU (approx), use `pptx.util.Inches`

  **WHY Each Reference Matters**:
  - `models.py:47-56` — These are the EXACT input types; function signature must accept `SlideContent`
  - python-pptx layouts — Must use correct indices or slides will have wrong structure
  - `conftest.py:sample_slide_content` — Test fixture with realistic data for pptx generation tests

  **Acceptance Criteria**:

  - [ ] `pytest tests/test_pptx_gen.py -v` passes with 7+ tests, 0 failures
  - [ ] Generated PPTX file opens without errors via `Presentation(path)`

  **QA Scenarios (MANDATORY):**

  ```
  Scenario: PPTX generation produces valid file with correct slide count
    Tool: Bash
    Preconditions: pptx_gen.py implemented, tests pass
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/backend && python -c "
from app.models import Slide, SlideContent
from app.services.pptx_gen import generate_pptx
content = SlideContent(title='Test Presentation', slides=[
    Slide(title='Intro', bullet_points=['Point 1', 'Point 2']),
    Slide(title='Main', bullet_points=['Detail A', 'Detail B', 'Detail C']),
    Slide(title='Conclusion', bullet_points=['Summary']),
])
path = generate_pptx(content, '/tmp/test_output.pptx')
from pptx import Presentation
prs = Presentation(path)
print(f'Slides: {len(prs.slides)}')
assert len(prs.slides) == 4  # 1 title + 3 content
print('OK')
"`
    Expected Result: Prints "Slides: 4" then "OK"
    Failure Indicators: ImportError, assertion error, file not created
    Evidence: .sisyphus/evidence/task-5-pptx-gen.txt

  Scenario: Empty bullet points don't crash
    Tool: Bash
    Preconditions: pptx_gen.py implemented
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/backend && python -c "
from app.models import Slide, SlideContent
from app.services.pptx_gen import generate_pptx
content = SlideContent(title='Empty Test', slides=[Slide(title='No Bullets', bullet_points=[])])
path = generate_pptx(content, '/tmp/test_empty.pptx')
print('OK - no crash')
"`
    Expected Result: Prints "OK - no crash"
    Failure Indicators: Exception raised, crash on empty list
    Evidence: .sisyphus/evidence/task-5-empty-bullets.txt
  ```

  **Commit**: YES
  - Message: `feat(backend): add PPTX generation service with tests`
  - Files: `app/services/pptx_gen.py`, `tests/test_pptx_gen.py`
  - Pre-commit: `cd backend && pytest tests/test_pptx_gen.py -v`

- [ ] 6. arq Pipeline with Redis Progress Tracking + Tests (TDD)

  **What to do**:
  - **TDD: Write tests first** in `backend/tests/test_pipeline.py`:
    - Test happy path: mock all services, verify pipeline calls them in order (download → extract → transcribe → summarize → generate pptx)
    - Test progress updates: verify Redis keys are set at each stage with correct progress percentages
    - Test error handling: mock a service to raise, verify FAILED stage is set in Redis with error message
    - Test temp file cleanup: verify cleanup runs even when pipeline fails (finally block)
    - Test `update_progress()` helper: verify Redis key format `vidslide:task:{task_id}`, JSON structure, TTL
  - **Then implement** `backend/app/tasks/pipeline.py`:
    - `async def update_progress(redis, task_id, stage, progress, error=None)` — sets `vidslide:task:{task_id}` Redis key with JSON `{"stage": str, "progress": int, "error": str|null}` and 3600s TTL
    - `async def process_video(ctx, task_id, source_type, source, title=None)` — arq task function:
      - `source_type` is `"upload"` or `"youtube"`
      - Stage progression with progress %: DOWNLOADING=10, EXTRACTING_AUDIO=20, TRANSCRIBING=40, SUMMARIZING=65, GENERATING_PPTX=85, COMPLETE=100
      - Wrap ALL sync service calls with `await asyncio.to_thread(func, *args)` — do NOT rewrite services
      - For youtube: `asyncio.to_thread(download_youtube_video, source, upload_dir)`
      - For upload: skip download, use source as file path directly
      - Extract audio → transcribe → summarize → generate slides → generate PPTX
      - On COMPLETE: store result (summary text, PPTX path, transcript) in Redis with 24h TTL at key `vidslide:result:{task_id}`
      - On error: catch exception, set FAILED stage with error message, re-raise for arq
      - `finally` block: clean up temp files (audio chunks, extracted audio) — NOT the uploaded file or output PPTX
    - Add `on_startup` async function to `WorkerSettings` in `worker.py` — currently missing, needed for `ctx['redis']` to be available
    - Update `worker.py` imports

  **Must NOT do**:
  - Don't rewrite services as async — wrap with `asyncio.to_thread()`
  - Don't add pipeline-level retries — retries are per-API-call via tenacity
  - Don't add per-chunk progress within transcription — per-stage only
  - Don't store PPTX file content in Redis — only the file path

  **Recommended Agent Profile**:
  - **Category**: `deep`
    - Reason: Complex async orchestration, Redis integration, error handling, cleanup logic
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `golang-pro`: Python async, not Go

  **Parallelization**:
  - **Can Run In Parallel**: NO (depends on T5 for pptx_gen import)
  - **Parallel Group**: Wave 2 (after T5)
  - **Blocks**: T7
  - **Blocked By**: T2, T5

  **References**:

  **Pattern References**:
  - `backend/app/services/audio.py:12-33` — `extract_audio()` — sync function to wrap with `to_thread`
  - `backend/app/services/youtube.py:50-91` — `download_youtube_video()` — sync, returns `DownloadResult` (after T2 fix)
  - `backend/app/services/transcription.py:42-100` — `transcribe_audio()` — sync, returns `TranscriptionResult`
  - `backend/app/services/summarizer.py:50-62` — `generate_summary()` — sync, returns str
  - `backend/app/services/summarizer.py:70-114` — `generate_slide_content()` — sync, returns `SlideContent`
  - `backend/app/worker.py:19-24` — Current `WorkerSettings` — needs `on_startup` added

  **API/Type References**:
  - `backend/app/models.py:9-17` — `TaskStage` enum — PENDING through COMPLETE/FAILED
  - `backend/app/models.py:60-63` — `DownloadResult` (video_path, title, duration)
  - `backend/app/models.py:67-70` — `TranscriptionResult` (text, segments, duration)
  - `backend/app/models.py:53-56` — `SlideContent` (title, slides)
  - `backend/app/config.py:7-8` — `settings.upload_dir`, `settings.output_dir` for file paths

  **Test References**:
  - `backend/tests/conftest.py` — `fake_redis` fixture for Redis mocking

  **External References**:
  - arq task signature: `async def process_video(ctx, task_id, ...)` — `ctx` is dict with `redis` key
  - arq `on_startup`: `async def startup(ctx)` — sets up `ctx['redis']` connection
  - `asyncio.to_thread(func, *args)` — runs sync function in thread pool executor
  - Redis `SET` with `EX` param for TTL: `await redis.set(key, value, ex=3600)`

  **WHY Each Reference Matters**:
  - `models.py:9-17` — Stage enum defines valid transitions; pipeline must follow this exact order
  - `worker.py:19-24` — Must add `on_startup` to make `ctx['redis']` available in tasks
  - Service function signatures — Pipeline must call each correctly and handle their return types
  - `config.py:7-8` — File paths for pipeline to determine where to save audio and PPTX files

  **Acceptance Criteria**:

  - [ ] `pytest tests/test_pipeline.py -v` passes with 5+ tests, 0 failures

  **QA Scenarios (MANDATORY):**

  ```
  Scenario: Pipeline test suite passes
    Tool: Bash
    Preconditions: pipeline.py implemented, all service mocks in place
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/backend && pytest tests/test_pipeline.py -v --tb=short 2>&1`
    Expected Result: Exit code 0, 5+ tests passed, 0 failed
    Failure Indicators: Import errors, mock failures, async errors
    Evidence: .sisyphus/evidence/task-6-pipeline-tests.txt

  Scenario: update_progress writes correct Redis format
    Tool: Bash
    Preconditions: pipeline.py implemented
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/backend && python -c "
import asyncio, json
from fakeredis.aioredis import FakeRedis
from app.tasks.pipeline import update_progress
async def test():
    r = FakeRedis()
    await update_progress(r, 'test-123', 'TRANSCRIBING', 40)
    raw = await r.get('vidslide:task:test-123')
    data = json.loads(raw)
    assert data['stage'] == 'TRANSCRIBING'
    assert data['progress'] == 40
    assert data['error'] is None
    ttl = await r.ttl('vidslide:task:test-123')
    assert ttl > 0
    print('OK')
asyncio.run(test())
"`
    Expected Result: Prints "OK"
    Failure Indicators: KeyError, wrong key format, missing TTL
    Evidence: .sisyphus/evidence/task-6-progress-format.txt

  Scenario: Pipeline wraps sync calls with to_thread
    Tool: Bash
    Preconditions: pipeline.py implemented
    Steps:
      1. Run `grep -c "to_thread" /home/vladislav/projects/vidslide/backend/app/tasks/pipeline.py`
    Expected Result: Returns 5+ (one per sync service call)
    Failure Indicators: Returns 0 — sync calls not wrapped
    Evidence: .sisyphus/evidence/task-6-to-thread.txt
  ```

  **Commit**: YES
  - Message: `feat(backend): add arq pipeline with Redis progress tracking`
  - Files: `app/tasks/pipeline.py`, `tests/test_pipeline.py`, `app/worker.py` (on_startup added)
  - Pre-commit: `cd backend && pytest tests/test_pipeline.py -v`

- [ ] 7. REST API Routes + Tests (TDD)

  **What to do**:
  - **TDD: Write tests first** in `backend/tests/test_routes.py`:
    - Test `GET /api/health` — returns `{"status": "ok"}`, 200
    - Test `POST /api/tasks/upload` — multipart file upload, returns `{"task_id": "..."}`, 202
    - Test `POST /api/tasks/upload` — no file → 422
    - Test `POST /api/tasks/upload` — file too large → 413 (or 422 with size error)
    - Test `POST /api/tasks/youtube` — valid URL body, returns `{"task_id": "..."}`, 202
    - Test `POST /api/tasks/youtube` — invalid URL → 422
    - Test `GET /api/tasks/{task_id}/status` — returns current stage/progress from Redis
    - Test `GET /api/tasks/{task_id}/status` — unknown task_id → 404
    - Test `GET /api/tasks/{task_id}/download` — completed task → FileResponse with PPTX
    - Test `GET /api/tasks/{task_id}/download` — non-complete task → 409 (conflict)
    - Use `httpx.AsyncClient` with `app` for testing (FastAPI TestClient pattern)
    - Mock `arq.ArqRedis.enqueue_job` for upload/youtube tests
    - Mock Redis `get` for status tests
  - **Then implement** `backend/app/api/routes.py`:
    - `router = APIRouter()`
    - `POST /tasks/upload`: Accept `UploadFile`, validate size ≤ 500MB, save to `settings.upload_dir/{uuid}.{ext}`, enqueue arq job `process_video(task_id, "upload", file_path, filename)`, return `UploadResponse(task_id=task_id)` with 202 status
    - `POST /tasks/youtube`: Accept `YouTubeRequest` body, validate URL with `validate_youtube_url()`, enqueue arq job `process_video(task_id, "youtube", url)`, return `UploadResponse(task_id=task_id)` with 202 status
    - `GET /tasks/{task_id}/status`: Read `vidslide:task:{task_id}` from Redis, parse JSON, return `TaskStatusResponse`. If key missing, check `vidslide:result:{task_id}` for completed task. If neither exists, 404.
    - `GET /tasks/{task_id}/download`: Check task is COMPLETE (from Redis), read PPTX path from `vidslide:result:{task_id}`, return `FileResponse` with `application/vnd.openxmlformats-officedocument.presentationml.presentation` content type and `Content-Disposition: attachment; filename="presentation.pptx"`. If not complete, 409.
    - `GET /health`: Return `HealthResponse(status="ok")`
    - Access `app.state.redis_pool` (ArqRedis from lifespan) for job enqueuing and Redis reads
  - Update `backend/app/main.py` to ensure `app.include_router(router, prefix="/api")` is correct (already done, but verify import path)

  **Must NOT do**:
  - Don't add authentication or authorization
  - Don't add rate limiting
  - Don't add pagination (no list endpoint)
  - Don't serve static frontend files from FastAPI — nginx handles that
  - Don't add SSE/WebSocket endpoints

  **Recommended Agent Profile**:
  - **Category**: `deep`
    - Reason: Complex API design with multiple endpoints, error handling, file I/O, Redis integration
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `typescript-expert`: Python API, not TypeScript

  **Parallelization**:
  - **Can Run In Parallel**: NO (depends on T6 for pipeline import and Redis progress format)
  - **Parallel Group**: Wave 2 (after T6)
  - **Blocks**: T10, T11, T13
  - **Blocked By**: T2, T6

  **References**:

  **Pattern References**:
  - `backend/app/main.py:10-20` — FastAPI app setup, CORS middleware, router inclusion
  - `backend/app/services/youtube.py:30-32` — `validate_youtube_url()` — use in youtube endpoint validation

  **API/Type References**:
  - `backend/app/models.py:20-21` — `UploadResponse(task_id: str)` — response for upload/youtube
  - `backend/app/models.py:24-25` — `YouTubeRequest(url: str)` — request body for youtube endpoint
  - `backend/app/models.py:28-40` — `TaskStatusResponse` — response for status endpoint
  - `backend/app/models.py:43-44` — `HealthResponse` — response for health endpoint
  - `backend/app/config.py:7-10` — `settings.upload_dir`, `settings.max_upload_size_mb`
  - `backend/app/tasks/pipeline.py` — `process_video` function signature (from T6)

  **Test References**:
  - `backend/tests/conftest.py` — `fake_redis` fixture for Redis mocking

  **External References**:
  - FastAPI `UploadFile`: `async def upload(file: UploadFile)` — `file.size`, `file.filename`, `file.read()`
  - FastAPI `FileResponse`: `return FileResponse(path, media_type=..., filename=...)`
  - FastAPI status codes: `from fastapi import status`, `status_code=status.HTTP_202_ACCEPTED`
  - httpx test: `async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:`

  **WHY Each Reference Matters**:
  - `models.py:20-40` — Exact response schemas that endpoints must return
  - `main.py:10-20` — Router is already included at `/api` prefix; routes must use relative paths
  - `pipeline.py` — Must match `process_video` signature for `enqueue_job` call
  - `config.py:7-10` — Upload directory and size limits used for file validation

  **Acceptance Criteria**:

  - [ ] `pytest tests/test_routes.py -v` passes with 10+ tests, 0 failures

  **QA Scenarios (MANDATORY):**

  ```
  Scenario: API routes test suite passes
    Tool: Bash
    Preconditions: routes.py implemented, all mocks configured
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/backend && pytest tests/test_routes.py -v --tb=short 2>&1`
    Expected Result: Exit code 0, 10+ tests passed, 0 failed
    Failure Indicators: Import errors, route not found, wrong status codes
    Evidence: .sisyphus/evidence/task-7-routes-tests.txt

  Scenario: Health endpoint responds correctly
    Tool: Bash
    Preconditions: routes.py implemented
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/backend && python -c "
import asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
async def test():
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
        r = await client.get('/api/health')
        assert r.status_code == 200
        assert r.json() == {'status': 'ok'}
        print('OK')
asyncio.run(test())
"`
    Expected Result: Prints "OK"
    Failure Indicators: Connection error, wrong status code, wrong response body
    Evidence: .sisyphus/evidence/task-7-health-endpoint.txt

  Scenario: Invalid YouTube URL returns 422
    Tool: Bash
    Preconditions: routes.py implemented
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/backend && python -c "
import asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
async def test():
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
        r = await client.post('/api/tasks/youtube', json={'url': 'https://not-youtube.com'})
        assert r.status_code == 422 or r.status_code == 400
        print(f'Status: {r.status_code} - OK')
asyncio.run(test())
"`
    Expected Result: Prints "Status: 422 - OK" or "Status: 400 - OK"
    Failure Indicators: 200 status (no validation), 500 (crash)
    Evidence: .sisyphus/evidence/task-7-invalid-url.txt
  ```

  **Commit**: YES
  - Message: `feat(backend): add REST API routes with tests`
  - Files: `app/api/routes.py`, `tests/test_routes.py`
  - Pre-commit: `cd backend && pytest tests/test_routes.py -v`

- [ ] 8. Frontend Scaffolding (Vite + React + TypeScript + Tailwind)

  **What to do**:
  - Initialize React project with Vite in `frontend/` directory:
    - `npm create vite@latest . -- --template react-ts` (or manual setup if directory not empty)
    - Add Tailwind CSS 4 (latest): `npm install tailwindcss @tailwindcss/vite` + configure
    - Configure `vite.config.ts` with proxy for `/api` → `http://localhost:8000` (dev mode)
  - Create project structure:
    - `frontend/src/api/client.ts` — placeholder (implemented in T10)
    - `frontend/src/components/` — empty dir for T9
    - `frontend/src/hooks/` — empty dir for T10
    - `frontend/src/App.tsx` — basic shell with title "VidSlide" and container div
    - `frontend/src/main.tsx` — React DOM root mount
    - `frontend/src/index.css` — Tailwind base imports
  - Verify: `npm run build` succeeds, `npx tsc --noEmit` passes

  **Must NOT do**:
  - Don't add React Router — single page
  - Don't add state management library — useState only
  - Don't add component library (MUI, Chakra, etc.)
  - Don't implement actual components yet — that's T9
  - Don't add axios — fetch API only

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Standard scaffolding with well-known tooling
  - **Skills**: [`frontend-design`]
    - `frontend-design`: Tailwind CSS setup and Vite configuration
  - **Skills Evaluated but Omitted**:
    - `vercel-react-best-practices`: Not Next.js, basic Vite setup

  **Parallelization**:
  - **Can Run In Parallel**: YES (independent of backend tasks)
  - **Parallel Group**: Wave 3 (start immediately in wave 3)
  - **Blocks**: T9, T10
  - **Blocked By**: None (can run as soon as wave 3 starts)

  **References**:

  **Pattern References**:
  - `/home/vladislav/projects/vidslide/frontend/` — Currently empty directory structure exists

  **External References**:
  - Vite React TS template: `npm create vite@latest . -- --template react-ts`
  - Tailwind v4 setup with Vite: `npm install tailwindcss @tailwindcss/vite`, add `tailwindcss()` plugin to vite.config.ts, import `tailwindcss` in CSS
  - Vite proxy config: `server: { proxy: { '/api': 'http://localhost:8000' } }` in vite.config.ts

  **WHY Each Reference Matters**:
  - Vite proxy — Enables local development without Docker (frontend at :5173, backend at :8000)
  - Tailwind v4 — Simplified setup vs v3, no config file needed, just CSS import

  **Acceptance Criteria**:

  - [ ] `cd frontend && npm run build` exits with code 0
  - [ ] `cd frontend && npx tsc --noEmit` exits with code 0

  **QA Scenarios (MANDATORY):**

  ```
  Scenario: Frontend project builds successfully
    Tool: Bash
    Preconditions: frontend/ scaffolded
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/frontend && npm ci && npm run build 2>&1`
      2. Run `ls /home/vladislav/projects/vidslide/frontend/dist/index.html`
    Expected Result: Step 1 exit code 0, step 2 finds index.html
    Failure Indicators: Build errors, missing index.html
    Evidence: .sisyphus/evidence/task-8-frontend-build.txt

  Scenario: TypeScript type check passes
    Tool: Bash
    Preconditions: frontend/ scaffolded, deps installed
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/frontend && npx tsc --noEmit 2>&1`
    Expected Result: Exit code 0, no type errors
    Failure Indicators: Type errors reported
    Evidence: .sisyphus/evidence/task-8-tsc.txt

  Scenario: App shell renders VidSlide title
    Tool: Bash
    Preconditions: frontend built
    Steps:
      1. Run `grep -i "vidslide" /home/vladislav/projects/vidslide/frontend/src/App.tsx`
    Expected Result: Contains "VidSlide" in component
    Failure Indicators: Title not found
    Evidence: .sisyphus/evidence/task-8-app-title.txt
  ```

  **Commit**: YES
  - Message: `feat(frontend): scaffold React + Vite + TypeScript + Tailwind`
  - Files: `frontend/` (all new files)
  - Pre-commit: `cd frontend && npm run build && npx tsc --noEmit`

- [ ] 9. Frontend Components (UploadForm + ProgressTracker + ResultView)

  **What to do**:
  - Create `frontend/src/components/UploadForm.tsx`:
    - File input (`<input type="file" accept="video/*">`) with label
    - YouTube URL text input with placeholder "Paste YouTube URL here..."
    - Submit button — disabled while processing, shows "Processing..." text when active
    - On submit: call API (upload file or submit URL), receive task_id, pass to parent via `onTaskCreated(taskId)` callback
    - Show error message if upload fails (red text below form)
    - Maximum file size validation client-side (500MB) with error message
    - Either file OR URL — not both simultaneously. When one is filled, disable the other.
  - Create `frontend/src/components/ProgressTracker.tsx`:
    - Props: `taskId: string`, `onComplete(result)`, `onError(error)`
    - Display current stage as human-readable text: "Downloading video...", "Extracting audio...", "Transcribing...", "Generating summary...", "Creating presentation...", "Complete!"
    - Progress bar (simple div with width % and transition) showing percentage
    - Percentage text next to progress bar
    - On COMPLETE: call `onComplete` with result data (summary, download URL)
    - On FAILED: call `onError` with error message
    - Uses `useTaskStatus` hook (from T10) for polling
  - Create `frontend/src/components/ResultView.tsx`:
    - Props: `summary: string`, `downloadUrl: string`, `transcript: string`
    - Display summary text in a readable format (paragraphs)
    - "Download Presentation" button linking to PPTX download URL
    - "Try Another Video" button that resets to upload form
    - Optionally show/hide transcript with expand/collapse toggle
  - Update `frontend/src/App.tsx`:
    - Three states: `idle` → `processing` → `complete`
    - Render `UploadForm` in idle, `ProgressTracker` in processing, `ResultView` in complete
    - Pass callbacks to transition between states
    - Simple `useState` for state management — no library needed

  **Must NOT do**:
  - Don't add drag-and-drop — standard file input only
  - Don't add animations or transitions beyond progress bar width
  - Don't add React Router — state-based rendering only
  - Don't add custom fonts — system font stack or Tailwind defaults
  - Don't over-style — clean and functional, not flashy

  **Recommended Agent Profile**:
  - **Category**: `visual-engineering`
    - Reason: UI components with Tailwind styling, user interaction patterns
  - **Skills**: [`frontend-design`]
    - `frontend-design`: Component design and Tailwind styling for polished look
  - **Skills Evaluated but Omitted**:
    - `vercel-react-best-practices`: Simple SPA, not Next.js optimization

  **Parallelization**:
  - **Can Run In Parallel**: YES (with T10, T11 — but depends on T8 scaffold and T10 for hook)
  - **Parallel Group**: Wave 3 (after T8, T10)
  - **Blocks**: T13
  - **Blocked By**: T8, T10

  **References**:

  **Pattern References**:
  - `frontend/src/App.tsx` — Shell created in T8, extend with state management

  **API/Type References**:
  - `backend/app/models.py:9-17` — `TaskStage` enum values — map to human-readable text in ProgressTracker
  - `backend/app/models.py:20-21` — `UploadResponse` — API returns `{task_id}` on upload
  - `backend/app/models.py:34-40` — `TaskStatusResponse` — API returns stage, progress, error, result
  - `backend/app/models.py:28-31` — `TaskResult` — summary, pptx_download_url, transcript
  - `frontend/src/api/client.ts` — API client (from T10) — upload, submitYoutube, getStatus, getDownloadUrl
  - `frontend/src/hooks/useTaskStatus.ts` — Polling hook (from T10) — returns { stage, progress, error, result }

  **External References**:
  - Tailwind CSS utility classes for layout, typography, colors, spacing
  - HTML5 file input: `<input type="file" accept="video/*" />`

  **WHY Each Reference Matters**:
  - `models.py:9-17` — Stage names must match exactly for status display mapping
  - `models.py:34-40` — TaskStatusResponse shape determines what ProgressTracker receives from polling
  - API client and hook — Components call these; must match their interfaces

  **Acceptance Criteria**:

  - [ ] `cd frontend && npm run build` exits 0
  - [ ] `cd frontend && npx tsc --noEmit` exits 0
  - [ ] All 3 components exist and are imported in App.tsx

  **QA Scenarios (MANDATORY):**

  ```
  Scenario: Frontend builds with all components
    Tool: Bash
    Preconditions: Components created, T8 scaffold exists
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/frontend && npm run build 2>&1`
      2. Run `grep -l "UploadForm\|ProgressTracker\|ResultView" /home/vladislav/projects/vidslide/frontend/src/App.tsx`
    Expected Result: Step 1 exit code 0, step 2 finds all 3 component names in App.tsx
    Failure Indicators: Build errors, missing imports
    Evidence: .sisyphus/evidence/task-9-components-build.txt

  Scenario: UploadForm renders file input and URL input
    Tool: Playwright (playwright skill)
    Preconditions: Frontend dev server running (`npm run dev`)
    Steps:
      1. Navigate to `http://localhost:5173`
      2. Assert `input[type="file"]` exists on page
      3. Assert `input[type="text"]` or `input[type="url"]` with placeholder containing "YouTube" exists
      4. Assert submit button exists and is enabled
      5. Take screenshot
    Expected Result: File input, URL input, and submit button all visible
    Failure Indicators: Missing inputs, page blank, JS errors in console
    Evidence: .sisyphus/evidence/task-9-upload-form.png

  Scenario: Client-side file size validation
    Tool: Playwright (playwright skill)
    Preconditions: Frontend dev server running
    Steps:
      1. Navigate to `http://localhost:5173`
      2. Create a mock file object > 500MB (or test the validation logic)
      3. Assert error message appears about file size
    Expected Result: Error message displayed for oversized files
    Failure Indicators: No validation, form submits anyway
    Evidence: .sisyphus/evidence/task-9-file-size-validation.png
  ```

  **Commit**: YES (groups with T10)
  - Message: `feat(frontend): add upload, progress, and results components`
  - Files: `src/components/UploadForm.tsx`, `src/components/ProgressTracker.tsx`, `src/components/ResultView.tsx`, `src/App.tsx`
  - Pre-commit: `cd frontend && npm run build && npx tsc --noEmit`

- [ ] 10. Frontend API Client + useTaskStatus Hook

  **What to do**:
  - Create `frontend/src/api/client.ts`:
    - `const API_BASE = '/api'` — relative URL, nginx proxies to backend
    - `async function uploadFile(file: File): Promise<{ task_id: string }>` — POST multipart/form-data to `/api/tasks/upload`
    - `async function submitYoutubeUrl(url: string): Promise<{ task_id: string }>` — POST JSON to `/api/tasks/youtube`
    - `async function getTaskStatus(taskId: string): Promise<TaskStatus>` — GET `/api/tasks/{taskId}/status`
    - `function getDownloadUrl(taskId: string): string` — returns `/api/tasks/${taskId}/download` (no fetch, just URL construction)
    - TypeScript types: `TaskStatus { task_id, status, progress, stage, error, result }`, `TaskResult { summary, pptx_download_url, transcript }`
    - Use `fetch` API — no axios
    - Throw on non-2xx responses with error message from response body
  - Create `frontend/src/hooks/useTaskStatus.ts`:
    - Custom hook: `useTaskStatus(taskId: string | null)`
    - Returns `{ status: TaskStatus | null, isPolling: boolean, error: string | null }`
    - When `taskId` is non-null, starts polling `getTaskStatus(taskId)` every 2 seconds
    - Stops polling when stage is COMPLETE or FAILED
    - Cleans up interval on unmount (`useEffect` cleanup)
    - Handles fetch errors gracefully (set error state, don't crash)

  **Must NOT do**:
  - Don't add axios or other HTTP libraries — fetch only
  - Don't add request caching or deduplication
  - Don't add retry logic in the client — let server handle retries

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Simple fetch wrapper + useState/useEffect hook — standard React patterns
  - **Skills**: [`typescript-expert`]
    - `typescript-expert`: TypeScript type definitions for API responses
  - **Skills Evaluated but Omitted**:
    - `frontend-design`: No visual components in this task

  **Parallelization**:
  - **Can Run In Parallel**: YES (with T9, but T9 imports from this)
  - **Parallel Group**: Wave 3 (before T9)
  - **Blocks**: T9, T13
  - **Blocked By**: T8, T7 (needs API contract from routes)

  **References**:

  **API/Type References**:
  - `backend/app/models.py:20-21` — `UploadResponse` — server returns `{task_id}` → client type must match
  - `backend/app/models.py:24-25` — `YouTubeRequest` — client must POST `{url}` as JSON body
  - `backend/app/models.py:34-40` — `TaskStatusResponse` — client `TaskStatus` type must mirror this
  - `backend/app/models.py:28-31` — `TaskResult` — nested in TaskStatusResponse when complete
  - `backend/app/api/routes.py` — Endpoint paths: `/tasks/upload`, `/tasks/youtube`, `/tasks/{id}/status`, `/tasks/{id}/download`

  **External References**:
  - `fetch` API: `fetch(url, { method: 'POST', body: formData })` for file upload
  - `FormData`: `const fd = new FormData(); fd.append('file', file)` for multipart upload
  - React hooks: `useState`, `useEffect`, `useCallback` from 'react'

  **WHY Each Reference Matters**:
  - `models.py:20-40` — TypeScript types MUST mirror Python Pydantic models exactly
  - Route paths — Client URLs must match server routes (with `/api` prefix)

  **Acceptance Criteria**:

  - [ ] `cd frontend && npx tsc --noEmit` passes (types are correct)
  - [ ] API client exports all 4 functions
  - [ ] useTaskStatus hook exports correctly

  **QA Scenarios (MANDATORY):**

  ```
  Scenario: API client types match backend models
    Tool: Bash
    Preconditions: client.ts created
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/frontend && npx tsc --noEmit 2>&1`
      2. Run `grep -c "export" /home/vladislav/projects/vidslide/frontend/src/api/client.ts`
    Expected Result: Step 1 exit code 0, step 2 returns 4+ (uploadFile, submitYoutubeUrl, getTaskStatus, getDownloadUrl)
    Failure Indicators: Type errors, missing exports
    Evidence: .sisyphus/evidence/task-10-api-types.txt

  Scenario: useTaskStatus hook compiles without errors
    Tool: Bash
    Preconditions: hook created
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide/frontend && npx tsc --noEmit 2>&1`
      2. Run `grep "useTaskStatus" /home/vladislav/projects/vidslide/frontend/src/hooks/useTaskStatus.ts`
    Expected Result: No type errors, function exported
    Failure Indicators: Type errors in hook
    Evidence: .sisyphus/evidence/task-10-hook.txt
  ```

  **Commit**: YES (groups with T9)
  - Message: `feat(frontend): add API client and useTaskStatus polling hook`
  - Files: `src/api/client.ts`, `src/hooks/useTaskStatus.ts`
  - Pre-commit: `cd frontend && npx tsc --noEmit`

- [ ] 11. Docker Infrastructure (Dockerfiles + nginx + docker-compose)

  **What to do**:
  - Create `backend/Dockerfile`:
    - Multi-stage: `python:3.12-slim-bookworm` as base
    - Install system deps: `ffmpeg`, `libsndfile1` (needed by pydub)
    - `pip install .` for production deps
    - Copy `app/` source code
    - Default CMD: `uvicorn app.main:app --host 0.0.0.0 --port 8000`
    - Worker uses same image but different command: `arq app.worker.WorkerSettings`
  - Create `frontend/Dockerfile`:
    - Stage 1: `node:20-slim` — `npm ci && npm run build`
    - Stage 2: `nginx:stable-alpine` — copy `dist/` to `/usr/share/nginx/html/`, copy custom nginx config
  - Create `frontend/nginx/default.conf`:
    - `location /` — serve static files from `/usr/share/nginx/html/`, `try_files $uri $uri/ /index.html`
    - `location /api/` — `proxy_pass http://api:8000;`, with proxy headers (`X-Real-IP`, `X-Forwarded-For`, `Host`)
    - `client_max_body_size 500m` — match backend upload limit
    - `proxy_request_buffering off` — stream uploads
    - `proxy_read_timeout 300s` — long-running uploads
    - `proxy_connect_timeout 60s`
  - Create `docker-compose.yml`:
    - **redis**: `redis:7-alpine`, healthcheck (`redis-cli ping`), port 6379 (internal only)
    - **api**: build from `backend/Dockerfile`, `command: uvicorn app.main:app --host 0.0.0.0 --port 8000`, env_file `.env`, depends_on redis (healthy), volumes: `vidslide-data:/tmp/vidslide`
    - **worker**: build from `backend/Dockerfile`, `command: arq app.worker.WorkerSettings`, env_file `.env`, depends_on redis (healthy), volumes: `vidslide-data:/tmp/vidslide`, `stop_grace_period: 120s`
    - **frontend**: build from `frontend/Dockerfile`, ports `80:80`, depends_on api
    - Named volume `vidslide-data` shared between api and worker
    - No PostgreSQL, no external databases

  **Must NOT do**:
  - Don't add SSL/TLS — HTTP only for MVP
  - Don't add PostgreSQL or any database service
  - Don't expose Redis port to host
  - Don't add health checks for api/worker (only Redis)
  - Don't add Docker networks beyond default

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Docker multi-stage builds, nginx config, compose orchestration
  - **Skills**: [`docker-expert`]
    - `docker-expert`: Docker best practices, multi-stage builds, compose configuration
  - **Skills Evaluated but Omitted**:
    - `ansible-automation`: Not deploying to servers

  **Parallelization**:
  - **Can Run In Parallel**: YES (with T9, T10, T12)
  - **Parallel Group**: Wave 3
  - **Blocks**: T13
  - **Blocked By**: T7 (needs backend routes complete for proxy config)

  **References**:

  **Pattern References**:
  - `backend/pyproject.toml:1-19` — Dependencies list for pip install in Dockerfile
  - `backend/app/main.py` — `app.main:app` — uvicorn entry point
  - `backend/app/worker.py` — `app.worker.WorkerSettings` — arq entry point

  **API/Type References**:
  - `backend/app/config.py:7-8` — `upload_dir = "/tmp/vidslide/uploads"`, `output_dir = "/tmp/vidslide/outputs"` — mount points for shared volume
  - `backend/app/config.py:12` — `allowed_origins` includes `localhost:5173` and `localhost:3000` — may need `http://localhost` for Docker

  **External References**:
  - `python:3.12-slim-bookworm` — Debian-based Python image
  - `apt-get install -y --no-install-recommends ffmpeg libsndfile1` — system deps for audio processing
  - `node:20-slim` — Node.js build image
  - `nginx:stable-alpine` — Lightweight nginx image
  - nginx `proxy_pass` directive with upstream name matching compose service name
  - Docker Compose `depends_on` with `condition: service_healthy`
  - Docker Compose `stop_grace_period` for graceful worker shutdown

  **WHY Each Reference Matters**:
  - `pyproject.toml:1-19` — All Python deps installed via `pip install .`
  - `config.py:7-8` — Volume mount must match these paths for file sharing between api and worker
  - `config.py:12` — CORS origins MUST be updated: add `http://localhost` (Docker port 80) to `allowed_origins` list. Currently only has `localhost:5173` and `localhost:3000`. Update in this task's Dockerfile or compose env, or directly in config.py

  **Acceptance Criteria**:

  - [ ] `docker compose config --quiet` exits 0
  - [ ] `docker compose build` exits 0

  **QA Scenarios (MANDATORY):**

  ```
  Scenario: Docker Compose config validates
    Tool: Bash
    Preconditions: All Docker files created
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide && docker compose config --quiet 2>&1`
    Expected Result: Exit code 0, no errors
    Failure Indicators: YAML parse error, undefined service, missing build context
    Evidence: .sisyphus/evidence/task-11-compose-config.txt

  Scenario: Docker images build successfully
    Tool: Bash
    Preconditions: Dockerfiles and compose created
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide && docker compose build 2>&1`
    Expected Result: Exit code 0, all 3 images built (api, worker share same image, frontend separate)
    Failure Indicators: Build errors, missing system deps, npm/pip install failures
    Evidence: .sisyphus/evidence/task-11-docker-build.txt

  Scenario: nginx config has correct proxy rules
    Tool: Bash
    Preconditions: nginx config created
    Steps:
      1. Run `grep "proxy_pass" /home/vladislav/projects/vidslide/frontend/nginx/default.conf`
      2. Run `grep "client_max_body_size" /home/vladislav/projects/vidslide/frontend/nginx/default.conf`
    Expected Result: proxy_pass points to `http://api:8000`, client_max_body_size is `500m`
    Failure Indicators: Wrong upstream, missing size limit
    Evidence: .sisyphus/evidence/task-11-nginx-config.txt
  ```

  **Commit**: YES
  - Message: `feat(docker): add Dockerfiles, nginx config, and docker-compose`
  - Files: `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx/default.conf`, `docker-compose.yml`
  - Pre-commit: `docker compose config --quiet`

- [ ] 12. Complete README.md

  **What to do**:
  - Flesh out `README.md` (stub from T1) with:
    - **Project title + description**: VidSlide — Video to Presentation & Summary
    - **Features**: File upload, YouTube URL, PPTX generation, text summary
    - **Architecture diagram** (ASCII): Client → nginx → FastAPI → arq → Worker → (Whisper + GPT-4o) → PPTX
    - **Tech Stack**: Python 3.12, FastAPI, arq, Redis, React, Vite, TypeScript, Tailwind CSS, Docker Compose
    - **Prerequisites**: Docker + Docker Compose, OpenAI API key
    - **Quick Start**: 
      1. `cp .env.example .env && nano .env` (set VIDSLIDE_OPENAI_API_KEY)
      2. `docker compose up --build -d`
      3. Open `http://localhost`
    - **Environment Variables**: Table of all VIDSLIDE_* vars with descriptions and defaults
    - **Development Setup**: Backend (pip install, uvicorn) + Frontend (npm ci, npm run dev) + Redis (docker run)
    - **API Endpoints**: Table of all routes with method, path, description, request/response
    - **Project Structure**: File tree with descriptions
    - **Limitations**: Max 60min video, 500MB upload, no auth, text-only slides

  **Must NOT do**:
  - Don't add contributing guidelines — MVP scope
  - Don't add license — user hasn't specified
  - Don't add CI/CD instructions — not set up yet

  **Recommended Agent Profile**:
  - **Category**: `writing`
    - Reason: Technical documentation writing
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `docx`: Not a Word document

  **Parallelization**:
  - **Can Run In Parallel**: YES (with T13)
  - **Parallel Group**: Wave 4
  - **Blocks**: None
  - **Blocked By**: T11

  **References**:

  **Pattern References**:
  - `/home/vladislav/projects/vidslide/AGENTS.md` — Project context file (from T1) with architecture, stack, conventions

  **API/Type References**:
  - `backend/app/api/routes.py` — All endpoint paths and methods (from T7)
  - `backend/app/config.py:4-13` — All settings with defaults → environment variables table
  - `docker-compose.yml` — Service names, ports, volumes (from T11)

  **WHY Each Reference Matters**:
  - `AGENTS.md` — Contains authoritative architecture description to reference (not duplicate)
  - `routes.py` — API documentation must match actual endpoints exactly
  - `config.py` — Environment variables table must list all configurable settings

  **Acceptance Criteria**:

  - [ ] README.md has all required sections (8+ sections)

  **QA Scenarios (MANDATORY):**

  ```
  Scenario: README contains all required sections
    Tool: Bash
    Preconditions: README.md written
    Steps:
      1. Run `grep -c "Quick Start\|Prerequisites\|Environment\|API\|Architecture\|Development\|Stack\|Limitations" /home/vladislav/projects/vidslide/README.md`
    Expected Result: Returns 8+
    Failure Indicators: Missing sections
    Evidence: .sisyphus/evidence/task-12-readme-sections.txt

  Scenario: Quick start instructions reference correct commands
    Tool: Bash
    Preconditions: README.md written
    Steps:
      1. Run `grep "docker compose up" /home/vladislav/projects/vidslide/README.md`
      2. Run `grep "VIDSLIDE_OPENAI_API_KEY" /home/vladislav/projects/vidslide/README.md`
    Expected Result: Both found
    Failure Indicators: Wrong commands, wrong env var names
    Evidence: .sisyphus/evidence/task-12-quickstart.txt
  ```

  **Commit**: YES
  - Message: `docs: complete README with architecture and setup instructions`
  - Files: `README.md`
  - Pre-commit: `test -s README.md`

- [ ] 13. End-to-End Integration Smoke Test

  **What to do**:
  - Run `docker compose up --build -d` and wait for all services healthy
  - Execute comprehensive smoke test sequence:
    1. Health check: `curl http://localhost/api/health` → `{"status":"ok"}`
    2. Frontend serves: `curl http://localhost/` → HTML containing "VidSlide"
    3. Invalid YouTube URL: `POST /api/tasks/youtube` with bad URL → 422/400
    4. Backend unit tests pass: `docker compose exec api pytest tests/ -v`
    5. (If OpenAI key available) Full E2E: upload short video → poll status → verify COMPLETE → download PPTX → verify slide count
  - Capture all evidence to `.sisyphus/evidence/task-13-*`
  - Fix any issues found (this is a verification + fix task)
  - If no OpenAI key, still verify all non-API paths work

  **Must NOT do**:
  - Don't add new features
  - Don't refactor working code
  - Don't change the API surface

  **Recommended Agent Profile**:
  - **Category**: `deep`
    - Reason: Complex integration testing across all services, debugging cross-service issues
  - **Skills**: [`playwright`, `docker-expert`]
    - `playwright`: Browser-based UI testing for frontend verification
    - `docker-expert`: Docker Compose debugging and log analysis
  - **Skills Evaluated but Omitted**:
    - `typescript-expert`: Not writing TypeScript, just testing

  **Parallelization**:
  - **Can Run In Parallel**: NO (depends on ALL prior tasks)
  - **Parallel Group**: Wave 4 (sequential after all implementation)
  - **Blocks**: F1-F4
  - **Blocked By**: T7, T9, T10, T11

  **References**:

  **Pattern References**:
  - All previous tasks' QA scenarios — this task validates them end-to-end in Docker

  **API/Type References**:
  - `backend/app/api/routes.py` — All endpoints to test
  - `docker-compose.yml` — Service names for `docker compose exec`

  **WHY Each Reference Matters**:
  - Routes — Must test every endpoint through nginx proxy (not direct to backend)
  - Compose — Service names needed for exec commands and log retrieval

  **Acceptance Criteria**:

  - [ ] `docker compose up --build -d` starts all services
  - [ ] Health endpoint responds through nginx
  - [ ] Frontend serves through nginx
  - [ ] Unit tests pass inside container

  **QA Scenarios (MANDATORY):**

  ```
  Scenario: Full stack starts and responds
    Tool: Bash
    Preconditions: All previous tasks complete
    Steps:
      1. Run `cd /home/vladislav/projects/vidslide && docker compose down -v 2>/dev/null; docker compose up --build -d 2>&1`
      2. Wait 20 seconds: `sleep 20`
      3. Run `curl -sf http://localhost/api/health`
      4. Run `curl -sf http://localhost/ | head -5`
      5. Run `docker compose ps --format "table {{.Name}}\t{{.Status}}"` 
    Expected Result: Health returns {"status":"ok"}, frontend returns HTML, all services "Up"
    Failure Indicators: Connection refused, 502 Bad Gateway, service not running
    Evidence: .sisyphus/evidence/task-13-stack-health.txt

  Scenario: Frontend UI loads correctly in browser
    Tool: Playwright (playwright skill)
    Preconditions: Docker stack running
    Steps:
      1. Navigate to `http://localhost`
      2. Wait for page load (timeout 10s)
      3. Assert page title or h1 contains "VidSlide"
      4. Assert file input exists: `input[type="file"]`
      5. Assert URL input exists
      6. Take screenshot
    Expected Result: Page loads with VidSlide branding, both inputs visible
    Failure Indicators: Blank page, JS errors, nginx 502
    Evidence: .sisyphus/evidence/task-13-frontend-ui.png

  Scenario: Invalid YouTube URL rejected through full stack
    Tool: Bash
    Preconditions: Docker stack running
    Steps:
      1. Run `curl -s -o /dev/null -w "%{http_code}" -X POST http://localhost/api/tasks/youtube -H "Content-Type: application/json" -d '{"url":"https://not-youtube.com/foo"}'`
    Expected Result: Returns 422 or 400 (not 500)
    Failure Indicators: Returns 200 (no validation) or 500 (unhandled error)
    Evidence: .sisyphus/evidence/task-13-invalid-url.txt

  Scenario: Unit tests pass inside Docker
    Tool: Bash
    Preconditions: Docker stack running
    Steps:
      1. Run `docker compose exec api pip install -e ".[dev]" && docker compose exec api pytest tests/ -v --tb=short 2>&1`
    Expected Result: All tests pass, 0 failures
    Failure Indicators: Test failures, missing deps, import errors
    Evidence: .sisyphus/evidence/task-13-docker-tests.txt
  ```

  **Commit**: YES (if fixes were needed)
  - Message: `fix: resolve integration issues found in smoke testing`
  - Files: Any files fixed during testing
  - Pre-commit: `docker compose up -d && curl -sf http://localhost/api/health`

---

## Final Verification Wave (MANDATORY — after ALL implementation tasks)

> 4 review agents run in PARALLEL. ALL must APPROVE. Rejection → fix → re-run.

- [ ] F1. **Plan Compliance Audit** — `oracle`
  Read the plan end-to-end. For each "Must Have": verify implementation exists (read file, curl endpoint, run command). For each "Must NOT Have": search codebase for forbidden patterns — reject with file:line if found. Check evidence files exist in `.sisyphus/evidence/`. Compare deliverables against plan.
  Output: `Must Have [N/N] | Must NOT Have [N/N] | Tasks [N/N] | VERDICT: APPROVE/REJECT`

- [ ] F2. **Code Quality Review** — `unspecified-high`
  Run `ruff check backend/` + `pytest tests/ -v --tb=short`. Review all changed files for: `as any`/`@ts-ignore`, empty catches, `console.log` in prod, commented-out code, unused imports. Check AI slop: excessive comments, over-abstraction, generic names. Run `cd frontend && npx tsc --noEmit` for frontend type check.
  Output: `Ruff [PASS/FAIL] | Tests [N pass/N fail] | TS [PASS/FAIL] | Files [N clean/N issues] | VERDICT`

- [ ] F3. **Real Manual QA** — `unspecified-high` (+ `playwright` skill for UI)
  Start from clean state (`docker compose down -v && docker compose up --build -d`). Execute EVERY QA scenario from EVERY task — follow exact steps, capture evidence. Test cross-task integration (upload → progress → download flow). Test edge cases: empty file, invalid URL, oversized file. Save to `.sisyphus/evidence/final-qa/`.
  Output: `Scenarios [N/N pass] | Integration [N/N] | Edge Cases [N tested] | VERDICT`

- [ ] F4. **Scope Fidelity Check** — `deep`
  For each task: read "What to do", read actual diff (`git log --oneline`, `git diff` per commit). Verify 1:1 — everything in spec was built (no missing), nothing beyond spec was built (no creep). Check "Must NOT do" compliance. Detect cross-task contamination: Task N touching Task M's files. Flag unaccounted changes.
  Output: `Tasks [N/N compliant] | Contamination [CLEAN/N issues] | Unaccounted [CLEAN/N files] | VERDICT`

---

## Commit Strategy

| # | Message | Key Files | Test Gate |
|---|---------|-----------|-----------|
| C1 | `init: project scaffolding and git setup` | `.gitignore`, `.env.example`, `AGENTS.md`, `README.md` stub | Files exist |
| C2 | `fix: resolve bugs in existing backend services` | `config.py`, `main.py`, `worker.py`, `youtube.py`, `audio.py`, `transcription.py`, `summarizer.py`, `.env.example` | `ruff check backend/` passes |
| C3 | `test(backend): add conftest and tests for audio service` | `tests/conftest.py`, `tests/test_audio.py` | `pytest tests/test_audio.py` passes |
| C4 | `test(backend): add tests for youtube, transcription, summarizer` | `tests/test_youtube.py`, `tests/test_transcription.py`, `tests/test_summarizer.py` | `pytest tests/ -v` passes |
| C5 | `feat(backend): add PPTX generation service with tests` | `app/services/pptx_gen.py`, `tests/test_pptx_gen.py` | `pytest tests/test_pptx_gen.py` passes |
| C6 | `feat(backend): add arq pipeline with Redis progress tracking` | `app/tasks/pipeline.py`, `tests/test_pipeline.py`, `app/worker.py` | `pytest tests/test_pipeline.py` passes |
| C7 | `feat(backend): add REST API routes with tests` | `app/api/routes.py`, `tests/test_routes.py`, `app/main.py` | `pytest tests/test_routes.py` passes |
| C8 | `feat(frontend): React app with upload, progress, and results` | `frontend/` (all files) | `cd frontend && npm ci && npm run build && npx tsc --noEmit` |
| C9 | `feat(docker): Dockerfiles, nginx config, docker-compose` | `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx/default.conf`, `docker-compose.yml` | `docker compose config` validates |
| C10 | `docs: complete README with architecture and setup` | `README.md` | README sections present |

---

## Success Criteria

### Verification Commands
```bash
# Backend unit tests
cd backend && pip install -e ".[dev]" && pytest tests/ -v --tb=short
# Expected: ALL tests pass, 0 failures

# Ruff lint
cd backend && ruff check .
# Expected: 0 errors

# Frontend build
cd frontend && npm ci && npm run build
# Expected: exit 0, dist/ created

# Frontend type check
cd frontend && npx tsc --noEmit
# Expected: exit 0

# Docker Compose validation
docker compose config --quiet
# Expected: exit 0

# Full stack smoke test
docker compose up --build -d && sleep 15
curl -sf http://localhost/api/health | python3 -c "import sys,json; d=json.load(sys.stdin); assert d['status']=='ok'"
curl -sf http://localhost/ | grep -q "VidSlide"
# Expected: both assertions pass

# End-to-end (requires VIDSLIDE_OPENAI_API_KEY)
# Upload a short video → poll status → download PPTX → verify 5+ slides
```

### Final Checklist
- [ ] All "Must Have" features implemented and working
- [ ] All "Must NOT Have" guardrails respected (no auth, no SSE, no custom themes, etc.)
- [ ] All unit tests pass (`pytest tests/ -v`)
- [ ] Ruff passes (`ruff check backend/`)
- [ ] Frontend builds (`npm run build`) and type-checks (`tsc --noEmit`)
- [ ] Docker Compose starts all services (`docker compose up --build`)
- [ ] Health endpoint responds
- [ ] Frontend loads in browser
- [ ] AGENTS.md exists with complete project context
- [ ] README.md exists with setup instructions
