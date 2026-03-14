# VidSlide UX Overhaul — Frontend Redesign, PPTX Themes, Sessions & Progress

## TL;DR

> **Quick Summary**: Major UX overhaul across 4 areas — Glassmorphism frontend redesign, 5 selectable PPTX presentation themes with Unsplash images, cookie-based session persistence, and granular multi-stage progress tracking with sub-step percentages.
> 
> **Deliverables**:
> - Glassmorphism-styled frontend (gradient bg, translucent cards, backdrop blur)
> - Theme selector UI component with 5 PPTX style presets
> - PPTX theme engine with rich formatting (fonts, colors, backgrounds, images)
> - Unsplash API integration for automatic slide images
> - Cookie-based IP-bound session management (task persistence across refresh)
> - Granular progress tracking with sub-stages and percentages
> - Updated ProgressTracker with stage timeline visualization
> - All existing 68 tests passing + new tests for all features
> 
> **Estimated Effort**: Large
> **Parallel Execution**: YES — 4 waves
> **Critical Path**: Task 1 → Task 3 → Task 6 → Task 8 → Task 11 → Task 13 → F1-F4

---

## Context

### Original Request
User requested 4 UX improvements after the successful MVP launch:
1. "Сделать более красочный дизайн на фронтенде" — Glassmorphism chosen
2. "Добавить различные стили в презентацию" — 5 themes with Unsplash images
3. "Добавить базовую сессию без авторизации с привязкой к ip" — Cookie sessions
4. "Добавить этапы обработки" — Granular progress with sub-steps

### Interview Summary
**Key Discussions**:
- **Frontend style**: Glassmorphism (translucent cards, backdrop-blur, gradient background) — NOT flat material, NOT dark neon
- **Presentation themes**: All 5 confirmed — Corporate (blue/gray), Creative (bright/bold), Minimal (whitespace/black), Dark (dark bg/light text), Academic (classic/formal)
- **Slide images**: Unsplash API free tier (needs UNSPLASH_ACCESS_KEY)
- **Progress detail**: Extended stages + percentage within each (e.g., "Транскрипция: 3/5 чанков")
- **Sessions**: Cookie-based, IP-bound, no auth, no database — Redis-backed

**Research Findings**:
- **python-pptx**: Cannot create slide masters programmatically. Must build code-based theme system using RGBColor, run.font, paragraph formatting, shapes.add_picture(), background.fill.solid(). Images: JPEG/PNG/GIF/BMP supported.
- **Current pptx_gen.py**: Extremely basic — no fonts, no colors, no images, no notes. Uses Presentation(), slide_layouts[0]/[1], placeholder text only.
- **Pipeline**: 6 coarse progress points. update_progress writes {stage, progress, error} to Redis. Easy to extend with sub_stage/detail fields.
- **Frontend**: React 19 + Tailwind v4 + Vite 8. Clean component structure (App.tsx, UploadForm, ProgressTracker, ResultView). All styling via Tailwind utility classes.
- **API**: No session/cookie handling. 4 endpoints (upload, youtube, status, download).

### Metis Review (Self-Applied Gap Analysis)
**Identified Gaps** (addressed in plan):
- Unsplash API rate limits (50 req/hour free tier) → Add caching + fallback to no-image slides
- Cookie size limits (4KB) → Store only last 5 task_ids, not full history
- CORS cookie handling with nginx reverse proxy → Set SameSite=Lax, httponly=false for JS access
- Transcription chunking granularity → transcription service already chunks audio; expose chunk index via callback
- Unsplash API key optionality → Make Unsplash optional; generate presentations without images if key missing
- Font availability in PPTX → Use safe system fonts (Calibri, Arial, Georgia) that exist on all OS

---

## Work Objectives

### Core Objective
Transform VidSlide from a functional MVP with basic UI into a polished product with professional visual design, customizable presentation output, session persistence, and detailed processing feedback.

### Concrete Deliverables
- Glassmorphism-styled `App.tsx`, `UploadForm.tsx`, `ProgressTracker.tsx`, `ResultView.tsx`
- New `ThemeSelector.tsx` component with 5 theme cards
- New `backend/app/services/themes.py` — theme engine with 5 presets
- New `backend/app/services/unsplash.py` — Unsplash API client
- Refactored `backend/app/services/pptx_gen.py` — themed PPTX generation with images
- Extended `backend/app/models.py` — theme/style/progress fields
- Extended `backend/app/tasks/pipeline.py` — granular progress reporting
- Extended `backend/app/api/routes.py` — session cookie + theme parameter + task list endpoint
- Extended `frontend/src/api/client.ts` — theme param + session + task list
- Extended `frontend/src/hooks/useTaskStatus.ts` — sub-stage support
- New `frontend/src/hooks/useSession.ts` — cookie session management
- Updated config, tests, Docker, AGENTS.md

### Definition of Done
- [ ] All 5 PPTX themes produce visually distinct presentations with colored backgrounds, styled fonts, and (optionally) Unsplash images
- [ ] Frontend displays Glassmorphism design: gradient background, translucent cards with backdrop-blur
- [ ] Theme selector allows choosing any of 5 styles before processing
- [ ] Page refresh preserves visibility of active/recent tasks via cookie
- [ ] Progress tracker shows stage timeline with sub-step detail (e.g., "Transcription: chunk 3/5")
- [ ] All existing 68 tests pass + new tests for themes, Unsplash, sessions, progress
- [ ] Frontend builds with zero errors
- [ ] Docker Compose validates and runs

### Must Have
- 5 distinct PPTX themes with different color palettes, fonts, and slide backgrounds
- Theme selector in upload form
- Cookie-based session persistence (page refresh keeps task visible)
- Sub-step progress reporting in both backend and frontend
- Glassmorphism visual style on all frontend components
- Unsplash integration (optional — works without API key)

