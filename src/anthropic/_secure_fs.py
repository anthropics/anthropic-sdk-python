"""The one way to the file system. An untrusted path is checked inside the call that uses it.

- Confinement: no call on a `Root` reaches anything outside it. Against code that writes in the root in the middle of a
  call, this holds only on POSIX.
- Read-only directories: no call changes what the caller marked. This does not hold against such code, or against
  whoever can rename the directory.
- Secrets and modes: what a call creates is owner-only, whatever the umask is, but for a download. A secret or config
  file that another user could have written is refused. Its parent directories are not checked, and the root user
  skips the owner check.
- Bounds: a call ends and stays within its caps, but not against such code. `read_unchecked_file`, `open_upload_file`
  and `write_download_file` have none.
- Terminal-safe text: what a call returns holds no character that a terminal acts on, but for the path from `locate`.
- Windows: it has no owners and none of these modes, so Secrets and modes does not hold.
"""

from __future__ import annotations

import os
import re
import sys
import json
import stat
import errno as errnos
import threading
import unicodedata
from typing import IO, Literal, TypeVar, NamedTuple, cast
from functools import partial
from contextlib import closing, suppress, contextmanager, asynccontextmanager
from collections.abc import Callable, Iterable, Awaitable, Generator, AsyncIterable, AsyncGenerator

import anyio
from anyio.to_thread import run_sync

_T = TypeVar("_T")
_R = TypeVar("_R")

MESSAGES: dict[SecureFSErrorCode, str] = {
    "invalid-path": "not a path this module accepts",
    "escapes-root": "path leads outside the root",
    "not-found": "no such file or directory",
    "exists": "already exists",
    "not-a-file": "not a regular file",
    "not-a-directory": "not a directory",
    "read-only": "inside a read-only directory",
    "too-large": "larger than the limit",
    "limit-exceeded": "more entries or bytes than the limit",
    "insecure-permissions": "owner or permissions are too open",
    "io": "file system error",
}

SecureFSErrorCode = Literal[
    "invalid-path",
    "escapes-root",
    "not-found",
    "exists",
    "not-a-file",
    "not-a-directory",
    "read-only",
    "too-large",
    "limit-exceeded",
    "insecure-permissions",
    "io",
]


class SecureFSError(Exception):
    code: SecureFSErrorCode

    path: str
    """The path as the caller wrote it, made printable."""

    errno: str | None
    """The name of the OS error, such as `EACCES`. Only with the code `io`."""

    def __init__(
        self, code: SecureFSErrorCode, path: str, *, errno: str | None = None, detail: str | None = None
    ) -> None:
        path = UNPRINTABLE.sub("\ufffd", path)
        shown = json.dumps(path, ensure_ascii=False)
        super().__init__(
            MESSAGES[code] + (f" ({errno})" if errno else "") + ": " + shown + (f". {detail}" if detail else "")
        )
        self.code = code
        self.path = path
        self.errno = errno


class TrustedPath:
    """A location chosen by someone the program trusts. The only way to name a place that is not inside a `Root`."""

    def __init__(self, _key: Key, path: str) -> None:
        # abspath keeps two separators at the start, which POSIX lets a system read in its own way.
        self._path = re.sub("^//", "/", os.path.abspath(path))
        if WINDOWS:
            self._uncollapsed = self._path
        else:
            self._uncollapsed = path if os.path.isabs(path) else join(os.getcwd(), path)

    @staticmethod
    def trust(path: str | os.PathLike[str]) -> TrustedPath:
        """States that whoever chose this string may point anywhere the process can reach."""
        return TrustedPath(construct, os.fspath(path))

    @staticmethod
    def from_env(variable: str) -> TrustedPath | None:
        """The value of an environment variable, trimmed. Unset or empty is `None`."""
        value = os.environ.get(variable, "").strip(" \t\r\n")
        return TrustedPath(construct, value) if value else None

    @staticmethod
    def home() -> TrustedPath:
        home = os.path.expanduser("~")
        if not os.path.isabs(home):
            raise SecureFSError("invalid-path", "~", detail="the home directory is not known")
        return TrustedPath(construct, home)

    def child(self, name: str) -> TrustedPath:
        """One more name, from anyone. A link at the name is followed."""
        return TrustedPath(construct, join(self._uncollapsed, parse_name(name)))

    @property
    def value(self) -> str:
        """To show to someone, or to hand to a process. Collapses `..`, which uploads and downloads leave to the OS."""
        return self._path


ReplacedFiles = Literal["keep-permissions", "owner-only"]
"""A replaced file keeps its mode, for a tree that people edit too, or becomes 0600. A new file is owner-only."""
Kind = Literal["file", "dir", "link", "other"]


class Stat(NamedTuple):
    kind: Literal["file", "dir", "other"]
    size: int
    mtime_ns: int
    ctime_ns: int
    executable: bool


class Entry(NamedTuple):
    path: str
    kind: Kind
    size: int
    mtime_ns: int
    ctime_ns: int
    executable: bool


IfUnlistable = Literal["skip", "skip-names", "refuse"]
Verdict = Literal["skip", "stop"] | None


class OpenFile(NamedTuple):
    size: int
    content: IO[bytes]


class AsyncOpenFile(NamedTuple):
    size: int
    content: anyio.AsyncFile[bytes]


IfExists = Literal["replace", "refuse"]


class StreamedData(NamedTuple):
    stream: Iterable[bytes]
    """No write closes the stream, so the caller closes it."""

    max_bytes: int | None


class AsyncStreamedData(NamedTuple):
    stream: AsyncIterable[bytes]
    """No write closes the stream, so the caller closes it."""

    max_bytes: int | None


class TreeDir(NamedTuple):
    path: str


class TreeFile(NamedTuple):
    path: str
    executable: bool
    content: str | bytes


TreeEntry = TreeDir | TreeFile


class BaseRoot:
    def __init__(self, _key: Key, state: State) -> None:
        self._state = state


