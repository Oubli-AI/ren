"""Two-tier native Strands byte storage: fast local NVMe hot path + durable Hugging Face Bucket sync.

Hot-path storage uses Strands' native ``LocalFileStorage`` with SQLite FTS5 ``Bm25SearchStrategy``
(<1 ms reads, writes, and full-text search; zero external network round-trips per turn).

When ``PANEL_STORAGE=huggingface``, ``HuggingFaceSyncedStorage`` (a ``LocalFileStorage`` subclass)
pairs that local NVMe store with native Hugging Face Buckets via ``HfApi.sync_bucket`` (Xet 64 KB
chunk-deduplicated delta sync):
- **Boot**: ``create_bucket(..., private=True, exist_ok=True)`` verifies credentials/bucket at
  startup, then pulls any newer files from ``hf://buckets/<bucket_id>`` to local disk and warms
  the local BM25 index (excluding ``.__strands_*`` SQLite index files).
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
from collections import OrderedDict
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, TypeVar

from strands.session import SnapshotSessionManager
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

T = TypeVar("T")

#: Exclude local SQLite FTS5 index files when syncing with Hugging Face Buckets.
HF_SYNC_EXCLUDE: list[str] = [".__strands_*", "**/.__strands_*"]
DEFAULT_HF_SYNC_DEBOUNCE_SECONDS = 15.0


def _path(value: str, *, prefix: bool = False) -> str:
    """Delegate to the native SDK key/prefix normalizers, also rejecting NUL and '.' segments."""
    if not isinstance(value, str) or "\x00" in value:
        raise StorageError("Storage keys must be strings without backslashes or NUL")
    normalized = _normalize_prefix(value) if prefix else _normalize_key(value)
    if "." in normalized.split("/"):
        raise StorageError("Relative path segments are not allowed in storage keys")
    return normalized


async def _run_sync(operation: Callable[[], T]) -> T:
    """Offload all blocking work, retaining write ownership on cancellation."""
    task = asyncio.create_task(asyncio.to_thread(operation))
    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:
        while not task.done():
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                continue
            except Exception:
                break
        if not task.cancelled():
            task.exception()
        raise


#: Default bound of the content-addressed read cache (bytes of cached object data).
DEFAULT_CACHE_BYTES = 64 * 1024 * 1024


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

    def ensure_bucket(self) -> None:
        """Create the private HF bucket if missing and hydrate local storage via ``sync_bucket``."""
        Path(self._base_dir).mkdir(parents=True, exist_ok=True)
        try:
            self._client.create_bucket(self.bucket_id, private=True, exist_ok=True, token=self._token)
        except Exception as error:
            raise StorageError(f"HF Bucket {self.bucket_id!r} is unavailable") from error
        self.pull_sync()

    def pull_sync(self) -> None:
        """Delta-pull remote bucket contents into local storage (non-destructive, excludes FTS5 DBs)."""
        Path(self._base_dir).mkdir(parents=True, exist_ok=True)
        try:
            with self._sync_thread_lock:
                self._client.sync_bucket(
                    self.bucket_uri,
                    self._base_dir,
                    delete=False,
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
        """Index pulled markdown files into their per-directory SQLite FTS5 BM25 indexes (MD5-deduped)."""
        strategy = self._search_strategy
        if not isinstance(strategy, Bm25SearchStrategy):
            return
        root = Path(self._base_dir)
        for md_file in root.rglob("*.md"):
            if any(part.startswith(".") for part in md_file.relative_to(root).parts):
                continue
            try:
                data = md_file.read_bytes()
            except OSError:
                continue
            # Index in the store directory (e.g. memory/brain, memory/tasks, or user scope) so FTS5 is warm.
            rel_parts = md_file.relative_to(root).parts
            for idx, part in enumerate(rel_parts):
                if part == "memory" and idx + 1 < len(rel_parts):
                    store_dir = root.joinpath(*rel_parts[: idx + 2])
                    rel_key = "/".join(rel_parts[idx + 2 :])
                    if rel_key:
                        store_view = LocalFileStorage(str(store_dir), search_strategy=strategy)
                        conn = strategy._ensure_connection(store_view)
                        digest = hashlib.md5(data, usedforsecurity=False).hexdigest()
                        strategy._upsert(conn, rel_key, data.decode("utf-8", errors="replace"), digest)
                    break

    def push_sync(self) -> None:
        """Delta-push local storage changes to the HF Bucket via Xet chunk deduplication."""
        with self._sync_thread_lock:
            self._dirty = False
            self._client.sync_bucket(
                self._base_dir,
                self.bucket_uri,
                delete=False,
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


class HuggingFaceBucketStorage:
    """Direct per-key ``Storage`` over an HF Bucket (retained for direct unit/integration callers).

    Production ``PANEL_STORAGE=huggingface`` uses :class:`HuggingFaceSyncedStorage` (local NVMe
    hot path + native ``HfApi.sync_bucket`` durability) to avoid blocking hot-path HTTP round-trips.
    """

    def __init__(self, bucket_id: str, *, token: str | None = None, client: Any = None,
                 search_strategy: SearchStrategy[Any] | None = None,
                 cache_bytes: int = DEFAULT_CACHE_BYTES) -> None:
        from huggingface_hub import HfApi

        if not bucket_id or len(bucket_id.split("/")) != 2 or any(
            not part.strip() or part in (".", "..") for part in bucket_id.split("/")
        ):
            raise ValueError("HF_BUCKET_ID must be 'namespace/bucket-name'")
        if cache_bytes < 0:
            raise ValueError("cache_bytes must be >= 0")
        self.bucket_id = bucket_id
        self._token: str | bool = token or False
        self._client = client if client is not None else HfApi(token=self._token)
        self._search_strategy: SearchStrategy[Any] = search_strategy or KeywordSearchStrategy()
        self._cache_bytes = cache_bytes
        self._cache: OrderedDict[str, tuple[str, bytes]] = OrderedDict()
        self._cached_bytes = 0
        self._hashes: dict[str, str] | None = None
        self._cache_lock = threading.Lock()

    def _remember(self, key: str, digest: str, data: bytes) -> None:
        if self._cache_bytes == 0 or len(data) > self._cache_bytes:
            return
        with self._cache_lock:
            previous = self._cache.pop(key, None)
            if previous is not None:
                self._cached_bytes -= len(previous[1])
            self._cache[key] = (digest, data)
            self._cached_bytes += len(data)
            while self._cached_bytes > self._cache_bytes and self._cache:
                _, (_, evicted) = self._cache.popitem(last=False)
                self._cached_bytes -= len(evicted)

    def _forget(self, key: str) -> None:
        with self._cache_lock:
            previous = self._cache.pop(key, None)
            if previous is not None:
                self._cached_bytes -= len(previous[1])
            if self._hashes is not None:
                self._hashes.pop(key, None)

    def _cached(self, key: str) -> bytes | None:
        with self._cache_lock:
            if self._hashes is None or key not in self._cache:
                return None
            digest = self._hashes.get(key)
            cached_digest, data = self._cache[key]
            if digest is None or digest != cached_digest:
                self._cache.pop(key)
                self._cached_bytes -= len(data)
                return None
            self._cache.move_to_end(key)
            return data

    def _record_listing(self, files: builtins.list[Any], prefix: str) -> None:
        with self._cache_lock:
            hashes = dict(self._hashes or {})
            for key in [key for key in hashes if key.startswith(prefix)]:
                hashes.pop(key)
            for entry in files:
                digest = getattr(entry, "xet_hash", None)
                if digest:
                    hashes[entry.path] = str(digest)
            self._hashes = hashes

    def ensure_bucket(self) -> None:
        try:
            self._client.create_bucket(self.bucket_id, private=True, exist_ok=True, token=self._token)
        except Exception as error:
            raise StorageError(f"HF Bucket {self.bucket_id!r} is unavailable") from error

    async def write(self, key: str, data: bytes) -> None:
        key = _path(key)
        payload = bytes(data)
        self._forget(key)
        try:
            await _run_sync(lambda: self._client.batch_bucket_files(
                self.bucket_id, add=[(payload, key)], token=self._token,
            ))
        except Exception as error:
            raise StorageError(f"HF Bucket write failed for {key!r}") from error
        await self._search_strategy.index(self, key, payload)

    async def read(self, key: str) -> bytes | None:
        from huggingface_hub.errors import EntryNotFoundError

        key = _path(key)
        cached = self._cached(key)
        if cached is not None:
            return cached

        def download() -> tuple[bytes, str | None]:
            with TemporaryDirectory(prefix="panel-bucket-") as directory:
                target = Path(directory) / "object"
                self._client.download_bucket_files(
                    self.bucket_id, [(key, target)],
                    raise_on_missing_files=True, token=self._token,
                )
                data = target.read_bytes()
            with self._cache_lock:
                digest = self._hashes.get(key) if self._hashes is not None else None
            return data, digest

        try:
            data, digest = await _run_sync(download)
        except EntryNotFoundError:
            self._forget(key)
            return None
        except Exception as error:
            raise StorageError(f"HF Bucket read failed for {key!r}") from error
        if digest:
            self._remember(key, digest, data)
        return data

    async def delete(self, key: str) -> None:
        from huggingface_hub.errors import EntryNotFoundError

        key = _path(key)
        self._forget(key)

        def delete() -> None:
            entries = builtins.list(self._client.get_bucket_paths_info(
                self.bucket_id, [key], token=self._token,
            ))
            if any(entry.path == key for entry in entries):
                self._client.batch_bucket_files(self.bucket_id, delete=[key], token=self._token)

        try:
            await _run_sync(delete)
        except EntryNotFoundError:
            pass
        except Exception as error:
            raise StorageError(f"HF Bucket delete failed for {key!r}") from error

    async def list(self, query: str = "") -> builtins.list[str]:
        from huggingface_hub import BucketFile

        prefix = _path(query, prefix=True)

        def listing() -> builtins.list[Any]:
            return [
                entry for entry in self._client.list_bucket_tree(
                    self.bucket_id, prefix=prefix or None, recursive=True, token=self._token,
                )
                if isinstance(entry, BucketFile) and entry.path.startswith(prefix)
            ]

        try:
            files = await _run_sync(listing)
        except Exception as error:
            raise StorageError(f"HF Bucket listing failed for prefix {prefix!r}") from error
        self._record_listing(files, prefix)
        return sorted({entry.path for entry in files})

    async def search(self, query: str) -> builtins.list[StorageSearchResult]:
        return await self._search_strategy.search(self, query)

    def namespace(self, prefix: str) -> _ScopedStorage:
        return _ScopedStorage(self, prefix)


class _ScopedStorage(_NamespacedStorage):
    """Scoped storage wrapper for non-filesystem backends (``InMemoryStorage``, ``HuggingFaceBucketStorage``)."""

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


def get_panel_storage() -> Storage:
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
                synced.ensure_bucket()
                _storage = synced
            else:
                raise ValueError("PANEL_STORAGE must be 'memory', 'local', or 'huggingface'")
        return _storage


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


def get_user_session_storage(user_id: str) -> Storage:
    """Return a user-isolated ``Storage`` for sessions, memory stores, and context offloading.

    When the root storage is a native ``LocalFileStorage`` (including ``HuggingFaceSyncedStorage``),
    returns a real ``LocalFileStorage`` scoped to the user's subdirectory with ``_namespaced=None``
    so ``FileMemoryStore``, ``SnapshotSessionManager``, and ``ContextOffloader`` each receive their
    own native ``LocalFileStorage`` subdirectory and SQLite FTS5 BM25 index.
    """
    root = get_panel_storage()
    scope = _user_scope(user_id)
    if isinstance(root, LocalFileStorage):
        scoped = root.namespace(scope)
        scoped._namespaced = None  # type: ignore[attr-defined]
        return scoped
    return _ScopedStorage(root, scope)


def thread_agent_id(user_id: str) -> str:
    """The one native ``agent_id`` every Ron agent uses for a user's threads."""
    return "panel-" + hashlib.sha256(user_id.encode()).hexdigest()[:32]


class ThreadSessionManager(SnapshotSessionManager):
    """``SnapshotSessionManager`` for a thread shared by Chat ``Agent`` and Live ``BidiAgent``."""

    def _capture(self, agent: Any) -> Any:
        return agent.take_snapshot(preset="session")


def thread_session_manager(user_id: str, session_id: str, **kwargs: Any) -> ThreadSessionManager:
    """The native session manager for one of this user's threads (same key for every agent kind)."""
    return ThreadSessionManager(session_id, storage=get_user_session_storage(user_id), **kwargs)