### Must NOT Have (Guardrails)
- ❌ No user authentication or login system
- ❌ No database (PostgreSQL, SQLite, etc.) — Redis only
- ❌ No SSE/WebSocket — polling only
- ❌ No PowerPoint template files (.pptx templates) — code-based themes only
- ❌ No component libraries (MUI, Chakra, etc.) — Tailwind only
- ❌ No state management library (Redux, Zustand) — React state + hooks only
- ❌ No axios — fetch API only
- ❌ No over-engineering — keep it simple, MVP-quality
- ❌ No custom fonts that require installation — safe system fonts only (Calibri, Arial, Georgia)
- ❌ No Unsplash dependency — app must work without Unsplash API key (images are optional enhancement)
- ❌ No breaking changes to existing API contract (add fields, don't remove)

---

## Verification Strategy

> **ZERO HUMAN INTERVENTION** — ALL verification is agent-executed. No exceptions.

### Test Decision
- **Infrastructure exists**: YES — pytest with 68 tests
- **Automated tests**: YES (TDD — tests first for backend, tests-after for frontend styling)
- **Framework**: pytest (backend), manual QA via Playwright (frontend)

### QA Policy
Every task MUST include agent-executed QA scenarios.
Evidence saved to `.sisyphus/evidence/task-{N}-{scenario-slug}.{ext}`.

- **Frontend/UI**: Use Playwright — Navigate, interact, assert DOM, screenshot
- **API/Backend**: Use Bash (curl) — Send requests, assert status + response fields
- **Library/Module**: Use Bash (pytest) — Run specific test files, verify pass/fail

---

## Execution Strategy

### Parallel Execution Waves

```
Wave 1 (Foundation — types, models, config, theme data):
├── Task 1: Extend backend models + config (types, theme enum, progress fields) [quick]
├── Task 2: PPTX theme engine — 5 theme definitions [unspecified-high]
├── Task 3: Unsplash API client service [quick]

Wave 2 (Core backend — PPTX gen, pipeline, sessions, API):
├── Task 4: Refactor pptx_gen.py with theme support + images [deep]
├── Task 5: Cookie-based session middleware + task list endpoint [unspecified-high]
├── Task 6: Granular progress tracking in pipeline [unspecified-high]

Wave 3 (Frontend — full redesign):
├── Task 7: Glassmorphism base layout + App.tsx redesign [visual-engineering]
├── Task 8: UploadForm redesign + ThemeSelector component [visual-engineering]
├── Task 9: ProgressTracker redesign — stage timeline + sub-steps [visual-engineering]
├── Task 10: ResultView redesign [visual-engineering]
├── Task 11: Frontend API client + hooks updates (theme, session, sub-stage) [quick]

Wave 4 (Integration + Verification):
├── Task 12: Backend tests for new features [unspecified-high]
├── Task 13: End-to-end integration testing + Docker validation [deep]
├── Task 14: AGENTS.md + README update [writing]

Wave FINAL (Independent review — 4 parallel):
├── F1: Plan compliance audit [oracle]
├── F2: Code quality review [unspecified-high]
├── F3: Real manual QA with Playwright [unspecified-high]
├── F4: Scope fidelity check [deep]

Critical Path: Task 1 → Task 4 → Task 6 → Task 11 → Task 13 → F1-F4
Parallel Speedup: ~65% faster than sequential
Max Concurrent: 5 (Wave 3)
```

### Dependency Matrix

| Task | Depends On | Blocks |
|------|-----------|--------|
| 1 | — | 2, 3, 4, 5, 6, 11 |
| 2 | 1 | 4 |
| 3 | 1 | 4 |
| 4 | 1, 2, 3 | 12, 13 |
| 5 | 1 | 11, 12 |
| 6 | 1 | 9, 11, 12 |
| 7 | — | 8, 9, 10 |
| 8 | 7, 11 | 13 |
| 9 | 7, 11 | 13 |
| 10 | 7, 11 | 13 |
| 11 | 1, 5, 6 | 8, 9, 10 |
| 12 | 4, 5, 6 | 13 |
| 13 | 8, 9, 10, 12 | F1-F4 |
| 14 | 4, 5, 6 | — |
| F1-F4 | 13 | — |

### Agent Dispatch Summary

- **Wave 1 (3 tasks)**: T1 → `quick`, T2 → `unspecified-high`, T3 → `quick`
- **Wave 2 (3 tasks)**: T4 → `deep`, T5 → `unspecified-high`, T6 → `unspecified-high`
- **Wave 3 (5 tasks)**: T7-T10 → `visual-engineering`, T11 → `quick`
- **Wave 4 (3 tasks)**: T12 → `unspecified-high`, T13 → `deep`, T14 → `writing`
- **FINAL (4 tasks)**: F1 → `oracle`, F2 → `unspecified-high`, F3 → `unspecified-high`, F4 → `deep`

---

## TODOs

- [ ] 1. Extend Backend Models, Config, and Types

  **What to do**:
  - Add `PresentationTheme` StrEnum to `backend/app/models.py` with values: `CORPORATE`, `CREATIVE`, `MINIMAL`, `DARK`, `ACADEMIC`
  - Add `theme: str = "corporate"` field to `UploadResponse` model (for echo-back) and accept `theme` parameter in `YouTubeRequest` model
  - Extend `Slide` dataclass: add `image_url: str | None = None`, `image_bytes: bytes | None = None`, `notes: str | None = None`
  - Extend `SlideContent` dataclass: add `theme: str = "corporate"`
  - Extend `TaskStatusResponse`: add `sub_stage: str | None = None`, `detail: str | None = None` fields
  - Add to `config.py`: `unsplash_access_key: str = ""`, `session_cookie_name: str = "vidslide_session"`, `session_max_tasks: int = 5`
  - Add new model `SessionData(BaseModel)`: `task_ids: list[str]`, `ip: str`
  - Write tests FIRST: test that PresentationTheme has exactly 5 values, test SlideContent can be constructed with theme, test TaskStatusResponse serializes sub_stage/detail

  **Must NOT do**:
  - Do NOT add database models or SQLAlchemy
  - Do NOT change existing field types (only add new fields with defaults)
  - Do NOT add any imports that don't already exist in the project (pydantic, dataclasses, enum are already used)

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Simple model extension — adding fields to existing dataclasses and Pydantic models
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `typescript-expert`: Backend Python task, not TypeScript

  **Parallelization**:
  - **Can Run In Parallel**: YES
  - **Parallel Group**: Wave 1 (alone — other Wave 1 tasks depend on this)
  - **Blocks**: Tasks 2, 3, 4, 5, 6, 11
  - **Blocked By**: None (can start immediately)

  **References**:

  **Pattern References**:
  - `backend/app/models.py:1-70` — All existing models. TaskStage StrEnum is the pattern for PresentationTheme. Slide/SlideContent dataclasses show how to add fields with defaults. TaskStatusResponse Pydantic model shows field patterns.
  - `backend/app/config.py:1-23` — Settings class. Add new settings following same pattern (type annotation + default value).

  **API/Type References**:
  - `backend/app/api/routes.py:42-78` — Shows how models are used in endpoints. UploadResponse and YouTubeRequest are used here.
  - `backend/app/tasks/pipeline.py:23-38` — update_progress function writes to Redis. The progress JSON shape ({stage, progress, error}) needs sub_stage and detail fields added.

  **Test References**:
  - `backend/tests/test_models.py` (if exists) or `backend/tests/conftest.py:1-50` — Test patterns for models.

  **Acceptance Criteria**:
  - [ ] `PresentationTheme` enum has exactly 5 values: CORPORATE, CREATIVE, MINIMAL, DARK, ACADEMIC
  - [ ] `Slide(title="test", image_url="http://example.com/img.jpg")` constructs without error
  - [ ] `SlideContent(title="test", theme="dark")` constructs without error
  - [ ] `TaskStatusResponse(task_id="x", status="y", sub_stage="chunk_3", detail="3/5")` serializes to JSON with sub_stage and detail
  - [ ] `settings.unsplash_access_key` defaults to empty string
  - [ ] `settings.session_cookie_name` defaults to `"vidslide_session"`
  - [ ] All 68 existing tests still pass: `cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest` → 68+ PASS

  **QA Scenarios**:

  ```
  Scenario: PresentationTheme enum has 5 values
    Tool: Bash (pytest)
    Preconditions: Backend venv active
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest tests/ -v -k "theme" --tb=short
      2. Verify test output shows PASSED for theme enum tests
    Expected Result: All theme-related tests pass
    Failure Indicators: ImportError, AttributeError, test FAILED
    Evidence: .sisyphus/evidence/task-1-theme-enum.txt

  Scenario: Existing tests still pass (regression)
    Tool: Bash (pytest)
    Preconditions: Backend venv active
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest --tb=short
      2. Verify 68+ tests pass, 0 failures
    Expected Result: 68+ passed, 0 failed
    Failure Indicators: Any FAILED or ERROR test
    Evidence: .sisyphus/evidence/task-1-regression.txt
  ```

  **Commit**: YES
  - Message: `feat(models): extend models with theme, session, and progress fields`
  - Files: `backend/app/models.py`, `backend/app/config.py`, `backend/tests/test_models.py`
  - Pre-commit: `.venv/bin/pytest --tb=short`

- [ ] 2. PPTX Theme Engine — 5 Theme Definitions

  **What to do**:
  - Create `backend/app/services/themes.py` with a `ThemeConfig` dataclass containing: `name`, `primary_color: RGBColor`, `secondary_color`, `accent_color`, `text_color`, `text_light_color`, `background_color`, `title_font: str`, `body_font: str`, `title_size_pt: int`, `body_size_pt: int`, `bullet_size_pt: int`
  - Define 5 theme presets as module-level constants:
    - **CORPORATE**: Blues/grays, Calibri, professional. Primary=#003366, Text=#333333, BG=#F5F5F5
    - **CREATIVE**: Bright oranges/teals, Arial Rounded (fallback Arial), bold. Primary=#FF6B35, Secondary=#00BFA6, BG=#FFF8F0
    - **MINIMAL**: Black/white, clean. Primary=#1A1A1A, Text=#333333, BG=#FFFFFF, title font Georgia
    - **DARK**: Dark backgrounds, light text. Primary=#1E1E2E, Text=#E0E0E0, Accent=#BB86FC, BG=#121212
    - **ACADEMIC**: Navy/burgundy, serif fonts. Primary=#1B2A4A, Secondary=#8B1A1A, Georgia, BG=#FFFFF0
  - Create `get_theme(name: str) -> ThemeConfig` function that returns theme by name (case-insensitive), defaulting to CORPORATE
  - Create `list_themes() -> list[str]` returning all theme names
  - Write tests FIRST: test get_theme returns correct colors for each theme, test default fallback, test list_themes returns 5 items

  **Must NOT do**:
  - Do NOT use .pptx template files — themes are pure Python data
  - Do NOT import python-pptx in themes.py — it's just data (colors as tuples, not RGBColor objects). Conversion happens in pptx_gen.py
  - Do NOT use fonts that might not be available (keep to Calibri, Arial, Georgia, Courier New)

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Requires careful color palette design and consistent theme definitions
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES (after Task 1)
  - **Parallel Group**: Wave 1 (with Task 3)
  - **Blocks**: Task 4
  - **Blocked By**: Task 1 (needs PresentationTheme enum)

  **References**:

  **Pattern References**:
  - `backend/app/models.py` — Dataclass patterns (use same `@dataclass` + `field()` style)
  - `backend/app/services/pptx_gen.py:1-56` — Current PPTX generation. Note: themes.py should NOT import python-pptx. Store colors as `tuple[int, int, int]` (RGB), convert to RGBColor in pptx_gen.py

  **External References**:
  - python-pptx RGBColor: `from pptx.dml.color import RGBColor` — takes (r, g, b) ints 0-255
  - python-pptx Pt: `from pptx.util import Pt` — font sizes in points

  **Acceptance Criteria**:
  - [ ] `get_theme("corporate")` returns ThemeConfig with primary_color=(0, 51, 102)
  - [ ] `get_theme("DARK")` returns ThemeConfig (case-insensitive)
  - [ ] `get_theme("nonexistent")` returns CORPORATE theme (fallback)
  - [ ] `list_themes()` returns exactly `["corporate", "creative", "minimal", "dark", "academic"]`
  - [ ] Each theme has distinct primary_color, background_color, title_font, and body_font
  - [ ] `pytest tests/test_themes.py` → all pass

  **QA Scenarios**:

  ```
  Scenario: All 5 themes load correctly
    Tool: Bash (pytest)
    Preconditions: themes.py created, tests written
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest tests/test_themes.py -v --tb=short
      2. Verify all theme tests pass
    Expected Result: 5+ tests pass, 0 failures
    Failure Indicators: ImportError for themes module, assertion failures on color values
    Evidence: .sisyphus/evidence/task-2-themes.txt

  Scenario: Invalid theme name falls back to corporate
    Tool: Bash (pytest)
    Preconditions: test covers get_theme("nonexistent")
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest tests/test_themes.py -v -k "fallback" --tb=short
      2. Verify fallback test passes
    Expected Result: Test passes, returns corporate theme
    Failure Indicators: KeyError, returns None
    Evidence: .sisyphus/evidence/task-2-fallback.txt
  ```

  **Commit**: YES (groups with Task 3)
  - Message: `feat(backend): add PPTX theme engine and Unsplash API client`
  - Files: `backend/app/services/themes.py`, `backend/tests/test_themes.py`
  - Pre-commit: `.venv/bin/pytest --tb=short`

- [ ] 3. Unsplash API Client Service

  **What to do**:
  - Create `backend/app/services/unsplash.py` with:
    - `UnsplashClient` class: takes `access_key: str` in constructor
    - `search_photo(query: str, orientation: str = "landscape") -> str | None` — returns URL of first matching photo or None
    - Uses `httpx` (already in deps via FastAPI) for HTTP requests to `https://api.unsplash.com/search/photos`
    - Add `utm_source=vidslide` parameter per Unsplash API guidelines
    - Simple in-memory cache (dict) to avoid re-fetching same queries — cache up to 100 entries
    - If `access_key` is empty/None, all methods return None immediately (graceful degradation)
    - Timeout: 5 seconds per request
  - Create helper function `fetch_slide_images(slides: list[Slide], access_key: str) -> list[Slide]` that:
    - For each slide, extracts 2-3 keywords from title using simple heuristic (nouns/keywords)
    - Calls `search_photo` with those keywords
    - Sets `slide.image_url` if photo found
    - Downloads the image bytes and sets `slide.image_bytes`
    - Returns updated slides list
  - Write tests FIRST: mock httpx responses, test search_photo returns URL, test graceful degradation when no key, test cache hit

  **Must NOT do**:
  - Do NOT make Unsplash a hard dependency — everything must work without it
  - Do NOT store images on disk permanently — only in-memory for PPTX generation
  - Do NOT use aiohttp — use httpx (sync, called via asyncio.to_thread in pipeline)
  - Do NOT exceed Unsplash rate limits — implement simple caching

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: Simple HTTP client with caching — straightforward implementation
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES (after Task 1, parallel with Task 2)
  - **Parallel Group**: Wave 1 (with Task 2)
  - **Blocks**: Task 4
  - **Blocked By**: Task 1 (needs Slide model with image fields)

  **References**:

  **Pattern References**:
  - `backend/app/services/transcription.py` — Service pattern with external API calls. Uses `google.genai` client. Follow similar error handling (try/except with logging).
  - `backend/app/services/summarizer.py` — Another service with external API. Shows retry pattern with tenacity (but Unsplash doesn't need retries — just return None on failure).
  - `backend/app/config.py:9` — `unsplash_access_key` setting (added in Task 1)

  **API/Type References**:
  - `backend/app/models.py` — Slide dataclass with image_url and image_bytes fields (added in Task 1)
  - Unsplash API: `GET https://api.unsplash.com/search/photos?query={query}&orientation=landscape&per_page=1` with header `Authorization: Client-ID {access_key}`

  **Test References**:
  - `backend/tests/test_transcription.py` — Shows how to mock external API calls. Use similar `unittest.mock.patch` approach for httpx.

  **Acceptance Criteria**:
  - [ ] `UnsplashClient("")` — all methods return None (no API key)
  - [ ] `search_photo("mountains")` with mocked response → returns photo URL string
  - [ ] Second call with same query → cache hit (no HTTP request)
  - [ ] Network error → returns None (no exception raised)
  - [ ] `fetch_slide_images` with mocked client → slides get image_url set
  - [ ] `pytest tests/test_unsplash.py` → all pass

  **QA Scenarios**:

  ```
  Scenario: Unsplash client returns None without API key
    Tool: Bash (pytest)
    Preconditions: unsplash.py created, tests written
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest tests/test_unsplash.py -v -k "no_key" --tb=short
      2. Verify graceful degradation test passes
    Expected Result: Test passes, search_photo returns None
    Failure Indicators: Exception raised, HTTP request attempted
    Evidence: .sisyphus/evidence/task-3-no-key.txt

  Scenario: Unsplash client fetches and caches photos
    Tool: Bash (pytest)
    Preconditions: tests with mocked httpx responses
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest tests/test_unsplash.py -v --tb=short
      2. Verify all unsplash tests pass
    Expected Result: 5+ tests pass, 0 failures
    Failure Indicators: Mock setup errors, cache miss assertions
    Evidence: .sisyphus/evidence/task-3-unsplash.txt
  ```

  **Commit**: YES (groups with Task 2)
  - Message: `feat(backend): add PPTX theme engine and Unsplash API client`
  - Files: `backend/app/services/unsplash.py`, `backend/tests/test_unsplash.py`
  - Pre-commit: `.venv/bin/pytest --tb=short`

- [ ] 4. Refactor pptx_gen.py with Theme Support + Unsplash Images

  **What to do**:
  - Rewrite `backend/app/services/pptx_gen.py` to accept `theme: str` parameter in `generate_pptx()`
  - Import and use `get_theme()` from `themes.py` to get ThemeConfig
  - Implement themed slide generation:
    - **Title slide**: Set slide background color via `slide.background.fill.solid()` + `fore_color.rgb`. Use theme's title_font, title_size_pt. Center-align title text.
    - **Content slides**: Background color. Title with theme styling. Body text with theme's body_font, body_size_pt, text_color. Bullet points with proper `paragraph.level`, `space_before`, `space_after`.
    - **Section divider slides**: Add between groups of 3-4 content slides. Accent color bar.
  - Add image support: If `slide.image_bytes` is not None, add image to slide via `slide.shapes.add_picture()` from BytesIO. Position image on right side of content slides (Inches(7), Inches(2), width=Inches(5)).
  - Add helper functions: `_apply_title_style(shape, theme)`, `_apply_body_style(text_frame, bullets, theme)`, `_set_slide_background(slide, color_tuple)`
  - Replace bare `slide.placeholders[1]` access with safe lookup: try index 1, fallback to `add_textbox()`
  - Keep existing function signature compatible: `generate_pptx(content: SlideContent, output_path: str) -> str` but add optional `theme: str = "corporate"`
  - Write tests: generate PPTX with each theme, verify slide count, verify no exceptions

  **Must NOT do**:
  - Do NOT use .pptx template files — create from scratch with Presentation()
  - Do NOT add external font files
  - Do NOT create more than 20 slides per presentation (cap at slide count from content)
  - Do NOT make the function async — keep sync, called via asyncio.to_thread

  **Recommended Agent Profile**:
  - **Category**: `deep`
    - Reason: Complex refactoring of core service — needs careful python-pptx API usage, backward compatibility, and multiple theme interactions
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Tasks 5, 6 in Wave 2)
  - **Parallel Group**: Wave 2
  - **Blocks**: Tasks 12, 13
  - **Blocked By**: Tasks 1, 2, 3

  **References**:

  **Pattern References**:
  - `backend/app/services/pptx_gen.py:1-56` — **ENTIRE CURRENT FILE**. This is the file being refactored. Current implementation: Presentation(), slide_layouts[0] for title, slide_layouts[1] for content, placeholders[1] for body, text_frame.paragraphs for bullets. No styling at all.
  - `backend/app/services/themes.py` (Task 2 output) — ThemeConfig dataclass with color tuples and font names. Use `get_theme(theme_name)` to load.
  - `backend/app/services/unsplash.py` (Task 3 output) — Not imported here directly. Images arrive already set on Slide.image_bytes by pipeline.

  **API/Type References**:
  - `backend/app/models.py` — Slide(title, bullet_points, image_url, image_bytes, notes), SlideContent(title, slides, theme)

  **External References**:
  - python-pptx: `from pptx import Presentation`, `from pptx.util import Inches, Pt`, `from pptx.dml.color import RGBColor`, `from pptx.enum.text import PP_ALIGN`, `from pptx.enum.shapes import MSO_SHAPE`
  - `slide.background.fill.solid()` then `fill.fore_color.rgb = RGBColor(r, g, b)` for slide backgrounds
  - `run.font.name = "Calibri"`, `run.font.size = Pt(32)`, `run.font.bold = True`, `run.font.color.rgb = RGBColor(r, g, b)` for text styling
  - `slide.shapes.add_picture(BytesIO(bytes), left, top, width)` for images from bytes
  - `paragraph.level = 0` for bullet indentation, `paragraph.space_before = Pt(6)` for spacing

  **Test References**:
  - `backend/tests/test_pptx_gen.py` — Existing PPTX generation tests. Extend with theme-specific tests.

  **Acceptance Criteria**:
  - [ ] `generate_pptx(content, path)` still works without theme arg (backward compatible, defaults to corporate)
  - [ ] `generate_pptx(content, path, theme="dark")` produces PPTX with dark background slides
  - [ ] Each of 5 themes produces visually distinct PPTX (different slide background colors)
  - [ ] Slides with `image_bytes` set have an image shape added
  - [ ] Slides without images still render correctly
  - [ ] Title slide has large styled title text
  - [ ] Content slides have properly formatted bullet points with font styling
  - [ ] No exceptions when generating with any theme
  - [ ] All existing pptx_gen tests still pass
  - [ ] `pytest tests/test_pptx_gen.py` → all pass

  **QA Scenarios**:

  ```
  Scenario: Generate PPTX with each theme
    Tool: Bash (pytest)
    Preconditions: pptx_gen.py refactored, themes.py available
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest tests/test_pptx_gen.py -v --tb=short
      2. Verify all PPTX generation tests pass including theme-specific ones
    Expected Result: All tests pass, including tests for each of 5 themes
    Failure Indicators: python-pptx API errors, placeholder access errors, image insertion errors
    Evidence: .sisyphus/evidence/task-4-pptx-themes.txt

  Scenario: Backward compatibility — no theme arg
    Tool: Bash (pytest)
    Preconditions: Existing test calls generate_pptx without theme parameter
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest tests/test_pptx_gen.py -v -k "test_generate" --tb=short
      2. Verify existing generate_pptx tests still pass
    Expected Result: Existing tests pass unchanged
    Failure Indicators: TypeError about missing argument
    Evidence: .sisyphus/evidence/task-4-backward-compat.txt
  ```

  **Commit**: YES
  - Message: `feat(pptx): refactor PPTX generation with themed styling and images`
  - Files: `backend/app/services/pptx_gen.py`, `backend/tests/test_pptx_gen.py`
  - Pre-commit: `.venv/bin/pytest --tb=short`

- [ ] 5. Cookie-Based Session Middleware + Task List Endpoint

  **What to do**:
  - Add session cookie middleware to `backend/app/main.py`:
    - On every request, read cookie `vidslide_session` (name from config)
    - Cookie value = JSON-encoded list of task_ids (max 5)
    - If cookie missing, create empty session
    - Store session data in Redis: `vidslide:session:{session_id}` with JSON `{task_ids: [...], ip: "x.x.x.x"}`
    - Session ID = UUID generated on first visit, stored in cookie
    - Set cookie with `SameSite=Lax`, `Path=/`, `Max-Age=86400` (24h), `httponly=False` (JS needs to read it for CORS/debugging)
  - Modify `POST /tasks/upload` and `POST /tasks/youtube` in `routes.py`:
    - After creating task_id, append it to session's task_ids list in Redis
    - Cap at session_max_tasks (5) — remove oldest when exceeded
    - Set updated cookie in response
  - Add new endpoint `GET /tasks/session` in `routes.py`:
    - Read session cookie, look up all task_ids
    - For each task_id, fetch status from Redis
    - Return list of `TaskStatusResponse` objects
  - Write tests FIRST: test session creation, test task_id appending, test max 5 cap, test session endpoint returns task list

  **Must NOT do**:
  - Do NOT use JWT or any auth token — plain cookie with session ID
  - Do NOT store session in database — Redis only
  - Do NOT use a session library (starlette-session, etc.) — implement directly with FastAPI Response cookies
  - Do NOT validate IP strictly — store IP for reference but don't block on mismatch (user might be behind proxy)

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Middleware + endpoint + cookie handling requires careful HTTP/cookie knowledge
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Tasks 4, 6 in Wave 2)
  - **Parallel Group**: Wave 2
  - **Blocks**: Tasks 11, 12
  - **Blocked By**: Task 1 (needs SessionData model, config fields)

  **References**:

  **Pattern References**:
  - `backend/app/main.py:1-40` — FastAPI app setup with lifespan, CORS middleware. Add session middleware here.
  - `backend/app/api/routes.py:42-78` — Existing endpoints. Shows how to access `request.app.state.redis_pool`, how to create task_id, and response models.
  - `backend/app/tasks/pipeline.py:23-38` — Shows Redis key patterns: `vidslide:task:{task_id}` for progress, `vidslide:result:{task_id}` for results. Session keys follow: `vidslide:session:{session_id}`.

  **API/Type References**:
  - `backend/app/models.py` — SessionData model (added in Task 1), TaskStatusResponse (with new fields)
  - FastAPI Response: `response.set_cookie(key, value, max_age, samesite, httponly, path)`
  - FastAPI Request: `request.cookies.get("vidslide_session")`

  **External References**:
  - FastAPI cookies: `from fastapi import Response` — `response.set_cookie(key="vidslide_session", value=session_id, max_age=86400, samesite="lax", httponly=False, path="/")`

  **Test References**:
  - `backend/tests/test_routes.py` — Existing route tests using httpx AsyncClient. Add session tests with cookie jar.

  **Acceptance Criteria**:
  - [ ] First request creates session cookie with UUID
  - [ ] POST /tasks/upload sets cookie and stores task_id in Redis session
  - [ ] GET /tasks/session returns list of recent task statuses
  - [ ] Session capped at 5 task_ids (oldest removed when 6th added)
  - [ ] Cookie persists across requests (same session ID)
  - [ ] All existing route tests still pass
  - [ ] `pytest tests/test_routes.py tests/test_session.py` → all pass

  **QA Scenarios**:

  ```
  Scenario: Session creation and task tracking
    Tool: Bash (curl)
    Preconditions: Backend running
    Steps:
      1. POST /api/tasks/youtube with valid URL — capture Set-Cookie header
      2. GET /api/tasks/session with cookie from step 1
      3. Verify response contains the task_id from step 1
    Expected Result: Session cookie set, task list contains 1 task
    Failure Indicators: No Set-Cookie header, empty task list, 404 on /tasks/session
    Evidence: .sisyphus/evidence/task-5-session.txt

  Scenario: Session task cap at 5
    Tool: Bash (pytest)
    Preconditions: Test submits 6 tasks with same session
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest tests/test_session.py -v -k "cap" --tb=short
      2. Verify oldest task_id removed when 6th is added
    Expected Result: Session contains exactly 5 most recent task_ids
    Failure Indicators: Session grows unbounded, wrong task_ids retained
    Evidence: .sisyphus/evidence/task-5-session-cap.txt
  ```

  **Commit**: YES
  - Message: `feat(api): add cookie-based session management`
  - Files: `backend/app/main.py`, `backend/app/api/routes.py`, `backend/tests/test_session.py`
  - Pre-commit: `.venv/bin/pytest --tb=short`

