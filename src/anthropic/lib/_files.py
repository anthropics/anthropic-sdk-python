from __future__ import annotations

import os
from pathlib import Path

import anyio

from .._types import FileTypes


def files_from_dir(directory: str | os.PathLike[str]) -> list[FileTypes]:
    path = Path(directory)

    files: list[FileTypes] = []
    _collect_files(path, path.parent, files, frozenset())
    return files


def _collect_files(
    directory: Path, relative_to: Path, files: list[FileTypes], ancestors: frozenset[Path]
) -> None:
    # A symlinked directory can point at one of its own parents, which would
    # recurse until the OS refuses to resolve the path any further.
    ancestors = ancestors | {directory.resolve()}

    for path in directory.iterdir():
        if path.is_dir():
            if path.resolve() in ancestors:
                continue
            _collect_files(path, relative_to, files, ancestors)
            continue

        files.append((path.relative_to(relative_to).as_posix(), path.read_bytes()))


async def async_files_from_dir(directory: str | os.PathLike[str]) -> list[FileTypes]:
    path = anyio.Path(directory)

    files: list[FileTypes] = []
    await _async_collect_files(path, path.parent, files, frozenset())
    return files


async def _async_collect_files(
    directory: anyio.Path, relative_to: anyio.Path, files: list[FileTypes], ancestors: frozenset[Path]
) -> None:
    # A symlinked directory can point at one of its own parents, which would
    # recurse until the OS refuses to resolve the path any further.
    ancestors = ancestors | {Path(os.path.realpath(directory))}

    async for path in directory.iterdir():
        if await path.is_dir():
            if Path(os.path.realpath(path)) in ancestors:
                continue
            await _async_collect_files(path, relative_to, files, ancestors)
            continue

        files.append((path.relative_to(relative_to).as_posix(), await path.read_bytes()))
