"""Native Strands byte storage (Hugging Face Buckets, local files or in-memory) and user-scoped thread sessions.

Long-term memory lives in ``core/memory.py`` and ``core/dreaming.py`` on top of :func:`get_user_session_storage`.

With ``PANEL_STORAGE=huggingface`` every read, write, delete and listing goes to the bucket itself
(``HuggingFaceBucketStorage``), so the server, the phone's agents and every desktop share one live copy.
Hugging Face mode uses huggingface_hub==1.20.1. Configuration is read from the environment only, on first
factory use. No dotenv or local Hugging Face credential files are loaded by this module.
"""

from __future__ import annotations

import asyncio
import builtins
import hashlib
import logging
import os
import re
import shutil
import tempfile
import threading
import time
import uuid
import weakref
from collections import OrderedDict
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

from strands.session import SnapshotSessionManager
from strands.storage import InMemoryStorage, LocalFileStorage, Storage
from strands.storage.search import KeywordSearchStrategy, SearchStrategy
from strands.storage.search.bm25 import Bm25SearchStrategy
from strands.storage.storage import StorageSearchResult
from strands.types.exceptions import StorageError

logger = logging.getLogger(__name__)

T = TypeVar("T")
_SLASH_RUNS = re.compile(r"/+")


def _path(value: str, *, prefix: bool = False) -> str:
    """Validate and normalize a '/'-separated storage key or prefix."""
    if not isinstance(value, str) or "\x00" in value or "\\" in value:
        raise StorageError("Storage keys must be strings without backslashes or NUL")
    normalized = _SLASH_RUNS.sub("/", value).strip("/")
    if not normalized:
        if prefix:
            return ""
        raise StorageError("Storage key must not be empty")
    segments = normalized.split("/")
    if ".." in segments:
        raise StorageError("'..' path segments are not allowed in storage keys")
    if "." in segments:
        raise StorageError("Relative path segments are not allowed in storage keys")
    return f"{normalized}/" if prefix else normalized


async def _run_sync(operation: Callable[[], T]) -> T:
    """Offload all blocking work, retaining write ownership on cancellation.

    Cancelling to_thread does not stop its worker. Wait until it finishes before
    propagating cancellation so a memory lock cannot be released mid-upload.
    """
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
            task.exception()  # Retrieve any worker failure; cancellation wins.
        raise


#: Default bound of the content-addressed read cache (bytes of cached object data).
DEFAULT_CACHE_BYTES = 64 * 1024 * 1024


class PromptPreservingSnapshotSessionManager(SnapshotSessionManager):
    """SnapshotSessionManager that omits ``system_prompt`` so code-composed prompts stay fresh across restarts."""

    def _capture(self, agent: Any) -> Any:
        return agent.take_snapshot(preset="session")

    async def _restore(self, agent: Any, *, snapshot_id: str | None = None) -> bool:
        current_prompt = agent.system_prompt
        restored = await super()._restore(agent, snapshot_id=snapshot_id)
        if restored:
            agent.system_prompt = current_prompt
        return restored


