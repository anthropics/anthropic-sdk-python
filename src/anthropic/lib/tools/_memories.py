"""Session-level memory-store download and sync.

A session may have several memory stores attached. This module resolves
where each store's folder goes on disk, creates it, and reconciles each
folder with its remote store — the merge rules live on `SessionMemoryStores`.
"""

from __future__ import annotations

import os
import hashlib
import logging
from time import time_ns, monotonic
from typing import TYPE_CHECKING, Literal, NamedTuple, cast
from pathlib import Path, PurePath
from functools import partial
from contextlib import suppress
from dataclasses import field, dataclass

import anyio
import anyio.lowlevel
from anyio.to_thread import run_sync

from ..._types import NotGiven, not_given
from ..._secure_fs import Root, Entry, Verdict, OwnedRoot, TrustedPath, SecureFSError, fold_name
from ..._exceptions import APIError, ConflictError, NotFoundError, APIStatusError
from ...types.beta.memory_stores import BetaManagedAgentsMemory

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from ..._client import AsyncAnthropic
    from ...types.beta import BetaManagedAgentsSession
    from ...types.beta.sessions import BetaManagedAgentsMemoryStoreResource
    from ...types.beta.memory_stores import BetaManagedAgentsMemoryView

__all__ = [
    "SessionMemoryStores",
    "SessionMemoryError",
    "MemoryDeleteMode",
    "DEFAULT_MEMORY_SYNC_INTERVAL",
    "MIN_MEMORY_SYNC_INTERVAL",
    "MEMORY_FLUSH_TIMEOUT",
    "MARKER_PATH",
]

#: Whether a locally deleted file may delete its server memory — `"log_only"` is the dry run.
MemoryDeleteMode = Literal["enabled", "log_only", "disabled"]

#: How often (seconds) the worker syncs the session's memory stores back
#: while the session runs. Checked after each dispatched tool call.
DEFAULT_MEMORY_SYNC_INTERVAL = 15.0

#: Smallest sync interval (seconds). Anything below it is rejected —
#: each sync lists every attached store, so sub-second cadences would
#: hammer the memory endpoints.
MIN_MEMORY_SYNC_INTERVAL = 5.0


def _check_sync_interval(interval: float) -> None:
    # Phrased so NaN fails: `NaN < floor` is False, so the inverse test
    # `interval < floor` would wave NaN through — and a NaN interval makes
    # every cadence check due, the exact hammering the floor exists to stop.
    if not interval >= MIN_MEMORY_SYNC_INTERVAL:
        raise ValueError(f"sync interval must be at least {MIN_MEMORY_SYNC_INTERVAL} seconds, got {interval}")


#: Bound (seconds) the worker puts on each shielded teardown pass — the final
#: sync, then the flush — so a slow server cannot stall teardown.
MEMORY_FLUSH_TIMEOUT = 30.0

#: Reserved marker at every store root — two lines: `version <n>` and the
#: store's `memory_store_id`; a sync trusts the folder only when both match.
#: Never itself synced.
MARKER_PATH = ".anthropic-memory-store"

_MARKER_VERSION = 1


def _marker_sha(memory_store_id: str) -> str:
    return hashlib.sha256(f"version {_MARKER_VERSION}\n{memory_store_id}".encode("utf-8")).hexdigest()


#: How long (seconds) a file must stay missing before its server delete goes out.
DELETE_CORROBORATION_SECONDS = 30.0

#: Page sizes for memory listings — the API's maximum per view: `basic`
#: pages carry up to 100 items, `full` pages are capped by the server.
_LIST_PAGE_SIZE = 100
_FULL_LIST_PAGE_SIZE = 20

#: How many single-memory content fetches may be in flight at once during
#: one store's pull pass. Well inside the client's keepalive pool (100),
#: so every fetch reuses a warm connection; a sync rarely pulls more than
#: a handful of memories, so a higher cap buys nothing in the common case.
_FETCH_CONCURRENCY = 16

#: How many uploads one store's flush keeps in flight. At ~0.3s per upload,
#: 32 clears the server's 2000-memories-per-store cap inside
#: `MEMORY_FLUSH_TIMEOUT`; eight stores at once stay far below the
#: client's connection limit.
_UPLOAD_CONCURRENCY = 32

#: Bounds of the per-sync delete cap — the floor keeps small stores'
#: legitimate deletions from crawling.
_DELETE_CAP_FLOOR = 8
_DELETE_CAP_CEILING = 50

#: Writes to memory files wait for a running sync, so each try of its requests gets a short time limit.
REQUEST_TIMEOUT = 30.0

#: How long (seconds) the result of a `bash` call waits for the upload of the files that the command changed.
UPLOAD_AFTER_COMMAND_TIMEOUT = 5.0

MAX_FILES_IN_NOTE = 10

NOT_SAVED = "not saved to memory, so the change was not made"
NOT_CONFIRMED = "the memory store did not confirm the change, so read the file again before you retry"
CHANGED_BY_ANOTHER_SESSION = (
    "another session changed this memory, so the next sync replaces this file with that version. "
    "Then read the file and make your change again"
)

log = logging.getLogger("anthropic.lib.tools.agent_toolset")


class _MarkerScan(NamedTuple):
    """One directory scan — the marker checked and removed in the same read as the file listing."""

    files: dict[str, str]
    #: The scan found a marker naming this store — the only state that may drive uploads or deletes.
    marker_ok: bool
    #: Why the marker check failed; `None` when it passed.
    distrust_reason: str | None


class UnsavedFile(NamedTuple):
    path: Path
    sha: str | None
    #: `None` if an upload can still save the file.
    why: str | None


class SessionMemoryError(Exception):
    """A memory store could not be materialised on disk.

    Raised by `SessionMemoryStores.download`; the worker lets it fail
    the work item.
    """


class MemoryWriteError(Exception):
    """A write to a memory file failed. The message is for the agent."""