- [ ] 6. Granular Progress Tracking in Pipeline

  **What to do**:
  - Extend `update_progress()` in `pipeline.py` to accept optional `sub_stage: str = None` and `detail: str = None` params
  - Update Redis progress JSON to include `sub_stage` and `detail` fields
  - Add granular progress calls throughout the pipeline:
    - **DOWNLOADING**: sub_stage="connecting" (10%), sub_stage="downloading" (15%) — if YouTube
    - **EXTRACTING_AUDIO**: sub_stage="extracting" (20%), sub_stage="converting" (25%)
    - **TRANSCRIBING**: This is the key one — transcription already processes audio in chunks via `whisper_chunk_size_mb`. Modify `transcribe_audio` to accept a progress callback. Report sub_stage=f"chunk_{i+1}/{total_chunks}" with progress interpolated between 30-60%
    - **SUMMARIZING**: sub_stage="generating_summary" (65%), sub_stage="generating_slides" (75%)
    - **GENERATING_PPTX**: sub_stage="creating_slides" (80%), sub_stage="adding_images" (85%), sub_stage="finalizing" (90%)
  - Modify `transcribe_audio()` in `transcription.py` to accept optional `progress_callback: Callable[[int, int], None] | None = None` — called with (current_chunk, total_chunks)
  - Modify pipeline to pass progress callback to transcription service
  - Add `theme` parameter to `process_video()` function signature and pass it through to `generate_pptx()`
  - Call `fetch_slide_images()` from unsplash service before PPTX generation (if unsplash key configured)
  - Update arq job enqueue calls in routes.py to pass theme parameter
  - Write tests: verify sub_stage appears in Redis progress, verify callback is called during transcription

  **Must NOT do**:
  - Do NOT change the existing stage names (DOWNLOADING, EXTRACTING_AUDIO, etc.) — only add sub_stage
  - Do NOT break backward compatibility of update_progress — sub_stage/detail default to None
  - Do NOT add WebSocket or SSE — keep polling
  - Do NOT change poll interval (stay at 2s)

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Touches pipeline + transcription service + routes — needs careful coordination
  - **Skills**: []

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Tasks 4, 5 in Wave 2)
  - **Parallel Group**: Wave 2
  - **Blocks**: Tasks 9, 11, 12
  - **Blocked By**: Task 1 (needs extended TaskStatusResponse, config)

  **References**:

  **Pattern References**:
  - `backend/app/tasks/pipeline.py:1-103` — **ENTIRE CURRENT FILE**. This is the file being modified. Shows current progress flow: update_progress called at 6 points with stage + progress int. Pipeline calls services sequentially.
  - `backend/app/services/transcription.py` — Current transcription service. Uses Gemini multimodal API with audio chunks. Need to find where chunks are iterated and add callback.
  - `backend/app/services/summarizer.py` — Summarizer service. Two calls: generate_summary() and generate_slide_content(). Add progress between them.

  **API/Type References**:
  - `backend/app/models.py` — TaskStage enum (unchanged), TaskStatusResponse with sub_stage/detail (Task 1)
  - `backend/app/api/routes.py:82-112` — Status endpoint reads progress from Redis. Must now include sub_stage and detail in response.

  **Test References**:
  - `backend/tests/test_pipeline.py` — Existing pipeline tests with mocked services. Extend to verify sub_stage in Redis data.
  - `backend/tests/test_transcription.py` — Transcription tests. Add test for progress callback.

  **Acceptance Criteria**:
  - [ ] `update_progress(redis, id, "TRANSCRIBING", 45, sub_stage="chunk_2/5", detail="Processing audio chunk 2 of 5")` writes correct JSON to Redis
  - [ ] GET /tasks/{id}/status returns sub_stage and detail fields
  - [ ] Transcription service calls progress_callback with (current_chunk, total_chunks)
  - [ ] Pipeline passes theme to generate_pptx
  - [ ] Pipeline calls fetch_slide_images when unsplash key is configured
  - [ ] All existing pipeline tests still pass
  - [ ] `pytest tests/test_pipeline.py` → all pass

  **QA Scenarios**:

  ```
  Scenario: Sub-stage progress in Redis
    Tool: Bash (pytest)
    Preconditions: Pipeline tests with mocked Redis
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest tests/test_pipeline.py -v -k "sub_stage" --tb=short
      2. Verify sub_stage data written to Redis
    Expected Result: Redis progress JSON contains sub_stage and detail fields
    Failure Indicators: Missing sub_stage in JSON, TypeError in update_progress
    Evidence: .sisyphus/evidence/task-6-substage.txt

  Scenario: Transcription progress callback
    Tool: Bash (pytest)
    Preconditions: Transcription test mocks Gemini and verifies callback
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest tests/test_transcription.py -v -k "callback" --tb=short
      2. Verify callback was called with correct chunk/total values
    Expected Result: Callback invoked with (1, N), (2, N), ..., (N, N)
    Failure Indicators: Callback never called, wrong arguments
    Evidence: .sisyphus/evidence/task-6-callback.txt
  ```

  **Commit**: YES
  - Message: `feat(pipeline): add granular progress tracking with sub-stages`
  - Files: `backend/app/tasks/pipeline.py`, `backend/app/services/transcription.py`, `backend/app/api/routes.py`
  - Pre-commit: `.venv/bin/pytest --tb=short`

