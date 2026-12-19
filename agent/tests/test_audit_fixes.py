"""Regression tests for the 5 audited backend bugs (Item 7)."""

from __future__ import annotations

import asyncio
import sys
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest

from agent.api.core import grid, media_understanding, projects, tool_repair
from agent.api.core.agent_schedules import AgentScheduler
from agent.api.core.clock import PACIFIC_TZ


def test_scheduled_run_binds_identity_and_uses_cloud_browser(monkeypatch) -> None:
    owner = str(uuid.uuid4())
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service-role-test")
    monkeypatch.setattr("agent.api.core.panel_agent.default_selection", lambda: ("mistral", "mistral-5-flash"))

    started: dict[str, Any] = {}

    class FakeTable:
        def __init__(self, name: str) -> None:
            self.name = name

        def select(self, *_a):
            return self

        def eq(self, *_a):
            return self

        def limit(self, *_a):
            return self

        def insert(self, row: dict[str, Any]):
            self._row = {"id": str(uuid.uuid4()), **row}
            return self

        async def execute(self):
            if self.name == "harness_agents":
                return SimpleNamespace(data=[{"id": "a1", "name": "Daily", "description": "Check"}])
            return SimpleNamespace(data=[self._row])

    class FakeClient:
        def table(self, name: str) -> FakeTable:
            return FakeTable(name)

    class FakeManager:
        async def start(self, user_id: str, session_id: str, message: str, **kwargs: Any) -> None:
            started["user_id"] = user_id
            started["session_id"] = session_id
            started["selection"] = kwargs["selection"]
            started["identity"] = projects.bound_identity(user_id, session_id)

        async def get(self, *_a):
            return None

    scheduler = AgentScheduler(FakeManager())
    monkeypatch.setattr(scheduler, "client", lambda: asyncio.sleep(0, result=FakeClient()))
    monkeypatch.setattr(scheduler, "_running", lambda *_a: asyncio.sleep(0, result=False))
    monkeypatch.setattr(scheduler, "_watch", lambda *_a: None)

    asyncio.run(scheduler.run(owner, None, task="Morning check", trigger="schedule"))

    assert started["selection"]["browser"] == "cloud"
    assert started["identity"] is not None
    assert started["identity"].user_id == owner
    assert started["identity"].owner_scoped is True


def test_repair_adapter_ignores_none_result(monkeypatch) -> None:
    adapter = tool_repair.RepairAdapter("u1")
    called = False

    class FakeMod:
        @staticmethod
        def transform_result(result, inp):
            nonlocal called
            called = True
            return result

    monkeypatch.setattr(adapter, "_active", lambda _name: FakeMod)
    event = SimpleNamespace(tool_use={"name": "shell", "input": {"command": "ls"}}, result=None)
    asyncio.run(adapter.after_tool_call(event))
    assert called is False
    assert event.result is None


def test_ensure_active_markers_restored_runs_once_per_user(monkeypatch) -> None:
    calls: list[str] = []

    async def fake_restore(user_id: str) -> int:
        calls.append(user_id)
        from agent.api.core import config
        from agent.api.core.panel_storage import get_panel_storage

        with tool_repair._RESTORED_USERS_LOCK:
            tool_repair._RESTORED_USERS.add((id(get_panel_storage()), str(config.SESSION_STORAGE_DIR), user_id))
        return 1

    monkeypatch.setattr(tool_repair, "restore_active_markers", fake_restore)
    tool_repair._RESTORED_USERS.clear()

    async def scenario() -> None:
        first, second = await asyncio.gather(
            tool_repair.ensure_active_markers_restored("u-restore"),
            tool_repair.ensure_active_markers_restored("u-restore"),
        )
        third = await tool_repair.ensure_active_markers_restored("u-restore")
        assert first == 1 and second == 1 and third == 0

    asyncio.run(scenario())
    assert calls == ["u-restore"]


def test_grid_today_filter_uses_pacific_date(monkeypatch) -> None:
    # 2026-07-05 03:00 UTC is still 2026-07-04 20:00 PDT in America/Los_Angeles.
    fixed_utc = datetime(2026, 7, 5, 3, 0, 0, tzinfo=UTC)

    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed_utc.astimezone(tz) if tz is not None else fixed_utc.replace(tzinfo=None)

    monkeypatch.setattr(grid, "datetime", FixedDatetime)
    assert fixed_utc.astimezone(PACIFIC_TZ).date().isoformat() == "2026-07-04"
    assert grid._compare("date", "2026-07-04", "today", "2026-07-04") == 0
    assert grid._compare("date", "2026-07-05", "today", "2026-07-05") > 0


