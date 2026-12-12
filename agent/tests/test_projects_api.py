"""Offline contract tests. Database RLS/concurrency require separate live acceptance tests."""
import asyncio
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
from fastapi import FastAPI

from agent.api.core.projects import RON_ASSIGNEE_ID, ProjectIdentity, ProjectService, project_identity
from agent.api.endpoints.projects import router


def test_projects_require_bearer_identity():
    async def scenario():
        app = FastAPI()
        app.include_router(router)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get('/projects')
            assert response.status_code == 401
    asyncio.run(scenario())


def test_relationship_delete_requires_confirmed_row(monkeypatch):
    async def scenario():
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[project_identity] = lambda: ProjectIdentity(str(uuid4()), 'token', 'https://offline.invalid', 'public')
        request = AsyncMock(return_value=[])
        monkeypatch.setattr(ProjectService, 'request', request)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            link_id = str(uuid4())
            assert (await client.delete(f'/projects/links/{link_id}')).status_code == 409
            request.return_value = [{'id': link_id}]
            assert (await client.delete(f'/projects/links/{link_id}')).json() == {'deleted': True}
    asyncio.run(scenario())


def test_database_transport_forwards_user_jwt_without_retry(monkeypatch):
    async def scenario():
        calls = []
        identity = ProjectIdentity(str(uuid4()), 'user-jwt', 'https://offline.invalid', 'public-key')

        def respond(request):
            calls.append(request)
            assert request.headers['authorization'] == 'Bearer user-jwt'
            assert request.headers['apikey'] == 'public-key'
            return httpx.Response(503, json={'message': 'Unavailable'})

        original_client = httpx.AsyncClient
        monkeypatch.setattr(httpx, 'AsyncClient', lambda **kwargs: original_client(
            transport=httpx.MockTransport(respond), **kwargs))
        from fastapi import HTTPException
        try:
            await ProjectService(identity).request('POST', 'projects', body={'name': 'Test'})
        except HTTPException as error:
            assert error.status_code == 503
        else:
            raise AssertionError('Failed write must not report success')
        assert len(calls) == 1
    asyncio.run(scenario())


def test_project_contracts_and_version_conflicts(monkeypatch):
    async def scenario():
        identity = ProjectIdentity(str(uuid4()), 'user-token', 'https://offline.invalid', 'public-key')
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[project_identity] = lambda: identity
        request = AsyncMock(return_value=[{'id': str(uuid4()), 'version': 1}])
        monkeypatch.setattr(ProjectService, 'request', request)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post('/projects', json={'name': 'Test', 'key': 'TEST'})
            assert response.status_code == 200
            body = request.call_args.kwargs['body']
            assert body['key'] == body['project_key'] == 'TEST'
            assert body['user_id'] == body['owner_id'] == identity.user_id
            request.reset_mock()
            response = await client.post('/projects', json={'name': 'Test', 'key': 'TEST', 'user_id': str(uuid4())})
            assert response.status_code == 422
            request.assert_not_awaited()

            issue_id = str(uuid4())
            response = await client.patch(f'/projects/issues/{issue_id}', json={'version': 4, 'due_date': None})
            assert response.status_code == 200
            assert request.call_args.kwargs['params'] == {'id': f'eq.{issue_id}', 'version': 'eq.4'}
            assert request.call_args.kwargs['body'] == {'due_date': None}
            for field in ['number', 'project_id', 'created_by', 'id']:
                response = await client.patch(f'/projects/issues/{issue_id}', json={'version': 4, field: str(uuid4())})
                assert response.status_code == 422
            request.return_value = []
            response = await client.patch(f'/projects/issues/{issue_id}', json={'version': 4, 'title': 'Stale'})
            assert response.status_code == 409
            response = await client.patch(f'/projects/{uuid4()}', json={'version': 4, 'name': 'Stale'})
            assert response.status_code == 409
    asyncio.run(scenario())


