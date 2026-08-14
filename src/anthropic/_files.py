from __future__ import annotations

import io
import os
import pathlib
from typing import Sequence, cast, overload
from typing_extensions import TypeVar, TypeGuard

from ._types import (
    FileTypes,
    FileContent,
    RequestFiles,
    HttpxFileTypes,
    Base64FileInput,
    HttpxFileContent,
    HttpxRequestFiles,
)
from ._utils import is_list, is_tuple, is_mapping, is_tuple_t, is_mapping_t, is_sequence_t
from ._secure_fs import TrustedPath, open_upload_file, async_open_upload_file

_T = TypeVar("_T")


def is_base64_file_input(obj: object) -> TypeGuard[Base64FileInput]:
    return isinstance(obj, io.IOBase) or isinstance(obj, os.PathLike)


def is_file_content(obj: object) -> TypeGuard[FileContent]:
    return isinstance(obj, bytes) or isinstance(obj, io.IOBase) or isinstance(obj, os.PathLike)


def assert_is_file_content(obj: object, *, key: str | None = None) -> None:
    if not is_file_content(obj) and not is_tuple_t(obj):
        prefix = f"Expected entry at `{key}`" if key is not None else f"Expected file input `{obj!r}`"
        raise RuntimeError(
            f"{prefix} to be bytes, an io.IOBase instance, PathLike or a tuple but received {type(obj)} instead. See https://platform.claude.com/docs/en/api/sdks/python"
        ) from None


@overload
def to_httpx_files(files: None) -> None: ...


@overload
def to_httpx_files(files: RequestFiles) -> HttpxRequestFiles: ...


def to_httpx_files(files: RequestFiles | None) -> HttpxRequestFiles | None:
    if files is None:
        return None

    if is_mapping_t(files):
        files = {key: _transform_file(file) for key, file in files.items()}
    elif is_sequence_t(files):
        files = [(key, _transform_file(file)) for key, file in files]
    else:
        raise TypeError(f"Unexpected file type input {type(files)}, expected mapping or sequence")

    return files


def _transform_file(file: FileTypes) -> HttpxFileTypes:
    if is_file_content(file):
        if isinstance(file, os.PathLike):
            return (file_name(file), read_file_content(file))

        if file_name(file) is None:
            return unnamed_file(file)

        return file

    if is_tuple_t(file):
        return copy_file_headers((file[0] or file_name(file[1]), read_file_content(file[1]), *file[2:]))

    raise TypeError(f"Expected file types input to be a FileContent type or to be a tuple")


def file_name(file: FileContent) -> str | None:
    name = os.fspath(file) if isinstance(file, os.PathLike) else getattr(file, "name", None)
    if isinstance(name, (str, bytes)):
        return pathlib.PurePath(os.fsdecode(name)).name
    return None


def copy_file_headers(file: HttpxFileTypes) -> HttpxFileTypes:
    # httpx writes the file's Content-Type into the headers it is given.
    if isinstance(file, tuple) and len(file) == 4:
        name, content, content_type, headers = file
        return (name, content, content_type, dict(headers))
    return file


def unnamed_file(file: HttpxFileContent) -> HttpxFileTypes:
    # Passed bare, httpx would name the file "upload"; the content type is the one that name implied.
    return (None, file, "application/octet-stream")


def read_file_content(file: FileContent) -> HttpxFileContent:
    if isinstance(file, os.PathLike):
        with open_upload_file(TrustedPath.trust(file)) as upload:
            return upload.read()
    return file


@overload
async def async_to_httpx_files(files: None) -> None: ...


@overload
async def async_to_httpx_files(files: RequestFiles) -> HttpxRequestFiles: ...


async def async_to_httpx_files(files: RequestFiles | None) -> HttpxRequestFiles | None:
    if files is None:
        return None

    if is_mapping_t(files):
        files = {key: await _async_transform_file(file) for key, file in files.items()}
    elif is_sequence_t(files):
        files = [(key, await _async_transform_file(file)) for key, file in files]
    else:
        raise TypeError(f"Unexpected file type input {type(files)}, expected mapping or sequence")

    return files


async def _async_transform_file(file: FileTypes) -> HttpxFileTypes:
    if is_file_content(file):
        if isinstance(file, os.PathLike):
            return (file_name(file), await async_read_file_content(file))

        if file_name(file) is None:
            return unnamed_file(file)

        return file

    if is_tuple_t(file):
        return copy_file_headers((file[0] or file_name(file[1]), await async_read_file_content(file[1]), *file[2:]))

    raise TypeError(f"Expected file types input to be a FileContent type or to be a tuple")


async def async_read_file_content(file: FileContent) -> HttpxFileContent:
    if isinstance(file, os.PathLike):
        async with await async_open_upload_file(TrustedPath.trust(file)) as upload:
            return await upload.read()

    return file


def deepcopy_with_paths(item: _T, paths: Sequence[Sequence[str]]) -> _T:
    """Copy only the containers along the given paths.

    Used to guard against mutation by extract_files without copying the entire structure.
    Only dicts and lists that lie on a path are copied; everything else
    is returned by reference.

    For example, given paths=[["foo", "files", "file"]] and the structure:
        {
            "foo": {
                "bar": {"baz": {}},
                "files": {"file": <content>}
            }
        }
    The root dict, "foo", and "files" are copied (they lie on the path).
    "bar" and "baz" are returned by reference (off the path).
    """
    return _deepcopy_with_paths(item, paths, 0)


def _deepcopy_with_paths(item: _T, paths: Sequence[Sequence[str]], index: int) -> _T:
    if not paths:
        return item
    if is_mapping(item):
        key_to_paths: dict[str, list[Sequence[str]]] = {}
        for path in paths:
            if index < len(path):
                key_to_paths.setdefault(path[index], []).append(path)

        # if no path continues through this mapping, it won't be mutated and copying it is redundant
        if not key_to_paths:
            return item

        result = dict(item)
        for key, subpaths in key_to_paths.items():
            if key in result:
                result[key] = _deepcopy_with_paths(result[key], subpaths, index + 1)
        return cast(_T, result)
    if is_list(item) or is_tuple(item):
        array_paths = [path for path in paths if index < len(path) and path[index] == "<array>"]

        # if no path expects an array here, nothing will be mutated inside it - return by reference
        if not array_paths:
            return cast(_T, item)
        copied_entries = [_deepcopy_with_paths(entry, array_paths, index + 1) for entry in item]
        if is_tuple(item):
            return cast(_T, tuple(copied_entries))
        return cast(_T, copied_entries)
    return item
