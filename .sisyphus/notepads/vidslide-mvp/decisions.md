# VidSlide MVP — Decisions

## [2026-03-14T19:46:44Z] Architectural Decisions
- **arq over Celery**: Lighter weight, async-native, sufficient for MVP scale
- **Redis-direct progress tracking**: arq lacks `update_state()`, worker writes to `vidslide:task:{task_id}` keys
- **Polling over SSE**: Simpler for MVP, every 2s via `useTaskStatus` hook
- **TDD for new modules**: pptx_gen, pipeline, routes get RED→GREEN→REFACTOR; existing services get tests-after
- **Tailwind v4**: Simplified setup, no config file needed
- **No component library**: Plain Tailwind utility classes only
- **asyncio.to_thread() for sync services**: All existing services stay synchronous, pipeline wraps them