class HuggingFaceBucketStorage:
    """Native ``Storage`` over an HF Bucket, using the public synchronous API.

    Only EntryNotFoundError means a missing object. Authentication failures,
    missing buckets, generic 404s, transfer errors and local I/O failures surface
    as StorageError.

    Like ``InMemoryStorage(search_strategy=)``, ``write`` indexes through the
    ``SearchStrategy`` and ``search`` delegates to it (default
    ``KeywordSearchStrategy``). Reads are cached by the bucket's content hash
    (``BucketFile.xet_hash``) as reported by the latest ``list_bucket_tree`` (and
    write-through on our own writes with a ``local:<sha256>`` digest until a later
    listing confirms the remote ``xet_hash``).
    """

    def __init__(self, bucket_id: str, *, token: str | None = None, client: Any = None,
                 search_strategy: SearchStrategy[Any] | None = None,
                 cache_bytes: int = DEFAULT_CACHE_BYTES,
                 list_ttl: float | None = None) -> None:
        from huggingface_hub import HfApi

        if not bucket_id or len(bucket_id.split("/")) != 2 or any(
            not part.strip() or part in (".", "..") for part in bucket_id.split("/")
        ):
            raise ValueError("HF_BUCKET_ID must be 'namespace/bucket-name'")
        if cache_bytes < 0:
            raise ValueError("cache_bytes must be >= 0")
        resolved_list_ttl = (
            float(os.getenv("RON_STORAGE_LIST_TTL_SECONDS", "5.0"))
            if list_ttl is None else float(list_ttl)
        )
        if resolved_list_ttl < 0:
            raise ValueError("list_ttl must be >= 0")
        self.bucket_id = bucket_id
        # False prevents HfApi from falling back to cached local credentials.
        self._token: str | bool = token or False
        self._client = client if client is not None else HfApi(token=self._token)
        self._search_strategy: SearchStrategy[Any] = search_strategy or KeywordSearchStrategy()
        self._cache_bytes = cache_bytes
        self._list_ttl = resolved_list_ttl
        # key -> (digest, data); insertion order is the LRU order.
        self._cache: OrderedDict[str, tuple[str, bytes]] = OrderedDict()
        self._cached_bytes = 0
        # key -> xet_hash (or local:<sha256>) from the most recent listing/write (None when never populated).
        self._hashes: dict[str, str] | None = None
        # key -> BucketFile from the most recent listing (avoids get_bucket_paths_info RTT on read miss).
        self._entries: dict[str, Any] = {}
        # key -> (local_digest, write_monotonic_ts) for write-through entries awaiting listing confirmation.
        self._local_digests: dict[str, tuple[str, float]] = {}
        # (prefix, recursive) -> (fetched_monotonic_ts, keys)
        self._list_cache: dict[tuple[str, bool], tuple[float, builtins.list[str]]] = {}
        self._inflight_lists: dict[tuple[str, bool], asyncio.Task[builtins.list[str]]] = {}
        self._mutation_seq = 0
        self._scratch_dir: Path | None = Path(tempfile.mkdtemp(prefix="panel-bucket-"))
        self._scratch_finalizer = weakref.finalize(self, shutil.rmtree, str(self._scratch_dir), True)
        self._cache_lock = threading.Lock()

    def close(self) -> None:
        """Clean up the persistent scratch directory used for bucket downloads."""
        with self._cache_lock:
            scratch = self._scratch_dir
            self._scratch_dir = None
        if scratch is not None:
            self._scratch_finalizer()
            shutil.rmtree(scratch, ignore_errors=True)

    def _ensure_scratch_dir(self) -> Path:
        with self._cache_lock:
            if self._scratch_dir is None or not self._scratch_dir.exists():
                self._scratch_dir = Path(tempfile.mkdtemp(prefix="panel-bucket-"))
                self._scratch_finalizer = weakref.finalize(self, shutil.rmtree, str(self._scratch_dir), True)
            return self._scratch_dir

    # --- cache -------------------------------------------------------------------

    def _invalidate_list_cache_locked(self, key: str) -> None:
        self._mutation_seq += 1
        for cache_key in [ck for ck in self._list_cache if key.startswith(ck[0])]:
            self._list_cache.pop(cache_key, None)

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

    def _forget(self, key: str, *, invalidate_lists: bool = False) -> None:
        with self._cache_lock:
            previous = self._cache.pop(key, None)
            if previous is not None:
                self._cached_bytes -= len(previous[1])
            if self._hashes is not None:
                self._hashes.pop(key, None)
            self._entries.pop(key, None)
            self._local_digests.pop(key, None)
            if invalidate_lists:
                self._invalidate_list_cache_locked(key)

    def _cached(self, key: str) -> bytes | None:
        """The cached bytes when the latest listing or write-through reports the same digest."""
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

    def _record_listing(
        self,
        files: builtins.list[Any],
        prefix: str,
        started_at: float,
        *,
        recursive: bool = True,
    ) -> None:
        with self._cache_lock:
            hashes = dict(self._hashes or {})
            listed_paths = {entry.path for entry in files}
            if recursive:
                for key in [key for key in hashes if key.startswith(prefix)]:
                    local_info = self._local_digests.get(key)
                    if local_info is not None and started_at <= local_info[1]:
                        continue
                    if key not in listed_paths:
                        hashes.pop(key, None)
                        self._entries.pop(key, None)
                        if local_info is not None:
                            self._local_digests.pop(key, None)
            for entry in files:
                path = entry.path
                local_info = self._local_digests.get(path)
                if local_info is not None and started_at <= local_info[1]:
                    continue
                self._entries[path] = entry
                digest = getattr(entry, "xet_hash", None)
                if digest:
                    new_digest = str(digest)
                    if local_info is not None:
                        # Upgrade write-through entry to authoritative xet_hash without re-downloading.
                        cached_entry = self._cache.get(path)
                        if cached_entry is not None and cached_entry[0] == local_info[0]:
                            self._cache[path] = (new_digest, cached_entry[1])
                        self._local_digests.pop(path, None)
                    hashes[path] = new_digest
                elif local_info is not None:
                    self._local_digests.pop(path, None)
            self._hashes = hashes

    def ensure_bucket(self) -> None:
        """Create the bucket (private) when it does not exist yet; blocking, call once at startup.

        Raises:
            StorageError: If the bucket cannot be created or inspected.
        """
        try:
            self._client.create_bucket(self.bucket_id, private=True, exist_ok=True, token=self._token)
        except Exception as error:
            raise StorageError(f"HF Bucket {self.bucket_id!r} is unavailable") from error

    # --- Storage -----------------------------------------------------------------

    async def write(self, key: str, data: bytes) -> None:
        key = _path(key)
        payload = bytes(data)
        self._forget(key, invalidate_lists=True)
        try:
            await _run_sync(lambda: self._client.batch_bucket_files(
                self.bucket_id, add=[(payload, key)], token=self._token,
            ))
        except Exception as error:
            raise StorageError(f"HF Bucket write failed for {key!r}") from error
        local_digest = f"local:{hashlib.sha256(payload).hexdigest()}"
        write_ts = time.monotonic()
        with self._cache_lock:
            if self._hashes is None:
                self._hashes = {}
            self._hashes[key] = local_digest
            self._entries.pop(key, None)
            self._local_digests[key] = (local_digest, write_ts)
            self._invalidate_list_cache_locked(key)
        self._remember(key, local_digest, payload)
        await self._search_strategy.index(self, key, payload)

    async def read(self, key: str) -> bytes | None:
        from huggingface_hub.errors import EntryNotFoundError

        key = _path(key)
        cached = self._cached(key)
        if cached is not None:
            return cached

        with self._cache_lock:
            known_entry = self._entries.get(key)
            known_digest = self._hashes.get(key) if self._hashes is not None else None

        def download() -> tuple[bytes, str | None]:
            # Reuse one persistent scratch dir per storage instance and unlink each temp file in finally.
            scratch = self._ensure_scratch_dir()
            target = scratch / uuid.uuid4().hex
            try:
                self._client.download_bucket_files(
                    self.bucket_id, [(known_entry or key, target)],
                    raise_on_missing_files=True, token=self._token,
                )
                data = target.read_bytes()
            finally:
                target.unlink(missing_ok=True)
            return data, known_digest

        try:
            data, digest = await _run_sync(download)
        except EntryNotFoundError:
            self._forget(key)
            return None
        except Exception as error:
            raise StorageError(f"HF Bucket read failed for {key!r}") from error
        if digest:
            with self._cache_lock:
                current = self._hashes.get(key) if self._hashes is not None else None
            if current == digest:
                self._remember(key, digest, data)
        return data

    async def delete(self, key: str) -> None:
        from huggingface_hub.errors import EntryNotFoundError

        key = _path(key)
        self._forget(key, invalidate_lists=True)

        def delete() -> None:
            # paths-info omits missing files but fails on missing/inaccessible
            # buckets. Both obtaining and exhausting this lazy iterator are I/O.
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
        with self._cache_lock:
            self._invalidate_list_cache_locked(key)

    async def list(self, query: str = "", *, recursive: bool = True) -> builtins.list[str]:
        from huggingface_hub import BucketFile

        prefix = _path(query, prefix=True)
        cache_key = (prefix, bool(recursive))
        if self._list_ttl > 0:
            with self._cache_lock:
                cached = self._list_cache.get(cache_key)
                if cached is not None and (time.monotonic() - cached[0]) < self._list_ttl:
                    return builtins.list(cached[1])

        inflight = self._inflight_lists.get(cache_key)
        if inflight is not None:
            return builtins.list(await asyncio.shield(inflight))

        async def _fetch() -> builtins.list[str]:
            started_at = time.monotonic()
            with self._cache_lock:
                seq_before = self._mutation_seq

            def listing() -> builtins.list[Any]:
                return [
                    entry for entry in self._client.list_bucket_tree(
                        self.bucket_id, prefix=prefix or None, recursive=recursive, token=self._token,
                    )
                    if isinstance(entry, BucketFile) and entry.path.startswith(prefix)
                ]

            try:
                files = await _run_sync(listing)
            except Exception as error:
                raise StorageError(f"HF Bucket listing failed for prefix {prefix!r}") from error
            self._record_listing(files, prefix, started_at, recursive=recursive)
            keys = sorted({entry.path for entry in files})
            if self._list_ttl > 0:
                with self._cache_lock:
                    if self._mutation_seq == seq_before:
                        self._list_cache[cache_key] = (time.monotonic(), keys)
            return keys

        task = asyncio.create_task(_fetch())
        self._inflight_lists[cache_key] = task
        try:
            return builtins.list(await asyncio.shield(task))
        finally:
            if self._inflight_lists.get(cache_key) is task and task.done():
                self._inflight_lists.pop(cache_key, None)

    async def search(self, query: str) -> builtins.list[StorageSearchResult]:
        return [
            result for result in await self._search_strategy.search(self, query)
            if not result.key.rsplit("/", 1)[-1].startswith(".")
        ]

    def namespace(self, prefix: str) -> _ScopedStorage:
        return _ScopedStorage(self, prefix)