class Root(BaseRoot):
    """A directory that untrusted paths cannot leave. A `path` is relative and from anyone, and `""` is the root."""

    @staticmethod
    def at(dir: TrustedPath, *, replaced_files: ReplacedFiles) -> Root:
        """The directory at a trusted path. Links on the way are followed, so no untrusted party may write on the
        way."""
        return Root(construct, state_at(dir, replaced_files))

    @staticmethod
    def ensure(dir: TrustedPath, *, replaced_files: ReplacedFiles) -> Root:
        """The same, created owner-only with any missing parents. One that is there is taken as it is, owner and mode
        too."""
        return Root(construct, ensure_top(dir, replaced_files))

    @staticmethod
    def locate(dirs: list[TrustedPath], path: str, *, replaced_files: ReplacedFiles) -> tuple[Root, str]:
        """The first of `dirs` that holds `path`, and the way from there. A relative `path` starts at the first."""
        dir, rest = locate(dirs, path)
        return Root.at(dir, replaced_files=replaced_files), rest

    def read(self, path: str, *, max_bytes: int | None) -> bytes | None:
        """The whole file, or `None` if there is none."""
        return read(self._state, path, max_bytes)

    @contextmanager
    def read_stream(self, path: str) -> Generator[OpenFile | None, None, None]:
        """The file, open for reading and seeking, or `None` if there is none. It is closed when the block ends."""
        opened = open_for_reading(self._state, path)
        if opened is None:
            yield None
            return
        with opened.content, translating(path):
            yield opened

    def stat(self, path: str) -> Stat | None:
        """What is at the path, or `None` if nothing is."""
        return stat_path(self._state, path)

    def walk(
        self,
        path: str,
        visit: Callable[[Entry], Verdict],
        *,
        if_unlistable: IfUnlistable,
        max_entries: int | None,
        max_depth: int | None,
    ) -> None:
        """Calls `visit` for every entry below `path`, sorted, parents first. Links are reported and never entered.
        `visit` can return `skip` to stay out of a directory, or `stop`. A directory more than 128 levels down is
        refused.

        Args:
            if_unlistable: `skip-names` passes over a name that cannot be handed back. `skip` also passes over what the
                OS does not show.
            max_entries: How many entries the call may list in all.
            max_depth: 1 lists the directory itself. `None` is the whole tree.
        """
        steps = walk_steps(self._state, path, if_unlistable, max_entries, max_depth)
        with closing(steps):
            item = resume(steps, None)
            while item is not None:
                item = resume(steps, visit(item))

    def write(self, path: str, data: str | bytes | StreamedData, *, if_exists: IfExists) -> None:
        """Creates the file. If one is there already, `replace` swaps it atomically and `refuse` raises."""
        if isinstance(data, StreamedData):
            feed(write_steps(self._state, path, if_exists, data.max_bytes), data.stream)
        else:
            write_whole(self._state, path, data, if_exists)

    def remove(self, path: str) -> None:
        """Removes a file or a link."""
        remove(self._state, path)

    def remove_tree(self, path: str) -> None:
        """Removes what is at the path, with everything in it. Nothing there is no failure. Links are removed, not
        entered. The root itself is refused, and so is a directory more than 128 levels down."""
        remove_tree(self._state, path)

    def rename(self, source: str, destination: str) -> None:
        """Moves a file or directory. Refuses if the destination exists."""
        rename(self._state, source, destination)

    def write_tree(
        self, name: str, entries: Iterable[TreeEntry], *, max_entries: int | None, max_total_bytes: int | None
    ) -> OwnedRoot:
        """Writes a whole directory in this one, or nothing. One name, from anyone. Refuses if it exists at the start.
        `max_entries` counts what the call creates, not what is handed in."""
        return OwnedRoot(construct, feed(write_tree_steps(self._state, name, max_entries, max_total_bytes), entries))

    def ensure_root(self, name: str) -> Root:
        """A narrower root at a directory in this one, created if it is missing. One name, from anyone, and never a
        path."""
        return Root(construct, ensure_root(self._state, name))

    def create_root(self, name: str) -> OwnedRoot:
        """A new directory in this one. Refuses if anything is already there. One name, like `ensure_root`."""
        return OwnedRoot(construct, create_root(self._state, name))

    def with_read_only(self, dirs: Iterable[TrustedPath]) -> Root:
        """The same root, refusing every change under these directories, by any path or link. Touches nothing."""
        return Root(construct, with_read_only(self._state, dirs))

    def path_for_subprocess(self, path: str) -> SubprocessPath:
        """Where something inside this root is on the host, for a process to be spawned on it.

        The process looks the path up again, so what was checked here holds for this instant only.
        """
        return path_for_subprocess(self._state, path)


class OwnedRoot(Root):
    """A root this process created. Only such a root can delete itself."""

    def destroy(self) -> None:
        """Removes the directory and everything in it."""
        destroy(self._state)


class AsyncRoot(BaseRoot):
    """`Root` for async callers. Each call does its blocking work on another thread."""

    @staticmethod
    def at(dir: TrustedPath, *, replaced_files: ReplacedFiles) -> AsyncRoot:
        return AsyncRoot(construct, state_at(dir, replaced_files))

    @staticmethod
    async def ensure(dir: TrustedPath, *, replaced_files: ReplacedFiles) -> AsyncRoot:
        return AsyncRoot(construct, await run_sync(ensure_top, dir, replaced_files))

    @staticmethod
    async def locate(dirs: list[TrustedPath], path: str, *, replaced_files: ReplacedFiles) -> tuple[AsyncRoot, str]:
        dir, rest = await run_sync(locate, dirs, path)
        return AsyncRoot.at(dir, replaced_files=replaced_files), rest

    async def read(self, path: str, *, max_bytes: int | None) -> bytes | None:
        return await run_sync(read, self._state, path, max_bytes)

    @asynccontextmanager
    async def read_stream(self, path: str) -> AsyncGenerator[AsyncOpenFile | None, None]:
        opened = await run_sync(open_for_reading, self._state, path)
        if opened is None:
            yield None
            return
        # Closed without a thread hop, which a canceled task would not be allowed to wait for.
        with opened.content, translating(path):
            yield AsyncOpenFile(opened.size, anyio.wrap_file(opened.content))

    async def stat(self, path: str) -> Stat | None:
        return await run_sync(stat_path, self._state, path)

    async def walk(
        self,
        path: str,
        visit: Callable[[Entry], Awaitable[Verdict]],
        *,
        if_unlistable: IfUnlistable,
        max_entries: int | None,
        max_depth: int | None,
    ) -> None:
        steps, lock = walk_steps(self._state, path, if_unlistable, max_entries, max_depth), threading.Lock()
        try:
            item = await run_sync(under, lock, partial(resume, steps, None))
            while item is not None:
                item = await run_sync(under, lock, partial(resume, steps, await visit(item)))
        finally:
            with anyio.CancelScope(shield=True):
                await run_sync(under, lock, steps.close)

    async def write(self, path: str, data: str | bytes | AsyncStreamedData, *, if_exists: IfExists) -> None:
        if isinstance(data, AsyncStreamedData):
            await async_feed(write_steps(self._state, path, if_exists, data.max_bytes), data.stream)
        else:
            await run_sync(write_whole, self._state, path, data, if_exists)

    async def remove(self, path: str) -> None:
        await run_sync(remove, self._state, path)

    async def remove_tree(self, path: str) -> None:
        await run_sync(remove_tree, self._state, path)

    async def rename(self, source: str, destination: str) -> None:
        await run_sync(rename, self._state, source, destination)

    async def write_tree(
        self, name: str, entries: AsyncIterable[TreeEntry], *, max_entries: int | None, max_total_bytes: int | None
    ) -> AsyncOwnedRoot:
        steps = write_tree_steps(self._state, name, max_entries, max_total_bytes)
        return AsyncOwnedRoot(construct, await async_feed(steps, entries))

    async def ensure_root(self, name: str) -> AsyncRoot:
        return AsyncRoot(construct, await run_sync(ensure_root, self._state, name))

    async def create_root(self, name: str) -> AsyncOwnedRoot:
        return AsyncOwnedRoot(construct, await run_sync(create_root, self._state, name))

    def with_read_only(self, dirs: Iterable[TrustedPath]) -> AsyncRoot:
        return AsyncRoot(construct, with_read_only(self._state, dirs))

    async def path_for_subprocess(self, path: str) -> SubprocessPath:
        return await run_sync(path_for_subprocess, self._state, path)