- [ ] 7. Glassmorphism Base Layout + App.tsx Redesign

  **What to do**:
  - Redesign `frontend/src/App.tsx` layout with Glassmorphism:
    - Replace `min-h-screen bg-gray-50` with `min-h-screen bg-gradient-to-br from-purple-900 via-blue-900 to-indigo-900`
    - Add animated decorative blobs behind content for depth: 2-3 `absolute` divs with `rounded-full bg-purple-500/20 blur-3xl` positioned at different corners, with subtle CSS animation (float/pulse)
    - Change title `text-gray-900` → `text-white` and subtitle `text-gray-500` → `text-white/60`
    - Keep `max-w-4xl mx-auto px-4 py-12` container structure
  - Add Glassmorphism CSS utility classes to `frontend/src/index.css`:
    - `.glass-card { @apply backdrop-blur-xl bg-white/10 border border-white/20 rounded-2xl shadow-xl; }`
    - `.glass-card-light { @apply backdrop-blur-md bg-white/5 border border-white/10 rounded-xl; }`
    - Keep `@import "tailwindcss"` at top
  - Add `@keyframes float` animation to index.css for the decorative blobs (gentle up/down movement, 6s cycle)
  - Do NOT touch child components (UploadForm, ProgressTracker, ResultView) — those are Tasks 8-10

  **Must NOT do**:
  - Do NOT install any CSS library or component library — Tailwind utilities only
  - Do NOT add React Router
  - Do NOT change the AppState type or state machine logic (`idle | processing | complete`)
  - Do NOT modify child component props or interfaces
  - Do NOT use inline `<style>` tags — put custom CSS in index.css

  **Recommended Agent Profile**:
  - **Category**: `visual-engineering`
    - Reason: Frontend visual redesign — gradient backgrounds, glassmorphism effects, CSS animations
  - **Skills**: [`frontend-design`]
    - `frontend-design`: Polished UI design with Tailwind, creative styling that avoids generic AI aesthetics
  - **Skills Evaluated but Omitted**:
    - `vercel-react-best-practices`: No performance optimization needed — purely visual changes
    - `typescript-expert`: No complex TypeScript — just JSX + Tailwind classes

  **Parallelization**:
  - **Can Run In Parallel**: YES (Wave 3 start — no backend dependency)
  - **Parallel Group**: Wave 3 (starts alongside Task 11 if backend Wave 2 complete)
  - **Blocks**: Tasks 8, 9, 10
  - **Blocked By**: None (can start as soon as Wave 3 begins; technically independent of backend tasks, but wave discipline groups it)

  **References**:

  **Pattern References**:
  - `frontend/src/App.tsx:1-56` — **ENTIRE FILE being redesigned**. Current layout: `min-h-screen bg-gray-50` outer div, `max-w-4xl mx-auto px-4 py-12` container, `h1.text-4xl.font-bold.text-gray-900` title, `p.text-lg.text-gray-500` subtitle. State machine: `idle→processing→complete` renders UploadForm/ProgressTracker/ResultView conditionally.
  - `frontend/src/index.css:1` — Currently only `@import "tailwindcss"`. Add `.glass-card` class and `@keyframes float` here.

  **API/Type References**:
  - `frontend/src/App.tsx:7` — `type AppState = 'idle' | 'processing' | 'complete'` — Do NOT change this.
  - `frontend/src/App.tsx:9-12` — State variables: `appState`, `taskId`, `completedStatus` — Do NOT change.

  **External References**:
  - Tailwind v4 `@import "tailwindcss"` — supports `@apply` inside CSS files, uses `@utility` for custom utilities
  - Glassmorphism pattern: `backdrop-blur-xl bg-white/10 border border-white/20` — the canonical Tailwind glassmorphism recipe

  **WHY Each Reference Matters**:
  - `App.tsx` is the container being styled — executor needs to know exact current classes to replace
  - `index.css` is where custom CSS goes — executor needs to know it's nearly empty (just the import)
  - State machine logic must be preserved unchanged — executor must only change visual classes

  **Acceptance Criteria**:
  - [ ] `App.tsx` has gradient background (`bg-gradient-to-br from-purple-900 via-blue-900 to-indigo-900`)
  - [ ] `index.css` has `.glass-card` utility class with `backdrop-blur-xl bg-white/10 border border-white/20 rounded-2xl shadow-xl`
  - [ ] Title text is white (`text-white`)
  - [ ] Decorative animated blobs present in markup
  - [ ] `@keyframes float` animation defined in index.css
  - [ ] State machine logic unchanged (idle/processing/complete still works)
  - [ ] `npm run build` succeeds with zero errors
  - [ ] TypeScript type-check: `npx tsc --noEmit` passes

  **QA Scenarios**:

  ```
  Scenario: Glassmorphism gradient background renders
    Tool: Playwright (playwright skill)
    Preconditions: Frontend dev server running at localhost:5173
    Steps:
      1. Navigate to http://localhost:5173
      2. Wait for page load (selector: h1 with text "VidSlide")
      3. Capture computed background-image CSS of the outermost div
      4. Assert background includes gradient (linear-gradient)
      5. Assert h1 text color is white (rgb(255, 255, 255))
      6. Screenshot full page
    Expected Result: Page has purple-to-indigo gradient background, white title text, decorative blur elements visible
    Failure Indicators: Gray background (bg-gray-50 still present), dark text on dark background, no gradient
    Evidence: .sisyphus/evidence/task-7-glassmorphism.png

  Scenario: Frontend build succeeds
    Tool: Bash
    Preconditions: Node modules installed
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/frontend && npm run build 2>&1
      2. Assert exit code 0
      3. Assert output contains "built in" or similar success message
    Expected Result: Build succeeds, dist/ directory created
    Failure Indicators: TypeScript errors, Tailwind class errors, module resolution failures
    Evidence: .sisyphus/evidence/task-7-build.txt
  ```

  **Commit**: YES (groups with Tasks 8, 9, 10, 11)
  - Message: `feat(frontend): glassmorphism redesign with theme selector and progress timeline`
  - Files: `frontend/src/App.tsx`, `frontend/src/index.css`
  - Pre-commit: `npm run build`