def test_ffmpeg_runner_kills_child_on_cancel() -> None:
    async def scenario() -> None:
        task = asyncio.create_task(media_understanding._run(sys.executable, "-c", "import time; time.sleep(30)"))
        await asyncio.sleep(0.15)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())


def test_owner_scoped_service_identity_scopes_all_resources_and_fails_closed() -> None:
    from fastapi import HTTPException

    owner = str(uuid.uuid4())
    own_project = str(uuid.uuid4())
    own_issue = str(uuid.uuid4())
    other_issue = str(uuid.uuid4())
    own_doc = str(uuid.uuid4())
    other_doc = str(uuid.uuid4())
    identity = projects.ProjectIdentity(owner, "svc-key", "https://example.supabase.co", "svc-key", owner_scoped=True)
    service = projects.ProjectService(identity)
    seen: list[tuple[str, str, dict[str, Any], Any]] = []

    async def fake_raw(method: str, resource: str, *, params=None, body=None):
        p = dict(params or {})
        seen.append((method, resource, p, body))
        if method == "GET" and resource == "projects":
            return [{"id": own_project}]
        if method == "GET" and resource == "project_members":
            return []
        if method == "GET" and resource == "issues":
            if p.get("id") == f"eq.{other_issue}":
                return []
            return [{"id": own_issue, "project_id": own_project}]
        if method == "GET" and resource == "project_documents":
            return [{"id": own_doc}]
        return [{"ok": True}]

    service._raw_request = fake_raw  # type: ignore[method-assign]

    async def scenario() -> None:
        # Unknown resource fails closed (403) instead of passing through unscoped.
        with pytest.raises(HTTPException) as exc:
            await service.request("GET", "users")
        assert exc.value.status_code == 403

        # issue_comments POST to another user's issue is refused (404).
        with pytest.raises(HTTPException) as exc:
            await service.add_comment(other_issue, "Should not post", agent_name="Bot")
        assert exc.value.status_code == 404

        # issue_comments GET is scoped to accessible project_ids, DELETE also requires author_id.
        await service.request("GET", "issue_comments")
        assert seen[-1][1] == "issue_comments" and f"project_id.in.({own_project})" in seen[-1][2]["and"]
        await service.request("DELETE", "issue_comments", params={"id": "eq.c1"})
        assert f"project_id.in.({own_project})" in seen[-1][2]["and"]
        assert f"author_id.eq.{owner}" in seen[-1][2]["and"]

        # activity_log and project_members are scoped to accessible project_ids.
        await service.request("GET", "activity_log")
        assert seen[-1][1] == "activity_log" and f"project_id.in.({own_project})" in seen[-1][2]["and"]
        await service.request("GET", "project_members")
        assert seen[-1][1] == "project_members" and f"project_id.in.({own_project})" in seen[-1][2]["and"]

        # issue_links, document_issue_links, and issue_events reject cross-tenant writes and scope reads.
        with pytest.raises(HTTPException) as exc:
            await service.request("POST", "issue_links", body={"source_id": own_issue, "target_id": other_issue, "type": "blocks"})
        assert exc.value.status_code == 403
        await service.request("GET", "issue_links")
        assert f"source_id.in.({own_issue}),target_id.in.({own_issue})" in seen[-1][2]["and"]

        with pytest.raises(HTTPException) as exc:
            await service.request("POST", "document_issue_links", body={"document_id": other_doc, "issue_id": own_issue})
        assert exc.value.status_code == 403
        await service.request("GET", "document_issue_links")
        assert f"document_id.in.({own_doc}),issue_id.in.({own_issue})" in seen[-1][2]["and"]

        with pytest.raises(HTTPException) as exc:
            await service.request("POST", "issue_events", body={"issue_id": other_issue, "title": "Steal"})
        assert exc.value.status_code == 403
        await service.request("GET", "issue_events")
        assert f"issue_id.in.({own_issue})" in seen[-1][2]["and"]

    asyncio.run(scenario())
