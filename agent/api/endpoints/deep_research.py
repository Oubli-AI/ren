"""Deep Research endpoints (loopback-only): status, runs, their events as SSE, workspace files.

Like ``/build``, ``/memory``, ``/teaching``, and ``/tools/repairs``, every ``/deep-research`` route
is strictly loopback-only and MUST NEVER be added to ``RON_NGROK_ALLOW_PATHS``.
"""

from __future__ import annotations

import hashlib
import json
import mimetypes
import re
from pathlib import Path, PurePosixPath
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, field_validator

from agent.api.core import config as app_config
from agent.api.core import deep_research, podcast, rooms
from agent.api.core.projects import ProjectIdentity, project_identity
from agent.rooms.cast import Kind


def require_loopback(request: Request) -> None:
    """Reject any non-loopback caller with HTTP 403."""
    host = request.client.host if request.client else ""
    if host not in ("127.0.0.1", "::1", "localhost", "testclient"):
        raise HTTPException(status_code=403, detail="deep-research is a loopback-only surface")


router = APIRouter(prefix="/deep-research", dependencies=[Depends(require_loopback)])

_ARTIFACT_MEDIA_TYPES: dict[str, str] = {
    ".pdf": "application/pdf",
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".cjs": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
    ".markdown": "text/markdown; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".map": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".ico": "image/x-icon",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
    ".ttf": "font/ttf",
    ".otf": "font/otf",
    ".txt": "text/plain; charset=utf-8",
}


def _artifact_media_type(file_path: Path) -> str:
    ext = file_path.suffix.lower()
    if ext in _ARTIFACT_MEDIA_TYPES:
        return _ARTIFACT_MEDIA_TYPES[ext]
    guessed, _ = mimetypes.guess_type(file_path.name)
    return guessed or "application/octet-stream"


def _content_disposition_attachment(filename: str) -> str:
    ascii_safe = "".join(ch if 32 <= ord(ch) < 127 and ch not in ('"', "\\") else "_" for ch in filename) or "artifact"
    encoded = quote(filename, safe="")
    if encoded == ascii_safe:
        return f'attachment; filename="{ascii_safe}"'
    return f"attachment; filename=\"{ascii_safe}\"; filename*=UTF-8''{encoded}"