- [ ] 8. UploadForm Redesign + ThemeSelector Component

  **What to do**:
  - Redesign `frontend/src/components/UploadForm.tsx` with Glassmorphism:
    - Replace `bg-white rounded-2xl shadow-sm border border-gray-200 p-8` card → use `glass-card p-8` class (from index.css Task 7)
    - Mode tabs: replace `bg-gray-100 p-1` → `bg-white/5 p-1`, active tab `bg-white text-gray-900` → `bg-white/20 text-white`, inactive `text-gray-500` → `text-white/50`
    - Labels: `text-gray-700` → `text-white/80`
    - Input fields: `border-gray-300 text-gray-900 placeholder-gray-400` → `bg-white/5 border-white/20 text-white placeholder-white/40 focus:border-purple-400 focus:ring-purple-400/20`
    - File input: `file:bg-indigo-50 file:text-indigo-700` → `file:bg-white/20 file:text-white`
    - Helper text: `text-gray-400` → `text-white/40`
    - Submit button: `bg-indigo-600 hover:bg-indigo-700` → `bg-gradient-to-r from-purple-500 to-indigo-500 hover:from-purple-600 hover:to-indigo-600`
    - Error text: keep `text-red-600` but lighten to `text-red-400`
  - Create new `frontend/src/components/ThemeSelector.tsx`:
    - Accepts `selectedTheme: string` and `onThemeChange: (theme: string) => void` props
    - Renders 5 clickable theme cards in a horizontal scroll / flex-wrap row
    - Each card shows: theme name (Corporate, Creative, Minimal, Dark, Academic) + a color swatch strip (3 small circles showing primary/secondary/accent colors from the theme palette)
    - Selected card has `ring-2 ring-purple-400 bg-white/20`, others `bg-white/5 hover:bg-white/10`
    - Card size: compact (`px-3 py-2 rounded-lg`)
    - Theme color data hardcoded in component as a simple array of `{ id, name, colors: [primary, secondary, accent] }` — matching backend theme definitions
  - Integrate ThemeSelector into UploadForm:
    - Add `selectedTheme` state (default "corporate")
    - Render `<ThemeSelector>` between mode tabs and file/url input
    - Pass `selectedTheme` to `onTaskCreated` callback — update prop type to `(taskId: string, theme?: string) => void` OR add theme to API calls directly (see Task 11 for API changes)
    - For now, store selectedTheme in local state; the API client update in Task 11 will wire it to the backend

  **Must NOT do**:
  - Do NOT install any UI library (no MUI, no Chakra, no Radix)
  - Do NOT change the file validation logic (500MB limit, accepted extensions)
  - Do NOT change the form submission logic (just add theme parameter)
  - Do NOT make ThemeSelector a heavy component — keep it simple, no animations beyond hover

  **Recommended Agent Profile**:
  - **Category**: `visual-engineering`
    - Reason: Frontend component redesign with Glassmorphism styling + new UI component
  - **Skills**: [`frontend-design`]
    - `frontend-design`: Creative UI component design, polished Tailwind styling
  - **Skills Evaluated but Omitted**:
    - `typescript-expert`: Minimal TS complexity — just props interface and state

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Tasks 9, 10 — all depend on Task 7 + 11)
  - **Parallel Group**: Wave 3 (after Tasks 7 and 11)
  - **Blocks**: Task 13
  - **Blocked By**: Task 7 (needs glass-card class), Task 11 (needs API client theme param)

  **References**:

  **Pattern References**:
  - `frontend/src/components/UploadForm.tsx:1-181` — **ENTIRE FILE being redesigned**. Key elements: mode tabs (line 84-107), file input (line 111-134), URL input (line 136-154), error display (line 157-159), submit button (line 161-177). Card wrapper: `bg-white rounded-2xl shadow-sm border border-gray-200 p-8 max-w-lg mx-auto`.
  - `frontend/src/index.css` — `.glass-card` class from Task 7. Use this on the card wrapper.
  - `frontend/src/components/ProgressTracker.tsx:5-14` — `STAGE_LABELS` pattern — similar static data mapping approach for theme color swatches.

  **API/Type References**:
  - `frontend/src/api/client.ts:37-54` — `uploadFile(file: File)` — will need `theme` param added in Task 11
  - `frontend/src/api/client.ts:62-78` — `submitYoutubeUrl(url: string)` — will need `theme` param added in Task 11
  - `frontend/src/App.tsx:14-17` — `handleTaskCreated(newTaskId: string)` — currently takes only taskId

  **External References**:
  - Theme color palettes (must match backend `themes.py` from Task 2):
    - Corporate: #003366, #666666, #0066CC
    - Creative: #FF6B35, #00BFA6, #FFD700
    - Minimal: #1A1A1A, #666666, #333333
    - Dark: #1E1E2E, #BB86FC, #03DAC6
    - Academic: #1B2A4A, #8B1A1A, #DAA520

  **WHY Each Reference Matters**:
  - `UploadForm.tsx` full source needed — executor must restyle every element, not just the wrapper
  - Theme colors must match backend exactly — executor needs the hex values
  - `App.tsx` callback shows the integration point for theme data flow

  **Acceptance Criteria**:
  - [ ] UploadForm card uses `glass-card` class (translucent, blurred background)
  - [ ] Mode tabs have translucent styling (white/5 bg, white text)
  - [ ] Input fields have dark-background-compatible styling (white/5 bg, white text)
  - [ ] Submit button has gradient (`from-purple-500 to-indigo-500`)
  - [ ] ThemeSelector renders 5 clickable cards
  - [ ] ThemeSelector shows color swatches for each theme
  - [ ] Selected theme has visible selection indicator (ring)
  - [ ] Default theme is "corporate"
  - [ ] `npm run build` succeeds
  - [ ] `npx tsc --noEmit` passes

  **QA Scenarios**:

  ```
  Scenario: ThemeSelector shows 5 themes and responds to clicks
    Tool: Playwright (playwright skill)
    Preconditions: Frontend dev server at localhost:5173, Tasks 7 and 11 complete
    Steps:
      1. Navigate to http://localhost:5173
      2. Wait for UploadForm visible (selector: button with text "Upload & Process")
      3. Count theme cards (selector: [data-testid="theme-card"] or div with theme name text)
      4. Assert 5 theme cards present
      5. Click on "Dark" theme card
      6. Assert "Dark" card has selection ring (ring-2 class or visual indicator)
      7. Screenshot the upload form area
    Expected Result: 5 theme cards visible, clicking "Dark" highlights it, form has glassmorphism styling
    Failure Indicators: Missing theme cards, no click response, broken layout
    Evidence: .sisyphus/evidence/task-8-theme-selector.png

  Scenario: UploadForm glassmorphism styling applied
    Tool: Playwright (playwright skill)
    Preconditions: Frontend dev server at localhost:5173
    Steps:
      1. Navigate to http://localhost:5173
      2. Capture computed backdrop-filter of upload form card
      3. Assert backdrop-filter includes "blur"
      4. Assert form card has translucent background (rgba with alpha < 1)
      5. Screenshot full form
    Expected Result: Form card is translucent with blur effect over gradient background
    Failure Indicators: Opaque white card (old styling), no blur effect
    Evidence: .sisyphus/evidence/task-8-form-glass.png
  ```

  **Commit**: YES (groups with Tasks 7, 9, 10, 11)
  - Message: `feat(frontend): glassmorphism redesign with theme selector and progress timeline`
  - Files: `frontend/src/components/UploadForm.tsx`, `frontend/src/components/ThemeSelector.tsx`
  - Pre-commit: `npm run build`

- [ ] 9. ProgressTracker Redesign — Stage Timeline + Sub-Steps

  **What to do**:
  - Completely redesign `frontend/src/components/ProgressTracker.tsx`:
    - Replace single progress bar with a **vertical stage timeline**
    - Define ordered stages as an array: `["PENDING", "DOWNLOADING", "EXTRACTING_AUDIO", "TRANSCRIBING", "SUMMARIZING", "GENERATING_PPTX", "COMPLETE"]`
    - Each stage renders as a timeline row with:
      - **Left**: Status icon circle — completed (green check ✓), active (pulsing purple dot), future (gray outline circle)
      - **Center**: Vertical connector line between stages (solid green for completed, dashed gray for future)
      - **Right**: Stage label + sub-stage detail text
    - For the **active stage**: show sub_stage text below the label (e.g., "Транскрипция: чанк 3 из 5") from `status.sub_stage` and `status.detail`
    - Show a thin overall progress bar at the bottom (same glassmorphism style) as a secondary indicator
    - Replace card wrapper: `bg-white rounded-2xl shadow-sm border border-gray-200 p-8` → `glass-card p-8`
    - Stage labels remain in `STAGE_LABELS` map but expand to include Russian detail text when sub_stage is present
    - The active stage row should have a subtle glow effect (`shadow-purple-500/20`)
  - Use `status.sub_stage` and `status.detail` from the extended `TaskStatusResponse` (added in Task 11 API client)
  - Error display: keep the error panel but style it with `bg-red-500/10 border-red-500/30` (glassmorphic error)
  - Polling spinner: restyle to match theme (white spinner on dark glass)

  **Must NOT do**:
  - Do NOT change the polling logic or `useTaskStatus` hook usage
  - Do NOT add SSE or WebSocket — keep polling every 2s
  - Do NOT install timeline or animation libraries — pure CSS + Tailwind
  - Do NOT change the `onComplete` callback behavior
  - Do NOT show DOWNLOADING stage if the task is a file upload (it skips that stage)

  **Recommended Agent Profile**:
  - **Category**: `visual-engineering`
    - Reason: Complex UI component redesign — timeline visualization, stage states, animations
  - **Skills**: [`frontend-design`]
    - `frontend-design`: Creative timeline component design with glassmorphism
  - **Skills Evaluated but Omitted**:
    - `typescript-expert`: TS complexity is minimal — just reading status fields

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Tasks 8, 10 after Tasks 7, 11 complete)
  - **Parallel Group**: Wave 3
  - **Blocks**: Task 13
  - **Blocked By**: Task 7 (needs glass-card class), Task 11 (needs sub_stage/detail in TaskStatusResponse), Task 6 (backend must emit sub_stage data)

  **References**:

  **Pattern References**:
  - `frontend/src/components/ProgressTracker.tsx:1-94` — **ENTIRE FILE being redesigned**. Key elements: `STAGE_LABELS` map (lines 5-14), `getStageLabel()` (16-18), `getBarColor()` (20-24), single progress bar (lines 59-64), error panel (67-73), spinner (83-91). Card: `bg-white rounded-2xl shadow-sm border border-gray-200 p-8 max-w-lg mx-auto`.
  - `frontend/src/hooks/useTaskStatus.ts:4-8` — `UseTaskStatusReturn` interface: `{ status: TaskStatusResponse | null, error: string | null, isPolling: boolean }`. The hook is used as-is, not modified.

  **API/Type References**:
  - `frontend/src/api/client.ts:18-25` — `TaskStatusResponse` — will have `sub_stage: string | null` and `detail: string | null` added in Task 11. Access via `status.sub_stage` and `status.detail`.
  - Backend stages (must match): PENDING, DOWNLOADING, EXTRACTING_AUDIO, TRANSCRIBING, SUMMARIZING, GENERATING_PPTX, COMPLETE, FAILED

  **External References**:
  - CSS timeline pattern: Use `flex` column with `relative` positioning. Left icons connected by `absolute` vertical lines. Active row gets `ring-2 ring-purple-400/50`.

  **WHY Each Reference Matters**:
  - Full ProgressTracker source needed — executor must understand every element being replaced
  - TaskStatusResponse shape needed — executor must use the new sub_stage/detail fields correctly
  - Stage list must match backend exactly — wrong stage names break the timeline

  **Acceptance Criteria**:
  - [ ] Timeline shows all 7 stages as vertical steps (or 6 if DOWNLOADING skipped for file uploads)
  - [ ] Completed stages show green check icon
  - [ ] Active stage shows pulsing purple dot + sub_stage detail text
  - [ ] Future stages show gray outline circle
  - [ ] Vertical connector lines link stages
  - [ ] Error state shows red-tinted glass error panel
  - [ ] Thin overall progress bar present at bottom
  - [ ] Card uses `glass-card` class
  - [ ] `npm run build` succeeds
  - [ ] `npx tsc --noEmit` passes

  **QA Scenarios**:

  ```
  Scenario: Stage timeline renders with correct visual states
    Tool: Playwright (playwright skill)
    Preconditions: Frontend running, backend running, task in TRANSCRIBING stage with sub_stage data
    Steps:
      1. Navigate to http://localhost:5173
      2. Submit a YouTube URL to start processing
      3. Wait for ProgressTracker to appear (selector: element containing stage label text)
      4. Wait until status shows TRANSCRIBING (poll or wait up to 30s)
      5. Assert timeline has 7 stage rows visible
      6. Assert PENDING and previous stages show completed indicator (green)
      7. Assert TRANSCRIBING shows active indicator (purple)
      8. Assert SUMMARIZING and later stages show future indicator (gray)
      9. Check for sub_stage text (e.g., "chunk" or "чанк")
      10. Screenshot the progress timeline
    Expected Result: Vertical timeline with colored state indicators, sub-stage detail visible for active stage
    Failure Indicators: Single progress bar (old design), no timeline, missing stages
    Evidence: .sisyphus/evidence/task-9-timeline.png

  Scenario: Error state displays correctly in glassmorphism style
    Tool: Playwright (playwright skill)
    Preconditions: Frontend running, trigger a FAILED task (e.g., invalid YouTube URL)
    Steps:
      1. Navigate to http://localhost:5173
      2. Submit an invalid YouTube URL (e.g., "https://youtube.com/watch?v=INVALID_VIDEO_ID_12345")
      3. Wait for error state (status FAILED, up to 60s)
      4. Assert error panel is visible with red-tinted styling
      5. Assert error message text is present
      6. Screenshot error state
    Expected Result: Error panel with translucent red glass styling, error message visible
    Failure Indicators: White error panel (old styling), no error message
    Evidence: .sisyphus/evidence/task-9-error-state.png
  ```

  **Commit**: YES (groups with Tasks 7, 8, 10, 11)
  - Message: `feat(frontend): glassmorphism redesign with theme selector and progress timeline`
  - Files: `frontend/src/components/ProgressTracker.tsx`
  - Pre-commit: `npm run build`

