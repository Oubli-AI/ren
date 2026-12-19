"""Native Strands issue-agent integration via ``PanelRuntimeManager`` and ``create_issue_chat_agent``."""
import asyncio
import copy
import json
from dataclasses import replace
from datetime import datetime, timezone
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI, HTTPException
from strands.storage import InMemoryStorage

from agent.api.core import config as app_config
from agent.api.core import connections, issue_agents, mcp_apps, panel_storage, web_tools
from agent.api.core.failure_note import describe
from agent.api.core.issue_agent_storage import IssueAgentStorage
from agent.api.core.issue_agents import (
    bind_issue_chat_identity,
    create_issue_chat_agent,
    issue_chat_service,
    issue_tools,
)
from agent.api.core.panel_runtime import PanelRuntimeManager, RuntimeConflict
from agent.api.core.projects import ProjectIdentity, project_identity
from agent.api.endpoints import projects as projects_endpoint
from agent.api.endpoints.projects import _issue_session_id, router
from agent.tests.test_panel_tools import OfflineModel, call_tool


class Database:
    def __init__(self):
        self.agents, self.runs, self.blobs = {}, {}, {}
        self.issues = {}
        self.access = set()

    def service(self, user=None, issue=None):
        user, issue = user or str(uuid4()), issue or str(uuid4())
        self.issues.setdefault(issue, {"id": issue, "project_id": str(uuid4()), "version": 1, "title": "Test issue"})
        self.access.add((user, issue))
        return Service(self, user), issue


class Service:
    def __init__(self, db, user):
        self.db = db
        self.identity = ProjectIdentity(user, 'user-jwt', 'https://offline.invalid', 'public')

    async def issue(self, issue_id):
        if (self.identity.user_id, issue_id) not in self.db.access:
            raise HTTPException(404, "Issue not accessible")
        return copy.deepcopy(self.db.issues[issue_id])

    def allowed(self, agent_id):
        agent = self.db.agents.get(agent_id)
        return agent and agent['user_id'] == self.identity.user_id and (agent['user_id'], agent['issue_id']) in self.db.access

    async def rows(self, table, **filters):
        return await self.request('GET', table, params=filters)

    async def request(self, method, resource, *, params=None, body=None):
        params = params or {}
        if resource == 'rpc/start_issue_agent_run':
            await self.issue(body['p_issue'])
            agent = next((a for a in self.db.agents.values() if a['issue_id'] == body['p_issue'] and a['user_id'] == self.identity.user_id), None)
            if not agent:
                agent = {'id': str(uuid4()), 'issue_id': body['p_issue'], 'user_id': self.identity.user_id,
                         'provider': body['p_provider'], 'model_id': body['p_model']}
                self.db.agents[agent['id']] = agent
            if any(r['agent_id'] == agent['id'] and r['status'] == 'running' for r in self.db.runs.values()):
                raise HTTPException(409, 'Already running')
            run = {'id': str(uuid4()), 'agent_id': agent['id'], 'message': body['p_message'], 'output': '',
                   'status': 'running', 'error': None, 'created_at': datetime.now(timezone.utc).isoformat()}
            self.db.runs[run['id']] = run
            return copy.deepcopy({'agent': agent, 'run': run})
        if resource == 'rpc/put_issue_agent_blob':
            if not self.allowed(body['p_agent']):
                raise HTTPException(403, 'Snapshot access denied')
            self.db.blobs[(body['p_agent'], body['p_key'])] = body['p_payload']
            return None
        if resource == 'issue_agents':
            candidates = [a for a in self.db.agents.values() if self.allowed(a['id'])]
        elif resource == 'issue_agent_runs':
            candidates = [r for r in self.db.runs.values() if self.allowed(r['agent_id'])]
        elif resource == 'issue_agent_blobs':
            candidates = [{'agent_id': a, 'key': k, 'payload': v} for (a, k), v in self.db.blobs.items() if self.allowed(a)]
        else:
            raise AssertionError(resource)
        for key, value in params.items():
            if isinstance(value, str) and value.startswith('eq.'):
                candidates = [row for row in candidates if str(row.get(key)) == value[3:]]
        if method == 'PATCH':
            for row in candidates:
                row.update(body)
        elif method == 'DELETE':
            for row in candidates:
                del self.db.blobs[(row['agent_id'], row['key'])]
        if params.get('order', '').startswith('created_at'):
            candidates.sort(key=lambda row: row['created_at'], reverse=True)
        offset = int(params.get('offset', 0))
        limit = int(params.get('limit', len(candidates)))
        return copy.deepcopy(candidates[offset:offset + limit])

    async def update_issue(self, issue_id, version, values):
        issue = await self.issue(issue_id)
        if version != issue['version']:
            raise HTTPException(409, 'Version conflict')
        issue.update(values, version=version + 1)
        self.db.issues[issue_id] = issue
        return issue

    async def create_issue(self, values):
        return values