@dataclass
class _AttachedStore:
    """One attached store: its folder on disk plus the sync baseline."""

    memory_store_id: str
    files: Root
    #: The same folder, for removing it.
    created: OwnedRoot
    #: The path of the folder, resolved before a command could replace it with a link.
    folder: Path
    read_only: bool
    #: The path of the folder that the agent was given, with no symlink followed.
    mount_path: Path
    #: `{rel_path → (version of the file, sha)}`.
    hashes: dict[str, tuple[tuple[int, int, int], str]] = field(
        default_factory=dict[str, tuple[tuple[int, int, int], str]]
    )
    #: `{rel_path → content sha}` as of the last download or successful sync.
    baseline: dict[str, str] = field(default_factory=dict[str, str])
    #: `{rel_path → sha}` the server refused; retried only after the file changes.
    refused_shas: dict[str, str] = field(default_factory=dict[str, str])
    #: `{(rel_path, sha) → why}` the store did not take this content, in words for the agent.
    upload_errors: dict[tuple[str, str | None], str] = field(default_factory=dict[tuple[str, str | None], str])
    #: `{rel_path → monotonic time first seen missing}`; the server delete waits for a later sync.
    pending_deletes: dict[str, float] = field(default_factory=dict[str, float])
    #: `{rel_path → shas}` of content sent whose outcome is unknown — recorded before the
    #: request, dropped after a successful response, else settled by the next listing.
    sent_shas: dict[str, set[str]] = field(default_factory=dict[str, set[str]])
    #: `{rel_path → sha on disk}` from before a `write_file` that is in `sent_shas`.
    shas_before_write: dict[str, str | None] = field(default_factory=dict[str, str | None])
    #: Paths that were missing after a call was stopped. They are pulled again, never deleted.
    to_restore: set[str] = field(default_factory=set[str])
    #: `{rel_path → memory id}` as of the last listing or upload.
    ids: dict[str, str] = field(default_factory=dict[str, str])

    def last_synced(self, rel: str) -> BetaManagedAgentsMemory | None:
        if rel not in self.baseline or rel not in self.ids:
            return None
        return BetaManagedAgentsMemory.construct(id=self.ids[rel], content_sha256=self.baseline[rel])


@dataclass
class _DeletePass:
    """One sync's server-delete discipline: the mode, the cap, and what was held back."""

    mode: MemoryDeleteMode
    cap: int
    #: Skip the waiting window — no later sync is coming to confirm.
    waive_window: bool = False
    attempted: int = 0
    capped: int = 0
    suppressed: int = 0

    def take_slot(self) -> bool:
        if self.attempted >= self.cap:
            self.capped += 1
            return False
        self.attempted += 1
        return True