class StartDeepResearchRequest(BaseModel):
    query: str
    user_id: str = "default"
    context: str = ""
    depth: deep_research.ResearchDepth = deep_research.DEFAULT_DEPTH
    #: What the run makes, in any combination; ``outcome`` is what an app that offers one sends.
    outcomes: list[deep_research.Outcome] = []
    outcome: deep_research.Outcome = deep_research.DEFAULT_OUTCOME
    provider: str | None = None
    model_id: str | None = None
    reasoning_effort: str | None = None

    @field_validator("query")
    @classmethod
    def _validate_query(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("query must not be empty")
        return cleaned

    @field_validator("depth", mode="before")
    @classmethod
    def _legacy_depth(cls, value: object) -> object:
        """A depth sent under an earlier name (``ultra``) as the level it is now."""
        return deep_research.LEGACY_DEPTHS.get(value, value) if isinstance(value, str) else value


@router.get("/status")
async def get_deep_research_status() -> dict[str, object]:
    """Whether Squad is on, the default model, the depths, the outcomes and what each of the others needs."""
    selection = deep_research.resolve_selection()
    return {
        "available": app_config.deep_research_enabled(),
        "default_selection": {
            "provider": selection[0] if selection else None,
            "model_id": selection[1] if selection else None,
            "reasoning_effort": None,
        },
        "depths": list(deep_research.VALID_DEPTHS),
        "outcomes": list(deep_research.available_outcomes()),
        "unavailable": deep_research.unavailable_outcomes(),
        "live_rooms": app_config.livekit_configured() and bool(app_config.DEEPGRAM_API_KEY),
    }


@router.post("/runs")
async def start_deep_research_run(body: StartDeepResearchRequest) -> deep_research.RunMeta:
    """Start a run in the background and return its meta."""
    if not app_config.deep_research_enabled():
        raise HTTPException(status_code=503, detail="Squad is disabled")
    try:
        return await deep_research.start_run(
            user_id=body.user_id.strip() or "default",
            query=body.query,
            context=body.context.strip(),
            depth=body.depth,
            outcomes=body.outcomes or [body.outcome],
            provider=body.provider or None,
            model_id=body.model_id or None,
            reasoning_effort=body.reasoning_effort or None,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@router.get("/runs")
async def list_deep_research_runs(user_id: str = "default") -> dict[str, list[deep_research.RunMeta]]:
    """The user's runs, newest first."""
    return {"runs": await deep_research.list_runs(user_id=user_id)}


@router.get("/runs/{session_id}", response_model=None)
async def get_deep_research_run(
    session_id: str, response: Response, user_id: str = "default",
    if_none_match: Annotated[str | None, Header()] = None,
) -> deep_research.JsonDict | Response:
    """The run's meta, its events and its workspace files (404 when unknown). The browser keeps its copy and only asks
    whether it is still the same (https://developer.mozilla.org/docs/Web/HTTP/Guides/Caching#force_revalidation)."""
    run = await deep_research.get_run(user_id=user_id, session_id=session_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Deep Research run not found")
    # Events are only ever added, so their number stands for them.
    version = hashlib.sha256(json.dumps({**run, "events": len(run["events"])}, sort_keys=True).encode()).hexdigest()
    headers = {"Cache-Control": "private, no-cache", "ETag": f'"{version}"'}
    if if_none_match == headers["ETag"]:
        return Response(status_code=304, headers=headers)
    response.headers.update(headers)
    return run


@router.get("/runs/{session_id}/artifacts/{artifact_path:path}")
async def get_deep_research_artifact(session_id: str, artifact_path: str, download: bool = False) -> FileResponse:
    """A file from the run's workspace, inline unless ``download`` is set; a folder serves its index.html."""
    root = deep_research.artifacts_dir(session_id).resolve()
    if "\\" in artifact_path or ".." in PurePosixPath(artifact_path).parts:
        raise HTTPException(status_code=404, detail="Deep Research artifact not found")
    resolved = (root / artifact_path).resolve()
    if resolved.is_dir():
        resolved = resolved / "index.html"
    if not resolved.is_relative_to(root) or not resolved.is_file():
        raise HTTPException(status_code=404, detail="Deep Research artifact not found")
    headers = {"Cache-Control": "no-cache"}
    if download:
        headers["Content-Disposition"] = _content_disposition_attachment(resolved.name)
    return FileResponse(resolved, media_type=_artifact_media_type(resolved), headers=headers)


@router.get("/characters/{name}.glb")
async def get_squad_character(name: str) -> FileResponse:
    """The 3D model of someone on Squad's stage."""
    if name not in podcast.CHARACTERS:
        raise HTTPException(status_code=404, detail="No such character")
    return FileResponse(podcast.CHARACTER_FILES / f"{name}.glb", media_type="model/gltf-binary",
                        headers={"Cache-Control": "private, max-age=31536000, immutable"})


@router.get("/runs/{session_id}/events")
async def stream_deep_research_events(
    session_id: str,
    user_id: str = "default",
    after: Annotated[int | None, Query(ge=0)] = None,
    last_event_id: Annotated[str | None, Header()] = None,
) -> StreamingResponse:
    """The run's events as SSE, from position ``after`` (or ``Last-Event-ID``), then ``event: run``."""
    if await deep_research.get_run(user_id=user_id, session_id=session_id) is None:
        raise HTTPException(status_code=404, detail="Deep Research run not found")
    cursor = after if after is not None else int(last_event_id) if last_event_id and last_event_id.isdigit() else 0
    return StreamingResponse(
        deep_research.stream_events(user_id=user_id, session_id=session_id, after=cursor),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/runs/{session_id}/document")
async def get_deep_research_document(
    session_id: str, user_id: str = "default", sheet: bool = False
) -> dict[str, object]:
    """The report, or with ``sheet`` the spreadsheet, as a Document's title and content, and the Document it was saved
    as (404 while there is none)."""
    document = await deep_research.report_document(user_id=user_id, session_id=session_id, sheet=sheet)
    if document is None:
        raise HTTPException(status_code=404, detail="Deep Research report not found")
    return document


class ReportDocument(BaseModel):
    document_id: str
    sheet: bool = False


@router.post("/runs/{session_id}/document")
async def set_deep_research_document(
    session_id: str, body: ReportDocument, user_id: str = "default"
) -> deep_research.RunMeta:
    """Record the Document the renderer saved the report or the spreadsheet as."""
    meta = await deep_research.set_report_document(user_id=user_id, session_id=session_id,
                                                   document_id=body.document_id, sheet=body.sheet)
    if meta is None:
        raise HTTPException(status_code=404, detail="Deep Research run not found")
    return meta


def _room_pass(room: rooms.RoomPass | None) -> rooms.RoomPass:
    if room is None:
        raise HTTPException(status_code=404, detail="This run has no room to join")
    return room


def _live_rooms() -> None:
    if not app_config.livekit_configured():
        raise HTTPException(status_code=503, detail="Live rooms need a LiveKit account")


class JoinRoom(BaseModel):
    name: str


@router.post("/runs/{session_id}/rooms/{kind}", dependencies=[Depends(_live_rooms)])
async def join_deep_research_room(
    session_id: str, kind: Kind, body: JoinRoom, user_id: str = "default"
) -> rooms.RoomPass:
    """The owner's pass to one of the run's rooms."""
    return _room_pass(await deep_research.join_room(
        user_id=user_id, session_id=session_id, kind=kind, identity=user_id, name=body.name.strip()))


class Guest(BaseModel):
    email: str
    #: The owner's name, as the invitation says it.
    invited_by: str = ""

    @field_validator("email")
    @classmethod
    def _address(cls, value: str) -> str:
        address = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", address):
            raise ValueError("That isn't an email address")
        return address


@router.post("/runs/{session_id}/guests")
async def invite_deep_research_guest(session_id: str, body: Guest, user_id: str = "default") -> deep_research.RunMeta:
    """Invite an Oubli user to the run's rooms: they show in their Squad when they are signed in with that address."""
    meta = await deep_research.set_guest(user_id=user_id, session_id=session_id, email=body.email,
                                         invited_by=body.invited_by.strip() or "Someone")
    if meta is None:
        raise HTTPException(status_code=404, detail="Deep Research run not found")
    return meta


@router.delete("/runs/{session_id}/guests/{email}")
async def remove_deep_research_guest(session_id: str, email: str, user_id: str = "default") -> deep_research.RunMeta:
    """Take an invitation back."""
    meta = await deep_research.set_guest(user_id=user_id, session_id=session_id, email=email, invited_by=None)
    if meta is None:
        raise HTTPException(status_code=404, detail="Deep Research run not found")
    return meta


async def _account(identity: Annotated[ProjectIdentity, Depends(project_identity)]) -> ProjectIdentity:
    if identity.guest or not identity.email:
        raise HTTPException(status_code=401, detail="Sign in to Oubli to join a room")
    return identity


@router.get("/invitations")
async def list_deep_research_invitations(
    account: Annotated[ProjectIdentity, Depends(_account)],
) -> dict[str, list[rooms.OpenInvitation]]:
    """The runs the signed-in account was invited to, each with the rooms it has."""
    return {"invitations": [
        {**invitation, "rooms": rooms.shared_rooms(deep_research.artifacts_dir(invitation["session_id"]))}
        for invitation in await rooms.invitations(account.email)]}


@router.post("/invitations/{session_id}/rooms/{kind}", dependencies=[Depends(_live_rooms)])
async def join_invited_room(
    session_id: str, kind: Literal["screening", "round_table"], body: JoinRoom, account: Annotated[ProjectIdentity, Depends(_account)]
) -> rooms.RoomPass:
    """An invited account's pass to one of the run's rooms (404 without an invitation)."""
    invitation = next((item for item in await rooms.invitations(account.email) if item["session_id"] == session_id), None)
    return _room_pass(None if invitation is None else await deep_research.join_room(
        user_id=invitation["owner"], session_id=session_id, kind=kind, identity=account.user_id,
        name=body.name.strip() or account.email.split("@")[0]))


class SteerRequest(BaseModel):
    #: The agent to message, as the run's events name it: empty for the lead, ``subagent``, or a node's id.
    agent: str = ""
    message: str


@router.post("/runs/{session_id}/steer")
async def steer_deep_research_run(session_id: str, body: SteerRequest, user_id: str = "default") -> dict[str, object]:
    """Send a message to one running agent of the run (404 when unknown, 409 when it has finished)."""
    try:
        event = await deep_research.steer_run(user_id=user_id, session_id=session_id, agent=body.agent,
                                              message=body.message)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if event is None:
        raise HTTPException(status_code=404, detail="Deep Research run not found")
    return event


class ApprovalAnswer(BaseModel):
    response: Literal["yes", "no"]


@router.post("/runs/{session_id}/approvals/{approval_id}")
async def answer_deep_research_approval(
    session_id: str, approval_id: str, body: ApprovalAnswer, user_id: str = "default",
) -> dict[str, str]:
    """Answer an agent that waits for the user's yes (404 without the run)."""
    if not await deep_research.answer_approval(user_id=user_id, session_id=session_id, approval_id=approval_id,
                                               response=body.response):
        raise HTTPException(status_code=404, detail="Deep Research run not found")
    return {"id": approval_id, "response": body.response}


@router.post("/runs/{session_id}/cancel")
async def cancel_deep_research_run(session_id: str, user_id: str = "default") -> deep_research.RunMeta:
    """Cancel an active run (404 when unknown)."""
    meta = await deep_research.cancel_run(user_id=user_id, session_id=session_id)
    if meta is None:
        raise HTTPException(status_code=404, detail="Deep Research run not found")
    return meta


@router.delete("/runs/{session_id}")
async def delete_deep_research_run(session_id: str, user_id: str = "default") -> dict[str, object]:
    """Delete a run, its events and its workspace (404 when unknown)."""
    if not await deep_research.delete_run(user_id=user_id, session_id=session_id):
        raise HTTPException(status_code=404, detail="Deep Research run not found")
    return {"deleted": True, "session_id": session_id}