#: Issue-scoped tools every issue chat agent carries.
ISSUE_AGENT_TOOLS = {
    'read_issue', 'update_issue', 'edit_issue', 'create_child', 'read_issue_context', 'link_issue',
    'save_work_product', 'add_workflow_to_description',
    'read_comments', 'add_comment',
    'list_learned_skills', 'use_skill', 'search_memory', 'memory',
    'http_request', 'understand_media',
    'render_ui', 'render_workflow', 'todo_write', 'journal', 'skills',
}


@pytest.fixture(autouse=True)
def isolated_offline_env(monkeypatch, tmp_path):
    from agent.api.core import teaching

    monkeypatch.setenv('TEACHING_STORAGE_DIR', str(tmp_path / 'teaching'))
    monkeypatch.setattr(teaching, '_service', None)
    monkeypatch.setattr(panel_storage, '_storage', InMemoryStorage())
    monkeypatch.setattr(issue_agents, '_CHAT_SERVICES', issue_agents.OrderedDict())
    monkeypatch.setattr(web_tools, 'hosted_web_clients', lambda: [])
    monkeypatch.setattr(web_tools, 'web_tools', lambda: [])
    monkeypatch.setattr(connections, 'connection_clients', lambda _uid: [])
    monkeypatch.setattr(mcp_apps, 'mcp_app_clients', lambda: [])
    monkeypatch.setattr(app_config, 'RON_RECOVERY_BASE_DELAY_S', 0.0)
    monkeypatch.setattr(app_config, 'RON_RECOVERY_MAX_DELAY_S', 0.0)


def _issue_selection(owner: Service, issue: dict) -> dict:
    return {
        'provider': 'openai',
        'model_id': 'offline',
        'issue_id': issue['id'],
        'project_id': issue['project_id'],
        'owner_id': owner.identity.user_id,
    }


def _runtime_for(model_factory, storage_map: dict[str, InMemoryStorage], identity: ProjectIdentity | None = None) -> PanelRuntimeManager:
    async def factory(*, user_id: str, session_id: str, selection: dict, options: dict, runtime_options: dict):
        if identity is not None:
            bind_issue_chat_identity(user_id, session_id, identity)
        provider = selection['provider']
        model_id = selection['model_id']
        model = model_factory(provider, model_id, hosted_tools=True)
        side = lambda _name: model_factory(provider, model_id, hosted_tools=False)
        return await asyncio.to_thread(
            create_issue_chat_agent,
            user_id=user_id,
            session_id=session_id,
            issue_id=selection['issue_id'],
            project_id=selection['project_id'],
            owner_id=selection['owner_id'],
            provider=provider,
            model_id=model_id,
            model=model,
            side_model_factory=side,
            options=options,
            **runtime_options,
        )

    return PanelRuntimeManager(
        factory=factory,
        storage_factory=lambda user: storage_map.setdefault(user, InMemoryStorage()),
        shutdown_timeout=0.5,
    )


def test_goal_uses_native_judge_and_revises_before_completion():
    class JudgeModel(OfflineModel):
        async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
            self.calls.append(messages)
            passed = len(self.calls) >= 2
            name = next(t['name'] for t in tool_specs if t['name'] == 'JudgeOutcome')
            yield {'messageStart': {'role': 'assistant'}}
            yield {'contentBlockStart': {'contentBlockIndex': 0, 'start': {'toolUse': {'toolUseId': str(uuid4()), 'name': name}}}}
            yield {'contentBlockDelta': {'contentBlockIndex': 0, 'delta': {'toolUse': {'input': json.dumps({'passed': passed, 'feedback': None if passed else 'Revise the description.'})}}}}
            yield {'contentBlockStop': {'contentBlockIndex': 0}}
            yield {'messageStop': {'stopReason': 'tool_use'}}

    async def scenario():
        db = Database()
        owner, issue_id = db.service()
        issue = await owner.issue(issue_id)
        worker, judge = OfflineModel('Description'), JudgeModel()
        runtime = _runtime_for(lambda *a, **k: worker if k['hosted_tools'] else judge, {}, owner.identity)
        try:
            session = await runtime.start(
                owner.identity.user_id,
                _issue_session_id(issue_id),
                'Write a complete description',
                selection=_issue_selection(owner, issue),
                options={'goal': 'Write a complete description'},
            )
            await asyncio.wait_for(session.wait(), 10)
            assert session.status == 'completed'
            assert len(worker.calls) == 2
            assert len(judge.calls) == 2
        finally:
            await runtime.shutdown()

    asyncio.run(scenario())