class _ScopedStorage(Storage):
    """Prefix-scoped view implementing the public ``Storage`` protocol for non-filesystem backends
    (the bucket, ``InMemoryStorage``), filtering hidden dotfiles during keyword search."""

    _keyword_strategy = KeywordSearchStrategy()

    def __init__(self, storage: Storage, prefix: str) -> None:
        self._storage = storage
        self._prefix = _path(prefix, prefix=True)

    async def write(self, key: str, data: bytes) -> None:
        await self._storage.write(self._prefix + _path(key), data)

    async def read(self, key: str) -> bytes | None:
        return await self._storage.read(self._prefix + _path(key))

    async def delete(self, key: str) -> None:
        await self._storage.delete(self._prefix + _path(key))

    async def list(self, query: str = "", *, recursive: bool = True) -> builtins.list[str]:
        prefix = self._prefix + _path(query, prefix=True)
        if isinstance(self._storage, (HuggingFaceBucketStorage, _ScopedStorage)):
            keys = await self._storage.list(prefix, recursive=recursive)
        else:
            keys = await self._storage.list(prefix)
        return sorted(key[len(self._prefix):] for key in keys if key.startswith(prefix))

    async def search(self, query: str) -> builtins.list[StorageSearchResult]:
        strategy = getattr(self._storage, "_search_strategy", None)
        if strategy is not None and getattr(strategy, "requires_host_fs", False):
            results = await self._storage.search(query)
            return [
                StorageSearchResult(key=result.key[len(self._prefix):], score=result.score, data=result.data)
                for result in results
                if result.key.startswith(self._prefix)
            ]
        return [result for result in await self._keyword_strategy.search(self, query)
                if not result.key.rsplit("/", 1)[-1].startswith(".")]

    def namespace(self, prefix: str) -> _ScopedStorage:
        return _ScopedStorage(self._storage, self._prefix + _path(prefix, prefix=True))

    def for_sandbox(self, sandbox: object) -> _ScopedStorage:
        if not hasattr(self._storage, "for_sandbox"):
            return self
        return _ScopedStorage(self._storage.for_sandbox(sandbox), self._prefix.rstrip("/"))


