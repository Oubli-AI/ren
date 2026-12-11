"""Two-tier native Strands byte storage: fast local NVMe hot path + durable Hugging Face Bucket sync.

Hot-path storage uses Strands' native ``LocalFileStorage`` with SQLite FTS5 ``Bm25SearchStrategy``
(<1 ms reads, writes, and full-text search; zero external network round-trips per turn).

When ``PANEL_STORAGE=huggingface``, ``HuggingFaceSyncedStorage`` (a ``LocalFileStorage`` subclass)
pairs that local NVMe store with native Hugging Face Buckets via ``HfApi.sync_bucket`` (Xet 64 KB
chunk-deduplicated delta sync):
- **Boot**: ``create_bucket(..., private=True, exist_ok=True)`` verifies credentials/bucket at
  startup, then pulls any newer files from ``hf://buckets/<bucket_id>`` to local disk and indexes
  them through public ``Bm25SearchStrategy.index()`` (excluding ``.__strands_*`` SQLite index files).
- **Runtime**: every write/delete hits local disk immediately (<1 ms) and triggers a debounced
  background ``HfApi.sync_bucket`` push off the hot path (``HF_SYNC_DEBOUNCE_SECONDS``, default 15s).
- **Shutdown**: ``flush_panel_storage()`` runs one final synchronous push before process exit.
"""

from __future__ import annotations

import asyncio
import builtins
import hashlib
import logging
import os
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from strands.storage import InMemoryStorage, LocalFileStorage, Storage
from strands.storage.search import KeywordSearchStrategy, SearchStrategy
from strands.storage.search.bm25 import Bm25SearchStrategy
from strands.storage.storage import (
    _NAMESPACED,
    StorageSearchResult,
    _NamespacedStorage,
    _normalize_key,
    _normalize_prefix,
)
from strands.types.exceptions import StorageError

logger = logging.getLogger(__name__)

#: Exclude local SQLite FTS5 index files when syncing with Hugging Face Buckets.
HF_SYNC_EXCLUDE: list[str] = [".__strands_*", "**/.__strands_*"]
#: Only sync panel sessions/memory/journals (never large unrelated workspace/ artifacts).
HF_SYNC_INCLUDE: list[str] = ["panel/*"]
DEFAULT_HF_SYNC_DEBOUNCE_SECONDS = 15.0


def _path(value: str, *, prefix: bool = False) -> str:
    """Delegate to the native SDK key/prefix normalizers, also rejecting NUL and '.' segments."""
    if not isinstance(value, str) or "\x00" in value:
        raise StorageError("Storage keys must be strings without backslashes or NUL")
    normalized = _normalize_prefix(value) if prefix else _normalize_key(value)
    if "." in normalized.split("/"):
        raise StorageError("Relative path segments are not allowed in storage keys")
    return normalized