def test_issue_chat_agent_durable_restart_task_and_user_isolation():
    async def scenario():
        db = Database()
        owner, first = db.service()
        _, second = db.service(owner.identity.user_id)
        member, _ = db.service(issue=first)
        first_issue = await owner.issue(first)
        second_issue = await owner.issue(second)
        member_issue = await member.issue(first)
        models = []
        storages: dict[str, InMemoryStorage] = {}

        def model_factory(provider, model_id, **kwargs):
            assert kwargs == {'hosted_tools': True}
            model = OfflineModel('task reply')
            models.append(model)
            return model

        runtime = _runtime_for(model_factory, storages, owner.identity)
        session = await runtime.start(
            owner.identity.user_id, _issue_session_id(first), 'private-first',
            selection=_issue_selection(owner, first_issue),
        )
        await asyncio.wait_for(session.wait(), 10)
        assert session.status == 'completed'
        assert any('snapshot_latest' in key for key in await storages[owner.identity.user_id].list(''))
        from agent.api.core.deep_research_tools import DEEP_RESEARCH_TOOL_NAMES
        tool_names = {t['name'] for t in models[0].calls[0]['tools']}
        assert (ISSUE_AGENT_TOOLS | set(DEEP_RESEARCH_TOOL_NAMES)) <= tool_names
        assert 'a2a_client' not in tool_names, 'no external RON_A2A_AGENTS configured'
        assert not ({'shell', 'read', 'write', 'edit', 'subagent', 'graph', 'swarm'} & tool_names)
        await runtime.shutdown()

        restarted = _runtime_for(model_factory, storages, owner.identity)
        resumed = await restarted.start(
            owner.identity.user_id, _issue_session_id(first), 'second turn',
            selection=_issue_selection(owner, first_issue),
        )
        await asyncio.wait_for(resumed.wait(), 10)
        assert resumed.status == 'completed'
        assert 'private-first' in json.dumps(models[1].calls[0]['messages'])

        other_issue = await restarted.start(
            owner.identity.user_id, _issue_session_id(second), 'different-task',
            selection=_issue_selection(owner, second_issue),
        )
        await asyncio.wait_for(other_issue.wait(), 10)
        assert 'private-first' not in json.dumps(models[2].calls[0]['messages'])

        assert await restarted.get(member.identity.user_id, _issue_session_id(first)) is None
        other_user = await restarted.start(
            member.identity.user_id, _issue_session_id(first), 'different-user',
            selection=_issue_selection(member, member_issue),
        )
        await asyncio.wait_for(other_user.wait(), 10)
        assert 'private-first' not in json.dumps(models[3].calls[0]['messages'])
        await restarted.shutdown()

    asyncio.run(scenario())


def test_a_model_failure_respawns_the_task_agent_on_the_same_session():
    class TransientFailure(RuntimeError):
        status_code = 503

    class FailingModel(OfflineModel):
        async def stream(self, messages, tool_specs=None, system_prompt=None, **kwargs):
            self.calls.append({"messages": list(messages), "tools": tool_specs or [], "prompt": system_prompt})
            raise TransientFailure("503 Service Unavailable")
            yield  # pragma: no cover

    async def scenario():
        db = Database()
        owner, issue_id = db.service()
        issue = await owner.issue(issue_id)
        models = []

        def model_factory(provider, model_id, **kwargs):
            model = FailingModel() if not models else OfflineModel('task reply')
            models.append(model)
            return model

        runtime = _runtime_for(model_factory, {}, owner.identity)
        try:
            session = await runtime.start(
                owner.identity.user_id, _issue_session_id(issue_id), 'finish the task',
                selection=_issue_selection(owner, issue),
            )
            await asyncio.wait_for(session.wait(), 10)
            assert session.status == 'completed'
            assert len(models) == 2
            sent = json.dumps(models[1].calls[0]['messages'])
            assert sent.count('finish the task') == 1
            assert describe(TransientFailure('503 Service Unavailable')) in sent
        finally:
            await runtime.shutdown()

    asyncio.run(scenario())