_factory_lock = threading.Lock()
_storage: Storage | None = None


def get_panel_storage() -> Storage:
    """Return the process singleton; environment changes require a restart.

    - ``PANEL_STORAGE=huggingface``: native ``HuggingFaceBucketStorage`` on ``HF_BUCKET_ID``, live on the bucket, so
      every process reads what the others wrote and a delete reaches them all. Requires ``HF_TOKEN``; the bucket is
      ensured here (``main.py`` calls this in the lifespan so misconfiguration fails at boot).
    - ``PANEL_STORAGE=local`` (or ``file``): native ``LocalFileStorage`` + ``Bm25SearchStrategy``.
    - ``PANEL_STORAGE=memory``: native ``InMemoryStorage`` (unit tests).

    Raises:
        ValueError: On an unknown mode, a malformed bucket id or a missing token.
        StorageError: When the bucket cannot be created or reached.
    """
    global _storage
    with _factory_lock:
        if _storage is None:
            mode = os.environ.get("PANEL_STORAGE", "memory").strip().lower()
            if mode == "memory":
                _storage = InMemoryStorage()
            elif mode in ("local", "file"):
                base_dir = os.environ.get("PANEL_STORAGE_DIR", "").strip() or str(Path.home() / ".ron" / "storage")
                _storage = LocalFileStorage(base_dir, search_strategy=Bm25SearchStrategy())
            elif mode == "huggingface":
                token = os.environ.get("HF_TOKEN", "").strip()
                if not token:
                    raise ValueError("PANEL_STORAGE=huggingface requires HF_TOKEN")
                hf_storage = HuggingFaceBucketStorage(os.environ.get("HF_BUCKET_ID", ""), token=token)
                hf_storage.ensure_bucket()
                _storage = hf_storage
            else:
                raise ValueError("PANEL_STORAGE must be 'memory', 'local', or 'huggingface'")
        return _storage