class AsyncOwnedRoot(AsyncRoot):
    """A root this process created. Only such a root can delete itself."""

    async def destroy(self) -> None:
        await run_sync(destroy, self._state)


class SubprocessPath:
    """Where something in a `Root` is on the host, for a process. Its name may come from anyone, so it is no
    `TrustedPath`."""

    def __init__(self, _key: Key, path: str) -> None:
        # A name of its own, so that what takes a `TrustedPath` fails on this.
        self._value = path

    @property
    def value(self) -> str:
        return self._value


def read_secret_file(path: TrustedPath) -> bytes | None:
    """A secret this program wrote, or `None` if there is none. Refused if anyone else can read or write it."""
    return read_checked(path, 0o077, "chmod 600")


def read_config_file(path: TrustedPath) -> bytes | None:
    """A file that decides where secrets go, or `None` if there is none. Refused if anyone else can change it."""
    return read_checked(path, 0o022, "chmod go-w")


def read_unchecked_file(path: TrustedPath) -> bytes | None:
    """No checks and no caps. For a file that someone else puts in place and rotates, such as a projected token."""
    try:
        with translating(path._path), open(path._path, "rb") as file:
            return file.read()
    except SecureFSError as error:
        return absent(error)


def write_secret_file(path: TrustedPath, data: str | bytes) -> None:
    """Owner-only from the first instant, replaced atomically. Missing parents are owner-only. A link there is
    replaced."""
    shown = path._path
    parent = ensure_top(TrustedPath.trust(os.path.dirname(shown)), "owner-only")
    with lookup(parent, [os.path.basename(shown)], shown, follow_leaf=False) as found:
        assert found.leaf is not None
        feed_whole(write_via_temp(found.dir, found.leaf, FILE_MODE, None, shown), data)
        # So that the rename itself is on disk after a crash. Best effort: not every file system allows it.
        with suppress(OSError):
            found.dir.sync()


def open_upload_file(path: TrustedPath) -> IO[bytes]:
    """A file to send, read-only. The errors are Python's own. The caller closes it."""
    return open(path._uncollapsed, "rb")


async def async_open_upload_file(path: TrustedPath) -> anyio.AsyncFile[bytes]:
    return await anyio.open_file(path._uncollapsed, "rb")


def write_download_file(path: TrustedPath, data: Iterable[bytes], *, if_exists: IfExists) -> None:
    """A response to save, written in place. A new file gets what the umask leaves of 0666. The errors are Python's
    own."""
    with open(path._uncollapsed, "wb" if if_exists == "replace" else "xb") as file:
        for chunk in data:
            file.write(chunk)


async def async_write_download_file(path: TrustedPath, data: AsyncIterable[bytes], *, if_exists: IfExists) -> None:
    # Closed without a thread hop, which a canceled task would not be allowed to wait for.
    with await run_sync(open, path._uncollapsed, "wb" if if_exists == "replace" else "xb") as file:
        async for chunk in data:
            await run_sync(file.write, chunk)


def resolve_trusted(path: str) -> list[str]:
    """Where a trusted path leads, then where each link on the way sits. Missing names are kept as written."""
    with translating(path):
        return walk_trusted(path)[0]


def inside_any(dirs: Iterable[TrustedPath]) -> Callable[[str], bool]:
    """Whether a resolved host path is inside one of the directories. For the process module, so that both fold
    alike."""
    prefixes = [fold(split_path(resolve_trusted(dir._path)[0])) for dir in dirs]

    def inside(resolved: str) -> bool:
        names = fold(split_path(resolved))
        return any(starts_with(names, prefix) for prefix in prefixes)

    return inside


def fold_name(name: str, *, windows: bool) -> str:
    """One spelling for the names that some file system takes for one entry. Only for refusing: it folds too much."""
    # Lower case alone keeps the long s, the dotless i and the final sigma apart, upper case alone the capital sharp s.
    folded = re.sub("[\u200c-\u200f\u202a-\u202e\u206a-\u206f\ufeff]", "", name)
    folded = unicodedata.normalize("NFD", folded).lower().upper().lower()
    return folded.split(":")[0].rstrip(". ") if windows else folded


def fold(names: list[str]) -> list[str]:
    return [fold_name(name, windows=WINDOWS) for name in names]


def name_problem(name: str, *, windows: bool) -> str | None:
    """Why a name from untrusted input is refused, or `None`."""
    # Half a surrogate pair is how Python holds a byte that is not UTF-8, so two strings would name one file.
    if UNPRINTABLE.search(name):
        return "the name has a character that cannot be shown"
    # What a listing leaves out, no input can name. Or an archive could plant what nobody sees.
    if TEMP_NAME.fullmatch(name):
        return "the name is reserved for temporary files"
    if windows and WINDOWS_ALIAS.search(name):
        return "Windows takes the name for another file or for a device"
    return None


def check_name(name: str, shown: str) -> None:
    why = name_problem(name, windows=WINDOWS)
    if why is not None:
        raise SecureFSError("invalid-path", shown, detail=why)


def parse_path(path: str) -> list[str]:
    """A relative path, as a list of names. The empty list is the root itself."""
    if len(path.encode("utf-8", "surrogatepass")) > MAX_PATH_BYTES:
        raise SecureFSError("invalid-path", path, detail="the path is too long")
    parts = SEPARATORS.split(path)
    if path != "" and parts[0] == "":
        raise SecureFSError("invalid-path", path, detail="the path must be relative")

    names: list[str] = []
    for part in parts:
        if part in ("", "."):
            continue
        # Collapsed before lookup, as os.path.normpath does: a/../b is b, whatever a is.
        if part != "..":
            names.append(part)
        elif names:
            names.pop()
        else:
            raise SecureFSError("escapes-root", path)

    if len(names) > MAX_LEVELS:
        raise SecureFSError("invalid-path", path, detail="the path is too long")
    for name in names:
        check_name(name, path)
    return names


