# VidSlide

Transform videos into presentations and summaries. Upload a video file or paste a YouTube URL — get a PPTX presentation and executive summary.

## Features

- **Video Upload**: Upload `.mp4`, `.webm`, `.mkv`, `.avi`, `.mov` files (up to 500 MB)
- **YouTube URL**: Paste any YouTube link for automatic download and processing
- **Speech Transcription**: Google Gemini multimodal audio input with chunked processing for long videos
- **AI Summarization**: Gemini generates executive summaries and structured slide content
- **PPTX Generation**: Automatic presentation creation with title slide, content slides, and bullet points
- **Real-time Progress**: Live progress tracking through the processing pipeline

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

# Start all services
docker compose up --build

# Open http://localhost in your browser
```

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

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `VIDSLIDE_GEMINI_API_KEY` | *(required)* | Google Gemini API key for transcription and summarization |
| `VIDSLIDE_REDIS_URL` | `redis://redis:6379/0` | Redis connection URL |
| `VIDSLIDE_UPLOAD_DIR` | `/tmp/vidslide/uploads` | Directory for uploaded/downloaded videos |
| `VIDSLIDE_OUTPUT_DIR` | `/tmp/vidslide/outputs` | Directory for generated PPTX files |
| `VIDSLIDE_MAX_VIDEO_DURATION_MINUTES` | `60` | Maximum video duration in minutes |
| `VIDSLIDE_MAX_UPLOAD_SIZE_MB` | `500` | Maximum upload file size in MB |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/tasks/upload` | Upload video file (multipart) → `{ task_id }` |
| `POST` | `/api/tasks/youtube` | Submit YouTube URL → `{ task_id }` |
| `GET` | `/api/tasks/{id}/status` | Poll task progress and status |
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
│   │   │   └── routes.py        # REST endpoints
│   │   ├── services/
│   │   │   ├── youtube.py       # YouTube URL validation + download
│   │   │   ├── audio.py         # Audio extraction + chunking
│   │   │   ├── transcription.py # Gemini multimodal transcription
│   │   │   ├── summarizer.py    # Gemini summarization + slide gen
│   │   │   └── pptx_gen.py      # PPTX file generation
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
│       │   └── useTaskStatus.ts # Polling hook (2s interval)
│       └── components/
│           ├── UploadForm.tsx    # File upload + YouTube URL input
│           ├── ProgressTracker.tsx # Real-time progress display
│           └── ResultView.tsx   # Summary + download + transcript
└── AGENTS.md
```

## Limitations (MVP)

- No user authentication
- No persistent database (Redis only, 24h TTL on results)
- YouTube URLs only (no Vimeo, Dailymotion, etc.)
- Text-only slides (no images or charts)
- No SSE/WebSocket — frontend polls every 2 seconds
- HTTP only (no SSL/TLS)
- Maximum 60 minute videos

## License

MIT