async def flush_panel_storage() -> None:
    """Close the local BM25 index or bucket scratch dir on shutdown."""
    strategy = getattr(_storage, "_search_strategy", None)
    if isinstance(strategy, Bm25SearchStrategy):
        try:
            await strategy.close()
        except Exception:
            logger.debug("BM25 strategy close skipped", exc_info=True)
    close = getattr(_storage, "close", None)
    if callable(close):
        try:
            close()
        except Exception:
            logger.debug("Panel storage close skipped", exc_info=True)


def _user_scope(user_id: str) -> str:
    if not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("user_id must be a non-empty string")
    return f"panel/users/{hashlib.sha256(user_id.encode('utf-8')).hexdigest()}"


def get_scoped_storage(scope: str) -> Storage:
    """Return a root ``Storage`` isolated under ``scope`` without marking ``_NAMESPACED``."""
    root = get_panel_storage()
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

    On a native ``LocalFileStorage`` root, a user-rooted ``LocalFileStorage`` sharing its ``Bm25SearchStrategy``;
    otherwise (the bucket, in-memory) a ``_ScopedStorage``. Either way ``FileMemoryStore``,
    ``SnapshotSessionManager`` and ``ContextOffloader`` each take their own native ``.namespace()``.
    """
    return get_scoped_storage(_user_scope(user_id))


def thread_agent_id(user_id: str) -> str:
    """The one native ``agent_id`` every Ron agent uses for a user's threads."""
    return "panel-" + hashlib.sha256(user_id.encode()).hexdigest()[:32]