def parse_name(name: str) -> str:
    if name in ("", ".", "..") or SEPARATORS.search(name):
        raise SecureFSError("invalid-path", name, detail="one file name is expected")
    check_name(name, name)
    return name


def temp_name() -> str:
    return ".secure-fs-tmp-" + os.urandom(8).hex()


def starts_with(names: list[str], prefix: list[str]) -> bool:
    return names[: len(prefix)] == prefix


def split_path(path: str) -> list[str]:
    return [part for part in SEPARATORS.split(path) if part not in ("", ".")]


def is_rooted(target: str) -> bool:
    return SEPARATORS.match(target) is not None or os.path.splitdrive(target)[0] != ""


class State(NamedTuple):
    """What a root is: a trusted directory, and the real names from there down to the root. Nothing is held open."""

    top: str
    floor: tuple[str, ...]
    keep_permissions: bool
    read_only: tuple[str, ...]


class Found(NamedTuple):
    dir: Dir

    leaf: str | None
    """`None` for the root itself."""

    names: list[str]
    """The real names from the top, after every link was resolved."""


class Key:
    """For the type checker: a constructor that takes one is for this module and the secure process module alone."""


construct = Key()


@contextmanager
def lookup(
    state: State,
    names: list[str],
    shown: str,
    *,
    follow_leaf: bool,
    make_parents: bool = False,
    changes: bool = False,
    on_mkdir: Callable[[], None] | None = None,
) -> Generator[Found, None, None]:
    """Looks names up one at a time below the root and hands over the open parent of the last one."""
    floor = len(state.floor)
    guard = read_only_guard(state, shown) if changes and state.read_only else None
    parts = [*state.floor, *names]
    links = 0
    steps = 0

    def follow(i: int, target: str) -> None:
        nonlocal links
        links += 1
        if i < floor or links > MAX_LINKS or is_rooted(target):
            raise SecureFSError("escapes-root", shown)
        target_parts = split_path(target)
        for part in target_parts:
            if part != "..":
                check_name(part, shown)
        parts[i : i + 1] = target_parts

    dir: Dir | None = None
    i = 0
    try:
        again = True
        while again:
            again = False
            dir = open_top(state.top)
            for i, part in enumerate(parts):
                steps += 1
                if steps > MAX_STEPS:
                    raise SecureFSError("escapes-root", shown)
                # Only a link's target has "..". What comes before it is real, so dropping one name is what the OS does.
                if part == "..":
                    if i <= floor:
                        raise SecureFSError("escapes-root", shown)
                    del parts[i - 1 : i + 1]
                    again = True
                    break

                # Everything before position i is real by the time this runs, so the comparison is on real names.
                if guard is not None:
                    guard(parts[: i + 1], dir.lstat_if_there(part), False)

                if i == len(parts) - 1 and i >= floor:
                    link = dir.read_link(part) if follow_leaf else None
                    if link is not None:
                        follow(i, link)
                        again = True
                    break

                if make_parents and i >= floor:
                    try:
                        dir.mkdir(part)
                    except FileExistsError:
                        pass
                    else:
                        if on_mkdir is not None:
                            on_mkdir()

                child = dir.open(part)
                if isinstance(child, str):
                    follow(i, child)
                    again = True
                    break
                dir.close()
                dir = child

            if again:
                dir.close()
                dir = None

        assert dir is not None
        leaf = parts[-1] if len(parts) > floor else None
        if guard is not None:
            guard(parts, dir.lstat_if_there(leaf or "."), True)
        i = len(parts)
        yield Found(dir, leaf, parts)
    except OSError as error:
        if error.errno == errnos.ENOTDIR and (dir is None or i < floor):
            raise SecureFSError("not-a-directory", "", detail="the root is not a directory") from None
        raise translate(error, shown) from None
    finally:
        if dir is not None:
            dir.close()


def open_leaf_dir(found: Found, shown: str) -> Dir:
    # For the root itself a second handle, because the caller closes what it is given.
    child = found.dir.open(found.leaf if found.leaf is not None else ".")
    if isinstance(child, str):
        raise SecureFSError("escapes-root", shown)
    return child


def open_top(path: str) -> Dir:
    if anchoring:
        return Dir(fd=os.open(path, flags("dir", follow_links=True)))
    # Windows cannot open a directory.
    if not stat.S_ISDIR(os.stat(path).st_mode):
        raise os_error(errnos.ENOTDIR)
    return Dir(path=path)


# For this module's tests only: False forces the portable lookup.
anchoring = sys.platform != "win32"


class Dir:
    """A directory reached during a lookup. With a descriptor (POSIX), names resolve against the open directory, so a
    swapped parent cannot redirect them. Without one (Windows), against a path whose components were each looked at."""

    def __init__(self, *, fd: int | None = None, path: str = "") -> None:
        self.fd = fd
        self.path = path

    def at(self, name: str) -> str:
        return name if self.fd is not None else join(self.path, name)

    def close(self) -> None:
        if self.fd is not None:
            os.close(self.fd)

    def open(self, name: str) -> Dir | str:
        """The child directory, or the link's target if the entry is a link."""
        if self.fd is None:
            # Whatever the mode says: that of a junction is a directory's.
            if name != "." and (link := self.read_link(name)) is not None:
                return link
            if not stat.S_ISDIR(self.lstat(name).st_mode):
                raise os_error(errnos.ENOTDIR)
            return Dir(path=self.at(name))

        try:
            return Dir(fd=os.open(name, flags("dir"), dir_fd=self.fd))
        except OSError as error:
            if error.errno not in (errnos.ELOOP, errnos.ENOTDIR):
                raise
            link = self.read_link(name)
            if link is None:
                raise
            return link

    def list(self) -> Generator[str, None, None]:
        """One name at a time, so that a caller with a cap takes no more from the OS than its cap."""
        with os.scandir(self.path) if self.fd is None else os.scandir(self.fd) as entries:
            for entry in entries:
                yield entry.name

    def read_link(self, name: str) -> str | None:
        """`None`: no link is there."""
        try:
            return os.readlink(self.at(name), dir_fd=self.fd)
        except ValueError:
            # Windows marks other things like links too, such as files that are only in the cloud.
            if WINDOWS and "\0" not in name:
                return None
            raise
        except OSError as error:
            if error.errno in (errnos.EINVAL, errnos.ENOENT, errnos.ENOTDIR):
                return None
            raise

    def open_file(self, name: str) -> int:
        return os.open(self.at(name), flags("file"), dir_fd=self.fd)

    def create_file(self, name: str) -> int:
        return os.open(self.at(name), flags("create"), FILE_MODE, dir_fd=self.fd)

    def lstat(self, name: str) -> os.stat_result:
        # Windows drops the ".", so it would be a link if the directory was reached through one.
        return os.stat(self.at(name), dir_fd=self.fd, follow_symlinks=name == ".")

    def lstat_if_there(self, name: str) -> os.stat_result | None:
        try:
            return self.lstat(name)
        except FileNotFoundError:
            return None

    def mkdir(self, name: str) -> None:
        os.mkdir(self.at(name), DIR_MODE, dir_fd=self.fd)

    def unlink(self, name: str) -> None:
        os.unlink(self.at(name), dir_fd=self.fd)

    def rmdir(self, name: str) -> None:
        os.rmdir(self.at(name), dir_fd=self.fd)

    def rename(self, name: str, to: Dir, to_name: str) -> None:
        os.replace(self.at(name), to.at(to_name), src_dir_fd=self.fd, dst_dir_fd=to.fd)

    def sync(self) -> None:
        fd = os.open(self.at("."), flags("dir"), dir_fd=self.fd)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def join(dir: str, name: str) -> str:
    # Never os.path.join: it starts over at a name that looks absolute, which on Windows "C:x" does too.
    return (dir if dir.endswith(os.sep) else dir + os.sep) + name


