"""Native SDK storage integration tests (InMemoryStorage, LocalFileStorage + Bm25SearchStrategy, HF sync_bucket)."""

import asyncio
import hashlib
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock

import httpx
import pytest
from huggingface_hub import HfApi
from huggingface_hub.errors import HfHubHTTPError
from strands.storage import InMemoryStorage, LocalFileStorage, Storage
from strands.types.exceptions import StorageError

from agent.api.core import panel_storage as panel


class FakeHF:
    """Match public HfApi bucket signatures offline."""

    def __init__(self):
        self.data = {}
        self.calls = []
        self.fail = {}
        self.buckets = []
        self.syncs = []

    def check(self, operation, token):
        self.calls.append((operation, threading.get_ident(), token))
        if operation in self.fail:
            raise self.fail[operation]

    def create_bucket(self, bucket_id, *, private=None, exist_ok=False, token=None):
        self.check("create-bucket", token)
        assert private is True and exist_ok is True
        self.buckets.append(bucket_id)

    def sync_bucket(self, source=None, dest=None, *, delete=False, include=None, exclude=None, quiet=False, token=None, **kwargs):
        self.check("sync-bucket", token)
        self.syncs.append((source, dest, list(include or []), list(exclude or [])))
        if source and source.startswith("hf://buckets/") and dest:
            prefix = source.split("hf://buckets/", 1)[1].split("/", 2)
            rel_prefix = (prefix[2].rstrip("/") + "/") if len(prefix) == 3 and prefix[2] else ""
            for key, payload in self.data.items():
                if rel_prefix and not key.startswith(rel_prefix):
                    continue
                rel = key[len(rel_prefix):] if rel_prefix else key
                target = Path(dest) / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(payload)
        elif dest and dest.startswith("hf://buckets/") and source:
            prefix = dest.split("hf://buckets/", 1)[1].split("/", 2)
            rel_prefix = (prefix[2].rstrip("/") + "/") if len(prefix) == 3 and prefix[2] else ""
            root = Path(source)
            if root.exists():
                for path in root.rglob("*"):
                    if path.is_file() and not any(part.startswith(".__strands_") for part in path.relative_to(root).parts):
                        self.data[rel_prefix + path.relative_to(root).as_posix()] = path.read_bytes()


@pytest.fixture(autouse=True)
def isolated_factory(monkeypatch):
    monkeypatch.setattr(panel, "_storage", None)
    for key in ("PANEL_STORAGE", "HF_BUCKET_ID", "HF_TOKEN", "PANEL_STORAGE_DIR"):
        monkeypatch.delenv(key, raising=False)


def test_installed_hf_public_api_contract():
    import inspect

    assert "exist_ok" in inspect.signature(HfApi.create_bucket).parameters
    assert "exclude" in inspect.signature(HfApi.sync_bucket).parameters
    assert not hasattr(panel, "HuggingFaceBucketStorage")


def test_in_memory_storage_roundtrip_and_user_isolation():
    alice = panel.get_user_session_storage("alice")
    bob = panel.get_user_session_storage("bob")

    async def run():
        assert isinstance(alice, Storage)
        assert await alice.read("absent") is None
        await alice.delete("absent")
        payload = bytes(range(256)) + b"\x00\xff\r\n"
        await alice.write("raw", payload)
        assert await alice.read("raw") == payload
        await alice.write("notes/a.md", b"tea coffee")
        await bob.write("notes/a.md", b"matcha")
        assert await alice.list("notes/") == ["notes/a.md"]
        assert [r.key for r in await alice.search("coffee")] == ["notes/a.md"]
        assert await bob.search("coffee") == []
        await alice.delete("raw")
        assert await alice.read("raw") is None

    asyncio.run(run())


def test_singleton_and_environment(monkeypatch, tmp_path):
    with ThreadPoolExecutor(max_workers=8) as pool:
        backends = list(pool.map(lambda _: panel.get_panel_storage(), range(32)))
    assert isinstance(backends[0], InMemoryStorage)
    assert all(backend is backends[0] for backend in backends)
    monkeypatch.setenv("PANEL_STORAGE", "huggingface")
    monkeypatch.setenv("PANEL_STORAGE_DIR", str(tmp_path / "hf-local"))
    assert panel.get_panel_storage() is backends[0]
    monkeypatch.setattr(panel, "_storage", None)
    # HF is the authority: no token -> refuse (never an in-memory fallback).
    with pytest.raises(ValueError, match="HF_TOKEN"):
        panel.get_panel_storage()
    assert panel._storage is None
    monkeypatch.setenv("HF_TOKEN", "synthetic-test-token")
    with pytest.raises(ValueError, match="HF_BUCKET_ID"):
        panel.get_panel_storage()
    monkeypatch.setenv("HF_BUCKET_ID", "test/bucket")
    fake = FakeHF()
    client_factory = Mock(return_value=fake)
    monkeypatch.setattr("huggingface_hub.HfApi", client_factory)
    storage = panel.get_panel_storage()
    assert isinstance(storage, panel.HuggingFaceSyncedStorage)
    assert isinstance(storage, LocalFileStorage)
    client_factory.assert_called_once_with(token="synthetic-test-token")
    assert fake.buckets == ["test/bucket"]
    assert len(fake.syncs) == 1 and fake.syncs[0][0] == "hf://buckets/test/bucket/panel"
    assert fake.syncs[0][2] == []
    assert fake.syncs[0][3] == panel.HF_SYNC_EXCLUDE
    assert not hasattr(panel, "HF_SYNC_INCLUDE")
    assert panel.get_panel_storage() is storage
    assert [c for c in fake.calls if c[0] == "create-bucket"] == [("create-bucket", threading.get_ident(), "synthetic-test-token")]
    # hydrate=False validates bucket credentials without blocking startup on sync_bucket.
    monkeypatch.setattr(panel, "_storage", None)
    fake_fast = FakeHF()
    monkeypatch.setattr("huggingface_hub.HfApi", Mock(return_value=fake_fast))
    fast_storage = panel.get_panel_storage(hydrate=False)
    assert isinstance(fast_storage, panel.HuggingFaceSyncedStorage)
    assert fake_fast.buckets == ["test/bucket"]
    assert fake_fast.syncs == []
    monkeypatch.setattr(panel, "_storage", None)
    monkeypatch.setenv("PANEL_STORAGE", "s3")
    with pytest.raises(ValueError, match="PANEL_STORAGE"):
        panel.get_panel_storage()