def test_concurrency_cancel_and_interrupted_recovery():
    async def scenario():
        db = Database()
        owner, issue_id = db.service()
        issue = await owner.issue(issue_id)
        entered, release = asyncio.Event(), asyncio.Event()
        runtime = _runtime_for(lambda *a, **k: OfflineModel(entered=entered, release=release), {}, owner.identity)
        session_id = _issue_session_id(issue_id)
        try:
            session = await runtime.start(
                owner.identity.user_id, session_id, 'blocked',
                selection=_issue_selection(owner, issue),
            )
            await asyncio.wait_for(entered.wait(), 5)
            with pytest.raises(RuntimeConflict):
                await runtime.start(
                    owner.identity.user_id, session_id, 'duplicate',
                    selection=_issue_selection(owner, issue),
                )
            assert (await runtime.snapshot(owner.identity.user_id, session_id))['status'] == 'running'
            await asyncio.wait_for(runtime.cancel(owner.identity.user_id, session_id), 5)
            release.set()
            await asyncio.wait_for(session.wait(), 5)
            assert session.status == 'cancelled'
        finally:
            await runtime.shutdown()

    asyncio.run(scenario())


def test_scope_tools_deny_completion_cross_task_and_stale_versions():
    async def scenario():
        db = Database()
        owner, issue = db.service()
        tools = {t.tool_name: t for t in issue_tools(owner, await owner.issue(issue))}
        for values in [{'status': 'done'}, {'project_id': str(uuid4())}, {'assignees': []}, {'parent_id': None}]:
            _, result = await call_tool(tools['update_issue'], {'version': 1, 'values': values})
            assert result['status'] == 'error'
        await call_tool(tools['update_issue'], {'version': 1, 'values': {'description': 'Saved'}})
        assert db.issues[issue]['description'] == 'Saved'
        _, edited = await call_tool(tools['edit_issue'], {'version': 2, 'values': {'description': 'Edited'}})
        assert edited['status'] == 'success'
        _, attachment = await call_tool(tools['save_work_product'], {'version': 3, 'title': 'Research',
            'content': 'Persistent findings', 'source_url': 'https://example.com', 'image_urls': ['https://example.com/preview.png']})
        assert attachment['status'] == 'success'
        assert db.issues[issue]['work_products'][0]['content'] == 'Persistent findings'
        for values in [{'version': 3, 'title': 'Stale', 'content': 'overwrite'},
                       {'version': 4, 'title': 'Unsafe', 'content': 'x', 'image_urls': ['javascript:alert(1)']}]:
            _, result = await call_tool(tools['save_work_product'], values)
            assert result['status'] == 'error'
        assert len(db.issues[issue]['work_products']) == 1
        _, child = await call_tool(tools['create_child'], {'type': 'subtask', 'title': 'Bound child'})
        assert child['status'] == 'success'
        assert 'backlog' in json.dumps(child) and 'medium' in json.dumps(child)
        assert issue in json.dumps(child)
        _, result = await call_tool(tools['update_issue'], {'version': 1, 'values': {'description': 'Stale'}})
        assert result['status'] == 'error'
        db.access.clear()
        _, result = await call_tool(tools['read_issue'], {})
        assert result['status'] == 'error'
        _, result = await call_tool(tools['create_child'], {'type': 'subtask', 'title': 'No access'})
        assert result['status'] == 'error'

    asyncio.run(scenario())


def test_storage_failure_cannot_report_completed(monkeypatch):
    async def scenario():
        db = Database()
        owner, issue_id = db.service()
        issue = await owner.issue(issue_id)
        failing_storage = InMemoryStorage()

        async def fail(*args, **kwargs):
            raise RuntimeError('Storage offline')

        monkeypatch.setattr(failing_storage, 'write', fail)
        runtime = _runtime_for(
            lambda *a, **k: OfflineModel(),
            {owner.identity.user_id: failing_storage},
            owner.identity,
        )
        try:
            session = await runtime.start(
                owner.identity.user_id, _issue_session_id(issue_id), 'test',
                selection=_issue_selection(owner, issue),
            )
            await asyncio.wait_for(session.wait(), 5)
            assert session.status == 'failed'
        finally:
            await runtime.shutdown()

    asyncio.run(scenario())