class _NotifyingLocalStorage(LocalFileStorage):
    """Native ``LocalFileStorage`` whose writes/deletes notify a root sync callback.

    Preserves ``LocalFileStorage`` identity and ``base_dir`` across ``.namespace()`` calls so
    Strands' ``Bm25SearchStrategy`` SQLite FTS5 indexing works natively at every namespace level.
    """

    def __init__(
        self,
        base_dir: str | Path,
        *,
        sandbox: Any = None,
        search_strategy: SearchStrategy[Any] | None = None,
        on_mutate: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(str(base_dir), sandbox=sandbox, search_strategy=search_strategy)
        self._on_mutate = on_mutate

    async def write(self, key: str, data: bytes) -> None:
        await super().write(key, data)
        if self._on_mutate is not None:
            self._on_mutate()

    async def delete(self, key: str) -> None:
        await super().delete(key)
        if self._on_mutate is not None:
            self._on_mutate()

    def namespace(self, prefix: str) -> _NotifyingLocalStorage:
        normalized = _normalize_prefix(prefix).rstrip("/")
        sub_dir = os.path.join(self._base_dir, *normalized.split("/")) if normalized else self._base_dir
        scoped = _NotifyingLocalStorage(
            sub_dir,
            sandbox=self._sandbox,
            search_strategy=self._search_strategy,
            on_mutate=self._on_mutate,
        )
        scoped._namespaced = _NAMESPACED  # type: ignore[attr-defined]
        return scoped


class HuggingFaceSyncedStorage(_NotifyingLocalStorage):
    """Two-tier native storage: ``LocalFileStorage`` + ``Bm25SearchStrategy`` synced to an HF Bucket.

    All reads, writes, deletes, listings, and BM25 searches execute locally in <1 ms. Durable
    long-term persistence uses ``huggingface_hub.HfApi.sync_bucket`` (Xet chunk-deduplicated):
    delta-pull at startup, debounced background push after mutations, and final flush on shutdown.
    """

    def __init__(
        self,
        bucket_id: str,
        local_dir: str | Path,
        *,
        token: str | None = None,
        client: Any = None,
        search_strategy: SearchStrategy[Any] | None = None,
        sync_debounce_seconds: float | None = None,
    ) -> None:
        from huggingface_hub import HfApi

        if not bucket_id or len(bucket_id.split("/")) != 2 or any(
            not part.strip() or part in (".", "..") for part in bucket_id.split("/")
        ):
            raise ValueError("HF_BUCKET_ID must be 'namespace/bucket-name'")
        self.bucket_id = bucket_id
        self.bucket_uri = f"hf://buckets/{bucket_id}"
        self._token: str | bool = token or False
        self._client = client if client is not None else HfApi(token=self._token)
        if sync_debounce_seconds is None:
            raw = os.environ.get("HF_SYNC_DEBOUNCE_SECONDS", "").strip()
            sync_debounce_seconds = float(raw) if raw else DEFAULT_HF_SYNC_DEBOUNCE_SECONDS
        self._debounce = max(0.0, sync_debounce_seconds)
        self._dirty = False
        self._sync_thread_lock = threading.Lock()
        self._sync_task: asyncio.Task[None] | None = None
        super().__init__(
            local_dir,
            search_strategy=search_strategy or Bm25SearchStrategy(),
            on_mutate=self._schedule_push,
        )

    def ensure_bucket(self, *, hydrate: bool = True) -> None:
        """Create the private HF bucket if missing and optionally hydrate local storage via ``sync_bucket``."""
        Path(self._base_dir).mkdir(parents=True, exist_ok=True)
        try:
            self._client.create_bucket(self.bucket_id, private=True, exist_ok=True, token=self._token)
        except Exception as error:
            raise StorageError(f"HF Bucket {self.bucket_id!r} is unavailable") from error
        if hydrate:
            self.pull_sync()

    def pull_sync(self) -> None:
        """Delta-pull remote bucket contents into local storage (non-destructive, panel/ only, excludes FTS5 DBs)."""
        Path(self._base_dir).mkdir(parents=True, exist_ok=True)
        try:
            with self._sync_thread_lock:
                self._client.sync_bucket(
                    self.bucket_uri,
                    self._base_dir,
                    delete=False,
                    include=HF_SYNC_INCLUDE,
                    exclude=HF_SYNC_EXCLUDE,
                    quiet=True,
                    token=self._token,
                )
        except Exception as error:
            logger.warning("bucket=<%s>, error=<%s> | initial HF bucket pull skipped; using local state",
                           self.bucket_id, error)
            return
        self._warm_bm25_sync()

    def _warm_bm25_sync(self) -> None:
        """Index pulled markdown files through public ``Bm25SearchStrategy.index()``."""
        strategy = self._search_strategy
        if not isinstance(strategy, Bm25SearchStrategy):
            return
        root = Path(self._base_dir)
        entries: list[tuple[Path, str, bytes]] = []
        for md_file in root.rglob("*.md"):
            rel_parts = md_file.relative_to(root).parts
            if any(part.startswith(".") for part in rel_parts):
                continue
            try:
                data = md_file.read_bytes()
            except OSError:
                continue
            for idx, part in enumerate(rel_parts):
                if part == "memory" and idx + 1 < len(rel_parts):
                    store_dir = root.joinpath(*rel_parts[: idx + 2])
                    rel_key = "/".join(rel_parts[idx + 2 :])
                    if rel_key:
                        entries.append((store_dir, rel_key, data))
                    break
        if not entries:
            return

        async def _index_all() -> None:
            for store_dir, rel_key, data in entries:
                await strategy.index(LocalFileStorage(str(store_dir), search_strategy=strategy), rel_key, data)

        try:
            asyncio.get_running_loop()
        except RuntimeError:
            asyncio.run(_index_all())
        else:
            with ThreadPoolExecutor(max_workers=1) as pool:
                pool.submit(asyncio.run, _index_all()).result()

    def push_sync(self) -> None:
        """Delta-push local storage changes to the HF Bucket via Xet chunk deduplication (panel/ only)."""
        with self._sync_thread_lock:
            self._dirty = False
            self._client.sync_bucket(
                self._base_dir,
                self.bucket_uri,
                delete=False,
                include=HF_SYNC_INCLUDE,
                exclude=HF_SYNC_EXCLUDE,
                quiet=True,
                token=self._token,
            )

    def _schedule_push(self) -> None:
        self._dirty = True
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        if self._sync_task is not None and not self._sync_task.done():
            return

        async def _debounced() -> None:
            try:
                if self._debounce > 0:
                    await asyncio.sleep(self._debounce)
                while self._dirty:
                    await asyncio.to_thread(self.push_sync)
            except asyncio.CancelledError:
                raise
            except Exception as error:
                self._dirty = True
                logger.warning("bucket=<%s>, error=<%s> | background HF bucket sync failed; will retry",
                               self.bucket_id, error)

        self._sync_task = loop.create_task(_debounced(), name=f"hf-bucket-sync-{self.bucket_id}")

    async def flush_sync(self) -> None:
        """Cancel any pending debounce wait and push all dirty local changes before shutdown."""
        task = self._sync_task
        self._sync_task = None
        if task is not None and not task.done():
            task.cancel()
            try:
                await task
            except BaseException:
                pass
        if self._dirty:
            try:
                await asyncio.to_thread(self.push_sync)
            except Exception as error:
                logger.warning("bucket=<%s>, error=<%s> | shutdown HF bucket sync failed", self.bucket_id, error)


class _ScopedStorage(_NamespacedStorage):
    """Scoped storage wrapper for non-filesystem backends (``InMemoryStorage``)."""

    _namespaced = None
    _keyword_strategy = KeywordSearchStrategy()

    def __init__(self, storage: Storage, prefix: str) -> None:
        super().__init__(storage, _path(prefix, prefix=True))

    async def write(self, key: str, data: bytes) -> None:
        await self._storage.write(self._prefix + _path(key), data)

    async def read(self, key: str) -> bytes | None:
        return await self._storage.read(self._prefix + _path(key))

    async def delete(self, key: str) -> None:
        await self._storage.delete(self._prefix + _path(key))

    async def list(self, query: str = "") -> builtins.list[str]:
        prefix = self._prefix + _path(query, prefix=True)
        return sorted(key[len(self._prefix):] for key in await self._storage.list(prefix)
                      if key.startswith(prefix))

    async def search(self, query: str) -> builtins.list[StorageSearchResult]:
        strategy = getattr(self._storage, "_search_strategy", None)
        if strategy is not None and getattr(strategy, "requires_host_fs", False):
            return await super().search(query)
        return await self._keyword_strategy.search(self, query)

    def namespace(self, prefix: str) -> _ScopedStorage:
        return _ScopedStorage(self._storage, self._prefix + _path(prefix, prefix=True))


_factory_lock = threading.Lock()
_storage: Storage | None = None


def _default_local_dir(suffix: str = "") -> str:
    configured = os.environ.get("PANEL_STORAGE_DIR", "").strip()
    if configured:
        return configured
    root = Path.home() / ".ron" / "storage"
    return str(root / suffix) if suffix else str(root)


def get_panel_storage(*, hydrate: bool = True) -> Storage:
    """Return the process singleton; environment changes require a restart.

    - ``PANEL_STORAGE=huggingface``: two-tier native ``HuggingFaceSyncedStorage`` (local NVMe
      ``LocalFileStorage`` + SQLite FTS5 ``Bm25SearchStrategy`` on the hot path, synced via
      native ``HfApi.sync_bucket`` to ``HF_BUCKET_ID`` for durable long-term memory & storage).
    - ``PANEL_STORAGE=local`` (or ``file``): native ``LocalFileStorage`` + ``Bm25SearchStrategy``.
    - ``PANEL_STORAGE=memory``: native ``InMemoryStorage`` (unit tests).
    """
    global _storage
    with _factory_lock:
        if _storage is None:
            mode = os.environ.get("PANEL_STORAGE", "memory").strip().lower()
            if mode == "memory":
                _storage = InMemoryStorage()
            elif mode in ("local", "file"):
                _storage = LocalFileStorage(_default_local_dir(), search_strategy=Bm25SearchStrategy())
            elif mode == "huggingface":
                token = os.environ.get("HF_TOKEN", "").strip()
                if not token:
                    raise ValueError("PANEL_STORAGE=huggingface requires HF_TOKEN")
                bucket_id = os.environ.get("HF_BUCKET_ID", "")
                local_dir = _default_local_dir(f"hf-{hashlib.sha256(bucket_id.encode()).hexdigest()[:12]}")
                synced = HuggingFaceSyncedStorage(bucket_id, local_dir, token=token)
                synced.ensure_bucket(hydrate=hydrate)
                _storage = synced
            else:
                raise ValueError("PANEL_STORAGE must be 'memory', 'local', or 'huggingface'")
        return _storage


def start_background_hydration() -> asyncio.Task[None] | None:
    """Pull remote HF bucket ``panel/*`` files in the background so server boot never blocks."""
    storage = _storage
    if not isinstance(storage, HuggingFaceSyncedStorage):
        return None
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return None
    return loop.create_task(asyncio.to_thread(storage.pull_sync), name="hf-bucket-hydrate")


async def flush_panel_storage() -> None:
    """Flush any pending two-tier HF Bucket sync and close local BM25 connections on shutdown."""
    storage = _storage
    if isinstance(storage, HuggingFaceSyncedStorage):
        await storage.flush_sync()
    strategy = getattr(storage, "_search_strategy", None)
    if isinstance(strategy, Bm25SearchStrategy):
        try:
            await strategy.close()
        except Exception:
            logger.debug("BM25 strategy close skipped", exc_info=True)


def _user_scope(user_id: str) -> str:
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("user_id must be a non-empty string")
    return f"panel/users/{hashlib.sha256(user_id.encode('utf-8')).hexdigest()}"


def get_scoped_storage(scope: str) -> Storage:
    """Return a root ``Storage`` isolated under ``scope`` without marking ``_NAMESPACED``."""
    root = get_panel_storage()
    if isinstance(root, _NotifyingLocalStorage):
        scoped_dir = os.path.join(root.base_dir, *scope.split("/"))
        return _NotifyingLocalStorage(
            scoped_dir,
            sandbox=root._sandbox,
            search_strategy=root._search_strategy,
            on_mutate=root._on_mutate,
        )
    if isinstance(root, LocalFileStorage):
        scoped_dir = os.path.join(root.base_dir, *scope.split("/"))
        return LocalFileStorage(
            scoped_dir,
            sandbox=root._sandbox,
            search_strategy=root._search_strategy,
        )
    return _ScopedStorage(root, scope)


def get_user_session_storage(user_id: str) -> Storage:
    """Return a user-isolated ``Storage`` for sessions, memory stores, and context offloading.

    When the root storage is a native ``LocalFileStorage`` (including ``HuggingFaceSyncedStorage``),
    constructs a fresh user-rooted ``LocalFileStorage`` / ``_NotifyingLocalStorage`` sharing the
    same ``Bm25SearchStrategy`` so ``FileMemoryStore``, ``SnapshotSessionManager``, and
    ``ContextOffloader`` can each take their own native ``.namespace()`` subdirectory.
    """
    return get_scoped_storage(_user_scope(user_id))


def thread_agent_id(user_id: str) -> str:
    """The one native ``agent_id`` every Ron agent uses for a user's threads."""
    return "panel-" + hashlib.sha256(user_id.encode()).hexdigest()[:32]
