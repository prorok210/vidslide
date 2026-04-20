# pyright: reportMissingImports=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUntypedFunctionDecorator=false, reportUnknownParameterType=false, reportMissingParameterType=false, reportUnknownArgumentType=false, reportAny=false, reportUnusedParameter=false
from __future__ import annotations

import json
import os

_ = os.environ.setdefault("VIDSLIDE_GEMINI_API_KEY", "test-gemini-key")

from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
def mock_redis():
    """Create a mock Redis that stores data in a dict."""
    storage = {}
    
    mock = AsyncMock()
    
    async def mock_get(key):
        return storage.get(key)
    
    async def mock_set(key, value, ex=None):
        storage[key] = value
    
    async def mock_enqueue_job(*args, **kwargs):
        return MagicMock()
    
    mock.get = mock_get
    mock.set = mock_set
    mock.enqueue_job = mock_enqueue_job
    mock._storage = storage  # expose for test assertions
    
    return mock


@pytest.fixture
async def client(mock_redis):
    """AsyncClient with mocked Redis pool."""
    app.state.redis_pool = mock_redis
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


class TestSessionMiddleware:
    @pytest.mark.anyio
    async def test_first_request_sets_session_cookie(self, client):
        """First request creates session cookie."""
        resp = await client.get("/api/health")
        assert resp.status_code == 200
        assert "vidslide_session" in resp.cookies

    @pytest.mark.anyio
    async def test_session_persists_across_requests(self, client):
        """Same session ID returned on subsequent requests."""
        resp1 = await client.get("/api/health")
        session_id = resp1.cookies.get("vidslide_session")
        assert session_id
        
        # Second request with cookie
        client.cookies.set("vidslide_session", session_id)
        resp2 = await client.get("/api/health")
        # Session ID should remain the same
        assert resp2.cookies.get("vidslide_session") == session_id


class TestSessionTaskTracking:
    @pytest.mark.anyio
    async def test_upload_adds_task_to_session(self, client, mock_redis):
        """POST /tasks/upload stores task_id in session."""
        import io
        files = {"file": ("test.mp4", io.BytesIO(b"fake-video-content"), "video/mp4")}
        resp = await client.post("/api/tasks/upload", files=files)
        assert resp.status_code == 202
        task_id = resp.json()["task_id"]
        session_id = resp.cookies.get("vidslide_session")
        
        # Verify session in Redis
        raw = await mock_redis.get(f"vidslide:session:{session_id}")
        assert raw is not None
        data = json.loads(raw)
        assert task_id in data["task_ids"]

    @pytest.mark.anyio
    async def test_session_endpoint_returns_tasks(self, client, mock_redis):
        """GET /tasks/session returns task statuses for session."""
        import io
        
        # Create a task first
        files = {"file": ("test.mp4", io.BytesIO(b"fake-video"), "video/mp4")}
        resp = await client.post("/api/tasks/upload", files=files)
        task_id = resp.json()["task_id"]
        session_id = resp.cookies.get("vidslide_session")
        
        # Set progress for the task
        await mock_redis.set(
            f"vidslide:task:{task_id}",
            json.dumps({"stage": "TRANSCRIBING", "progress": 45, "error": None})
        )
        
        # Query session endpoint
        client.cookies.set("vidslide_session", session_id)
        resp = await client.get("/api/tasks/session")
        assert resp.status_code == 200
        tasks = resp.json()
        assert len(tasks) >= 1
        found = [t for t in tasks if t["task_id"] == task_id]
        assert len(found) == 1
        assert found[0]["stage"] == "TRANSCRIBING"

    @pytest.mark.anyio
    async def test_session_cap_at_five(self, client, mock_redis):
        """Session caps at 5 task_ids (oldest removed)."""
        import io
        
        session_id = None
        task_ids = []
        
        # Create 6 tasks
        for i in range(6):
            files = {"file": (f"test{i}.mp4", io.BytesIO(b"fake"), "video/mp4")}
            if session_id:
                client.cookies.set("vidslide_session", session_id)
            resp = await client.post("/api/tasks/upload", files=files)
            task_ids.append(resp.json()["task_id"])
            if not session_id:
                session_id = resp.cookies.get("vidslide_session")
        
        # Verify session has exactly 5 (the 5 most recent)
        raw = await mock_redis.get(f"vidslide:session:{session_id}")
        data = json.loads(raw)
        assert len(data["task_ids"]) == 5
        # First task should be dropped
        assert task_ids[0] not in data["task_ids"]
        # Last 5 should be present
        for tid in task_ids[1:]:
            assert tid in data["task_ids"]

    @pytest.mark.anyio
    async def test_empty_session_returns_empty_list(self, client):
        """GET /tasks/session with no tasks returns empty list."""
        resp = await client.get("/api/tasks/session")
        assert resp.status_code == 200
        assert resp.json() == []