def flags(what: Literal["dir", "file", "create"], *, follow_links: bool = False) -> int:
    """How to open. `os.open` keeps every descriptor out of child processes by itself."""
    if sys.platform == "win32":
        # Without O_BINARY Windows rewrites line endings.
        return os.O_BINARY | (os.O_WRONLY | os.O_CREAT | os.O_EXCL if what == "create" else os.O_RDONLY)
    how = {
        "dir": os.O_RDONLY | os.O_DIRECTORY,
        "file": os.O_RDONLY | os.O_NONBLOCK,
        "create": os.O_WRONLY | os.O_CREAT | os.O_EXCL,
    }[what]
    return how if follow_links else how | os.O_NOFOLLOW


def walk_trusted(path: str) -> tuple[list[str], list[str]]:
    """What `resolve_trusted` returns, and each ".." on the way, as an entry of the directory it steps out of.

    Moving that directory moves the path.
    """
    links: list[str] = []
    ups: list[str] = []
    drive, rest = os.path.splitdrive(path)
    at = drive + os.sep
    names = split_path(rest)
    steps = 0
    while names:
        steps += 1
        if steps > MAX_STEPS:
            raise os_error(errnos.ELOOP)
        name = names.pop(0)
        # A link's target can contain "..", and so can a path that is handed over as written.
        if name == "..":
            ups.append(join(at, name))
            at = os.path.dirname(at)
            continue

        target = Dir(path=at).read_link(name)
        if target is None:
            at = join(at, name)
            continue

        links.append(join(at, name))
        if len(links) > MAX_TRUSTED_LINKS:
            raise os_error(errnos.ELOOP)
        if is_rooted(target):
            drive, target = os.path.splitdrive(target)
            at = (drive or os.path.splitdrive(at)[0]) + os.sep
        names[:0] = split_path(target)
    # Windows can spell one path in several ways, and links lead to unusual ones.
    return [os.path.realpath(path) if WINDOWS else at, *links], ups


def read_only_guard(state: State, shown: str) -> Callable[[list[str], os.stat_result | None, bool], None]:
    """Refuses an entry, with its names counted from the top, that is inside a read-only directory. `whole`: or that
    contains one.

    Both sides are resolved first. Every link and every ".." that a read-only path goes through is read-only too.
    """
    # Some disks give an entry a second name, such as the short names of a Windows disk on Linux. So an entry counts under
    # the names of the first path that led to it. Windows itself has no such names left: parse_path refuses them.
    known: dict[tuple[int, int], list[str]] = {}
    names_at: dict[str, list[str]] = {}

    def enter(parent: list[str], name: str, entry: os.stat_result | None) -> list[str]:
        names = [*parent, *fold([name])]
        return names if entry is None or WINDOWS else known.setdefault((entry.st_dev, entry.st_ino), names)

    def names_of(path: str) -> list[str]:
        below: list[str] = []
        while path not in names_at and os.path.dirname(path) != path:
            below.append(path)
            path = os.path.dirname(path)
        names = names_at.get(path) or fold(split_path(path))
        for path in reversed(below):
            names = names_at[path] = enter(names, os.path.basename(path), lstat_if_there(path))
        return names

    dirs: list[list[str]] = []
    try:
        top = names_of(walk_trusted(state.top)[0][0])
        for path in state.read_only:
            places, ups = walk_trusted(path)
            dirs += [names_of(place) for place in places]
            dirs += [[*names_of(os.path.dirname(up)), ".."] for up in ups]
    except OSError:
        raise SecureFSError("read-only", shown, detail="a read-only directory could not be resolved") from None
    # What the names lead to so far, by their number. The lookup asks about each entry on the way in turn.
    real = {0: top}

    def guard(names: list[str], entry: os.stat_result | None, whole: bool) -> None:
        last = len(names)
        if last > 0:
            real[last] = enter(real[last - 1], names[-1], entry)
        target = real[last]
        if any(starts_with(target, dir) or (whole and starts_with(dir, target)) for dir in dirs):
            raise SecureFSError("read-only", shown)

    return guard


def lstat_if_there(path: str) -> os.stat_result | None:
    try:
        return os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return None


# An operation that needs the caller's code half way (a visitor, the next chunk) is a generator that yields at each such
# point. So one implementation serves both flavors: Root resumes it in place, AsyncRoot on another thread.
def resume(steps: Generator[_T, _R, None], value: _R) -> _T | None:
    """`None`: the steps have ended."""
    # StopIteration cannot cross a thread hop.
    try:
        return steps.send(value)
    except StopIteration:
        return None


def finish(steps: Generator[None, _T | None, _R]) -> _R:
    try:
        steps.send(None)
    except StopIteration as stop:
        result: _R = stop.value
        return result
    raise AssertionError("the steps went on after the last item")


def feed(steps: Generator[None, _T | None, _R], items: Iterable[_T]) -> _R:
    """Runs steps that take items one at a time."""
    with closing(steps):
        steps.send(None)
        for item in items:
            steps.send(item)
        return finish(steps)


def feed_whole(steps: Generator[None, bytes | None, _R], data: str | bytes) -> _R:
    return feed(steps, [data.encode("utf-8") if isinstance(data, str) else data])