- [ ] 10. ResultView Redesign

  **What to do**:
  - Redesign `frontend/src/components/ResultView.tsx` with Glassmorphism:
    - Replace card: `bg-white rounded-2xl shadow-sm border border-gray-200 p-8 max-w-2xl mx-auto` → `glass-card p-8 max-w-2xl mx-auto`
    - Success badge: Replace `bg-green-100` circle → `bg-green-500/20` with `text-green-400` icon. Title `text-gray-900` → `text-white`
    - Executive summary section: `text-gray-500` heading → `text-white/50`, `text-gray-700` body → `text-white/80`
    - Download button: `bg-indigo-600 hover:bg-indigo-700` → `bg-gradient-to-r from-purple-500 to-indigo-500 hover:from-purple-600 hover:to-indigo-600` (match UploadForm submit button style)
    - Transcript toggle: `text-gray-600 hover:text-gray-900` → `text-white/60 hover:text-white`
    - Transcript content: `bg-gray-50 border-gray-200 text-gray-700` → `bg-white/5 border-white/10 text-white/70 font-mono`
    - "Process Another" button: `border-gray-300 text-gray-700 hover:bg-gray-50` → `border-white/20 text-white/70 hover:bg-white/10`
  - Add a subtle success animation on mount: the success badge fades in with a scale-up effect (CSS `animate-in` with Tailwind `animate-bounce` or custom `@keyframes fade-in-up`)

  **Must NOT do**:
  - Do NOT change the summary/transcript/download logic
  - Do NOT change the `getDownloadUrl` function usage
  - Do NOT add share buttons, email, or social features
  - Do NOT change the `ResultViewProps` interface (status + onReset)

  **Recommended Agent Profile**:
  - **Category**: `visual-engineering`
    - Reason: Component visual redesign — applying glassmorphism theme consistently
  - **Skills**: [`frontend-design`]
    - `frontend-design`: Polished styling with attention to color contrast and hierarchy
  - **Skills Evaluated but Omitted**:
    - `typescript-expert`: No TS changes needed

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Tasks 8, 9 after Task 7 complete)
  - **Parallel Group**: Wave 3
  - **Blocks**: Task 13
  - **Blocked By**: Task 7 (needs glass-card class), Task 11 (no direct dep but should use same style tokens)

  **References**:

  **Pattern References**:
  - `frontend/src/components/ResultView.tsx:1-90` — **ENTIRE FILE being redesigned**. Key elements: success badge (lines 20-27), summary section (29-39), download button (42-51), transcript toggle (54-78), "Process Another" button (81-87). Card: `bg-white rounded-2xl shadow-sm border border-gray-200 p-8 max-w-2xl mx-auto`.
  - `frontend/src/components/UploadForm.tsx` (Task 8 output) — Match the glassmorphism button styles (gradient submit button, translucent secondary button).
  - `frontend/src/index.css` (Task 7 output) — `.glass-card` class. Potentially add `@keyframes fade-in-up` animation here.

  **API/Type References**:
  - `frontend/src/api/client.ts:12-16` — `TaskResult { summary, pptx_download_url, transcript }` — read-only, no changes
  - `frontend/src/api/client.ts:105-107` — `getDownloadUrl(taskId)` — used as-is for download link

  **WHY Each Reference Matters**:
  - Full ResultView source needed — every element needs restyling for dark-glass theme
  - UploadForm Task 8 output — must match button gradient style for visual consistency
  - `glass-card` class — the unified card wrapper style

  **Acceptance Criteria**:
  - [ ] ResultView card uses `glass-card` class
  - [ ] Success badge uses green-on-dark styling (`bg-green-500/20 text-green-400`)
  - [ ] Download button uses gradient matching UploadForm (`from-purple-500 to-indigo-500`)
  - [ ] Transcript panel uses dark translucent styling (`bg-white/5`)
  - [ ] "Process Another" button uses translucent border styling
  - [ ] All text is light-colored for dark background readability
  - [ ] `npm run build` succeeds
  - [ ] `npx tsc --noEmit` passes

  **QA Scenarios**:

  ```
  Scenario: ResultView displays with glassmorphism styling
    Tool: Playwright (playwright skill)
    Preconditions: Frontend running, a completed task exists (or mock completed status)
    Steps:
      1. Navigate to http://localhost:5173
      2. Submit a short YouTube video (or file) and wait for COMPLETE status
      3. Assert ResultView card is visible (selector: text "Processing Complete" or equivalent)
      4. Capture computed backdrop-filter of result card — assert includes "blur"
      5. Assert download button has gradient background
      6. Click transcript toggle — assert transcript panel appears with dark styling
      7. Screenshot the result view
    Expected Result: Glassmorphic result card with gradient download button, translucent transcript panel
    Failure Indicators: White opaque card (old styling), dark text on dark background
    Evidence: .sisyphus/evidence/task-10-result-glass.png

  Scenario: Process Another resets to upload form
    Tool: Playwright (playwright skill)
    Preconditions: ResultView displayed after successful processing
    Steps:
      1. Click "Process Another Video" button
      2. Assert UploadForm appears (selector: button with text "Upload & Process")
      3. Assert ResultView is no longer visible
    Expected Result: App resets to idle state, upload form displayed
    Failure Indicators: Page stuck on result, error on reset
    Evidence: .sisyphus/evidence/task-10-reset.png
  ```

  **Commit**: YES (groups with Tasks 7, 8, 9, 11)
  - Message: `feat(frontend): glassmorphism redesign with theme selector and progress timeline`
  - Files: `frontend/src/components/ResultView.tsx`
  - Pre-commit: `npm run build`

- [ ] 11. Frontend API Client + Hooks Updates (Theme, Session, Sub-Stage)

  **What to do**:
  - Update `frontend/src/api/client.ts`:
    - Extend `TaskStatusResponse` interface: add `sub_stage: string | null` and `detail: string | null`
    - Add `theme` parameter to `uploadFile(file: File, theme?: string)`: append `formData.append('theme', theme ?? 'corporate')` before the fetch call
    - Add `theme` parameter to `submitYoutubeUrl(url: string, theme?: string)`: add `theme` field to the JSON body
    - Add new function `getSessionTasks(): Promise<TaskStatusResponse[]>` — `GET /api/tasks/session` with `credentials: 'include'` (for cookies)
    - Add `credentials: 'include'` to ALL fetch calls (upload, youtube, status) to ensure cookies are sent cross-origin
  - Create `frontend/src/hooks/useSession.ts`:
    - Custom hook that calls `getSessionTasks()` on mount
    - Returns `{ sessionTasks: TaskStatusResponse[], isLoading: boolean, refreshSession: () => void }`
    - On mount, fetch session tasks. If any task is in a non-terminal state (not COMPLETE, not FAILED), auto-resume it (set appState to processing + taskId)
    - `refreshSession()` re-fetches session tasks
  - Update `frontend/src/hooks/useTaskStatus.ts`:
    - No structural changes needed — `TaskStatusResponse` type extension in client.ts automatically flows through
    - Optionally: extract `sub_stage` and `detail` from `status` in the return value for convenience (but components can also access via `status.sub_stage`)
  - Integrate session hook in `frontend/src/App.tsx`:
    - Import and call `useSession()` at the top of App component
    - On initial load, if `useSession` finds an active (non-terminal) task, auto-transition to `processing` state with that task's ID
    - Show a subtle "resuming previous task" indicator if auto-resuming
    - Pass `theme` parameter from UploadForm through to the API calls

  **Must NOT do**:
  - Do NOT use axios — keep native fetch API
  - Do NOT change the polling interval (2 seconds)
  - Do NOT add authentication headers — session is cookie-based
  - Do NOT change the existing function return types (only extend interfaces)
  - Do NOT remove `getDownloadUrl` function

  **Recommended Agent Profile**:
  - **Category**: `quick`
    - Reason: API client extensions + simple hook — straightforward TypeScript changes
  - **Skills**: [`typescript-expert`]
    - `typescript-expert`: TypeScript interface extension, hook patterns, type safety
  - **Skills Evaluated but Omitted**:
    - `frontend-design`: No visual work — pure logic and API layer

  **Parallelization**:
  - **Can Run In Parallel**: YES (can start as soon as Tasks 1, 5, 6 complete — independent of Task 7)
  - **Parallel Group**: Wave 3 (runs parallel with Task 7; Tasks 8, 9, 10 depend on BOTH 7 and 11)
  - **Blocks**: Tasks 8, 9, 10
  - **Blocked By**: Task 1 (needs backend model changes), Task 5 (needs session endpoint), Task 6 (needs sub_stage in status)

  **References**:

  **Pattern References**:
  - `frontend/src/api/client.ts:1-107` — **ENTIRE FILE being extended**. Current functions: `uploadFile(file: File)` (lines 37-54), `submitYoutubeUrl(url: string)` (62-78), `getTaskStatus(taskId: string)` (86-98), `getDownloadUrl(taskId: string)` (105-107). Types: `UploadResponse`, `TaskResult`, `TaskStatusResponse`.
  - `frontend/src/hooks/useTaskStatus.ts:1-72` — **ENTIRE FILE**. Polling hook pattern. `useSession` hook follows similar pattern (useEffect + fetch on mount).
  - `frontend/src/App.tsx:9-12` — App state variables. Session hook integration point — add `useSession()` call and auto-resume logic.

  **API/Type References**:
  - Backend `POST /api/tasks/upload`: Accepts `multipart/form-data` with `file` field. Task 6 adds `theme` field.
  - Backend `POST /api/tasks/youtube`: Accepts JSON `{ url: string }`. Task 6 adds `theme` field → `{ url: string, theme?: string }`.
  - Backend `GET /api/tasks/session`: Returns `TaskStatusResponse[]` (added in Task 5). Requires session cookie.
  - Backend `GET /api/tasks/{id}/status`: Returns `TaskStatusResponse` with new `sub_stage` and `detail` fields (added in Tasks 1 + 6).

  **WHY Each Reference Matters**:
  - Full client.ts source — executor must add theme param to existing functions without breaking them
  - useTaskStatus.ts pattern — useSession hook follows the same fetch-on-mount pattern
  - App.tsx state — executor needs to understand how auto-resume integrates with existing state machine

  **Acceptance Criteria**:
  - [ ] `uploadFile(file, "dark")` sends formData with theme field
  - [ ] `submitYoutubeUrl(url, "creative")` sends JSON with theme field
  - [ ] `TaskStatusResponse` has `sub_stage: string | null` and `detail: string | null` fields
  - [ ] `getSessionTasks()` calls `GET /api/tasks/session` with credentials
  - [ ] All fetch calls include `credentials: 'include'`
  - [ ] `useSession` hook fetches session tasks on mount
  - [ ] `useSession` returns active task for auto-resume if found
  - [ ] `npm run build` succeeds
  - [ ] `npx tsc --noEmit` passes

  **QA Scenarios**:

  ```
  Scenario: Theme parameter sent in upload request
    Tool: Bash
    Preconditions: Frontend and backend running
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/frontend && npx tsc --noEmit 2>&1
      2. Assert exit code 0 (types compile)
      3. Run: cd /home/vladislav/projects/vidslide/frontend && npm run build 2>&1
      4. Assert exit code 0 (build succeeds)
    Expected Result: TypeScript compiles, build succeeds with new API signatures
    Failure Indicators: Type errors on sub_stage/detail, missing theme parameter types
    Evidence: .sisyphus/evidence/task-11-typecheck.txt

  Scenario: Session auto-resume on page load
    Tool: Playwright (playwright skill)
    Preconditions: Backend running with a processing task, session cookie set from previous request
    Steps:
      1. Submit a YouTube URL via the frontend (starts processing)
      2. Note the task_id
      3. Reload the page (F5 / navigate to http://localhost:5173)
      4. Assert ProgressTracker appears automatically (not the UploadForm)
      5. Assert the same task_id is being tracked
    Expected Result: After page reload, the app auto-resumes showing the processing task
    Failure Indicators: UploadForm shown (no resume), different task_id, cookie not sent
    Evidence: .sisyphus/evidence/task-11-session-resume.png
  ```

  **Commit**: YES (groups with Tasks 7, 8, 9, 10)
  - Message: `feat(frontend): glassmorphism redesign with theme selector and progress timeline`
  - Files: `frontend/src/api/client.ts`, `frontend/src/hooks/useSession.ts`, `frontend/src/hooks/useTaskStatus.ts`, `frontend/src/App.tsx`
  - Pre-commit: `npm run build`

