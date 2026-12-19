"""Projects API: verified Supabase identity and one shared mutation path."""
import base64
import json
from datetime import datetime, timezone
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from agent.api.core import document_export
from agent.api.core.document_export import ExportFormat
from agent.api.core.grid import XLSX_MEDIA_TYPE, GridCell, grid_xlsx, normalize_grid
from agent.api.core.grid_bots import saved
from agent.api.core.projects import ProjectIdentity, ProjectService, project_identity

router = APIRouter(prefix="/projects")
Identity = Annotated[ProjectIdentity, Depends(project_identity)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProjectCreate(StrictModel):
    name: str = Field(min_length=1, max_length=200)
    key: str = Field(pattern=r"^[A-Z][A-Z0-9]{1,11}$")
    type: str = "software-development"
    summary: str = ""


class ProjectUpdate(StrictModel):
    version: int = Field(ge=1)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    summary: str | None = None
    lifecycle: Literal["active", "paused", "completed", "archived"] | None = None
    settings: dict[str, Any] | None = None


class IssueCreate(StrictModel):
    project_id: UUID
    parent_id: UUID | None = None
    type: str
    title: str = Field(min_length=1, max_length=500)
    description: str = ""
    status: Literal["backlog", "in-progress", "review", "blocked", "done"] = "backlog"
    priority: Literal["critical", "high", "medium", "low"] = "medium"
    assignees: list[UUID] = Field(default_factory=list)
    labels: list[str] = Field(default_factory=list)
    estimate: float | None = Field(default=None, ge=0)
    start_date: str | None = None
    end_date: str | None = None
    due_date: str | None = None
    custom_fields: dict[str, Any] = Field(default_factory=dict)


class IssueUpdate(StrictModel):
    version: int = Field(ge=1)
    # Explicit whitelist; immutable identity/ownership columns cannot be patched.
    title: str | None = Field(default=None, min_length=1, max_length=500)
    description: str | None = None
    description_markdown: str | None = None
    type: str | None = None
    parent_id: UUID | None = None
    status: Literal["backlog", "in-progress", "review", "blocked", "done"] | None = None
    priority: Literal["critical", "high", "medium", "low"] | None = None
    assignees: list[UUID] | None = None
    labels: list[str] | None = None
    estimate: float | None = Field(default=None, ge=0)
    start_date: str | None = None
    end_date: str | None = None
    due_date: str | None = None
    rank: float | None = None
    custom_fields: dict[str, Any] | None = None
    work_products: list[dict[str, Any]] | None = None
    context: list[dict[str, Any]] | None = None


class LinkCreate(StrictModel):
    source_id: UUID
    target_id: UUID
    type: Literal["blocks", "enables", "implements", "fixes", "duplicates", "discovers", "relates"]


class EventCreate(StrictModel):
    title: str = Field(min_length=1, max_length=300)
    starts_at: str
    ends_at: str
    timezone: str = "UTC"
    meeting_url: str | None = None
    agenda: str = ""
    participants: list[str] = Field(default_factory=list)


#: List rows omit `content`; a page body is read with GET /projects/documents/{id}.
DOCUMENT_SUMMARY = "id,project_id,parent_id,title,version,created_by,created_at,updated_at"


class DocumentCreate(StrictModel):
    #: None is a personal page (only its author sees it). A child page is always in its parent's project.
    project_id: UUID | None = None
    parent_id: UUID | None = None
    title: str = Field(default="Untitled", min_length=1, max_length=300)
    content: str = Field(default="", max_length=2_000_000)


class DocumentMove(StrictModel):
    project_id: UUID


class CommentCreate(StrictModel):
    #: Checked after trimming by ProjectService.add_comment (blank or longer than COMMENT_MAX is a 422).
    body: str
    agent_name: str | None = Field(default=None, max_length=120)


class CommentUpdate(StrictModel):
    version: int = Field(ge=1)
    body: str


class MemberInvite(StrictModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    email: str = Field(min_length=3, max_length=320, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class DocumentLinkCreate(StrictModel):
    document_id: UUID
    issue_id: UUID


class DocumentConversationCreate(StrictModel):
    title: str = Field(min_length=1, max_length=200)
    goal: bool = False


class DocumentConversationUpdate(StrictModel):
    title: str = Field(min_length=1, max_length=200)


class DocumentUpdate(StrictModel):
    version: int = Field(ge=1)
    title: str | None = Field(default=None, min_length=1, max_length=300)
    content: str | None = Field(default=None, max_length=2_000_000)
    parent_id: UUID | None = None


class DocumentSkillPublish(StrictModel):
    """Whose skill the page becomes: the teaching scope (``user_id`` + ``agent_id``, ``panel`` = Ron)."""
    user_id: str = Field(min_length=1, max_length=256)
    agent_id: str = Field(default="panel", min_length=1, max_length=256)


@router.get("")
async def list_projects(identity: Identity, offset: int = Query(0, ge=0), limit: int = Query(200, ge=1, le=500)):
    return await ProjectService(identity).rows("projects", order="id.asc", offset=offset, limit=limit)


@router.get("/links")
async def list_links(identity: Identity, offset: int = Query(0, ge=0), limit: int = Query(200, ge=1, le=500)):
    return await ProjectService(identity).rows("issue_links", order="id.asc", offset=offset, limit=limit)


@router.get("/activity")
async def list_activity(identity: Identity, offset: int = Query(0, ge=0), limit: int = Query(200, ge=1, le=500)):
    return await ProjectService(identity).rows("activity_log", order="timestamp.desc,id.asc", offset=offset, limit=limit)


@router.post("")
async def create_project(body: ProjectCreate, identity: Identity):
    rows = await ProjectService(identity).request("POST", "projects", body={**body.model_dump(),
        "project_key": body.key, "user_id": identity.user_id, "owner_id": identity.user_id})
    return rows[0]


@router.patch("/{project_id}")
async def update_project(project_id: UUID, body: ProjectUpdate, identity: Identity):
    from fastapi import HTTPException
    rows = await ProjectService(identity).request("PATCH", "projects",
        params={"id": f"eq.{project_id}", "version": f"eq.{body.version}"},
        body=body.model_dump(exclude={"version"}, exclude_unset=True))
    if not rows: raise HTTPException(409, "Project changed or access was removed; reload before saving")
    return rows[0]


@router.get("/{project_id}/issues")
async def list_issues(project_id: UUID, identity: Identity, offset: int = Query(0, ge=0), limit: int = Query(200, ge=1, le=500)):
    return await ProjectService(identity).rows("issues", project_id=f"eq.{project_id}", order="rank.asc,id.asc", offset=offset, limit=limit)


@router.get("/{project_id}/members")
async def list_members(project_id: UUID, identity: Identity):
    """The owner, then the people they invited. A guest workspace has only its owner."""
    return await ProjectService(identity).members(str(project_id))


@router.post("/{project_id}/members")
async def invite_member(project_id: UUID, body: MemberInvite, identity: Identity):
    """Invite an existing Oubli account by email (owner only; guests sign in first)."""
    return await ProjectService(identity).invite_member(str(project_id), body.email)


@router.delete("/{project_id}/members/{user_id}")
async def remove_member(project_id: UUID, user_id: UUID, identity: Identity):
    """The owner removes a member, or a member leaves (their own user_id)."""
    return await ProjectService(identity).remove_member(str(project_id), str(user_id))


#: Rows per activity_log request (Supabase's default PostgREST max-rows) and the most read for one history.
HISTORY_PAGE = 1000
HISTORY_MAX_ROWS = 10_000


def _epoch_ms(value: Any) -> int | None:
    try:
        moment = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return int(moment.timestamp() * 1000)


def issue_transitions(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Compact the audit trail (oldest first) into per-issue status/estimate/type changes.

    Each `new_value` is the issue row as JSON text (audit_canonical_issue, guest `audit`). An issue's
    first readable row is its first transition; later rows are kept only when one of the three changed.
    """
    last: dict[str, tuple[Any, Any, Any]] = {}
    transitions = []
    for row in rows:
        issue_id = row.get("issue_id")
        at = _epoch_ms(row.get("timestamp"))
        if not issue_id or at is None or not row.get("new_value"):
            continue
        try:
            value = json.loads(row["new_value"])
        except (TypeError, ValueError):
            continue
        if not isinstance(value, dict) or not isinstance(value.get("status"), str):
            continue
        estimate = value.get("estimate")
        estimate = float(estimate) if isinstance(estimate, (int, float)) and not isinstance(estimate, bool) else None
        state = (value["status"], estimate, value.get("type"))
        if last.get(issue_id) == state:
            continue
        last[issue_id] = state
        transitions.append({"issue_id": issue_id, "at": at, "status": state[0], "estimate": estimate, "type": state[2]})
    return transitions


@router.get("/{project_id}/history")
async def project_history(project_id: UUID, identity: Identity):
    """Status/estimate/type transitions of every issue in one project, oldest first, for the dashboard.

    Reads the newest audit rows first so that, when HISTORY_MAX_ROWS binds, the recent window is complete
    and only the oldest history is dropped (`truncated`, `since` = the oldest row read).
    """
    service = ProjectService(identity)
    if not await service.rows("projects", select="id", id=f"eq.{project_id}"):
        raise HTTPException(404, "Project not found or not accessible")
    rows: list[dict[str, Any]] = []
    truncated = False
    while True:
        if len(rows) >= HISTORY_MAX_ROWS:
            truncated = bool(await service.rows("activity_log", select="id", project_id=f"eq.{project_id}",
                                                order="timestamp.desc,id.desc", offset=len(rows), limit=1))
            break
        # Stop on an empty page, not a short one: the server may cap a page below HISTORY_PAGE.
        page = await service.rows("activity_log", select="issue_id,timestamp,new_value", project_id=f"eq.{project_id}",
                                  order="timestamp.desc,id.desc", offset=len(rows),
                                  limit=min(HISTORY_PAGE, HISTORY_MAX_ROWS - len(rows)))
        if not page:
            break
        rows.extend(page)
    rows.reverse()
    return {"project_id": str(project_id), "transitions": issue_transitions(rows), "rows_read": len(rows),
            "truncated": truncated, "since": _epoch_ms(rows[0]["timestamp"]) if rows else None}


@router.post("/issues")
async def create_issue(body: IssueCreate, identity: Identity):
    return await ProjectService(identity).create_issue(body.model_dump(mode="json"))


@router.get("/issues/{issue_id}")
async def get_issue(issue_id: UUID, identity: Identity) -> dict[str, Any]:
    """Read one canonical issue with hydrated attached page context and ``description_markdown``."""
    from agent.api.core.media_understanding import html_to_markdown, with_current_pages

    service = ProjectService(identity)
    current = await service.issue(str(issue_id))
    return {
        **current,
        "context": await with_current_pages(service, current),
        "description_markdown": html_to_markdown(current.get("description") or ""),
    }


@router.get("/issues/{issue_id}/context")
async def issue_context(issue_id: UUID, identity: Identity):
    return await ProjectService(identity).context(str(issue_id))


@router.patch("/issues/{issue_id}")
async def update_issue(issue_id: UUID, body: IssueUpdate, identity: Identity):
    patch = body.model_dump(mode="json", exclude={"version", "description_markdown"}, exclude_unset=True)
    if body.description_markdown is not None:
        from agent.api.core.media_understanding import markdown_to_html

        patch["description"] = markdown_to_html(body.description_markdown)
    return await ProjectService(identity).update_issue(str(issue_id), body.version, patch)


@router.post("/links")
async def create_link(body: LinkCreate, identity: Identity):
    return await ProjectService(identity).link_issues(body.model_dump(mode="json"))


@router.delete("/links/{link_id}")
async def delete_link(link_id: UUID, identity: Identity):
    return await ProjectService(identity).unlink_issues(str(link_id))


@router.post("/issues/{issue_id}/events")
async def create_event(issue_id: UUID, body: EventCreate, identity: Identity):
    rows = await ProjectService(identity).request("POST", "issue_events", body={**body.model_dump(), "issue_id": str(issue_id)})
    return rows[0]


@router.get("/issues/{issue_id}/comments")
async def list_comments(issue_id: UUID, identity: Identity, offset: int = Query(0, ge=0), limit: int = Query(200, ge=1, le=500)):
    """The issue's comments, oldest first (404 when the issue is not visible)."""
    return await ProjectService(identity).comments(str(issue_id), offset=offset, limit=limit)


@router.post("/issues/{issue_id}/comments")
async def add_comment(issue_id: UUID, body: CommentCreate, identity: Identity):
    """A person's comment, or an agent's when ``agent_name`` is supplied (e.g. ElevenLabs ``add_comment`` client tool)."""
    return await ProjectService(identity).add_comment(str(issue_id), body.body, agent_name=body.agent_name)


@router.patch("/comments/{comment_id}")
async def edit_comment(comment_id: UUID, body: CommentUpdate, identity: Identity):
    return await ProjectService(identity).edit_comment(str(comment_id), body.version, body.body)


@router.delete("/comments/{comment_id}")
async def delete_comment(comment_id: UUID, identity: Identity):
    return await ProjectService(identity).delete_comment(str(comment_id))


@router.get("/{project_id}/documents")
async def list_documents(project_id: UUID, identity: Identity, offset: int = Query(0, ge=0), limit: int = Query(200, ge=1, le=500)):
    return await ProjectService(identity).rows("project_documents", select=DOCUMENT_SUMMARY, project_id=f"eq.{project_id}",
                                               order="created_at.asc,id.asc", offset=offset, limit=limit)


@router.get("/documents")
async def list_all_documents(identity: Identity, offset: int = Query(0, ge=0), limit: int = Query(200, ge=1, le=500)):
    """Every page the caller can access: across projects, plus their personal pages (`project_id` null)."""
    return await ProjectService(identity).rows("project_documents", select=DOCUMENT_SUMMARY,
                                               order="updated_at.desc,id.asc", offset=offset, limit=limit)


@router.get("/document-links")
async def list_document_links(identity: Identity, document_id: UUID | None = None, issue_id: UUID | None = None,
                              offset: int = Query(0, ge=0), limit: int = Query(200, ge=1, le=500)):
    """Links of one page (document_id) or of one issue (issue_id)."""
    if (document_id is None) == (issue_id is None):
        raise HTTPException(422, "Pass exactly one of document_id or issue_id")
    where = {"document_id": f"eq.{document_id}"} if document_id else {"issue_id": f"eq.{issue_id}"}
    return await ProjectService(identity).rows("document_issue_links", order="created_at.asc,id.asc",
                                               offset=offset, limit=limit, **where)


@router.post("/document-links")
async def create_document_link(body: DocumentLinkCreate, identity: Identity):
    rows = await ProjectService(identity).request("POST", "document_issue_links", body=body.model_dump(mode="json"))
    return rows[0]


@router.delete("/document-links/{link_id}")
async def delete_document_link(link_id: UUID, identity: Identity):
    rows = await ProjectService(identity).request("DELETE", "document_issue_links", params={"id": f"eq.{link_id}"})
    if not rows:
        raise HTTPException(404, "Link not found or not accessible")
    return {"deleted": True}


@router.get("/documents/{document_id}/conversations")
async def list_document_conversations(document_id: UUID, identity: Identity, offset: int = Query(0, ge=0),
                                      limit: int = Query(100, ge=1, le=500)):
    """The caller's saved Ask Ron conversations on one page, most recently used first."""
    return await ProjectService(identity).rows("document_conversations", document_id=f"eq.{document_id}",
                                               order="updated_at.desc,id.asc", offset=offset, limit=limit)


@router.post("/documents/{document_id}/conversations")
async def create_document_conversation(document_id: UUID, body: DocumentConversationCreate, identity: Identity):
    """A new conversation on this page; the database assigns its session id (`doc-<id>`)."""
    rows = await ProjectService(identity).request("POST", "document_conversations",
        body={"document_id": str(document_id), **body.model_dump(mode="json")})
    return rows[0]


@router.patch("/document-conversations/{conversation_id}")
async def touch_document_conversation(conversation_id: UUID, body: DocumentConversationUpdate, identity: Identity):
    """Marks the conversation as used now (the trigger sets updated_at) and keeps or renames its title."""
    rows = await ProjectService(identity).request("PATCH", "document_conversations",
        params={"id": f"eq.{conversation_id}"}, body=body.model_dump(mode="json"))
    if not rows:
        raise HTTPException(404, "Conversation not found or not accessible")
    return rows[0]


@router.get("/documents/{document_id}")
async def get_document(document_id: UUID, identity: Identity):
    rows = await ProjectService(identity).rows("project_documents", id=f"eq.{document_id}")
    if not rows:
        raise HTTPException(404, "Document not found or not accessible")
    return rows[0]


@router.post("/documents")
async def create_document(body: DocumentCreate, identity: Identity):
    return await ProjectService(identity).create_document(body.model_dump(mode="json"))


@router.post("/documents/{document_id}/move")
async def move_document(document_id: UUID, body: DocumentMove, identity: Identity):
    """Add a page (with every page under it) to a project, or move it to another one; it leaves its parent."""
    return await ProjectService(identity).move_document(str(document_id), str(body.project_id))


async def update_document(document_id: UUID, body: DocumentUpdate, identity: Identity):
    rows = await ProjectService(identity).request("PATCH", "project_documents",
        params={"id": f"eq.{document_id}", "version": f"eq.{body.version}"},
        body=body.model_dump(mode="json", exclude={"version"}, exclude_unset=True))
    if not rows:
        raise HTTPException(409, "This page changed elsewhere or access was removed. Reload before saving again.")
    return rows[0]


@router.patch("/documents/{document_id}")
async def save_document(document_id: UUID, body: DocumentUpdate, identity: Identity, request: Request,
                        background: BackgroundTasks):
    """A person's save: ``update_document``, then, after the response, the spreadsheet bots it meets
    (core/grid_bots.py) against the page as the saved version held it. Oubli's own saves (workspace_tools.py) start
    none, so no run starts itself again; guests have no runs."""
    scheduler = getattr(request.app.state, "agent_scheduler", None)
    before = None
    if scheduler is not None and body.content is not None and "bots" in body.content and not identity.guest:
        held = await ProjectService(identity).rows("project_documents", select="content,version", id=f"eq.{document_id}")
        before = (held[0].get("content") or "") if held and held[0].get("version") == body.version else None
    page = await update_document(document_id, body, identity)
    if scheduler is not None and before is not None and body.content is not None:
        background.add_task(saved, scheduler, identity.user_id, str(document_id), before, body.content)
    return page


@router.delete("/documents/{document_id}")
async def delete_document(document_id: UUID, identity: Identity):
    rows = await ProjectService(identity).request("DELETE", "project_documents", params={"id": f"eq.{document_id}"})
    if not rows:
        raise HTTPException(404, "Document not found or not accessible")
    return {"deleted": True}


@router.get("/documents/{document_id}/export")
async def export_document(document_id: UUID, format: ExportFormat, identity: Identity):
    """The saved page as a PDF, HTML or Word file: its name, media type and bytes in base64."""
    rows = await ProjectService(identity).rows("project_documents", select="title,content", id=f"eq.{document_id}")
    if not rows:
        raise HTTPException(404, "Document not found or not accessible")
    exported = await document_export.export_document(rows[0]["title"], rows[0]["content"] or "", format)
    return {"filename": exported["filename"], "media_type": exported["media_type"],
            "data": base64.b64encode(exported["data"]).decode("ascii")}


class GridExport(StrictModel):
    grid: dict[str, object]
    #: Each formula's result, by sheet, row and cell, as the spreadsheet calculated it.
    values: list[list[list[GridCell]]] = Field(default_factory=list)


@router.post("/grids/export", dependencies=[Depends(project_identity)])
async def export_grid(body: GridExport):
    """A spreadsheet as an Excel file: its name, media type and bytes in base64, as a page's export answers."""
    grid = normalize_grid(body.grid)
    if grid is None:
        raise HTTPException(422, "This isn't a spreadsheet: it has no sheets.")
    return {"filename": document_export.filename(grid["title"], "xlsx"), "media_type": XLSX_MEDIA_TYPE,
            "data": base64.b64encode(grid_xlsx(grid, body.values)).decode("ascii")}


@router.get("/documents/{document_id}/skill")
async def get_document_skill(document_id: UUID, identity: Identity, user_id: str = Query(min_length=1, max_length=256),
                             agent_id: str = Query("panel", min_length=1, max_length=256)):
    """The agent skill this page was published as (``core/document_skills.py``), or ``{"skill": null}``."""
    from agent.api.core.document_skills import bind_owner, document_skill
    from agent.api.core.teaching import get_teaching_service

    bind_owner(identity, user_id)
    try:
        return {"skill": await document_skill(get_teaching_service(), identity, user_id=user_id, agent_id=agent_id,
                                              document_id=str(document_id))}
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


@router.post("/documents/{document_id}/skill")
async def publish_document_skill(document_id: UUID, body: DocumentSkillPublish, identity: Identity):
    """Publish (or republish) the page as a native Agent Skill of ``agent_id``, read with the caller's own access.

    Stored with the agent's taught skills, so ``GET /teaching/skills`` and ``use_skill`` find it. 422 lists every
    unknown reference or missing section; 403 when the credential is another user's.
    """
    from agent.api.core.document_skills import bind_owner, publish_document_skill as publish
    from agent.api.core.teaching import get_teaching_service

    bind_owner(identity, body.user_id)
    try:
        return await publish(get_teaching_service(), identity, user_id=body.user_id, agent_id=body.agent_id,
                             document_id=str(document_id))
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


class IssueAgentMessage(StrictModel):
    message: str = Field(min_length=1, max_length=20000)


def _issue_session_id(issue_id: str) -> str:
    return f"issue-desc-{issue_id}"


def _panel_runtime(request: Request):
    runtime = getattr(request.app.state, "panel_runtime", None)
    if runtime is None:
        raise HTTPException(503, "Panel runtime has not started")
    return runtime


def _project_issue_runs(session: Any) -> list[dict[str, Any]]:
    """Project ``SessionRun`` history into the ``issue_agent_runs`` response shape expected by the UI."""
    runs: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    for event in getattr(session, "_history", ()):
        rid = event.get("run_id")
        if not rid:
            continue
        if rid not in runs:
            runs[rid] = {
                "id": rid,
                "status": "running",
                "message": "",
                "output": "",
                "error": None,
                "activity": [],
            }
            order.append(rid)
        rec = runs[rid]
        ev_type = event.get("type")
        if ev_type == "text_delta" and not event.get("node_path"):
            rec["output"] += str(event.get("data") or "")
        elif ev_type == "tool_input" and not event.get("node_path"):
            rec["activity"].append({
                "id": event.get("id", ""),
                "name": event.get("name", ""),
                "status": "running",
                "input": event.get("input", {}),
            })
        elif ev_type == "tool_result" and not event.get("node_path"):
            tid = event.get("id", "")
            matched = next((item for item in reversed(rec["activity"]) if item["id"] == tid), None)
            if matched is not None:
                matched["status"] = event.get("status", "success")
            else:
                rec["activity"].append({
                    "id": tid,
                    "name": event.get("name", ""),
                    "status": event.get("status", "success"),
                })
        elif ev_type == "error" and not event.get("node_path"):
            rec["error"] = str(event.get("error") or "Agent execution failed")
        elif ev_type == "run_finished":
            status = str(event.get("status") or "completed")
            rec["status"] = "canceled" if status == "cancelled" else status
    if session.run_id and session.run_id not in runs:
        status = str(session.status or "idle")
        if status in ("starting", "finishing"):
            status = "running"
        elif status == "cancelled":
            status = "canceled"
        runs[session.run_id] = {
            "id": session.run_id,
            "status": status,
            "message": session.input if isinstance(session.input, str) else "",
            "output": "",
            "error": str(session.error) if session.error else None,
            "activity": [],
        }
        order.append(session.run_id)
    if session.run_id and session.run_id in runs and isinstance(session.input, str):
        runs[session.run_id]["message"] = session.input
    return [runs[rid] for rid in reversed(order)]


def _issue_agent_factory(identity: ProjectIdentity):
    import asyncio
    from agent.api.core.issue_agents import bind_issue_chat_identity, create_issue_chat_agent
    from agent.api.core.panel_agent import build_model

    async def factory(*, user_id: str, session_id: str, selection: dict[str, Any],
                      options: dict[str, Any], runtime_options: dict[str, Any]):
        bind_issue_chat_identity(user_id, session_id, identity)
        provider = selection["provider"]
        model_id = selection["model_id"]
        issue_id = selection["issue_id"]
        project_id = selection["project_id"]
        owner_id = selection["owner_id"]

        def build():
            model = build_model(provider, model_id, hosted_tools=True)
            side = lambda _name: build_model(provider, model_id, hosted_tools=False)
            return create_issue_chat_agent(
                user_id=user_id,
                session_id=session_id,
                issue_id=issue_id,
                project_id=project_id,
                owner_id=owner_id,
                provider=provider,
                model_id=model_id,
                model=model,
                side_model_factory=side,
                options=options,
                **runtime_options,
            )

        return await asyncio.to_thread(build)

    return factory


@router.get("/issues/{issue_id}/agent")
async def issue_agent_history(issue_id: UUID, identity: Identity, request: Request, offset: int = Query(0, ge=0)):
    from agent.api.core.issue_agents import bind_issue_chat_identity
    from agent.api.core.panel_agent import default_selection

    service = ProjectService(identity)
    issue = await service.issue(str(issue_id))
    session_id = _issue_session_id(str(issue_id))
    bind_issue_chat_identity(identity.user_id, session_id, identity)
    runtime = _panel_runtime(request)
    session = await runtime.get(identity.user_id, session_id, factory=_issue_agent_factory(identity))
    runs = _project_issue_runs(session)[offset:offset + 50] if session is not None else []
    agent_info = {
        "id": session_id,
        "issue_id": str(issue_id),
        "project_id": issue["project_id"],
        "user_id": identity.user_id,
    } if session is not None else None
    return {
        "agent": agent_info,
        "runs": runs,
        "available": default_selection() is not None,
        "owner_id": identity.user_id,
    }


@router.post("/issues/{issue_id}/agent/messages", status_code=202)
async def issue_agent_message(issue_id: UUID, body: IssueAgentMessage, identity: Identity, request: Request):
    from agent.api.core.issue_agents import bind_issue_chat_identity
    from agent.api.core.panel_agent import default_selection
    from agent.api.core.panel_runtime import RuntimeConflict

    text = body.message.strip()
    if not text:
        raise HTTPException(422, "Message cannot be blank")
    service = ProjectService(identity)
    issue = await service.issue(str(issue_id))
    selection = default_selection()
    if selection is None:
        raise HTTPException(503, "Configure an agent provider before starting task Ren")
    session_id = _issue_session_id(str(issue_id))
    bind_issue_chat_identity(identity.user_id, session_id, identity)
    runtime = _panel_runtime(request)
    prompt = text
    options: dict[str, Any] = {}
    if text.startswith("/goal "):
        options["goal"] = text[6:].strip()
        prompt = options["goal"] or text
    sel_payload = {
        "provider": selection[0],
        "model_id": selection[1],
        "issue_id": str(issue_id),
        "project_id": issue["project_id"],
        "owner_id": identity.user_id,
    }
    try:
        session = await runtime.start(
            identity.user_id,
            session_id,
            message=prompt,
            factory=_issue_agent_factory(identity),
            selection=sel_payload,
            options=options,
        )
    except RuntimeConflict as conflict:
        raise HTTPException(409, str(conflict)) from conflict
    return {
        "agent": {
            "id": session_id,
            "issue_id": str(issue_id),
            "project_id": issue["project_id"],
            "user_id": identity.user_id,
            "provider": selection[0],
            "model_id": selection[1],
        },
        "run": {
            "id": session.run_id,
            "status": "running",
            "message": text,
            "output": "",
            "error": None,
            "activity": [],
        },
        "owner_id": identity.user_id,
    }


@router.post("/issues/{issue_id}/agent/cancel")
async def cancel_issue_agent(issue_id: UUID, identity: Identity, request: Request):
    await ProjectService(identity).issue(str(issue_id))
    session_id = _issue_session_id(str(issue_id))
    runtime = _panel_runtime(request)
    try:
        return await runtime.cancel(identity.user_id, session_id)
    except KeyError as missing:
        raise HTTPException(409, "No live run. Refresh to recover an interrupted run.") from missing