async def async_feed(steps: Generator[None, _T | None, _R], items: AsyncIterable[_T]) -> _R:
    lock = threading.Lock()
    try:
        await run_sync(under, lock, partial(steps.send, None))
        async for item in items:
            await run_sync(under, lock, partial(steps.send, item))
        return await run_sync(under, lock, partial(finish, steps))
    except BaseException:
        # Removes what was written so far, which a canceled task still has to wait for.
        with anyio.CancelScope(shield=True):
            await run_sync(under, lock, steps.close)
        raise


def under(lock: threading.Lock, call: Callable[[], _T]) -> _T:
    # A task that asyncio itself cancels leaves its thread inside the steps. The close has to wait for that thread.
    with lock:
        return call()


class Budget:
    """How many more bytes or entries there may be, and what to say when they run out."""

    def __init__(self, *, limit: int | None, code: Literal["too-large", "limit-exceeded"]) -> None:
        self.left = limit
        self.code: Literal["too-large", "limit-exceeded"] = code

    def spend(self, count: int, shown: str) -> None:
        if self.left is None:
            return
        self.left -= count
        if self.left < 0:
            raise SecureFSError(self.code, shown)


def state_at(dir: TrustedPath, replaced_files: ReplacedFiles) -> State:
    return State(top=dir._path, floor=(), keep_permissions=replaced_files == "keep-permissions", read_only=())


def ensure_top(dir: TrustedPath, replaced_files: ReplacedFiles) -> State:
    try:
        make_dirs(dir._path)
    except OSError as error:
        # Something that is no directory is there or on the way.
        if error.errno in (errnos.EEXIST, errnos.ELOOP):
            raise SecureFSError("not-a-directory", dir._path) from None
        raise translate(error, dir._path) from None
    return state_at(dir, replaced_files)


def make_dirs(path: str) -> None:
    # Not os.makedirs, which gives the mode to the last directory only and leaves the parents to the umask.
    try:
        os.mkdir(path, DIR_MODE)
    except FileNotFoundError:
        if os.path.dirname(path) == path:
            raise
        make_dirs(os.path.dirname(path))
        with suppress(FileExistsError):
            os.mkdir(path, DIR_MODE)
    except OSError:
        # Not only FileExistsError: macOS and Windows have other errors for a root of the file system.
        if not os.path.isdir(path):
            raise


def locate(dirs: list[TrustedPath], path: str) -> tuple[TrustedPath, str]:
    full = os.path.normpath(os.path.join(dirs[0]._path if dirs else os.sep, path))
    for dir in dirs:
        try:
            real = os.path.realpath(dir._path, strict=True)
        except OSError:
            real = dir._path
        for top in (dir._path, real):
            # On Windows normcase makes the letters small.
            prefix = split_path(os.path.normcase(top))
            if starts_with(split_path(os.path.normcase(full)), prefix):
                return dir, "/".join(split_path(full)[len(prefix) :])
    raise SecureFSError("escapes-root", path)


def read(state: State, path: str, max_bytes: int | None) -> bytes | None:
    opened = open_for_reading(state, path)
    if opened is None:
        return None
    with opened.content, translating(path):
        return read_capped(opened.content.fileno(), max_bytes, path)


def stat_path(state: State, path: str) -> Stat | None:
    try:
        with lookup(state, parse_path(path), path, follow_leaf=True) as found:
            st = found.dir.lstat(found.leaf if found.leaf is not None else ".")
            return Stat(cast(Literal["file", "dir", "other"], kind_of(st.st_mode)), *info_of(st))
    except SecureFSError as error:
        return absent(error)


def walk_steps(
    state: State, path: str, if_unlistable: IfUnlistable, max_entries: int | None, max_depth: int | None
) -> Generator[Entry, Verdict, None]:
    """Yields each entry and is sent the visitor's verdict."""
    entries_left = Budget(limit=max_entries, code="limit-exceeded")
    deepest = float("inf") if max_depth is None else max_depth

    def gone(error: OSError) -> bool:
        # An entry that was removed since it was listed is not a gap in the listing.
        return if_unlistable == "skip" or error.errno == errnos.ENOENT

    # False: the caller said stop.
    def descend(dir: Dir, names: list[str], depth: int) -> Generator[Entry, Verdict, bool]:
        with closing(dir):
            try:
                listed = listing(dir, path, if_unlistable, entries_left)
            except OSError as error:
                # The portable lookup only finds out here that a directory cannot be opened.
                if depth == 1 or not gone(error):
                    raise
                return True
            for name in listed:
                try:
                    st = dir.lstat(name)
                    verdict = yield Entry("/".join([*names, name]), kind_of(st.st_mode), *info_of(st))
                    if verdict == "stop":
                        return False
                    if not stat.S_ISDIR(st.st_mode) or verdict == "skip" or depth >= deepest:
                        continue
                    if depth > MAX_LEVELS:
                        raise SecureFSError("invalid-path", path)
                    child = dir.open(name)
                except OSError as error:
                    if not gone(error):
                        raise
                    continue
                if not isinstance(child, str) and not (yield from descend(child, [*names, name], depth + 1)):
                    return False
            return True

    names = parse_path(path)
    with lookup(state, names, path, follow_leaf=True) as found:
        yield from descend(open_leaf_dir(found, path), names, 1)


def listing(dir: Dir, shown: str, if_unlistable: IfUnlistable, entries_left: Budget) -> list[str]:
    listed: list[str] = []
    with closing(dir.list()) as found:
        for name in found:
            if TEMP_NAME.fullmatch(name):
                continue
            # Only names that the other methods would take back, and that mean the same file when they do.
            if name_problem(name, windows=WINDOWS) is not None:
                if if_unlistable == "refuse":
                    raise SecureFSError("invalid-path", shown, detail="the directory has a name that cannot be listed")
                continue
            entries_left.spend(1, shown)
            listed.append(name)
    return sorted(listed)


def write_steps(
    state: State, path: str, if_exists: IfExists, max_bytes: int | None
) -> Generator[None, bytes | None, None]:
    replace = if_exists == "replace"
    with lookup(state, parse_path(path), path, follow_leaf=replace, make_parents=True, changes=True) as found:
        if found.leaf is None:
            raise SecureFSError("not-a-file" if replace else "exists", path)
        existing = found.dir.lstat_if_there(found.leaf)
        if existing is not None and not replace:
            raise SecureFSError("exists", path)
        if existing is not None and not stat.S_ISREG(existing.st_mode):
            raise SecureFSError("not-a-file", path)
        mode = existing.st_mode & 0o777 if state.keep_permissions and existing is not None else FILE_MODE
        yield from (write_via_temp if replace else write_exclusive)(found.dir, found.leaf, mode, max_bytes, path)


