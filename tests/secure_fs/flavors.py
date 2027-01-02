"""Puts `Root` and `AsyncRoot` behind one blocking interface, so that each check is written once and run on both."""

from __future__ import annotations

from typing import Any, TypeVar
from functools import partial
from collections.abc import Callable, Iterable, AsyncIterator

from anyio.from_thread import BlockingPortal

from anthropic import _secure_fs as S

_T = TypeVar("_T")


async def as_async(items: Iterable[_T]) -> AsyncIterator[_T]:
    for item in items:
        yield item


class Handle:
    """A root of either flavor."""

    def __init__(self, root: S.Root | S.AsyncRoot, portal: BlockingPortal | None) -> None:
        self.root = root
        self.portal = portal

    @property
    def owned(self) -> bool:
        return isinstance(self.root, (S.OwnedRoot, S.AsyncOwnedRoot))

    def _call(self, method: str, *args: Any, **kwargs: Any) -> Any:
        bound = partial(getattr(self.root, method), *args, **kwargs)
        got = bound() if self.portal is None else self.portal.call(bound)
        return Handle(got, self.portal) if isinstance(got, (S.Root, S.AsyncRoot)) else got

    def __getattr__(self, method: str) -> Callable[..., Any]:
        """Every method that takes and returns the same in both flavors."""
        return partial(self._call, method)

    def read_stream(
        self, path: str, *, read: bool = True, raising: Exception | None = None
    ) -> tuple[int, bytes] | None:
        """The size the module reported and the bytes read from the open file, or `None` if there is no file."""
        if isinstance(self.root, S.Root):
            with self.root.read_stream(path) as opened:
                if raising is not None:
                    raise raising
                return opened and (opened.size, opened.content.read() if read else b"")

        root = self.root

        async def run() -> tuple[int, bytes] | None:
            async with root.read_stream(path) as opened:
                if raising is not None:
                    raise raising
                return opened and (opened.size, await opened.content.read() if read else b"")

        assert self.portal is not None
        return self.portal.call(run)

    def walk(self, path: str, visit: Callable[[S.Entry], S.Verdict], **options: Any) -> None:
        if isinstance(self.root, S.Root):
            return self.root.walk(path, visit, **options)

        async def async_visit(entry: S.Entry) -> S.Verdict:
            return visit(entry)

        self._call("walk", path, async_visit, **options)

    def collect(self, path: str, **options: Any) -> list[S.Entry]:
        got: list[S.Entry] = []
        self.walk(path, got.append, **{"if_unlistable": "skip", "max_entries": None, "max_depth": None, **options})
        return got

    def write(self, path: str, data: str | bytes | S.StreamedData, *, if_exists: S.IfExists) -> None:
        if isinstance(data, S.StreamedData) and isinstance(self.root, S.AsyncRoot):
            streamed = S.AsyncStreamedData(as_async(data.stream), data.max_bytes)
            return self._call("write", path, streamed, if_exists=if_exists)
        self._call("write", path, data, if_exists=if_exists)

    def write_tree(self, name: str, entries: Iterable[S.TreeEntry], **limits: int | None) -> Handle:
        return self._call("write_tree", name, entries if isinstance(self.root, S.Root) else as_async(entries), **limits)


class Flavor:
    """Which classes are under test, and which lookup they use."""

    def __init__(self, lookup: str, portal: BlockingPortal | None) -> None:
        self.lookup = lookup
        self.portal = portal

    def at(self, dir: S.TrustedPath, *, replaced_files: S.ReplacedFiles) -> Handle:
        root = S.Root if self.portal is None else S.AsyncRoot
        return Handle(root.at(dir, replaced_files=replaced_files), self.portal)

    def ensure(self, dir: S.TrustedPath, *, replaced_files: S.ReplacedFiles) -> Handle:
        if self.portal is None:
            return Handle(S.Root.ensure(dir, replaced_files=replaced_files), None)
        return Handle(self.portal.call(partial(S.AsyncRoot.ensure, dir, replaced_files=replaced_files)), self.portal)

    def locate(self, dirs: list[S.TrustedPath], path: str, *, replaced_files: S.ReplacedFiles) -> tuple[Handle, str]:
        if self.portal is None:
            root, rest = S.Root.locate(dirs, path, replaced_files=replaced_files)
            return Handle(root, None), rest
        found, rest = self.portal.call(partial(S.AsyncRoot.locate, dirs, path, replaced_files=replaced_files))
        return Handle(found, self.portal), rest

    def upload(self, path: S.TrustedPath) -> bytes:
        if self.portal is None:
            with S.open_upload_file(path) as file:
                return file.read()

        async def run() -> bytes:
            async with await S.async_open_upload_file(path) as file:
                return await file.read()

        return self.portal.call(run)

    def download(self, path: S.TrustedPath, data: Iterable[bytes], *, if_exists: S.IfExists) -> None:
        if self.portal is None:
            return S.write_download_file(path, data, if_exists=if_exists)
        self.portal.call(partial(S.async_write_download_file, path, as_async(data), if_exists=if_exists))