class SessionMemoryStores:
    """The memory stores attached to one session, materialised on disk.

    `download` creates each attached store's directory (its `mount_path`, or a workdir fallback
    — see `download`), pulls its memories,
    and records each one's `content_sha256` as the sync baseline. Each
    sync (`sync_if_due` on the worker's cadence, `finish` once
    at the end) reconciles disk against server, per store and per path:

    - a memory changed only remotely is written to disk;
    - a file changed only locally is uploaded — an update with a
      `content_sha256` precondition, or a create for a new file;
    - a file changed on both sides logs a warning and takes the server
      version;
    - a file the server refuses (too large, invalid content) is skipped —
      warned once and retried only after the file changes; other files keep
      syncing;
    - an upload whose response never arrives may still have been saved, so
      the sha of the bytes sent is remembered until the next sync has listed
      the server: a memory holding exactly that sha is this sync's own
      upload, not a remote edit, and a newer local edit goes out over it;
    - a file deleted locally is deleted on the server, guarded by an
      `expected_content_sha256` precondition — a concurrent server-side
      edit wins and the file is restored instead. The delete never goes
      out on the first sync that sees the file missing: it waits
      `DELETE_CORROBORATION_SECONDS`, re-checks the file and the
      marker, and each sync sends a bounded number — the rest wait.
      `sync_deletions="log_only"` runs the same checks and only logs;
      `"disabled"` turns server deletes off. A file that `restore_missing`
      found missing is pulled again instead;
    - a memory deleted on the server is deleted on disk — unless the file
      holds an un-pushed edit, making it the only copy: a writable store
      re-creates the memory, a read-only store keeps the file unsynced;
    - a store attached read-only pulls but never pushes.

    A download pulls the whole store, so it lists with content included.
    The recurring syncs instead run two phases: a content-free listing
    (paths and shas) drives the merge decisions, then only the memories
    actually being written to disk are fetched, a bounded number at a
    time. A sync that finds nothing changed moves no content at all.

    A file whose write to disk failed is never in the baseline, so its
    absence reads as a failed download — it is pulled again, never deleted.
    A write never re-creates a store folder that vanished mid-sync: it fails,
    and the next sync's scan finds whatever is at the path by then — nothing
    (re-downloaded) or someone else's files (left alone) — under the rules below.

    `download` stamps `MARKER_PATH` into the folder, and every
    sync checks it in the same directory scan it syncs from:

    - the folder or marker gone with no files left, or the marker intact
      but every one of two-or-more files gone at once: the store is
      re-downloaded — a full local wipe never propagates;
    - the marker gone or naming another store while files remain: the sync
      does nothing — those files never upload and never drive deletes.

    `download` raises `SessionMemoryError` on the first store it
    cannot materialise. The syncs never raise: mid-session, one bad store
    or one bad file is logged and the rest continue. Instances are not safe for
    concurrent use, except for `write_file` and `save_changed_files`.
    The worker builds one on its token-scoped sub-client (the
    memory endpoints reject the environment key): `sync_if_due` after each
    tool call, `finish` once at a clean end, a bounded
    `flush_writes` in every teardown, `dispose` last.
    """

    def __init__(
        self,
        client: AsyncAnthropic,
        *,
        workdir: str | os.PathLike[str],
        sync_interval: float = DEFAULT_MEMORY_SYNC_INTERVAL,
        sync_deletions: MemoryDeleteMode = "enabled",
    ) -> None:
        _check_sync_interval(sync_interval)
        self._client = client
        self._workdir = workdir
        self._sync_interval = sync_interval
        self._sync_deletions: MemoryDeleteMode = sync_deletions
        self._last_sync = monotonic()
        self._finished = False
        self._stores: list[_AttachedStore] = []
        self._unsaved: dict[UnsavedFile, bool] = {}
        """The files that were not saved after the last command, and whether a note has listed them."""

    @property
    def roots(self) -> list[Path]:
        """Every attached store's folder on disk.

        The worker adds these to the file tools' allowed roots, so a store
        mounted outside the working directory stays reachable.
        """
        return [s.mount_path for s in self._stores]

    @property
    def read_only_roots(self) -> list[Path]:
        """Root directories of stores attached read-only.

        The file tools consult this to refuse writes into read-only stores.
        """
        return [s.folder for s in self._stores if s.read_only]

    def _store_root(self, resource: BetaManagedAgentsMemoryStoreResource) -> Path:
        """Where one store's files land on disk.

        The store's files land at its `mount_path` — the very location the
        agent's system prompt tells it to read. A `mount_path` we cannot use
        verbatim is refused rather than quietly relocated: the agent would read
        an empty folder at the path it was told about, and write notes somewhere
        the next session looks for nothing.
        """
        if resource.mount_path:
            if not resource.mount_path.startswith("/") or ".." in resource.mount_path.split("/"):
                raise SessionMemoryError(
                    f"memory store mount_path is not a clean absolute path: {resource.mount_path!r} "
                    f"(memory_store_id={resource.memory_store_id})"
                )
            return Path(resource.mount_path)
        # No mount_path at all: nothing points the agent anywhere, so the
        # workdir is as good a home as any.
        folder_name = resource.name or resource.memory_store_id
        if (
            not folder_name
            or folder_name in {".", ".."}
            or "/" in folder_name
            or "\\" in folder_name
            or "\x00" in folder_name
            or Path(folder_name).is_absolute()
            or Path(folder_name).parts != (folder_name,)
        ):
            raise SessionMemoryError(
                f"memory store name is not a safe directory name: {folder_name!r} "
                f"(memory_store_id={resource.memory_store_id})"
            )
        return Path(self._workdir) / "memory" / folder_name

    def _parent_of(self, folder: Path) -> Root:
        """The directory that holds `folder`, created if it is missing."""
        workdir = Path(os.path.abspath(self._workdir))
        # A command can replace a directory in the workdir with a link that leads out of it.
        top = workdir if folder.parent.is_relative_to(workdir) else folder.parent
        parent = Root.ensure(TrustedPath.trust(top), replaced_files="keep-permissions")
        for name in folder.parent.relative_to(top).parts:
            parent = parent.ensure_root(name)
        return parent

    async def download(self, session: BetaManagedAgentsSession) -> None:
        """Download every attached store's memories to disk.

        `session` arrives already fetched — one snapshot shared with the
        skills download.
        """
        plan = [(r, self._store_root(r)) for r in session.resources if r.type == "memory_store"]
        for resource, root in plan:
            root = Path(os.path.abspath(root))
            created: OwnedRoot | None = None
            try:
                try:
                    parent = await run_sync(self._parent_of, root)
                    created = await run_sync(parent.create_root, root.name)
                    files = await run_sync(parent.ensure_root, root.name)
                except SecureFSError as e:
                    # What is already there is a dead run's leftovers; the first
                    # sync would upload them into the customer's store.
                    if e.code == "exists":
                        raise SessionMemoryError(
                            f"something already exists at the memory store's path: {root} "
                            f"(memory_store_id={resource.memory_store_id}); "
                            "it must not exist when the session starts"
                        ) from e
                    # An unmountable root fails the item, not just one file.
                    raise SessionMemoryError(
                        f"cannot create the memory store's folder: {root} "
                        f"(memory_store_id={resource.memory_store_id}): {e}; "
                        "the worker host must make this mount path writable"
                    ) from e
                store = _AttachedStore(
                    memory_store_id=resource.memory_store_id,
                    files=files,
                    created=created,
                    folder=Path((await run_sync(files.path_for_subprocess, "")).value),
                    read_only=resource.access == "read_only",
                    mount_path=root,
                )
                await self._stamp_and_pull(store, timeout=not_given)
                log.info(
                    "downloaded %d memories memory_store_id=%s -> %s",
                    len(store.baseline),
                    store.memory_store_id,
                    store.folder,
                )
                self._stores.append(store)
            except BaseException as e:
                # A half-downloaded folder self-destructs, also on a cancel.
                if created is not None:
                    with anyio.CancelScope(shield=True), suppress(SecureFSError):
                        await run_sync(created.destroy)
                # Every store must land: a session missing a folder its system
                # prompt names runs with amnesia and syncs nothing back.
                if isinstance(e, SessionMemoryError) or not isinstance(e, Exception):
                    raise
                raise SessionMemoryError(
                    f"failed to download memory store memory_store_id={resource.memory_store_id}: {e}"
                ) from e
        self._last_sync = monotonic()

    async def finish(self) -> None:
        """The session's last sync — once, at a clean end.

        Same reconciliation as the cadence syncs, but server deletes skip
        the waiting window (the cap still applies). Raises on a second
        call — a repeat would keep skipping the window.
        """
        if self._finished:
            raise RuntimeError("finish() was already called: it is the session's last sync and runs once")
        self._finished = True
        await self._sync_all(final=True)

    async def restore_missing(self) -> None:
        """Have the files that are missing now pulled again instead of deleted. Never raises.

        A call that was stopped can have moved files away and not put them back.
        """
        for store in self._stores:
            local: dict[str, str] = {}
            with suppress(Exception):
                local = await run_sync(hash_files, store)
            store.to_restore |= {*store.baseline, *store.sent_shas} - local.keys()

    async def _sync_all(self, *, final: bool) -> None:
        async with anyio.create_task_group() as tg:
            for store in self._stores:
                tg.start_soon(self._sync_store, store, final)
        self._last_sync = monotonic()

    async def _scan_marker(self, store: _AttachedStore) -> _MarkerScan:
        # Only a scan that started after a path was recorded can show that the file is back.
        recorded, store.to_restore = store.to_restore, set()
        try:
            local = await run_sync(hash_files, store)
            marker = local.pop(MARKER_PATH, None)
            local = {rel: sha for rel, sha in local.items() if not is_marker(rel)}
            if marker == _marker_sha(store.memory_store_id):
                recorded -= local.keys()
                return _MarkerScan(files=local, marker_ok=True, distrust_reason=None)
        finally:
            store.to_restore |= recorded
        return _MarkerScan(
            files=local,
            marker_ok=False,
            distrust_reason=(
                "the marker file does not match this store" if marker is not None else "the marker file is gone"
            ),
        )

    async def _sync_store(self, store: _AttachedStore, final: bool = False) -> None:
        try:
            scan = await self._scan_marker(store)
            local = scan.files
            if not scan.marker_ok:
                if local:
                    log.warning(
                        "%s; leaving the memory store folder as found and not syncing root=%s memory_store_id=%s",
                        scan.distrust_reason,
                        store.folder,
                        store.memory_store_id,
                    )
                    return
                await self._recover(store, "the folder or its marker is gone")
                return
            remote = await self._list_and_settle(store)
            # One file gone is a delete; every file gone at once is a wipe —
            # counted after settling, so an upload that landed unheard counts.
            if not local and len(store.baseline) > 1:
                await self._recover(store, "every memory file is gone at once")
                return

            deletes = _DeletePass(
                mode=self._sync_deletions,
                cap=max(_DELETE_CAP_FLOOR, min(_DELETE_CAP_CEILING, len(store.baseline) // 4)),
                waive_window=final,
            )
            pulls: list[tuple[str, BetaManagedAgentsMemory]] = []
            # This sync uploads again what the store did not refuse.
            store.upload_errors = {k: v for k, v in store.upload_errors.items() if k in store.refused_shas.items()}
            for rel in sorted({*remote, *local, *store.baseline}):
                remote_item = remote.get(rel)
                local_sha = local.get(rel)
                base_sha = store.baseline.get(rel)
                # Branch server-delete candidates off so the delete discipline
                # stays out of the merge rules.
                if (
                    local_sha is None
                    and base_sha is not None
                    and remote_item is not None
                    and remote_item.content_sha256 == base_sha
                    and not store.read_only
                    and rel not in store.to_restore
                ):
                    sha = await self._corroborated_delete(store, rel, remote_item, base_sha, deletes=deletes)
                else:
                    sha = await self._sync_path(store, rel, remote_item, local_sha, pulls=pulls)
                # Recorded at once, so that an upload of an interrupted sync does not read as a remote edit.
                if sha is not None:
                    store.baseline[rel] = sha
                else:
                    store.baseline.pop(rel, None)
            # The content pass: everything above moved only shas.
            await self._pull_all(store, pulls)
            if deletes.suppressed:
                log.debug(
                    "server deletes are disabled; %d locally deleted memories stay on the server memory_store_id=%s",
                    deletes.suppressed,
                    store.memory_store_id,
                )
            if deletes.capped:
                log.warning(
                    "delete cap reached: %s %d deletes, held %d for later syncs memory_store_id=%s",
                    "would send" if deletes.mode == "log_only" else "sent",
                    deletes.attempted,
                    deletes.capped,
                    store.memory_store_id,
                )
        except Exception as e:
            log.warning("memory sync failed memory_store_id=%s: %s", store.memory_store_id, e)

    async def sync_if_due(self) -> None:
        """Run one sync when `sync_interval` has elapsed since the last.

        Stores sync in parallel; a store's own paths reconcile in a
        deterministic order. Never raises — a failure on one store is
        logged and the others continue.
        """
        if monotonic() - self._last_sync < self._sync_interval:
            return
        await self._sync_all(final=False)

    async def write_file(self, path: Path, content: str, replacing: str | None, *, lock: anyio.Lock) -> bool:
        """Save `content` to the store whose folder holds `path`, and then write the file.

        Returns `False` and does nothing if `path` is in no store's folder. `replacing` is the text that
        the file must still have, and `lock` keeps the syncs out. Raises `MemoryWriteError`.
        """
        store = next((store for store in self._stores if path.is_relative_to(store.folder)), None)
        if store is None:
            for store in self._stores:
                if PurePath(fold(str(path))).is_relative_to(fold(str(store.folder))):
                    raise MemoryWriteError(f"{NOT_SAVED}: the path of this memory folder is {store.mount_path}.")
            return False
        # The tools check `read_only_roots`, but a command can change a link in the path of one.
        if store.read_only:
            raise MemoryWriteError(f"{NOT_SAVED}: this memory store is read-only.")

        rel = path.relative_to(store.folder).as_posix()
        error = f"{NOT_CONFIRMED}: no answer within {MEMORY_FLUSH_TIMEOUT:g} seconds"
        with anyio.move_on_after(MEMORY_FLUSH_TIMEOUT), suppress(TimeoutError):
            async with lock:
                try:
                    await self._save(store, rel, content, replacing)
                    return True
                except SecureFSError as e:
                    error = f"{NOT_SAVED}: {e}"
                except ConflictError as e:
                    error = f"{NOT_SAVED}: {e.api_message or e.message}. Read the file again before you retry."
                    await self._sync_store(store)
                except APIStatusError as e:
                    error = f"{NOT_SAVED if e.status_code < 500 else NOT_CONFIRMED}: {e.api_message or e.message}"
                except APIError as e:
                    error = f"{NOT_CONFIRMED}: {e.message}"
        raise MemoryWriteError(error)

    async def _save(self, store: _AttachedStore, rel: str, content: str, replacing: str | None) -> None:
        if rel not in store.baseline:
            rel = await run_sync(path_on_disk, store.files, rel)
        if is_marker(rel):
            raise MemoryWriteError(f"{NOT_SAVED}: this file marks the folder as a memory store.")
        if await run_sync(hash_file, store.files, MARKER_PATH) != _marker_sha(store.memory_store_id):
            raise MemoryWriteError(f"{NOT_SAVED}: the folder cannot sync without its original {MARKER_PATH} file.")
        sha_on_disk = await run_sync(hash_file, store.files, rel)
        if replacing is not None and sha_on_disk != hashlib.sha256(replacing.encode("utf-8")).hexdigest():
            raise MemoryWriteError(f"{NOT_SAVED}: the file changed in the meantime. Read it again before you retry.")
        if rel in store.sent_shas:
            await self._list_and_settle(store)

        existing = store.last_synced(rel)
        store.shas_before_write[rel] = sha_on_disk
        try:
            try:
                sha = await self._send(store, rel, content, existing=existing)
            except NotFoundError:
                if existing is None:
                    raise
                sha = await self._send(store, rel, content, existing=None)
        except ConflictError:
            # The client's retry of an upload that was saved gets a 409 too.
            sha = hashlib.sha256(content.encode("utf-8")).hexdigest()
            listed = (await self._list_and_settle(store)).get(rel)
            if listed is None or listed.content_sha256 != sha:
                raise

        # If the file cannot be written, the next sync pulls what the store saved, unless the file changes first.
        store.sent_shas[rel] = {sha}
        with anyio.CancelScope(shield=True):
            if not await self._write(store, rel, content):
                raise MemoryWriteError("the memory store saved this, but the file could not be written.")
        store.baseline[rel] = sha
        store.sent_shas.pop(rel, None)

    async def save_changed_files(self, *, lock: anyio.Lock) -> str | None:
        """Upload the changed files, and return a note for the agent that lists the files that are still not saved.

        A file is listed once for each content and reason. Waits at most `UPLOAD_AFTER_COMMAND_TIMEOUT`
        for the uploads and for `lock`, which the syncs hold. Never raises.
        """
        unsaved: set[UnsavedFile] = set()
        # The command is done, so a call that is stopped now can still report its output.
        with anyio.CancelScope(shield=True):
            unsaved = await self._find_unsaved()
            # A file that was tried before and has not changed is left to the syncs.
            if unsaved - self._unsaved.keys():
                with anyio.move_on_after(UPLOAD_AFTER_COMMAND_TIMEOUT):
                    async with lock:
                        try:
                            async with anyio.create_task_group() as tg:
                                for store in self._stores:
                                    tg.start_soon(self._flush_store, store, False)
                        finally:
                            # Before the lock is released, because a running sync can make a saved file look unsaved.
                            with anyio.CancelScope(shield=True):
                                unsaved = await self._find_unsaved()

        new = sorted((file for file in unsaved if not self._unsaved.get(file)), key=lambda file: file.path)
        later = new[MAX_FILES_IN_NOTE:]
        # The result of a call that was stopped can be dropped, so the next one lists the files again.
        if anyio.current_effective_deadline() > anyio.current_time():
            self._unsaved = dict.fromkeys(unsaved, True) | dict.fromkeys(later, False)
            if any(file.why == CHANGED_BY_ANOTHER_SESSION for file in new):
                # The agent is told to wait for the next sync.
                self._last_sync = float("-inf")
        if not new:
            return None

        lines = [
            f"{file.path}: {file.why or 'not uploaded yet, and the upload will be tried again'}"
            for file in new[:MAX_FILES_IN_NOTE]
        ]
        if later:
            lines.append(f"and {len(later)} more files, which the next bash results list")
        return (
            "[These memory files are not saved, so each one is the only copy of its current content, including anything "
            "you merged into it from files you deleted. That content is lost if the session ends first. Each line says why. "
            "Fix what you can, for example by splitting a file that is too large. "
            "A file is listed again only if it or its reason changes.\n" + "\n".join(lines) + "]"
        )

    async def _find_unsaved(self) -> set[UnsavedFile]:
        unsaved: set[UnsavedFile] = set()
        for store in self._stores:
            try:
                files = await run_sync(hash_files, store)
            except SecureFSError:
                why = "the folder or a file in it cannot be read, so it cannot sync"
                unsaved.add(UnsavedFile(store.mount_path, None, why))
                continue

            for rel, sha in files.items():
                if sha == store.baseline.get(rel) or is_marker(rel):
                    continue
                if store.read_only:
                    why = "the memory store is read-only"
                elif files.get(MARKER_PATH) != _marker_sha(store.memory_store_id):
                    why = f"the folder cannot sync without its original {MARKER_PATH} file"
                else:
                    why = store.upload_errors.get((rel, sha))
                unsaved.add(UnsavedFile(store.mount_path / rel, sha, why))
        return unsaved

    async def flush_writes(self) -> None:
        """Upload new and changed files; send no deletes and pull nothing.

        The push-only pass for a session that goes idle or ends on an error or cancel —
        best-effort, bounded by the caller. Each store uploads a bounded number
        of files at a time; a store cut off part-way logs how many changed
        files it had not uploaded. Skips read-only stores, refused files, files
        the server already holds, and folders that fail the marker check.
        Never raises.
        """
        async with anyio.create_task_group() as tg:
            for store in self._stores:
                tg.start_soon(self._flush_store, store)

    async def _flush_store(self, store: _AttachedStore, always_list: bool = True) -> None:
        dirty: dict[str, str] = {}
        unsent: set[str] = set()
        try:
            if store.read_only:
                return
            scan = await self._scan_marker(store)
            if not scan.marker_ok:
                log.warning(
                    "%s; not uploading anything from the memory store folder root=%s memory_store_id=%s",
                    scan.distrust_reason,
                    store.folder,
                    store.memory_store_id,
                )
                return
            # A path with an unsettled send counts even at its baseline sha:
            # the send may have landed, leaving the server ahead of the file.
            dirty = {
                rel: sha
                for rel, sha in scan.files.items()
                if (sha != store.baseline.get(rel) or rel in store.sent_shas) and store.refused_shas.get(rel) != sha
            }
            if not dirty:
                return
            unsent.update(dirty)
            # Only a listing can tell whether an upload that failed was saved, or lost to another session.
            must_list = always_list or dirty.keys() & store.sent_shas.keys()
            if must_list:
                remote = await self._list_and_settle(store)
            else:
                remote = {rel: memory for rel in dirty if (memory := store.last_synced(rel)) is not None}
            limiter = anyio.CapacityLimiter(_UPLOAD_CONCURRENCY)

            async def upload_one(rel: str, local_sha: str, existing: BetaManagedAgentsMemory | None) -> None:
                async with limiter:
                    sha = await self._upload(store, rel, local_sha, existing=existing)
                    unsent.discard(rel)
                    if sha is not None:
                        store.baseline[rel] = sha

            async with anyio.create_task_group() as tg:
                for rel in sorted(dirty):
                    local_sha = dirty[rel]
                    base_sha = store.baseline.get(rel)
                    existing = remote.get(rel)
                    if local_sha == base_sha:
                        # Listed only for its unsettled send, which never
                        # landed: the file holds nothing the server lacks.
                        unsent.discard(rel)
                        continue
                    if existing is not None and existing.content_sha256 == local_sha:
                        store.baseline[rel] = local_sha
                        unsent.discard(rel)
                        continue
                    if existing is not None and existing.content_sha256 != base_sha:
                        # A push-only pass cannot pull the winner over the file.
                        log.warning(
                            "memory changed both locally and remotely; the flush leaves the "
                            "remote version path=%s memory_store_id=%s",
                            rel,
                            store.memory_store_id,
                        )
                        store.upload_errors[rel, local_sha] = CHANGED_BY_ANOTHER_SESSION
                        unsent.discard(rel)
                        continue
                    tg.start_soon(upload_one, rel, local_sha, existing)
            if not must_list and dirty.keys() & store.sent_shas.keys():
                await self._flush_store(store)
        except Exception as e:
            log.warning("memory flush failed memory_store_id=%s: %s", store.memory_store_id, e)
        except anyio.get_cancelled_exc_class():
            if unsent:
                log.warning(
                    "memory flush cut off part-way; %d of %d changed files had not finished uploading "
                    "memory_store_id=%s",
                    len(unsent),
                    len(dirty),
                    store.memory_store_id,
                )
            raise

    async def dispose(self) -> None:
        """Remove every store directory that `download` created.

        A folder that holds files but fails the marker check is also kept — sync promised to leave
        it as found, and the next download refuses it visibly.
        """
        for store in self._stores:
            # The caller is tearing down and will not retry.
            try:
                scan = await self._scan_marker(store)
                if not scan.marker_ok and scan.files:
                    log.warning(
                        "%s; leaving the memory store folder on disk root=%s memory_store_id=%s",
                        scan.distrust_reason,
                        store.folder,
                        store.memory_store_id,
                    )
                    continue
                await run_sync(store.created.destroy)
            except SecureFSError as e:
                log.warning(
                    "failed to remove the memory store folder root=%s memory_store_id=%s: %s",
                    store.folder,
                    store.memory_store_id,
                    e,
                )
                continue
            log.info("removed memory store dir %s memory_store_id=%s", store.folder, store.memory_store_id)

    async def _recover(self, store: _AttachedStore, reason: str) -> None:
        """Rebuild a destroyed folder from the server; sends no deletes, no uploads."""
        log.warning(
            "%s; re-downloading the memory store folder instead of syncing root=%s memory_store_id=%s",
            reason,
            store.folder,
            store.memory_store_id,
        )
        parent = await run_sync(self._parent_of, store.mount_path)
        await run_sync(parent.ensure_root, store.mount_path.name)
        await self._stamp_and_pull(store)

    async def _list_and_settle(self, store: _AttachedStore) -> dict[str, BetaManagedAgentsMemory]:
        """List the store by path, and resolve the uploads whose response never arrived.

        A memory holding a sha that was sent is that upload, so it enters the baseline. The file that
        a failed `write_file` left is older than it, and must be pulled over: its record stays until the file changes.
        """
        remote = {item.path.lstrip("/"): item async for item in self._list_memories(store.memory_store_id)}
        store.ids = {rel: item.id for rel, item in remote.items()}
        local = await run_sync(hash_files, store) if store.sent_shas else {}
        kept: dict[str, set[str]] = {}
        for rel, shas in store.sent_shas.items():
            listed = remote.get(rel)
            if listed is None or listed.content_sha256 not in shas:
                continue
            if rel in store.shas_before_write and local.get(rel) in (None, store.shas_before_write[rel]):
                kept[rel] = shas
            else:
                store.baseline[rel] = listed.content_sha256
        store.sent_shas = kept
        store.shas_before_write = {rel: sha for rel, sha in store.shas_before_write.items() if rel in kept}
        return remote

    async def _stamp_and_pull(self, store: _AttachedStore, *, timeout: float | NotGiven = REQUEST_TIMEOUT) -> None:
        """Write the trust marker, then pull every remote memory; pushes nothing.

        The baseline is cleared and rebuilt from successful writes only, so a
        failure mid-pull leaves no entry a later pass could read as a delete.
        Every memory is needed here, so the listing carries the content —
        pages cost far fewer round-trips than a request per memory.
        """
        store.baseline = {}
        store.sent_shas.clear()
        # The disk was just rebuilt, so earlier absence observations mean nothing.
        store.pending_deletes.clear()
        store.to_restore.clear()
        marker = f"version {_MARKER_VERSION}\n{store.memory_store_id}"
        await run_sync(partial(store.files.write, MARKER_PATH, marker, if_exists="replace"))
        async for item in self._list_memories(store.memory_store_id, view="full", timeout=timeout):
            rel = item.path.lstrip("/")
            store.ids[rel] = item.id
            if await self._write(store, rel, item.content or ""):
                store.baseline[rel] = item.content_sha256

    async def _sync_path(
        self,
        store: _AttachedStore,
        rel: str,
        remote: BetaManagedAgentsMemory | None,
        local_sha: str | None,
        *,
        pulls: list[tuple[str, BetaManagedAgentsMemory]],
    ) -> str | None:
        base_sha = store.baseline.get(rel)
        if local_sha is not None:
            store.pending_deletes.pop(rel, None)

        if remote is None:
            if local_sha is None:
                store.pending_deletes.pop(rel, None)
                return None
            if base_sha is not None:
                if local_sha == base_sha:
                    fresh = await self._remove_local(store, rel, base_sha)
                    if fresh is None:
                        return None
                    if fresh == base_sha:
                        return base_sha
                    local_sha = fresh
                # An un-pushed edit exists only in this file, so the remote
                # delete loses: fall through and re-create it (writable) or
                # keep it on disk unsynced (read-only).
                if store.read_only:
                    log.warning(
                        "memory deleted remotely but edited locally; keeping the file, "
                        "which a read-only store cannot push path=%s memory_store_id=%s",
                        rel,
                        store.memory_store_id,
                    )
                elif store.refused_shas.get(rel) != local_sha:
                    log.info(
                        "memory deleted remotely but edited locally; re-creating it from the file "
                        "path=%s memory_store_id=%s",
                        rel,
                        store.memory_store_id,
                    )
            if store.read_only:
                return None
            if store.refused_shas.get(rel) == local_sha:
                return None
            return await self._upload(store, rel, local_sha, existing=None)

        remote_sha = remote.content_sha256
        remote_changed = remote_sha != base_sha
        locally_edited = local_sha is not None and local_sha not in (base_sha, remote_sha)
        # Read-only stores never push, so their local edits don't count.
        local_changed = not store.read_only and locally_edited

        if local_sha is None and base_sha is not None:
            # Only successful writes enter the baseline, so this file was
            # verifiably on disk and is now gone: a real local deletion.
            if remote_changed:
                log.warning(
                    "memory deleted locally but changed remotely; restoring the remote version "
                    "path=%s memory_store_id=%s",
                    rel,
                    store.memory_store_id,
                )
            if remote_changed or rel in store.to_restore:
                store.pending_deletes.pop(rel, None)
                pulls.append((rel, remote))
            return base_sha

        if remote_changed:
            if local_sha == remote_sha:
                # The file already holds the remote bytes — adopt without a fetch.
                return remote_sha
            # Read-only edits never push, but overwriting one still logs.
            if locally_edited:
                log.warning(
                    "memory changed both locally and remotely; keeping the remote version path=%s memory_store_id=%s",
                    rel,
                    store.memory_store_id,
                )
            pulls.append((rel, remote))
            return base_sha
        if local_changed:
            if store.refused_shas.get(rel) == local_sha:
                return remote_sha
            # local_changed implies local_sha is present.
            return await self._upload(store, rel, cast(str, local_sha), existing=remote) or remote_sha
        return remote_sha

    async def _remove_local(self, store: _AttachedStore, rel: str, expect_sha: str) -> str | None:
        """Remove the file for a memory the server no longer has, if it still holds `expect_sha`.

        Returns `None` when the file is gone from disk, `expect_sha` when it must
        stay in the baseline (I/O error, remove failed), or the file's fresh sha when
        it was edited since the scan.
        """
        try:
            fresh_sha = await run_sync(hash_file, store.files, rel)
        except SecureFSError:
            return expect_sha
        if fresh_sha is None:
            return None
        if fresh_sha != expect_sha:
            return fresh_sha
        try:
            await run_sync(store.files.remove, rel)
        except SecureFSError as e:
            log.warning(
                "failed to remove memory deleted remotely path=%s memory_store_id=%s: %s",
                rel,
                store.memory_store_id,
                e,
            )
            return expect_sha
        return None

    async def _write(self, store: _AttachedStore, rel: str, content: str) -> bool:
        """Write a memory's content to disk; `False` (and a warning) on failure."""
        try:
            await run_sync(write_memory, store.files, rel, content)
        except SecureFSError as e:
            log.warning("failed to write memory path=%s memory_store_id=%s: %s", rel, store.memory_store_id, e)
            return False
        return True

    async def _pull_all(self, store: _AttachedStore, pulls: list[tuple[str, BetaManagedAgentsMemory]]) -> None:
        """Fetch and write the given memories, `_FETCH_CONCURRENCY` at a time.

        The sync's content pass: the listing carried no content, so each
        memory is fetched individually and written as it arrives. On
        success the path's baseline advances; on a failed fetch or write
        the old entry stays and the next sync retries. A 404 means the
        memory was deleted after the listing — the next sync reconciles it.
        """
        if not pulls:
            return
        limiter = anyio.CapacityLimiter(_FETCH_CONCURRENCY)

        async def pull_one(rel: str, listed: BetaManagedAgentsMemory) -> None:
            # The write stays inside the limiter so a slow disk cannot let
            # fetched bodies pile up beyond the concurrency bound.
            async with limiter:
                try:
                    item = await self._client.beta.memory_stores.memories.retrieve(
                        listed.id, memory_store_id=store.memory_store_id, view="full", timeout=REQUEST_TIMEOUT
                    )
                except Exception as e:
                    if isinstance(e, APIStatusError) and e.status_code == 404:
                        return
                    log.warning(
                        "failed to fetch memory content path=%s memory_store_id=%s: %s", rel, store.memory_store_id, e
                    )
                    return
                if await self._write(store, rel, item.content or ""):
                    store.baseline[rel] = item.content_sha256
                    store.to_restore.discard(rel)

        async with anyio.create_task_group() as tg:
            for rel, listed in pulls:
                tg.start_soon(pull_one, rel, listed)

    async def _list_memories(
        self,
        memory_store_id: str,
        *,
        view: BetaManagedAgentsMemoryView = "basic",
        timeout: float | NotGiven = REQUEST_TIMEOUT,
    ) -> AsyncIterator[BetaManagedAgentsMemory]:
        """The store's memories — `basic` view (shas, no content) at
        `_LIST_PAGE_SIZE` per page unless the caller needs `full`
        pages. `memory_prefix` rollups and the reserved marker path are
        skipped."""
        limit = _LIST_PAGE_SIZE if view == "basic" else _FULL_LIST_PAGE_SIZE
        async for item in self._client.beta.memory_stores.memories.list(
            memory_store_id, view=view, limit=limit, timeout=timeout
        ):
            if item.type != "memory":
                continue
            if is_marker(item.path):
                log.warning(
                    "the server listed the reserved marker path; skipping path=%s memory_store_id=%s",
                    item.path,
                    memory_store_id,
                )
                continue
            yield item

    async def _upload(
        self, store: _AttachedStore, rel: str, local_sha: str | None, *, existing: BetaManagedAgentsMemory | None
    ) -> str | None:
        """Push one local file; `None` keeps the old baseline so the next pass retries.

        A refusal the server would repeat (400/413, the utf-8 gate) enters
        `refused_shas`: warned once, retried only after the file changes.
        """
        try:
            data = await run_sync(partial(store.files.read, rel, max_bytes=None))
            if data is None:
                return None
            return await self._send(store, rel, data.decode("utf-8"), existing=existing)
        except Exception as e:
            await anyio.lowlevel.checkpoint_if_cancelled()
            status = e.status_code if isinstance(e, APIStatusError) else None
            if existing is not None and status == 404:
                # Deleted remotely since the listing, so this file is now the only copy.
                return await self._upload(store, rel, local_sha, existing=None)
            permanent = isinstance(e, UnicodeDecodeError) or status in (400, 413)
            if isinstance(e, UnicodeDecodeError):
                store.upload_errors[rel, local_sha] = "the file is not valid utf-8"
            elif isinstance(e, APIStatusError) and e.status_code < 500 and status not in (408, 429):
                store.upload_errors[rel, local_sha] = e.api_message or f"status {e.status_code}"
            if existing is not None and status == 409:
                # The precondition lost a race: the remote moved under us, so
                # the push is dropped. The next sync pulls the winner over the
                # file; from the shutdown flush there is no next sync. A client
                # retry of an attempt that was saved ends here too, so the sent
                # sha stays for the next listing to tell the two apart.
                log.warning(
                    "memory changed both locally and remotely; the upload was refused and the "
                    "local edit loses path=%s memory_store_id=%s",
                    rel,
                    store.memory_store_id,
                )
            elif permanent and local_sha is not None:
                store.refused_shas[rel] = local_sha
                log.warning(
                    "the server rejected this memory file, so it stays un-synced until its content "
                    "changes path=%s memory_store_id=%s rejection=%s",
                    rel,
                    store.memory_store_id,
                    e,
                )
            else:
                log.warning("failed to upload memory path=%s memory_store_id=%s: %s", rel, store.memory_store_id, e)
            return None

    async def _send(
        self, store: _AttachedStore, rel: str, content: str, *, existing: BetaManagedAgentsMemory | None
    ) -> str:
        sha = hashlib.sha256(content.encode("utf-8")).hexdigest()
        unsettled = store.sent_shas.get(rel, set[str]())
        store.sent_shas[rel] = {*unsettled, sha}
        # A cancelled request can still be saved after the next listing, and would then read as a remote edit.
        time_left = anyio.current_effective_deadline() - anyio.current_time()
        try:
            with anyio.fail_after(min(time_left, MEMORY_FLUSH_TIMEOUT), shield=True):
                if existing is None:
                    item = await self._client.beta.memory_stores.memories.create(
                        store.memory_store_id, path="/" + rel, content=content
                    )
                else:
                    item = await self._client.beta.memory_stores.memories.update(
                        existing.id,
                        memory_store_id=store.memory_store_id,
                        content=content,
                        precondition={"type": "content_sha256", "content_sha256": existing.content_sha256},
                    )
        except APIStatusError as e:
            if e.status_code in (400, 413):
                del store.sent_shas[rel]
                if unsettled:
                    store.sent_shas[rel] = unsettled
            raise
        store.refused_shas.pop(rel, None)
        store.sent_shas.pop(rel, None)
        store.ids[rel] = item.id
        return item.content_sha256

    async def _corroborated_delete(
        self,
        store: _AttachedStore,
        rel: str,
        remote: BetaManagedAgentsMemory,
        base_sha: str,
        *,
        deletes: _DeletePass,
    ) -> str | None:
        """Send the server delete only after the file's absence is confirmed.

        Records the miss on the first sync; deletes on a later one after
        the window, a fresh re-check, and the per-pass cap.
        """
        if deletes.mode == "disabled":
            deletes.suppressed += 1
            return base_sha
        first_absent = store.pending_deletes.setdefault(rel, monotonic())
        if not deletes.waive_window and monotonic() - first_absent < DELETE_CORROBORATION_SECONDS:
            return base_sha
        try:
            # Re-check now — the folder may have been destroyed mid-sync.
            marker_ok = await run_sync(hash_file, store.files, MARKER_PATH) == _marker_sha(store.memory_store_id)
            still_absent = await run_sync(hash_file, store.files, rel) is None
        except SecureFSError:
            marker_ok = still_absent = False
        if not marker_ok:
            return base_sha
        if not still_absent:
            store.pending_deletes.pop(rel, None)
            return base_sha
        if not deletes.take_slot():
            return base_sha
        if deletes.mode == "log_only":
            # Repeats every sync — the dry run mirrors what "enabled" would keep trying.
            log.info(
                "log-only: sync would delete this memory on the server path=%s memory_store_id=%s",
                rel,
                store.memory_store_id,
            )
            return base_sha
        sha = await self._delete_remote(store, rel, remote, base_sha)
        if sha is None:
            store.pending_deletes.pop(rel, None)
        return sha

    async def _delete_remote(
        self, store: _AttachedStore, rel: str, remote: BetaManagedAgentsMemory, base_sha: str
    ) -> str | None:
        try:
            await self._client.beta.memory_stores.memories.delete(
                remote.id,
                memory_store_id=store.memory_store_id,
                expected_content_sha256=base_sha,
                timeout=REQUEST_TIMEOUT,
            )
        except Exception as e:
            status = e.status_code if isinstance(e, APIStatusError) else None
            if status == 404:
                return None  # already gone remotely too
            if status in (409, 412):
                log.warning(
                    "memory deleted locally but changed remotely; keeping the remote version "
                    "path=%s memory_store_id=%s",
                    rel,
                    store.memory_store_id,
                )
            else:
                log.warning("failed to delete memory path=%s memory_store_id=%s: %s", rel, store.memory_store_id, e)
            return base_sha
        log.info("propagated local deletion path=%s memory_store_id=%s", rel, store.memory_store_id)
        return None


def fold(path: str) -> str:
    """One spelling for the names that some disk takes for the same file."""
    return fold_name(path, windows=False)


def is_marker(rel: str) -> bool:
    return fold(rel.lstrip("/")) == MARKER_PATH


# The helpers below block; they are always called via run_sync.


def hash_files(store: _AttachedStore) -> dict[str, str]:
    """`{rel_path → sha}` of every file, and none when the folder is gone. Links are no files."""
    shas: dict[str, str] = {}

    def visit(entry: Entry) -> Verdict:
        if entry.kind != "file":
            return None
        version = (entry.size, entry.mtime_ns, entry.ctime_ns)
        cached_version, sha = store.hashes.get(entry.path, (None, None))
        if version != cached_version:
            sha = hash_file(store.files, entry.path)
        if sha is not None:
            shas[entry.path] = sha
            # Disks stamp times with coarse clocks, so a later change could get the same ones.
            if entry.ctime_ns < time_ns() - 2_000_000_000:
                store.hashes[entry.path] = (version, sha)
        return None

    try:
        store.files.walk("", visit, if_unlistable="skip-names", max_entries=None, max_depth=None)
    except SecureFSError as e:
        if e.code != "not-found":
            raise
    return shas


def hash_file(files: Root, rel: str) -> str | None:
    """One file's sha256; `None` when absent."""
    digest = hashlib.sha256()
    with files.read_stream(rel) as file:
        if file is None:
            return None
        while chunk := file.content.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def write_memory(files: Root, rel: str, content: str) -> None:
    folder = files.path_for_subprocess("").value
    names = rel.split("/")
    found: str | None = None
    for count in range(1, len(names) + 1):
        try:
            found = files.path_for_subprocess("/".join(names[:count])).value
        except SecureFSError:
            found = None
        # Through a link or a `..`, this would overwrite another memory's file.
        if found is not None and found != os.sep.join([folder, *names[:count]]):
            raise SecureFSError("invalid-path", rel, detail="it leads to another file")
    # Nothing found can also be a link to nothing, which "refuse" does not follow.
    files.write(rel, content, if_exists="refuse" if found is None else "replace")


def path_on_disk(files: Root, rel: str) -> str:
    """Return `rel` as the folder lists it. A disk can find a file under other spellings too."""
    on_disk = ""
    for name in rel.split("/"):
        parent = files.stat(on_disk)
        if parent is not None and parent.kind != "dir":
            raise SecureFSError("not-a-directory", rel)
        wanted = f"{on_disk}/{name}".lstrip("/")
        if files.stat(wanted) is not None:
            similar = [path for path in paths_in(files, on_disk) if fold(path) == fold(wanted)]
            if similar and wanted not in similar:
                wanted = similar[0]
        on_disk = wanted
    return on_disk


def paths_in(files: Root, directory: str) -> list[str]:
    paths: list[str] = []
    files.walk(
        directory,
        lambda entry: paths.append(entry.path),
        if_unlistable="skip-names",
        max_entries=None,
        max_depth=1,
    )
    return paths