def write_whole(state: State, path: str, data: str | bytes, if_exists: IfExists) -> None:
    feed_whole(write_steps(state, path, if_exists, None), data)


def remove(state: State, path: str) -> None:
    with with_entry(state, path) as (dir, leaf):
        if stat.S_ISDIR(dir.lstat(leaf).st_mode):
            raise SecureFSError("not-a-file", path)
        dir.unlink(leaf)


def remove_tree(state: State, path: str) -> None:
    try:
        with with_entry(state, path) as (dir, leaf):
            remove_entry(dir, leaf)
    except SecureFSError as error:
        if error.code != "not-found":
            raise


def rename(state: State, source: str, destination: str) -> None:
    with with_entry(state, source) as (dir, leaf):
        dir.lstat(leaf)
        with lookup(
            state, parse_path(destination), destination, follow_leaf=False, make_parents=True, changes=True
        ) as target:
            if target.leaf is None or target.dir.lstat_if_there(target.leaf) is not None:
                raise SecureFSError("exists", destination)
            dir.rename(leaf, target.dir, target.leaf)


def write_tree_steps(
    state: State, name: str, max_entries: int | None, max_total_bytes: int | None
) -> Generator[None, TreeEntry | None, State]:
    """Makes a hidden directory, then is sent the entries, then `None`, and only then gives the directory its name."""
    entries_left = Budget(limit=max_entries, code="limit-exceeded")

    def count() -> None:
        entries_left.spend(1, name)

    budget = Budget(limit=max_total_bytes, code="limit-exceeded")

    # The parent stays open throughout, so that the last step and the removal after a failure reach the same directory.
    with lookup(state, [parse_name(name)], name, follow_leaf=False, changes=True) as found:
        parent = found.dir
        if parent.lstat_if_there(name) is not None:
            raise SecureFSError("exists", name)
        temp = temp_name()
        parent.mkdir(temp)
        try:
            staged = state._replace(floor=(*found.names[:-1], temp))
            while (entry := (yield)) is not None:
                with lookup(
                    staged, parse_path(entry.path), entry.path, follow_leaf=False, make_parents=True, on_mkdir=count
                ) as inside:
                    if inside.leaf is None:
                        raise SecureFSError("invalid-path", entry.path)
                    if isinstance(entry, TreeDir):
                        with suppress(FileExistsError):
                            inside.dir.mkdir(inside.leaf)
                            count()
                        continue
                    count()
                    mode = EXECUTABLE_MODE if entry.executable else FILE_MODE
                    steps = write_exclusive(inside.dir, inside.leaf, mode, None, entry.path, budget)
                    feed_whole(steps, entry.content)

            parent.rename(temp, parent, name)
        except BaseException:
            with suppress(OSError):
                remove_entry(parent, temp)
            raise
        return state._replace(floor=tuple(found.names), keep_permissions=False)


def ensure_root(state: State, name: str) -> State:
    parse_name(name)
    try:
        with lookup(state, [name], name, follow_leaf=True) as found:
            open_leaf_dir(found, name).close()
            return state._replace(floor=tuple(found.names))
    except SecureFSError as error:
        if error.code != "not-found":
            raise

    # The extra name is never touched: it makes the directory itself one of the parents to create.
    with lookup(state, [name, temp_name()], name, follow_leaf=False, make_parents=True, changes=True) as found:
        return state._replace(floor=tuple(found.names[:-1]))


def create_root(state: State, name: str) -> State:
    with lookup(state, [parse_name(name)], name, follow_leaf=False, changes=True) as found:
        found.dir.mkdir(name)
        return state._replace(floor=tuple(found.names), keep_permissions=False)


def with_read_only(state: State, dirs: Iterable[TrustedPath]) -> State:
    return state._replace(read_only=(*state.read_only, *(dir._path for dir in dirs)))


def path_for_subprocess(state: State, path: str) -> SubprocessPath:
    with lookup(state, parse_path(path), path, follow_leaf=True) as found:
        found.dir.lstat(found.leaf if found.leaf is not None else ".")
        host = os.path.realpath(state.top, strict=True)
        for name in found.names:
            host = join(host, name)
        return SubprocessPath(construct, host)


def destroy(state: State) -> None:
    parent, name = state._replace(floor=state.floor[:-1]), state.floor[-1]
    try:
        with lookup(parent, [name], "", follow_leaf=False, changes=True) as found:
            if not stat.S_ISDIR(found.dir.lstat(name).st_mode):
                raise SecureFSError("not-a-directory", "")
            remove_entry(found.dir, name)
    except SecureFSError as error:
        absent(error)


def open_for_reading(state: State, path: str) -> OpenFile | None:
    try:
        with lookup(state, parse_path(path), path, follow_leaf=True) as found:
            if found.leaf is None:
                raise SecureFSError("not-a-file", path)
            # Windows cannot open a directory to find out that it is one.
            if found.dir.fd is None and stat.S_ISDIR(found.dir.lstat(found.leaf).st_mode):
                raise SecureFSError("not-a-file", path)

            fd = found.dir.open_file(found.leaf)
            try:
                st = os.fstat(fd)
                if not stat.S_ISREG(st.st_mode):
                    raise SecureFSError("not-a-file", path)
                return OpenFile(st.st_size, os.fdopen(fd, "rb"))
            except BaseException:
                os.close(fd)
                raise
    except SecureFSError as error:
        return absent(error)


def read_capped(fd: int, max_bytes: int | None, shown: str) -> bytes:
    """Reads to the end, not to the size stat reported: the file can grow in between."""
    data = bytearray()
    while chunk := os.read(fd, 64 * 1024):
        data += chunk
        if max_bytes is not None and len(data) > max_bytes:
            raise SecureFSError("too-large", shown)
    return bytes(data)


def read_checked(path: TrustedPath, forbidden: int, fix: str) -> bytes | None:
    shown = path._path
    try:
        with translating(shown):
            fd = os.open(shown, flags("file", follow_links=True))
            try:
                st = os.fstat(fd)
                if not stat.S_ISREG(st.st_mode):
                    raise SecureFSError("not-a-file", shown)
                # Windows has neither uids nor these mode bits.
                if sys.platform != "win32":  # spelled out for the type checker, which knows geteuid only here
                    uid = os.geteuid()
                    # A container that runs as the root user and reads a bind-mounted home is common.
                    owner_ok = uid == 0 or st.st_uid in (uid, 0)
                    if not owner_ok or st.st_mode & forbidden:
                        raise SecureFSError(
                            "insecure-permissions",
                            shown,
                            detail=f"It belongs to uid {st.st_uid} with mode 0{st.st_mode & 0o777:03o}. "
                            f"It must belong to uid {uid} or to the root user, with none of the bits 0{forbidden:03o}. "
                            f"Fix: {fix if owner_ok else f'chown {uid}'}",
                        )
                return read_capped(fd, MAX_CHECKED_BYTES, shown)
            finally:
                os.close(fd)
    except SecureFSError as error:
        return absent(error)