- [ ] 12. Backend Tests for New Features

  **What to do**:
  - Create/extend test files for all new backend features:
  - `backend/tests/test_pptx_gen.py` — Extend with theme-specific tests:
    - Test `generate_pptx` with each of 5 themes produces valid PPTX
    - Test backward compatibility (no theme arg defaults to corporate)
    - Test with image_bytes on slides — verify image shape added
    - Test with empty slides list — no crash
  - `backend/tests/test_session.py` — Create new:
    - Test session cookie creation on first request
    - Test session cookie round-trip (create → read back)
    - Test task_id appended to session in Redis
    - Test session cap at 5 task_ids (submit 6, verify oldest dropped)
    - Test GET /tasks/session returns task list
    - Test session without cookie returns empty list
    - Use httpx `AsyncClient` with `cookies` parameter for cookie tests
  - `backend/tests/test_pipeline.py` — Extend:
    - Test `update_progress` with sub_stage and detail params
    - Test sub_stage data appears in Redis JSON
    - Test theme parameter flows through pipeline to generate_pptx
    - Test fetch_slide_images called when unsplash key configured (mock)
    - Test fetch_slide_images NOT called when unsplash key empty
  - `backend/tests/test_routes.py` — Extend:
    - Test POST /tasks/youtube with theme parameter → theme stored
    - Test POST /tasks/upload with theme parameter → theme stored
    - Test GET /tasks/{id}/status returns sub_stage and detail fields
  - Run full test suite: `cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest -v` → all pass

  **Must NOT do**:
  - Do NOT delete or modify existing passing tests — only ADD new tests
  - Do NOT use real Gemini API calls — mock all external services
  - Do NOT use real Unsplash API calls — mock httpx
  - Do NOT create integration tests that require running services (that's Task 13)

  **Recommended Agent Profile**:
  - **Category**: `unspecified-high`
    - Reason: Multiple test files across different modules — needs careful mock setup and assertion design
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `typescript-expert`: Python backend tests, not TypeScript

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Tasks 13, 14 in Wave 4)
  - **Parallel Group**: Wave 4
  - **Blocks**: Task 13
  - **Blocked By**: Tasks 4, 5, 6 (needs all backend features implemented)

  **References**:

  **Pattern References**:
  - `backend/tests/test_pptx_gen.py` — Existing PPTX tests. Follow same patterns (create SlideContent, call generate_pptx, assert file exists, check slide count).
  - `backend/tests/test_routes.py` — Existing route tests with httpx AsyncClient. Pattern: `async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:`.
  - `backend/tests/test_pipeline.py` — Existing pipeline tests with mocked Redis + services. Pattern: mock `asyncio.to_thread`, assert `redis.set` calls.
  - `backend/tests/conftest.py` — Shared fixtures. `settings` fixture, `mock_redis`, `sample_audio_bytes`, etc.
  - `backend/tests/test_transcription.py` — Mocking pattern for external APIs (google.genai). Use `unittest.mock.patch`.
  - `backend/tests/test_unsplash.py` (Task 3 output) — Unsplash mock patterns.

  **API/Type References**:
  - `backend/app/models.py` — All model definitions including PresentationTheme, SessionData, extended Slide/SlideContent
  - `backend/app/services/themes.py` (Task 2) — get_theme(), list_themes()
  - `backend/app/services/unsplash.py` (Task 3) — UnsplashClient, fetch_slide_images
  - `backend/app/api/routes.py` (Task 5) — Session endpoint, theme parameter
  - `backend/app/tasks/pipeline.py` (Task 6) — Extended update_progress, theme flow

  **WHY Each Reference Matters**:
  - Existing test files show the exact mock setup patterns — executor must follow identical conventions
  - conftest.py has shared fixtures that must be reused, not recreated
  - Each backend module being tested needs its specific test patterns understood

  **Acceptance Criteria**:
  - [ ] All 68 existing tests still pass (regression)
  - [ ] New theme tests: ≥5 tests in test_pptx_gen.py (one per theme + backward compat)
  - [ ] New session tests: ≥5 tests in test_session.py (create, roundtrip, append, cap, endpoint)
  - [ ] New pipeline tests: ≥3 tests for sub_stage and theme flow
  - [ ] New route tests: ≥2 tests for theme param and sub_stage response
  - [ ] Total test count: 80+ (68 existing + 15+ new)
  - [ ] `cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest -v` → ALL PASS

  **QA Scenarios**:

  ```
  Scenario: Full test suite passes with new tests
    Tool: Bash (pytest)
    Preconditions: All backend tasks (1-6) complete
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest -v --tb=short 2>&1
      2. Count total tests
      3. Assert 0 failures, 0 errors
      4. Assert total count ≥ 80
    Expected Result: 80+ tests pass, 0 failures
    Failure Indicators: Any FAILED or ERROR, import errors, fixture errors
    Evidence: .sisyphus/evidence/task-12-full-suite.txt

  Scenario: No existing test modified (regression safety)
    Tool: Bash
    Preconditions: Git tracking
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide && git diff --name-only backend/tests/ 2>&1
      2. Verify only ADDED files or EXTENDED files (new lines only, no deletions in existing test files)
    Expected Result: Existing test files have additions only, no lines removed
    Failure Indicators: Deleted lines in existing test files
    Evidence: .sisyphus/evidence/task-12-regression-check.txt
  ```

  **Commit**: YES
  - Message: `test: add tests for themes, unsplash, sessions, and progress`
  - Files: `backend/tests/test_pptx_gen.py`, `backend/tests/test_session.py`, `backend/tests/test_pipeline.py`, `backend/tests/test_routes.py`
  - Pre-commit: `.venv/bin/pytest --tb=short`

- [ ] 13. End-to-End Integration Testing + Docker Validation

  **What to do**:
  - Verify the entire stack works together by running integration checks:
  - **Docker Compose validation**:
    - Run `docker compose config --quiet` — must exit 0
    - Verify `docker-compose.yml` still has correct service definitions (backend, frontend, redis, worker)
    - Check that `env_file: .env.local` is still correct and `.env.local` has all required vars:
      - `VIDSLIDE_GEMINI_API_KEY` (required)
      - `VIDSLIDE_UNSPLASH_ACCESS_KEY` (optional — may be empty)
      - `VIDSLIDE_REDIS_URL` (defaults in config)
  - **Frontend build verification**:
    - Run `cd frontend && npm run build` — must exit 0
    - Run `cd frontend && npx tsc --noEmit` — must exit 0
    - Check that `dist/` directory is created with `index.html`
  - **Backend full test suite**:
    - Run `cd backend && .venv/bin/pytest -v --tb=short` — must show 80+ tests, 0 failures
  - **API contract verification** (test that new and existing endpoints match spec):
    - Start backend locally (or use httpx test client)
    - Test `POST /api/tasks/youtube` with `{ url: "...", theme: "dark" }` → 200 with `task_id`
    - Test `GET /api/tasks/session` → 200 with list (may be empty)
    - Test `GET /api/tasks/{id}/status` → response includes `sub_stage` and `detail` fields (may be null)
    - Test `GET /api/tasks/{id}/download` for completed task → 200 with PPTX file
  - **Cross-component integration**:
    - Verify theme flows end-to-end: API accepts theme → pipeline passes to pptx_gen → PPTX uses themed styles
    - Verify session cookie flows: first request creates cookie → subsequent requests include cookie → session endpoint returns tasks
  - Fix any issues found during integration testing

  **Must NOT do**:
  - Do NOT change application code — only test and verify (fix bugs if found, document what was fixed)
  - Do NOT run `docker compose up` (Docker socket not accessible from agent) — only validate config
  - Do NOT add new features during integration testing
  - Do NOT skip any verification step

  **Recommended Agent Profile**:
  - **Category**: `deep`
    - Reason: Comprehensive integration testing across full stack — needs systematic verification and potential bug fixing
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `docker-expert`: Only validating compose config, not building images
    - `playwright`: QA scenarios below handle browser testing

  **Parallelization**:
  - **Can Run In Parallel**: NO (needs all prior tasks complete — this is the integration checkpoint)
  - **Parallel Group**: Wave 4 (sequential after Tasks 8, 9, 10, 12)
  - **Blocks**: F1-F4
  - **Blocked By**: Tasks 8, 9, 10, 12 (all implementation + tests must be done)

  **References**:

  **Pattern References**:
  - `docker-compose.yml` — Docker service definitions. Verify env_file, ports, depends_on.
  - `backend/tests/` — Full test suite location. Run with `.venv/bin/pytest`.
  - `frontend/package.json` — Build scripts: `"build": "tsc -b && vite build"`.

  **API/Type References**:
  - `backend/app/api/routes.py` — All endpoints (after Tasks 5, 6 modifications): upload, youtube, status, download, session
  - `backend/app/models.py` — Request/response schemas with theme, sub_stage, detail fields

  **External References**:
  - `.env.local` — Environment variables needed. Must have VIDSLIDE_GEMINI_API_KEY at minimum.
  - `.env.example` — Template showing all available env vars.

  **WHY Each Reference Matters**:
  - docker-compose.yml validation catches config drift from multiple tasks modifying backend
  - Full test suite run is the primary regression gate
  - API contract tests verify all tasks integrated correctly

  **Acceptance Criteria**:
  - [ ] `docker compose config --quiet` → exit 0
  - [ ] `npm run build` → exit 0 with dist/ created
  - [ ] `npx tsc --noEmit` → exit 0
  - [ ] `.venv/bin/pytest -v` → 80+ pass, 0 fail
  - [ ] POST /tasks/youtube with theme → 200 + task_id
  - [ ] GET /tasks/session → 200 + list
  - [ ] GET /tasks/{id}/status → includes sub_stage, detail fields
  - [ ] Theme flows from API to PPTX generation (verified via test or inspection)
  - [ ] Session cookie set and round-tripped correctly

  **QA Scenarios**:

  ```
  Scenario: Full stack integration — theme to PPTX
    Tool: Bash (pytest + curl)
    Preconditions: Backend running, all features implemented
    Steps:
      1. Run: cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest -v --tb=short 2>&1
      2. Assert 80+ tests pass, 0 failures
      3. Run: cd /home/vladislav/projects/vidslide/frontend && npm run build 2>&1
      4. Assert exit code 0
      5. Run: cd /home/vladislav/projects/vidslide && docker compose config --quiet 2>&1
      6. Assert exit code 0
    Expected Result: All verification commands pass
    Failure Indicators: Test failures, build errors, Docker config errors
    Evidence: .sisyphus/evidence/task-13-integration.txt

  Scenario: API contract verification
    Tool: Bash (pytest)
    Preconditions: Backend test client available
    Steps:
      1. Run integration-style tests via pytest that verify:
         - POST /api/tasks/youtube with theme field accepted
         - GET /api/tasks/session returns list
         - Status response includes sub_stage, detail
      2. Assert all pass
    Expected Result: All API contracts match expected schema
    Failure Indicators: 422 validation errors, missing fields in response, wrong status codes
    Evidence: .sisyphus/evidence/task-13-api-contract.txt
  ```

  **Commit**: YES
  - Message: `chore: integration testing and Docker validation`
  - Files: Any bug fixes found during integration
  - Pre-commit: `.venv/bin/pytest --tb=short && cd ../frontend && npm run build`

