# VidSlide MVP — Known Issues

## [2026-03-14T19:46:44Z] Pre-existing Bugs (to be fixed in T2)
1. **BUG-1** — `.env.example:1`: Wrong env var name (should be `VIDSLIDE_OPENAI_API_KEY`)
2. **BUG-2** — `main.py:5`: Unused `StaticFiles` import
3. **BUG-3** — `main.py:23`: Deprecated `@app.on_event("startup")` → use lifespan
4. **BUG-4** — `worker.py:11-15`: Fragile Redis URL parsing → use `urlparse`
5. **BUG-5** — `youtube.py:84`: Hardcoded output filename instead of `prepare_filename()`
6. **BUG-6** — `audio.py:54` + `transcription.py:72`: Independent `5.0` overlap constants
7. **BUG-7** — All files: Zero logging anywhere
8. **BUG-8** — `config.py:5`: `openai_api_key: str = ""` allows empty key (should fail at startup)
9. **BUG-9** — `main.py:1`: `import os` cleanup needed after lifespan migration
10. **BUG-10** — `worker.py:22`: `max_jobs=4` too high → set to 2
11. **BUG-11** — Pipeline: No temp file cleanup (addressed in T6)
12. **BUG-12** — `youtube.py:85-89`: Returns dict not `DownloadResult` dataclass