def kind_of(mode: int) -> Kind:
    if stat.S_ISREG(mode):
        return "file"
    if stat.S_ISDIR(mode):
        return "dir"
    if stat.S_ISLNK(mode):
        return "link"
    return "other"


def info_of(st: os.stat_result) -> tuple[int, int, int, bool]:
    return st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_mode & 0o100 != 0


def write_via_temp(
    dir: Dir, leaf: str, mode: int, max_bytes: int | None, shown: str
) -> Generator[None, bytes | None, None]:
    temp = temp_name()
    yield from write_exclusive(dir, temp, mode, max_bytes, shown)
    try:
        dir.rename(temp, dir, leaf)
    except BaseException:
        with suppress(OSError):
            dir.unlink(temp)
        raise


def write_exclusive(
    dir: Dir, name: str, mode: int, max_bytes: int | None, shown: str, common: Budget | None = None
) -> Generator[None, bytes | None, None]:
    """Creates the file, then is sent its chunks, then `None`. If it is closed before that, the file is removed.

    `common`: what is left of a limit on all the files of a tree together.
    """
    budget = common or Budget(limit=max_bytes, code="too-large")
    fd = dir.create_file(name)
    try:
        try:
            # On the descriptor, and before any data is in the file. Without it the file stays owner-only.
            if mode != FILE_MODE and not WINDOWS:
                with ignore_not_on_this_disk():
                    os.fchmod(fd, mode)
            while (chunk := (yield)) is not None:
                budget.spend(len(chunk), shown)
                write_all(fd, chunk)
            # Not for an entry of a tree that is being staged: nothing syncs the rename that puts the tree in place.
            if common is None:
                with ignore_not_on_this_disk():
                    os.fsync(fd)
        finally:
            # Inside the try: some network disks say only now that the data did not fit.
            os.close(fd)
    except BaseException:
        with suppress(OSError):
            dir.unlink(name)
        raise


def write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    while view:
        view = view[os.write(fd, view) :]


@contextmanager
def with_entry(state: State, path: str) -> Generator[tuple[Dir, str], None, None]:
    """For a call that removes or moves what is at the path. The root itself is refused."""
    with lookup(state, parse_path(path), path, follow_leaf=False, changes=True) as found:
        if found.leaf is None:
            raise SecureFSError("invalid-path", path)
        yield found.dir, found.leaf


def remove_entry(dir: Dir, name: str, depth: int = 1) -> None:
    if not stat.S_ISDIR(dir.lstat(name).st_mode):
        return dir.unlink(name)
    # Each level holds a directory open.
    if depth > MAX_LEVELS + 1:
        raise os_error(errnos.ENAMETOOLONG)
    child = dir.open(name)
    if isinstance(child, str):
        return dir.unlink(name)
    with closing(child):
        for entry in list(child.list()):
            # Or remove_tree would take an entry that someone else removed first for a missing tree, and leave the rest.
            with suppress(FileNotFoundError):
                remove_entry(child, entry, depth + 1)
    dir.rmdir(name)


def translate(error: OSError, shown: str) -> SecureFSError:
    """Python's file system errors have host paths in their text, so they are translated."""
    number = error.errno or 0
    code = ERRNO_CODES.get(number)
    if code is not None:
        return SecureFSError(code, shown)
    return SecureFSError("io", shown, errno=errnos.errorcode.get(number, "UNKNOWN"))


ERRNO_CODES: dict[int, SecureFSErrorCode] = {
    errnos.ENOENT: "not-found",
    errnos.EEXIST: "exists",
    errnos.EISDIR: "not-a-file",
    errnos.ENOTDIR: "not-a-directory",
    errnos.ENAMETOOLONG: "invalid-path",
}


@contextmanager
def translating(shown: str) -> Generator[None, None, None]:
    try:
        yield
    except OSError as error:
        raise translate(error, shown) from None


def absent(error: SecureFSError) -> None:
    """A file that is not there, also because its parent is a file, is an ordinary answer. Every other refusal raises.

    So does a root that is itself no directory, which is the path "". Or a caller would take the root for gone.
    """
    if error.code != "not-found" and (error.code != "not-a-directory" or error.path == ""):
        raise error


def os_error(number: int) -> OSError:
    """What the module finds out itself, in the shape of the OS's errors, for `translate`."""
    return OSError(number, os.strerror(number))


@contextmanager
def ignore_not_on_this_disk() -> Generator[None, None, None]:
    try:
        yield
    except OSError as error:
        if error.errno not in NOT_ON_THIS_DISK:
            raise


# From a step that some disks cannot do at all, such as network and FUSE mounts.
NOT_ON_THIS_DISK = (errnos.EINVAL, errnos.ENOTSUP, errnos.EOPNOTSUPP, errnos.ENOSYS)

FILE_MODE = 0o600
EXECUTABLE_MODE = 0o700  # write_tree entries only
DIR_MODE = 0o700
MAX_LINKS = 8  # links followed in one lookup
MAX_STEPS = 8192  # names looked at in one lookup. A link, and each ".." in its target, starts again from the top
MAX_PATH_BYTES = 4096  # the OS limit for a path. The anchored lookup never hands the OS the whole path
MAX_LEVELS = 128  # names in a path. walk and remove_tree go one level deeper, for write_tree's temporary directory
MAX_TRUSTED_LINKS = 40  # the kernel's limit, for a path the OS would resolve itself
MAX_CHECKED_BYTES = 1024 * 1024  # read_secret_file and read_config_file
TEMP_NAME = re.compile(r"\.secure-fs-tmp-[0-9a-f]{16}")
WINDOWS = sys.platform == "win32"
SEPARATORS = re.compile(r"[\\/]" if WINDOWS else "/")
# A trailing dot or space, a colon, a short name, a device with or without an extension.
WINDOWS_ALIAS = re.compile(r"[. ]$|:|~[0-9]|^(con|prn|aux|nul|(com|lpt)[1-9¹²³]|con(in|out)\$) *(\.|$)", re.I | re.A)
# C0, DEL, C1, the line separators, the characters that reorder text, and half a surrogate pair.
UNPRINTABLE = re.compile("[\x00-\x1f\x7f-\x9f\u061c\u200e\u200f\u2028-\u202e\u2066-\u2069\ud800-\udfff]")
