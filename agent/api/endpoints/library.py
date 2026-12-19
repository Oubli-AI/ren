"""Oubli Library (`ron://library`): one direct router over `panel_storage` + Starlette `FileResponse` (Range) + `publish_to_library`."""

from __future__ import annotations

import asyncio
import datetime as dt
import hashlib
import mimetypes
import os
import pathlib
import posixpath
import secrets
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict
from starlette.responses import FileResponse, RedirectResponse, Response
from strands import tool
from strands.types.tools import AgentTool

from agent.api.core import config as app_config, panel_storage, ren_mcp
from agent.api.core.server_pass import require_loopback_or_pass
from agent.api.endpoints.build import PREVIEW_HEADERS

LibraryKind = Literal["mobile_app", "web_app", "game", "website", "image", "video", "audio"]

ITEMS_PREFIX = "library/items"
BLOBS_PREFIX = "library/blobs"
_MAX_BYTES = 256 * 1024 * 1024

_DEFAULTS: dict[str, Any] = {
    "title": "",
    "created_at": "",
    "updated_at": "",
    "description": "",
    "prompt": "",
    "source": "agent",
    "provider": "",
    "favorite": False,
    "featured": False,
    "mime_type": "",
    "blob_file": "",
    "blob_hash": "",
    "size_bytes": 0,
    "duration_seconds": None,
    "external_url": "",
    "site_entry": "",
    "package_name": "",
    "version_code": None,
    "version_name": "",
    "workspace_session_id": "",
    "voice": None,
    "tags": [],
}


def _safe_path(value: str, *, single: bool = False) -> str:
    raw = (value or "").replace("\\", "/").strip().strip("/")
    if not raw or "\x00" in raw:
        raise ValueError("Invalid library path")
    parts = [part for part in raw.split("/") if part]
    if not parts or any(part in (".", "..") for part in parts):
        raise ValueError("Invalid library path")
    if single and len(parts) != 1:
        raise ValueError("Invalid library item id")
    return "/".join(parts)