def test_issue_chat_identity_refresh_updates_active_service():
    db = Database()
    owner, issue_id = db.service()
    session_id = _issue_session_id(issue_id)
    bind_issue_chat_identity(owner.identity.user_id, session_id, owner.identity)
    service = issue_chat_service(owner.identity.user_id, session_id)
    assert service.identity.token == 'user-jwt'
    refreshed = replace(owner.identity, token='refreshed-jwt')
    bind_issue_chat_identity(owner.identity.user_id, session_id, refreshed)
    assert issue_chat_service(owner.identity.user_id, session_id) is service
    assert service.identity.token == 'refreshed-jwt'


def test_issue_agent_routes_require_identity_and_reject_scope_inputs(monkeypatch):
    async def scenario():
        db = Database()
        owner, issue_id = db.service()
        monkeypatch.setattr(projects_endpoint, 'ProjectService', lambda identity: Service(db, identity.user_id))
        app = FastAPI()
        app.include_router(router)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
            path = f'/projects/issues/{issue_id}/agent'
            assert (await client.get(path)).status_code == 401
            assert (await client.post(path + '/messages', json={'message': 'Hello'})).status_code == 401
            assert (await client.post(path + '/cancel')).status_code == 401
            app.dependency_overrides[project_identity] = lambda: owner.identity
            for extra in ['context_id', 'user_id', 'agent_id', 'tools', 'provider']:
                assert (await client.post(path + '/messages', json={'message': 'Hello', extra: 'forged'})).status_code == 422
            assert (await client.post(path + '/messages', json={'message': ' '})).status_code == 422
            assert (await client.get(path)).status_code == 503

    asyncio.run(scenario())


def test_cancel_before_agent_build_and_closed_runtime():
    async def scenario():
        db = Database()
        owner, issue_id = db.service()
        issue = await owner.issue(issue_id)
        models = []

        def build(*a, **k):
            model = OfflineModel()
            models.append(model)
            return model

        runtime = _runtime_for(build, {}, owner.identity)
        session_id = _issue_session_id(issue_id)
        session = await runtime.start(
            owner.identity.user_id, session_id, 'Cancel before invocation',
            selection=_issue_selection(owner, issue),
        )
        await runtime.cancel(owner.identity.user_id, session_id)
        await asyncio.wait_for(session.wait(), 5)
        assert session.status == 'cancelled'
        assert not models or not models[0].calls
        await runtime.shutdown()
        with pytest.raises(RuntimeConflict, match='shut down'):
            await runtime.start(
                owner.identity.user_id, session_id, 'No new runs',
                selection=_issue_selection(owner, issue),
            )

    asyncio.run(scenario())


def test_revocation_blocks_history_cancel_and_new_runs(monkeypatch):
    async def scenario():
        db = Database()
        owner, issue_id = db.service()
        monkeypatch.setattr(projects_endpoint, 'ProjectService', lambda identity: Service(db, identity.user_id))
        runtime = _runtime_for(lambda *a, **k: OfflineModel(), {}, owner.identity)
        app = FastAPI()
        app.include_router(router)
        app.state.panel_runtime = runtime
        app.dependency_overrides[project_identity] = lambda: owner.identity
        db.access.clear()
        try:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
                path = f'/projects/issues/{issue_id}/agent'
                assert (await client.get(path)).status_code == 404
                assert (await client.post(path + '/messages', json={'message': 'Denied'})).status_code == 404
                assert (await client.post(path + '/cancel')).status_code == 404
            assert not db.agents and not runtime._sessions
        finally:
            await runtime.shutdown()

    asyncio.run(scenario())


def test_database_snapshot_bytes_and_namespace_isolation():
    async def scenario():
        db = Database()
        owner, issue = db.service()
        record = await owner.request('POST', 'rpc/start_issue_agent_run', body={
            'p_issue': issue, 'p_provider': 'openai', 'p_model': 'offline', 'p_message': 'test'})
        storage = IssueAgentStorage(owner, record['agent']['id'])
        await storage.write('snapshots/one', b'\x00\xffnative-bytes')
        await storage.write('other/two', b'two')
        assert await storage.read('snapshots/one') == b'\x00\xffnative-bytes'
        assert await storage.list('snapshots/') == ['snapshots/one']
        await storage.delete('snapshots/one')
        assert await storage.read('snapshots/one') is None
        with pytest.raises(Exception, match="'..' path segments are not allowed"):
            await storage.write('../escape', b'bad')
        member, _ = db.service(issue=issue)
        other = IssueAgentStorage(member, record['agent']['id'])
        assert await other.read('other/two') is None
        with pytest.raises(HTTPException):
            await other.write('other/two', b'injection')

    asyncio.run(scenario())