class TestSessionCookieBehavior:
    @pytest.mark.anyio
    async def test_session_cookie_created_on_first_request(self, client):
        """First request creates session cookie."""
        resp = await client.get("/api/health")
        assert resp.status_code == 200
        assert "vidslide_session" in resp.cookies
        session_id = resp.cookies.get("vidslide_session")
        assert session_id
        assert len(session_id) > 0

    @pytest.mark.anyio
    async def test_session_cookie_round_trip(self, client):
        """Cookie sent on first request, reused on second request."""
        resp1 = await client.get("/api/health")
        session_id_1 = resp1.cookies.get("vidslide_session")
        assert session_id_1

        client.cookies.set("vidslide_session", session_id_1)
        resp2 = await client.get("/api/health")
        session_id_2 = resp2.cookies.get("vidslide_session", session_id_1)
        assert session_id_1 == session_id_2

    @pytest.mark.anyio
    async def test_task_id_appended_to_session_in_redis(self, client, mock_redis):
        """POST /tasks/upload appends task_id to session in Redis."""
        import io
        files = {"file": ("video.mp4", io.BytesIO(b"video-data"), "video/mp4")}
        resp = await client.post("/api/tasks/upload", files=files)
        assert resp.status_code == 202
        task_id = resp.json()["task_id"]
        session_id = resp.cookies.get("vidslide_session")

        raw = await mock_redis.get(f"vidslide:session:{session_id}")
        assert raw is not None
        data = json.loads(raw)
        assert "task_ids" in data
        assert task_id in data["task_ids"]

    @pytest.mark.anyio
    async def test_session_cap_at_max_tasks(self, client, mock_redis):
        """Oldest task_id dropped when session reaches max_tasks."""
        import io

        session_id = None
        task_ids = []

        for i in range(6):
            files = {"file": (f"video{i}.mp4", io.BytesIO(b"data"), "video/mp4")}
            if session_id:
                client.cookies.set("vidslide_session", session_id)
            resp = await client.post("/api/tasks/upload", files=files)
            task_ids.append(resp.json()["task_id"])
            if not session_id:
                session_id = resp.cookies.get("vidslide_session")

        raw = await mock_redis.get(f"vidslide:session:{session_id}")
        data = json.loads(raw)
        assert len(data["task_ids"]) == 5
        assert task_ids[0] not in data["task_ids"]
        for tid in task_ids[1:]:
            assert tid in data["task_ids"]

    @pytest.mark.anyio
    async def test_get_tasks_session_returns_task_statuses(self, client, mock_redis):
        """GET /tasks/session returns status for all session tasks."""
        import io

        files = {"file": ("test.mp4", io.BytesIO(b"video"), "video/mp4")}
        resp = await client.post("/api/tasks/upload", files=files)
        task_id = resp.json()["task_id"]
        session_id = resp.cookies.get("vidslide_session")

        await mock_redis.set(
            f"vidslide:task:{task_id}",
            json.dumps({"stage": "TRANSCRIBING", "progress": 50, "error": None, "sub_stage": None, "detail": None})
        )

        client.cookies.set("vidslide_session", session_id)
        resp = await client.get("/api/tasks/session")
        assert resp.status_code == 200
        tasks = resp.json()
        assert len(tasks) >= 1
        found = [t for t in tasks if t["task_id"] == task_id]
        assert len(found) == 1
        assert found[0]["stage"] == "TRANSCRIBING"
        assert found[0]["progress"] == 50

    @pytest.mark.anyio
    async def test_session_without_cookie_returns_empty_list(self, client):
        """GET /tasks/session without cookie returns empty list."""
        resp = await client.get("/api/tasks/session")
        assert resp.status_code == 200
        assert resp.json() == []