def test_collection_reads_are_paginated_without_owner_filter(monkeypatch):
    async def scenario():
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[project_identity] = lambda: ProjectIdentity(str(uuid4()), 'token', 'https://offline.invalid', 'public')
        request = AsyncMock(return_value=[])
        monkeypatch.setattr(ProjectService, 'request', request)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            for path, table in [('', 'projects'), ('/links', 'issue_links'), ('/activity', 'activity_log')]:
                response = await client.get(f'/projects{path}?offset=200&limit=200')
                assert response.status_code == 200
                assert request.call_args.args == ('GET', table)
                params = request.call_args.kwargs['params']
                assert params['offset'] == 200 and params['limit'] == 200
                assert 'user_id' not in params
            assert (await client.get('/projects?limit=501')).status_code == 422
            assert (await client.get('/projects?offset=-1')).status_code == 422
    asyncio.run(scenario())


def test_assignees_limited_to_signed_in_user_and_ron(monkeypatch):
    async def scenario():
        identity = ProjectIdentity(str(uuid4()), 'user-token', 'https://offline.invalid', 'public-key')
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[project_identity] = lambda: identity
        request = AsyncMock(return_value=[{'id': str(uuid4()), 'version': 1}])
        monkeypatch.setattr(ProjectService, 'request', request)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            project_id, issue_id = str(uuid4()), str(uuid4())
            allowed = [identity.user_id, RON_ASSIGNEE_ID]
            create = {'project_id': project_id, 'type': 'task', 'title': 'T'}
            assert (await client.post('/projects/issues', json={**create, 'assignees': allowed})).status_code == 200
            assert (await client.patch(f'/projects/issues/{issue_id}', json={'version': 1, 'assignees': allowed})).status_code == 200
            assert (await client.patch(f'/projects/issues/{issue_id}', json={'version': 1, 'assignees': []})).status_code == 200
            request.reset_mock()
            stranger = [str(uuid4())]
            assert (await client.post('/projects/issues', json={**create, 'assignees': stranger})).status_code == 422
            assert (await client.patch(f'/projects/issues/{issue_id}', json={'version': 1, 'assignees': stranger})).status_code == 422
            request.assert_not_awaited()
    asyncio.run(scenario())



def test_project_history_pages_newest_first_and_returns_oldest_first_transitions(monkeypatch):
    import json as jsonlib
    from agent.api.endpoints import projects as endpoints

    async def scenario():
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[project_identity] = lambda: ProjectIdentity(str(uuid4()), 'token', 'https://offline.invalid', 'public')
        project_id, issue_id = str(uuid4()), str(uuid4())

        def audit(minute, **row):
            value = {'id': issue_id, 'status': 'backlog', 'estimate': None, 'type': 'task', 'title': 'T', **row}
            return {'issue_id': issue_id, 'timestamp': f'2026-11-01T10:{minute:02d}:00+00:00', 'new_value': jsonlib.dumps(value)}

        # Newest first, exactly as `order=timestamp.desc,id.desc` returns them.
        log = [audit(5, status='done', estimate=2), audit(4, status='in-progress', estimate=2, title='Renamed'),
               audit(3, status='in-progress', estimate=2), audit(2, status='in-progress'),
               {'issue_id': None, 'timestamp': '2026-11-01T10:01:30+00:00', 'new_value': '{}'},
               {'issue_id': issue_id, 'timestamp': '2026-11-01T10:01:10+00:00', 'new_value': 'not json'},
               audit(1)]
        calls = []

        async def request(self, method, table, *, params=None, body=None):
            calls.append((table, params))
            if table == 'projects':
                return [{'id': project_id}]
            offset, limit = params['offset'], params['limit']
            return log[offset:offset + limit]

        monkeypatch.setattr(ProjectService, 'request', request)
        monkeypatch.setattr(endpoints, 'HISTORY_PAGE', 3)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            body = (await client.get(f'/projects/{project_id}/history')).json()
            assert [(t['status'], t['estimate']) for t in body['transitions']] == [
                ('backlog', None), ('in-progress', None), ('in-progress', 2.0), ('done', 2.0)]
            assert body['transitions'][0]['at'] == 1793527260000 and body['truncated'] is False
            assert body['rows_read'] == len(log)
            pages = [params for table, params in calls if table == 'activity_log']
            assert all(p['project_id'] == f'eq.{project_id}' and p['order'] == 'timestamp.desc,id.desc' for p in pages)
            assert [p['offset'] for p in pages] == [0, 3, 6, 7]  # stops on an empty page, not a short one

            calls.clear()
            monkeypatch.setattr(endpoints, 'HISTORY_MAX_ROWS', 4)
            body = (await client.get(f'/projects/{project_id}/history')).json()
            # The newest four rows are kept; one more exists, so the history is reported as truncated.
            assert body['truncated'] is True and body['rows_read'] == 4
            assert [(t['status'], t['estimate']) for t in body['transitions']] == [('in-progress', None), ('in-progress', 2.0), ('done', 2.0)]
            assert body['since'] == 1793527320000

        async def hidden(self, method, table, *, params=None, body=None):
            return []

        monkeypatch.setattr(ProjectService, 'request', hidden)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            assert (await client.get(f'/projects/{project_id}/history')).status_code == 404
    asyncio.run(scenario())