- [ ] 14. AGENTS.md + README Update

  **What to do**:
  - Update `AGENTS.md` with new architecture knowledge:
    - Add **UX Overhaul section** documenting:
      - Glassmorphism design pattern (glass-card CSS class, gradient background, translucent components)
      - PPTX theme system (5 themes, ThemeConfig dataclass, get_theme/list_themes functions)
      - Unsplash integration (optional, UnsplashClient, fetch_slide_images, caching)
      - Cookie-based sessions (Redis-backed, session_id in cookie, max 5 tasks, no auth)
      - Granular progress tracking (sub_stage, detail fields, transcription callback)
    - Update **Data Flow** section to include theme selection and image fetching steps
    - Update **Pipeline Stages** section to include sub-stage detail
    - Add new env vars to documentation: `VIDSLIDE_UNSPLASH_ACCESS_KEY`, `VIDSLIDE_SESSION_COOKIE_NAME`, `VIDSLIDE_SESSION_MAX_TASKS`
    - Update file organization listing with new files (themes.py, unsplash.py, ThemeSelector.tsx, useSession.ts)
  - Update `README.md`:
    - Add **Features** section highlighting: 5 PPTX themes, Glassmorphism UI, session persistence, detailed progress
    - Update **Configuration** section with new env vars
    - Add usage instructions for theme selection
    - Update screenshots/description to reflect new UI (note: actual screenshots can be added later)
    - Add note about Unsplash API key being optional

  **Must NOT do**:
  - Do NOT change the technical architecture descriptions (just ADD new sections)
  - Do NOT remove existing documentation — only extend
  - Do NOT add marketing language or excessive descriptions — keep technical and concise
  - Do NOT add screenshots (agents can't generate them)

  **Recommended Agent Profile**:
  - **Category**: `writing`
    - Reason: Technical documentation update — needs clear, structured writing
  - **Skills**: []
  - **Skills Evaluated but Omitted**:
    - `typescript-expert`: Documentation task, not code
    - `docker-expert`: No Docker changes, just documenting existing config

  **Parallelization**:
  - **Can Run In Parallel**: YES (with Tasks 12, 13 in Wave 4 — independent of test tasks)
  - **Parallel Group**: Wave 4
  - **Blocks**: None
  - **Blocked By**: Tasks 4, 5, 6 (needs to know final backend API shape for accurate docs)

  **References**:

  **Pattern References**:
  - `AGENTS.md:1-end` — **ENTIRE FILE being extended**. Current structure: Project Name, Architecture Overview, Technology Stack, Key Conventions, Data Flow, Pipeline Stages, Key Architectural Decisions, External Dependencies, Development Notes. Follow same heading levels and formatting.
  - `README.md:1-end` — **ENTIRE FILE being extended**. Current structure varies. Add new sections following existing formatting.

  **API/Type References**:
  - `backend/app/config.py` — Settings class with all env vars (source of truth for env var docs)
  - `backend/app/services/themes.py` (Task 2) — Theme system to document
  - `backend/app/services/unsplash.py` (Task 3) — Unsplash integration to document
  - `backend/app/api/routes.py` (Task 5) — Session endpoint to document
  - `backend/app/tasks/pipeline.py` (Task 6) — Progress tracking to document

  **WHY Each Reference Matters**:
  - AGENTS.md is the primary knowledge base for future agents — must accurately reflect current architecture
  - README.md is user-facing — must document all config options and features
  - Config.py is source of truth for env var names and defaults

  **Acceptance Criteria**:
  - [ ] AGENTS.md mentions all 5 PPTX themes
  - [ ] AGENTS.md documents session management (cookie-based, Redis, max 5 tasks)
  - [ ] AGENTS.md documents granular progress tracking (sub_stage, detail)
  - [ ] AGENTS.md documents Unsplash integration (optional, caching, rate limits)
  - [ ] AGENTS.md lists new files (themes.py, unsplash.py, ThemeSelector.tsx, useSession.ts)
  - [ ] AGENTS.md lists new env vars (UNSPLASH_ACCESS_KEY, SESSION_COOKIE_NAME, SESSION_MAX_TASKS)
  - [ ] README.md has updated feature list
  - [ ] README.md has new env var documentation
  - [ ] Both files have no broken markdown formatting

  **QA Scenarios**:

  ```
  Scenario: AGENTS.md contains all new architecture details
    Tool: Bash (grep)
    Preconditions: AGENTS.md updated
    Steps:
      1. Run: grep -c "theme" /home/vladislav/projects/vidslide/AGENTS.md
      2. Assert count ≥ 3 (theme system documented)
      3. Run: grep -c "session" /home/vladislav/projects/vidslide/AGENTS.md
      4. Assert count ≥ 3 (session management documented)
      5. Run: grep -c "sub_stage" /home/vladislav/projects/vidslide/AGENTS.md
      6. Assert count ≥ 1 (progress tracking documented)
      7. Run: grep -c "unsplash" /home/vladislav/projects/vidslide/AGENTS.md
      8. Assert count ≥ 1 (Unsplash documented)
    Expected Result: All new features documented in AGENTS.md
    Failure Indicators: Missing sections, zero matches for key terms
    Evidence: .sisyphus/evidence/task-14-agents-md.txt

  Scenario: README.md has updated configuration
    Tool: Bash (grep)
    Preconditions: README.md updated
    Steps:
      1. Run: grep -c "UNSPLASH" /home/vladislav/projects/vidslide/README.md
      2. Assert count ≥ 1
      3. Run: grep -c "theme" /home/vladislav/projects/vidslide/README.md
      4. Assert count ≥ 2
    Expected Result: README documents new env vars and features
    Failure Indicators: Missing env var documentation
    Evidence: .sisyphus/evidence/task-14-readme.txt
  ```

  **Commit**: YES
  - Message: `docs: update AGENTS.md and README for UX overhaul`
  - Files: `AGENTS.md`, `README.md`
  - Pre-commit: None

---

## Final Verification Wave (MANDATORY — after ALL implementation tasks)

> 4 review agents run in PARALLEL. ALL must APPROVE. Rejection → fix → re-run.

- [ ] F1. **Plan Compliance Audit** — `oracle`
  Read the plan end-to-end. For each "Must Have": verify implementation exists (read file, curl endpoint, run command). For each "Must NOT Have": search codebase for forbidden patterns — reject with file:line if found. Check evidence files exist in .sisyphus/evidence/. Compare deliverables against plan.
  Output: `Must Have [N/N] | Must NOT Have [N/N] | Tasks [N/N] | VERDICT: APPROVE/REJECT`

- [ ] F2. **Code Quality Review** — `unspecified-high`
  Run linter + `pytest`. Review all changed files for: `as any`/`@ts-ignore`, empty catches, console.log in prod, commented-out code, unused imports. Check AI slop: excessive comments, over-abstraction, generic names. Verify all 68+ tests pass. Run `npx tsc --noEmit` in frontend.
  Output: `Build [PASS/FAIL] | Tests [N pass/N fail] | Files [N clean/N issues] | VERDICT`

- [ ] F3. **Real Manual QA** — `unspecified-high` (+ `playwright` skill if UI)
  Start from clean state. Open frontend in browser. Test full flow: select theme → upload file → watch progress stages → download PPTX. Verify Glassmorphism styling. Test cookie persistence (refresh page, verify task visible). Test all 5 themes produce distinct PPTX files. Screenshot each stage.
  Output: `Scenarios [N/N pass] | Integration [N/N] | Edge Cases [N tested] | VERDICT`

- [ ] F4. **Scope Fidelity Check** — `deep`
  For each task: read "What to do", read actual diff (git log/diff). Verify 1:1 — everything in spec was built (no missing), nothing beyond spec was built (no creep). Check "Must NOT do" compliance. Detect cross-task contamination. Flag unaccounted changes.
  Output: `Tasks [N/N compliant] | Contamination [CLEAN/N issues] | Unaccounted [CLEAN/N files] | VERDICT`

---

## Commit Strategy

| After Task(s) | Commit Message | Key Files |
|--------|----------------|-----------|
| 1 | `feat(models): extend models with theme, session, and progress fields` | models.py, config.py |
| 2, 3 | `feat(backend): add PPTX theme engine and Unsplash API client` | themes.py, unsplash.py |
| 4 | `feat(pptx): refactor PPTX generation with themed styling and images` | pptx_gen.py |
| 5 | `feat(api): add cookie-based session management` | routes.py, main.py |
| 6 | `feat(pipeline): add granular progress tracking with sub-stages` | pipeline.py |
| 7, 8, 9, 10, 11 | `feat(frontend): glassmorphism redesign with theme selector and progress timeline` | App.tsx, components/*, hooks/*, api/client.ts, index.css |
| 12 | `test: add tests for themes, unsplash, sessions, and progress` | tests/*.py |
| 13 | `chore: integration testing and Docker validation` | docker-compose.yml |
| 14 | `docs: update AGENTS.md and README for UX overhaul` | AGENTS.md, README.md |

---

## Success Criteria

### Verification Commands
```bash
# Backend tests
cd /home/vladislav/projects/vidslide/backend && .venv/bin/pytest -v  # Expected: 80+ tests PASS

# Frontend build
cd /home/vladislav/projects/vidslide/frontend && npm run build  # Expected: zero errors

# Docker validation
cd /home/vladislav/projects/vidslide && docker compose config --quiet  # Expected: no output (valid)

# Type check
cd /home/vladislav/projects/vidslide/frontend && npx tsc --noEmit  # Expected: zero errors
```

### Final Checklist
- [ ] All "Must Have" present
- [ ] All "Must NOT Have" absent
- [ ] All tests pass (68 existing + new)
- [ ] Frontend builds clean
- [ ] Docker Compose validates
- [ ] All 5 PPTX themes generate visually distinct files
- [ ] Cookie session persists task across page refresh
- [ ] Progress tracker shows sub-step detail
