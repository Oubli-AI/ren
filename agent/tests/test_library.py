"""Offline tests for Oubli Library (`/library/*`) and `publish_to_library` Strands `@tool`."""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi.testclient import TestClient

from agent.api.endpoints.library import library_tools
from agent.api.main import app

client = TestClient(app)


def test_library_upload_range_patch_and_delete(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("RON_HF_BLOB_CACHE_DIR", str(tmp_path / "hf-blobs"))
    payload = b"0123456789abcdefghijklmnopqrstuvwxyz"

    uploaded = client.post(
        "/library/upload",
        data={"user_id": "u-lib", "kind": "audio", "title": "Theme Song"},
        files={"file": ("theme.mp3", payload, "audio/mpeg")},
    )
    assert uploaded.status_code == 200
    item = uploaded.json()["item"]
    assert item["kind"] == "audio"
    assert item["title"] == "Theme Song"
    assert item["blob_url"] == f"/library/items/{item['id']}/blob?user_id=u-lib"
    assert item["size_bytes"] == len(payload)

    listed = client.get("/library/items", params={"user_id": "u-lib", "kind": "audio", "q": "theme"})
    assert listed.status_code == 200
    assert [entry["id"] for entry in listed.json()["items"]] == [item["id"]]

    # Native Starlette FileResponse handles HTTP Range requests (206 Partial Content).
    partial = client.get(item["blob_url"], headers={"Range": "bytes=4-9"})
    assert partial.status_code == 206
    assert partial.content == b"456789"
    assert partial.headers["content-range"].startswith("bytes 4-9/")

    patched = client.patch(
        f"/library/items/{item['id']}",
        json={"user_id": "u-lib", "favorite": True, "title": "Theme Song (Remastered)"},
    )
    assert patched.status_code == 200
    assert patched.json()["item"]["favorite"] is True
    assert patched.json()["item"]["title"] == "Theme Song (Remastered)"

    favs = client.get("/library/items", params={"user_id": "u-lib", "favorite": "true"})
    assert len(favs.json()["items"]) == 1

    deleted = client.delete(f"/library/items/{item['id']}", params={"user_id": "u-lib"})
    assert deleted.status_code == 200
    assert deleted.json() == {"deleted": item["id"]}
    assert client.get("/library/items", params={"user_id": "u-lib"}).json()["items"] == []


def test_library_static_site_and_publish_tool(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("RON_HF_BLOB_CACHE_DIR", str(tmp_path / "hf-blobs"))
    site_dir = tmp_path / "arcade"
    site_dir.mkdir()
    (site_dir / "index.html").write_text("<h1>Snake</h1>", encoding="utf-8")
    (site_dir / "app.js").write_text("console.log('ok');", encoding="utf-8")

    (publish_tool,) = library_tools("u-pub", workspace_session_id="ws-1")
    result = asyncio.run(publish_tool(kind="game", title="Snake Arcade", path=str(site_dir)))
    assert result["status"] == "success"
    item = result["content"][0]["json"]["item"]
    assert item["kind"] == "game"
    assert item["source"] == "build"
    assert item["site_url"] == f"/library/{item['id']}/site/?user_id=u-pub"

    index_resp = client.get(item["site_url"])
    assert index_resp.status_code == 200
    assert "<h1>Snake</h1>" in index_resp.text

    js_resp = client.get(f"/library/{item['id']}/site/app.js", params={"user_id": "u-pub"})
    assert js_resp.status_code == 200
    assert "console.log('ok');" in js_resp.text


def test_library_invalid_ids_return_404_and_upload_sanitizes_filename_and_no_file_cap(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("RON_HF_BLOB_CACHE_DIR", str(tmp_path / "hf-blobs"))

    # Invalid item IDs return 404 (never 500) on patch, delete, send-to-phone.
    assert client.patch("/library/items/..", json={"user_id": "u-bad", "title": "x"}).status_code == 404
    assert client.delete("/library/items/..", params={"user_id": "u-bad"}).status_code == 404
    assert client.post("/library/items/../send-to-phone", json={"user_id": "u-bad"}).status_code == 404
    assert client.patch("/library/items/%00bad", json={"user_id": "u-bad", "title": "x"}).status_code == 404
    assert client.delete("/library/items/%00bad", params={"user_id": "u-bad"}).status_code == 404
    assert client.post("/library/items/%00bad/send-to-phone", json={"user_id": "u-bad"}).status_code == 404

    # Path-traversal upload filename is stripped to its basename rather than 500.
    up = client.post(
        "/library/upload",
        data={"user_id": "u-bad", "kind": "image"},
        files={"file": ("../../etc/photo.png", b"\x89PNG\r\n\x1a\n", "image/png")},
    )
    assert up.status_code == 200
    assert up.json()["item"]["blob_file"] == "photo.png"

    # Directory publishing has no arbitrary 400-file cap.
    big_dir = tmp_path / "big-site"
    big_dir.mkdir()
    (big_dir / "index.html").write_text("<h1>Big</h1>", encoding="utf-8")
    for idx in range(405):
        (big_dir / f"asset_{idx:03d}.txt").write_text(f"v{idx}", encoding="utf-8")
    res = client.post("/library/items", json={"user_id": "u-big", "kind": "web_app", "title": "Big", "path": str(big_dir)})
    assert res.status_code == 200
    item_id = res.json()["item"]["id"]
    last = client.get(f"/library/{item_id}/site/asset_404.txt", params={"user_id": "u-big"})
    assert last.status_code == 200 and last.text == "v404"
