# VidSlide

Transform videos into presentations and summaries. Upload a video file or paste a YouTube URL — get a PPTX presentation and executive summary.

## Features

- 🎥 **YouTube URL or file upload** — `.mp4`, `.webm`, `.mkv`, `.avi`, `.mov` (up to 500 MB)
- 📝 **Speech Transcription** — Google Gemini multimodal audio input with chunked processing
- 🤖 **AI Summarization** — Executive summary and structured slide content via Gemini
- 🎨 **5 PPTX presentation themes** — Corporate, Creative, Minimal, Dark, Academic
- 🖼️ **Auto slide images via Unsplash API** — Optional; disabled without API key
- 💎 **Glassmorphism UI design** — Translucent glass-card components on animated gradient background
- 🔄 **Session persistence** — Resume tasks after page refresh via cookie-backed sessions
- 📊 **Detailed progress tracking** — Sub-stage and detail fields for granular progress display
- 📝 **Executive summary + full transcript** — Both included in results

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Frontend   │────▶│  FastAPI     │────▶│  arq Worker  │
│  React/Vite  │◀────│  REST API   │     │  (async)     │
│   nginx      │     │             │     │              │
└─────────────┘     └──────┬──────┘     └──────┬───────┘
                           │                    │
                      ┌────▼────────────────────▼────┐
                      │          Redis               │
                      │  Queue + Progress + Results  │
                      └──────────────────────────────┘
```

### Processing Pipeline

```
Upload/URL → Download → Extract Audio → Transcribe → Summarize → Generate PPTX
                                (ffmpeg)    (Gemini)    (Gemini)   (python-pptx)
```

**Progress stages**: `PENDING` → `DOWNLOADING` → `EXTRACTING_AUDIO` → `TRANSCRIBING` → `SUMMARIZING` → `GENERATING_PPTX` → `COMPLETE`

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 19, TypeScript, Tailwind CSS v4, Vite 8 |
| Backend | FastAPI, Python 3.12+, Pydantic v2 |
| Task Queue | arq (async Redis queue) |
| Cache/Queue | Redis 7 |
| AI Services | Google Gemini (transcription + summarization) |
| Media | ffmpeg, yt-dlp, pydub |
| Presentation | python-pptx |
| Deployment | Docker Compose |

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Google Gemini API key

### Run with Docker Compose

```bash
# Clone the repository
git clone <repo-url>
cd vidslide

# Set your Gemini API key
export GEMINI_API_KEY=your-gemini-api-key-here

# (Optional) Set Unsplash API key for slide images
export VIDSLIDE_UNSPLASH_ACCESS_KEY=your-unsplash-access-key

# Start all services
docker compose up --build

# Open http://localhost in your browser
```

### Usage

1. Open the app and paste a YouTube URL or upload a video file.
2. Select a **presentation theme** (Corporate, Creative, Minimal, Dark, Academic) from the theme picker.
3. Submit — the app creates a session and begins processing.
4. Monitor real-time progress with sub-stage detail.
5. Download the generated PPTX when complete.
6. **Refresh the page** — the session cookie automatically resumes any active task.

### Local Development

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# Start Redis (required)
docker run -d --name vidslide-redis -p 6379:6379 redis:7-alpine

# Set environment variables
export VIDSLIDE_GEMINI_API_KEY=your-gemini-api-key-here
export VIDSLIDE_REDIS_URL=redis://localhost:6379/0

# Start API server
uvicorn app.main:app --reload --port 8000

# Start worker (in separate terminal)
arq app.worker.WorkerSettings
```

#### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start dev server (proxies /api to localhost:8000)
npm run dev