def test_project_identity_uses_native_supabase_get_claims_jwks(monkeypatch):
    import base64
    import json as jsonlib
    import time
    import pytest
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
    from fastapi import HTTPException
    from starlette.requests import Request
    from agent.api.core import projects as projects_core
    from agent.api.core import provider_clients

    def _b64u(raw: bytes) -> str:
        return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

    priv = ec.generate_private_key(ec.SECP256R1())
    pub = priv.public_key().public_numbers()
    kid = "test-es256-kid"
    jwk = {
        "kty": "EC", "crv": "P-256", "alg": "ES256", "use": "sig", "kid": kid,
        "x": _b64u(pub.x.to_bytes(32, "big")),
        "y": _b64u(pub.y.to_bytes(32, "big")),
    }

    def _sign_es256(sub: str, exp: int) -> str:
        header = _b64u(jsonlib.dumps({"alg": "ES256", "typ": "JWT", "kid": kid}).encode())
        payload = _b64u(jsonlib.dumps({"sub": sub, "exp": exp, "role": "authenticated"}).encode())
        der = priv.sign(f"{header}.{payload}".encode(), ec.ECDSA(hashes.SHA256()))
        r, s = decode_dss_signature(der)
        sig = _b64u(r.to_bytes(32, "big") + s.to_bytes(32, "big"))
        return f"{header}.{payload}.{sig}"

    def _req(token: str) -> Request:
        return Request({"type": "http", "headers": [(b"authorization", f"Bearer {token}".encode())]})

    expected_uid = str(uuid4())
    jwks_calls = 0
    user_calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal jwks_calls, user_calls
        if request.url.path == "/auth/v1/.well-known/jwks.json":
            jwks_calls += 1
            return httpx.Response(200, json={"keys": [jwk]})
        if request.url.path == "/auth/v1/user":
            user_calls += 1
            return httpx.Response(200, json={
                "id": expected_uid, "aud": "authenticated",
                "app_metadata": {}, "user_metadata": {}, "created_at": "2026-01-01T00:00:00Z",
            })
        return httpx.Response(404)

    async def scenario():
        monkeypatch.setenv("SUPABASE_URL", "https://supabase.offline.invalid")
        monkeypatch.setenv("SUPABASE_ANON_KEY", "pub-key")

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as fake_http:
            monkeypatch.setattr(provider_clients, "shared_http_client", lambda: fake_http)
            valid = _sign_es256(expected_uid, int(time.time()) + 3600)
            first = await projects_core.project_identity(_req(valid))
            second = await projects_core.project_identity(_req(valid))
            assert first.user_id == expected_uid and second.user_id == expected_uid
            # Native Supabase SDK caches JWKS and verifies ES256 locally with 0 /user calls.
            assert jwks_calls == 1 and user_calls == 0

            expired = _sign_es256(expected_uid, int(time.time()) - 10)
            with pytest.raises(HTTPException) as exc:
                await projects_core.project_identity(_req(expired))
            assert exc.value.status_code == 401

            # Legacy symmetric HS256 JWT falls back natively to /auth/v1/user inside Supabase SDK.
            hs256 = (
                f"{_b64u(b'{\"alg\":\"HS256\",\"typ\":\"JWT\"}')}."
                f"{_b64u(jsonlib.dumps({'sub': expected_uid, 'exp': int(time.time()) + 3600}).encode())}.sig"
            )
            fallback = await projects_core.project_identity(_req(hs256))
            assert fallback.user_id == expected_uid and user_calls == 1

    asyncio.run(scenario())