class LibraryItem(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    kind: LibraryKind

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        return (self.__pydantic_extra__ or {}).get(name, _DEFAULTS.get(name, ""))

    def wire(self, uid: str) -> dict[str, Any]:
        blob_url = f"/library/items/{self.id}/blob?user_id={uid}" if self.blob_file else (self.external_url or None)
        site_url = (
            f"/library/{self.id}/site/?user_id={uid}"
            if self.site_entry
            else (self.external_url if self.kind in ("web_app", "game", "website") and self.external_url else None)
        )
        apk_url = blob_url if self.kind == "mobile_app" and self.blob_file else None
        return {
            **_DEFAULTS,
            "updated_at": self.created_at,
            **self.model_dump(),
            "blob_url": blob_url,
            "site_url": site_url,
            "apk_url": apk_url,
        }


def blob_cache_dir() -> pathlib.Path:
    raw = os.getenv("RON_HF_BLOB_CACHE_DIR", "").strip()
    if raw:
        directory = pathlib.Path(raw).expanduser()
    elif os.access("/config", os.W_OK):
        directory = pathlib.Path("/config/.cache/hf-blobs")
    else:
        directory = app_config.SESSION_STORAGE_DIR / "hf-blobs"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


async def _get(uid: str, item_id: str, storage: Any = None) -> LibraryItem | None:
    st = storage or panel_storage.get_user_session_storage(uid)
    raw = await st.read(f"{ITEMS_PREFIX}/{_safe_path(item_id, single=True)}.json")
    return LibraryItem.model_validate_json(raw) if raw else None


async def list_library_items(
    user_id: str,
    *,
    kind: LibraryKind | None = None,
    favorite: bool | None = None,
    query: str = "",
) -> list[LibraryItem]:
    st = panel_storage.get_user_session_storage(user_id)
    keys = [key for key in await st.list(f"{ITEMS_PREFIX}/") if key.endswith(".json")]
    raws = await asyncio.gather(*(st.read(key) for key in keys)) if keys else []
    items = [LibraryItem.model_validate_json(raw) for raw in raws if raw]
    needle = query.strip().lower()
    filtered = [
        item for item in items
        if (kind is None or item.kind == kind)
        and (favorite is not True or item.favorite)
        and (
            not needle
            or needle in f"{item.title} {item.description} {item.prompt} {item.package_name} {' '.join(item.tags)}".lower()
        )
    ]
    return sorted(filtered, key=lambda item: (item.created_at, item.id), reverse=True)


async def ingest_library_bytes(
    user_id: str,
    *,
    kind: LibraryKind,
    title: str,
    data: bytes = b"",
    filename: str = "",
    mime_type: str = "",
    description: str = "",
    prompt: str = "",
    source: str = "agent",
    provider: str = "",
    item_id: str | None = None,
    external_url: str = "",
    site_entry: str = "",
    package_name: str = "",
    version_name: str = "",
    tags: list[str] | None = None,
    **extra: Any,
) -> LibraryItem:
    st = panel_storage.get_user_session_storage(user_id)
    pkg = package_name.strip()
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    matches = (
        [item for item in await list_library_items(user_id, kind="mobile_app") if pkg and item.package_name == pkg]
        if kind == "mobile_app"
        else []
    )
    rid = _safe_path(item_id, single=True) if item_id else (matches[0].id if matches else f"{kind[:10]}-{secrets.token_hex(6)}")
    safe_file = _safe_path(filename) if filename else ""
    digest = hashlib.sha256(data).hexdigest() if safe_file else ""
    version_code = (max((item.version_code or 0 for item in matches), default=0) + 1) if kind == "mobile_app" else None
    if safe_file:
        cache_path = (await asyncio.to_thread(blob_cache_dir)) / digest
        await asyncio.gather(
            st.write(f"{BLOBS_PREFIX}/{rid}/{safe_file}", data),
            asyncio.to_thread(cache_path.write_bytes, data),
        )
    prev = await _get(user_id, rid, st)
    mime = (
        "application/vnd.android.package-archive"
        if safe_file.endswith(".apk")
        else (mime_type or (mimetypes.guess_type(safe_file)[0] if safe_file else "") or ("text/html" if site_entry else ""))
    )
    item = LibraryItem(
        id=rid,
        kind=kind,
        title=(title or "").strip()[:200] or safe_file or external_url[:80] or kind,
        created_at=prev.created_at if prev else now,
        updated_at=now,
        description=description.strip()[:4000],
        prompt=prompt.strip()[:4000],
        source=source,
        provider=provider,
        favorite=bool(prev.favorite) if prev else False,
        mime_type=mime,
        blob_file=safe_file,
        blob_hash=digest,
        size_bytes=extra.pop("size_bytes", len(data)),
        external_url=external_url.strip(),
        site_entry=site_entry,
        package_name=pkg,
        version_code=version_code,
        version_name=version_name.strip() or (f"1.0.{version_code}" if version_code else ""),
        tags=list(tags or (prev.tags if prev else (["android", "apk"] if kind == "mobile_app" else []))),
        **extra,
    )
    await st.write(f"{ITEMS_PREFIX}/{rid}.json", item.model_dump_json().encode("utf-8"))
    return item


async def publish_path_to_library(
    user_id: str,
    *,
    kind: LibraryKind,
    title: str,
    path: str = "",
    external_url: str = "",
    **kwargs: Any,
) -> dict[str, Any]:
    def _stat_target() -> tuple[pathlib.Path | None, bool, bool]:
        resolved = pathlib.Path(path).expanduser().resolve() if path.strip() else None
        if resolved is None:
            return None, False, False
        return resolved, resolved.exists(), resolved.is_dir()

    target, target_exists, target_is_dir = await asyncio.to_thread(_stat_target)
    if target is None and not external_url.strip():
        raise ValueError("Provide either `path` or `external_url`")
    if target is not None and not target_exists:
        raise FileNotFoundError(f"Path not found: {target}")
    if target is None or not target_is_dir:
        resolved_kind: LibraryKind = "mobile_app" if target and target.suffix.lower() == ".apk" else kind
        payload = await asyncio.to_thread(target.read_bytes) if target else b""
        item = await ingest_library_bytes(
            user_id,
            kind=resolved_kind,
            title=title,
            data=payload,
            filename=target.name if target else "",
            external_url=external_url,
            **kwargs,
        )
        return item.wire(user_id)
    if kind not in ("web_app", "game", "website"):
        raise ValueError(f"Directory publishing requires web_app, game, or website; got {kind!r}")

    def _scan_dir(root: pathlib.Path) -> tuple[list[tuple[pathlib.Path, str, int]], int]:
        found = sorted(p for p in root.rglob("*") if p.is_file())
        records = [(p, _safe_path(str(p.relative_to(root))), p.stat().st_size) for p in found]
        return records, sum(size for _, _, size in records)

    records, total_size = await asyncio.to_thread(_scan_dir, target)
    if not records:
        raise ValueError(f"Directory has no files: {target}")
    st = panel_storage.get_user_session_storage(user_id)
    rid = f"{kind[:10]}-{secrets.token_hex(6)}"
    rels = [rel for _, rel, _ in records]

    async def _upload_file(file_path: pathlib.Path, rel: str) -> None:
        raw = await asyncio.to_thread(file_path.read_bytes)
        await st.write(f"{BLOBS_PREFIX}/{rid}/site/{rel}", raw)

    await asyncio.gather(*(_upload_file(p, rel) for p, rel, _ in records))
    entry = "index.html" if "index.html" in rels else next((rel for rel in rels if rel.endswith(".html")), rels[0])
    item = await ingest_library_bytes(
        user_id,
        kind=kind,
        title=title or target.name,
        item_id=rid,
        external_url=external_url,
        site_entry=entry,
        size_bytes=total_size,
        **kwargs,
    )
    return item.wire(user_id)


async def read_cached_blob_path(user_id: str, item_id: str) -> tuple[pathlib.Path, LibraryItem, str]:
    st = panel_storage.get_user_session_storage(user_id)
    item = await _get(user_id, item_id, st)
    if item is None or not item.blob_file:
        raise FileNotFoundError(item_id)
    key = item.blob_hash or hashlib.sha256(f"{user_id}:{item.id}:{item.blob_file}".encode("utf-8")).hexdigest()
    cached = (await asyncio.to_thread(blob_cache_dir)) / key
    if not await asyncio.to_thread(cached.is_file):
        raw = await st.read(f"{BLOBS_PREFIX}/{item.id}/{item.blob_file}")
        if raw is None:
            raise FileNotFoundError(item.blob_file)
        await asyncio.to_thread(cached.write_bytes, raw)
    mime = item.mime_type or mimetypes.guess_type(item.blob_file)[0] or "application/octet-stream"
    return cached, item, mime


async def delete_library_item(user_id: str, item_id: str) -> bool:
    st = panel_storage.get_user_session_storage(user_id)
    item = await _get(user_id, item_id, st)
    if item is None:
        return False
    blob_keys = await st.list(f"{BLOBS_PREFIX}/{item.id}/")
    await asyncio.gather(
        st.delete(f"{ITEMS_PREFIX}/{item.id}.json"),
        *(st.delete(key) for key in blob_keys),
    )
    return True


router = APIRouter(dependencies=[Depends(require_loopback_or_pass("library"))])


@router.get("/library/items")
async def get_items(
    user_id: str = "default",
    kind: LibraryKind | None = None,
    favorite: bool | None = None,
    q: str = "",
) -> dict[str, Any]:
    items = await list_library_items(user_id, kind=kind, favorite=favorite, query=q)
    return {"items": [item.wire(user_id) for item in items]}


@router.post("/library/items")
async def create_item(body: Annotated[dict[str, Any], Body()]) -> dict[str, Any]:
    uid = str(body.get("user_id") or "default")
    kind = body.get("kind")
    if kind not in ("mobile_app", "web_app", "game", "website", "image", "video", "audio"):
        raise HTTPException(422, f"Unsupported library kind: {kind!r}")
    try:
        item = await publish_path_to_library(
            uid,
            kind=kind,
            title=str(body.get("title") or ""),
            path=str(body.get("path") or ""),
            external_url=str(body.get("external_url") or ""),
            description=str(body.get("description") or ""),
            prompt=str(body.get("prompt") or ""),
            package_name=str(body.get("package_name") or ""),
            version_name=str(body.get("version_name") or ""),
            workspace_session_id=str(body.get("workspace_session_id") or ""),
            featured=bool(body.get("featured", False)),
            tags=list(body.get("tags") or []) or None,
        )
    except FileNotFoundError as error:
        raise HTTPException(404, str(error)) from error
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return {"item": item}


@router.post("/library/upload")
async def upload_file(
    file: Annotated[UploadFile, File()],
    user_id: Annotated[str, Form()] = "default",
    kind: Annotated[LibraryKind, Form()] = "image",
    title: Annotated[str, Form()] = "",
    description: Annotated[str, Form()] = "",
    package_name: Annotated[str, Form()] = "",
    featured: Annotated[bool, Form()] = False,
) -> dict[str, Any]:
    raw = await file.read(_MAX_BYTES + 1)
    if not raw or len(raw) > _MAX_BYTES:
        raise HTTPException(413 if raw else 422, "Invalid upload size")
    raw_name = pathlib.PurePosixPath((file.filename or "").replace("\\", "/")).name
    filename = raw_name if raw_name and raw_name not in (".", "..") else f"{kind}.bin"
    resolved_kind: LibraryKind = "mobile_app" if filename.lower().endswith(".apk") else kind
    try:
        item = await ingest_library_bytes(
            user_id,
            kind=resolved_kind,
            title=title.strip() or os.path.splitext(filename)[0] or kind,
            data=raw,
            filename=filename,
            mime_type=file.content_type or "",
            description=description,
            package_name=package_name,
            source="upload",
            featured=featured,
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return {"item": item.wire(user_id)}


@router.patch("/library/items/{item_id}")
async def patch_item(item_id: str, body: Annotated[dict[str, Any], Body()]) -> dict[str, Any]:
    uid = str(body.get("user_id") or "default")
    st = panel_storage.get_user_session_storage(uid)
    try:
        cur = await _get(uid, item_id, st)
    except ValueError as error:
        raise HTTPException(404, "Unknown library item") from error
    if cur is None:
        raise HTTPException(404, "Unknown library item")
    updates: dict[str, Any] = {"updated_at": dt.datetime.now(dt.timezone.utc).isoformat()}
    for key in ("title", "description", "favorite", "featured", "tags"):
        if body.get(key) is not None:
            value = body[key]
            updates[key] = value.strip()[:4000] if isinstance(value, str) else value
    updated = cur.model_copy(update=updates)
    await st.write(f"{ITEMS_PREFIX}/{cur.id}.json", updated.model_dump_json().encode("utf-8"))
    return {"item": updated.wire(uid)}


@router.delete("/library/items/{item_id}")
async def delete_item(item_id: str, user_id: str = "default") -> dict[str, Any]:
    try:
        deleted = await delete_library_item(user_id, item_id)
    except ValueError as error:
        raise HTTPException(404, "Unknown library item") from error
    if not deleted:
        raise HTTPException(404, "Unknown library item")
    return {"deleted": item_id}


@router.get("/library/items/{item_id}/blob")
async def stream_item_blob(item_id: str, user_id: str = "default") -> Response:
    try:
        item = await _get(user_id, item_id)
        if item is not None and not item.blob_file and item.external_url:
            return RedirectResponse(item.external_url, status_code=307)
        path, resolved, mime = await read_cached_blob_path(user_id, item_id)
    except (FileNotFoundError, ValueError) as error:
        raise HTTPException(404, "Library blob not found") from error
    # Starlette's FileResponse handles HTTP Range / 206 Partial Content natively.
    return FileResponse(path, media_type=mime, filename=resolved.blob_file or resolved.id)


@router.get("/library/{item_id}/site/{asset_path:path}")
async def serve_site(item_id: str, asset_path: str = "", user_id: str = "default") -> Response:
    st = panel_storage.get_user_session_storage(user_id)
    try:
        item = await _get(user_id, item_id, st)
    except ValueError as error:
        raise HTTPException(404, "Site asset not found") from error
    if item is None or not item.site_entry:
        raise HTTPException(404, "Site asset not found")
    try:
        rel = _safe_path(asset_path.strip().lstrip("/") or item.site_entry)
    except ValueError as error:
        raise HTTPException(404, "Site asset not found") from error
    raw = await st.read(f"{BLOBS_PREFIX}/{item.id}/site/{rel}")
    if raw is None and not posixpath.splitext(rel)[1]:
        rel = _safe_path(item.site_entry)
        raw = await st.read(f"{BLOBS_PREFIX}/{item.id}/site/{rel}")
    if raw is None:
        raise HTTPException(404, "Site asset not found")
    mime = mimetypes.guess_type(rel)[0] or "application/octet-stream"
    return Response(content=raw, media_type=mime, headers=PREVIEW_HEADERS)


@router.post("/library/items/{item_id}/send-to-phone")
async def send_to_phone(item_id: str, body: Annotated[dict[str, Any], Body()]) -> dict[str, Any]:
    uid = str(body.get("user_id") or "default")
    try:
        item = await _get(uid, item_id)
    except ValueError as error:
        raise HTTPException(404, f"Unknown mobile app {item_id!r}") from error
    if item is None or item.kind != "mobile_app":
        raise HTTPException(404, f"Unknown mobile app {item_id!r}")
    return await ren_mcp.install_phone_app(item.id, uid, item.title)


def library_tools(user_id: str, *, workspace_session_id: str = "") -> list[AgentTool]:
    """Native Strands `@tool` for publishing apps, sites, or media to the user's Oubli Library."""

    @tool
    async def publish_to_library(
        kind: LibraryKind,
        title: str,
        path: str = "",
        external_url: str = "",
        description: str = "",
        package_name: str = "",
        featured: bool = False,
    ) -> dict[str, Any]:
        """Publish a built APK, static site directory, media file, or URL to the user's Oubli Library."""
        published = await publish_path_to_library(
            user_id,
            kind=kind,
            title=title,
            path=path,
            external_url=external_url,
            description=description,
            package_name=package_name,
            workspace_session_id=workspace_session_id,
            featured=featured,
            source="build" if workspace_session_id else "agent",
        )
        return {
            "status": "success",
            "content": [
                {"json": {"item": published}},
                {"text": f"Published {title!r} ({published['id']})."},
            ],
        }

    return [publish_to_library]