def test_bucket_creation_failure_is_a_storage_error_not_a_fallback(monkeypatch, tmp_path):
    monkeypatch.setenv("PANEL_STORAGE", "huggingface")
    monkeypatch.setenv("PANEL_STORAGE_DIR", str(tmp_path / "hf-err"))
    monkeypatch.setenv("HF_BUCKET_ID", "test/bucket")
    monkeypatch.setenv("HF_TOKEN", "synthetic-test-token")
    fake = FakeHF()
    fake.fail["create-bucket"] = HfHubHTTPError("forbidden", response=httpx.Response(
        403, request=httpx.Request("POST", "https://example.invalid/bucket")))
    monkeypatch.setattr("huggingface_hub.HfApi", Mock(return_value=fake))
    with pytest.raises(StorageError) as caught:
        panel.get_panel_storage()
    assert caught.value.__cause__ is fake.fail["create-bucket"]
    assert panel._storage is None


def test_local_file_storage_with_bm25_and_user_isolation(monkeypatch, tmp_path):
    """PANEL_STORAGE=local uses native LocalFileStorage + Bm25SearchStrategy and isolates user scopes."""
    monkeypatch.setenv("PANEL_STORAGE", "local")
    monkeypatch.setenv("PANEL_STORAGE_DIR", str(tmp_path / "ron-storage"))
    root = panel.get_panel_storage()
    assert isinstance(root, LocalFileStorage)
    assert isinstance(root._search_strategy, panel.Bm25SearchStrategy)

    alice = panel.get_user_session_storage("alice")
    bob = panel.get_user_session_storage("bob")

    async def run():
        await alice.write("memory/facts/prefs.md", b"Alice prefers dark roast espresso")
        await bob.write("memory/facts/prefs.md", b"Bob prefers green matcha tea")
        alice_hits = await alice.search("espresso")
        assert [r.key for r in alice_hits] == ["memory/facts/prefs.md"]
        assert await alice.search("matcha") == []
        bob_hits = await bob.search("matcha")
        assert [r.key for r in bob_hits] == ["memory/facts/prefs.md"]
        assert await bob.search("espresso") == []

    asyncio.run(run())


def test_two_tier_hf_synced_storage_hydrates_searches_locally_and_flushes(monkeypatch, tmp_path):
    """Two-tier storage serves reads/writes/BM25 locally (<1 ms) and syncs via native HfApi.sync_bucket."""
    fake = FakeHF()
    user_scope = panel._user_scope("alice")
    fake.data[f"{user_scope}/memory/brain/shared/coffee.md"] = b"# Coffee\nAlice loves single origin Ethiopian pour-over."
    monkeypatch.setenv("PANEL_STORAGE", "huggingface")
    monkeypatch.setenv("PANEL_STORAGE_DIR", str(tmp_path / "synced"))
    monkeypatch.setenv("HF_TOKEN", "synthetic-test-token")
    monkeypatch.setenv("HF_BUCKET_ID", "test/bucket")
    monkeypatch.setattr("huggingface_hub.HfApi", Mock(return_value=fake))

    root = panel.get_panel_storage()
    assert isinstance(root, panel.HuggingFaceSyncedStorage)
    assert len(fake.syncs) == 1  # initial hydrate pull

    async def run():
        alice_brain = panel.get_user_session_storage("alice").namespace("memory/brain")
        # Hydrated file is immediately searchable via local SQLite FTS5 BM25 with zero HF network calls.
        hits = await alice_brain.search("Ethiopian")
        assert [h.key for h in hits] == ["shared/coffee.md"]
        assert len(fake.syncs) == 1

        # Writes land on local disk immediately; the HF push starts in the background right away.
        await alice_brain.write("panel/flights.md", b"# Flights\nPrefers window seats.")
        assert [h.key for h in await alice_brain.search("window")] == ["panel/flights.md"]

        # Shutdown flush pushes local state to HF bucket, excluding Strands internal SQLite index files.
        await panel.flush_panel_storage()
        assert len(fake.syncs) >= 2 and fake.syncs[-1][1] == "hf://buckets/test/bucket/panel"
        assert f"{user_scope}/memory/brain/panel/flights.md" in fake.data
        assert not any(".__strands_" in k for k in fake.data)

    asyncio.run(run())