# Open http://localhost:5173
```

#### Run Tests

```bash
cd backend
source .venv/bin/activate
pytest                    # Run all tests
pytest --cov=app          # With coverage
pytest tests/test_audio.py  # Single test file
```

## Configuration

| Variable | Required | Default | Description |
|---|---|---|---|
| `VIDSLIDE_GEMINI_API_KEY` | Yes | — | Google Gemini API key |
| `VIDSLIDE_GEMINI_MODEL` | No | `gemini-2.5-flash` | Gemini model name |
| `VIDSLIDE_REDIS_URL` | No | `redis://localhost:6379/0` | Redis connection URL |
| `VIDSLIDE_UPLOAD_DIR` | No | `/tmp/vidslide/uploads` | Directory for uploaded/downloaded videos |
| `VIDSLIDE_OUTPUT_DIR` | No | `/tmp/vidslide/outputs` | Directory for generated PPTX files |
| `VIDSLIDE_MAX_VIDEO_DURATION_MINUTES` | No | `60` | Maximum video duration in minutes |
| `VIDSLIDE_MAX_UPLOAD_SIZE_MB` | No | `500` | Maximum upload file size in MB |
| `VIDSLIDE_UNSPLASH_ACCESS_KEY` | No | *(empty)* | Unsplash API key for slide images |
| `VIDSLIDE_SESSION_COOKIE_NAME` | No | `vidslide_session` | Cookie name for session tracking |
| `VIDSLIDE_SESSION_MAX_TASKS` | No | `5` | Max tasks tracked per session |

> **Unsplash API key is optional.** Without it, presentations are generated without slide images.

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/tasks/upload` | Upload video file (multipart); `?theme=<name>` param → `{ task_id }` |
| `POST` | `/api/tasks/youtube` | Submit YouTube URL with optional `theme` field → `{ task_id }` |
| `GET` | `/api/tasks/session` | List all tasks in current session (cookie-identified) |
| `GET` | `/api/tasks/{id}/status` | Poll task progress (`stage`, `sub_stage`, `detail`, `progress`) |
| `GET` | `/api/tasks/{id}/download` | Download generated PPTX file |

## Project Structure

```
vidslide/
├── docker-compose.yml
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py              # FastAPI app with lifespan
│   │   ├── config.py            # Pydantic settings (VIDSLIDE_ prefix)
│   │   ├── models.py            # Pydantic models + dataclasses
│   │   ├── worker.py            # arq worker settings
│   │   ├── api/
│   │   │   └── routes.py        # REST endpoints + session middleware
│   │   ├── services/
│   │   │   ├── youtube.py       # YouTube URL validation + download
│   │   │   ├── audio.py         # Audio extraction + chunking
│   │   │   ├── transcription.py # Gemini multimodal transcription
│   │   │   ├── summarizer.py    # Gemini summarization + slide gen
│   │   │   ├── pptx_gen.py      # PPTX file generation (theme-aware)
│   │   │   ├── themes.py        # ThemeConfig dataclass + 5 presets
│   │   │   └── unsplash.py      # Unsplash API client + fetch_slide_images
│   │   └── tasks/
│   │       └── pipeline.py      # Processing pipeline orchestration
│   └── tests/                   # 63 tests across 7 test files
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── vite.config.ts
│   ├── nginx/
│   │   └── default.conf         # nginx reverse proxy config
│   └── src/
│       ├── App.tsx              # Main app with state machine
│       ├── api/
│       │   └── client.ts        # Typed API client (fetch)
│       ├── hooks/
│       │   ├── useTaskStatus.ts # Polling hook (2s interval)
│       │   └── useSession.ts    # Session auto-resume hook
│       └── components/
│           ├── UploadForm.tsx    # File upload + YouTube URL input
│           ├── ThemeSelector.tsx # Presentation theme picker
│           ├── ProgressTracker.tsx # Real-time progress with sub-stages
│           └── ResultView.tsx   # Summary + download + transcript
└── AGENTS.md
```

## Limitations

- No user authentication
- No persistent database (Redis only, 24h TTL on results)
- YouTube URLs only (no Vimeo, Dailymotion, etc.)
- No SSE/WebSocket — frontend polls every 2 seconds
- HTTP only (no SSL/TLS)
- Maximum 60 minute videos
- Unsplash free tier: 50 image requests/hour per access key

## License

MIT
