"""Filesystem checks for browser toolsets.

`beta_check_upload_path` is default-deny: no roots means every path is refused. `BetaLocalFilePolicy`
is the file policy the SDK ships: upload roots, a download directory, and whether download paths
reach the model.
"""

from __future__ import annotations

import os
import re
from pathlib import PurePath
from collections.abc import Iterable, Sequence

from ._hooks import BetaURLContext
from ._errors import ToolsetConfigError, UploadNoRootsError, UploadRefusedError, UploadOutsideRootsError
from ...._secure_fs import Root, TrustedPath, SecureFSError, inside_any, resolve_trusted

__all__ = ["beta_check_upload_path", "BetaLocalFilePolicy"]


def beta_check_upload_path(
    path: str | os.PathLike[str],
    roots: Sequence[str | os.PathLike[str]],
    *,
    strict_roots: bool = True,
) -> str:
    """Return the resolved path of `path` if it exists under one of `roots`, else raise `UploadRefusedError`
    (a `ToolError`). A symlink below a root has to be relative and stay in that root.

    The refusal never lists the roots. Empty `roots` refuses everything. Pass `strict_roots=False` for a lenient
    containment check, where neither the path nor the root has to exist yet.
    """
    if isinstance(roots, (str, bytes, os.PathLike)):
        # A bare str satisfies `Sequence[str]`, so beta_check_upload_path(p, "/srv/uploads") type-checks
        # and then iterates characters: the first, "/", resolves to a parent of every absolute
        # path and approves everything. Fail closed and loudly on the shape instead.
        raise ToolsetConfigError("roots must be a sequence of paths, not a single path")
    if not roots:
        raise UploadNoRootsError()

    candidate = os.fspath(path)
    if not candidate or "\x00" in candidate:
        raise UploadRefusedError("file_upload path is empty or contains a NUL byte")

    usable_roots = [text for text in (os.fspath(r) for r in roots) if text.strip() and "\x00" not in text]
    if not usable_roots:
        # A list whose entries are all blank (an empty or stray-comma upload-roots setting) configures
        # no usable root, so report that rather than reporting the path as outside the roots.
        raise UploadNoRootsError()

    if any(part == ".." for part in re.split(r"[\\/]", candidate)):
        # An upload path is model output (the deployer supplies the roots, the model the path), so a
        # ".." component is never legitimate.
        raise UploadRefusedError("file_upload path must not contain a '..' component")

    directories = [TrustedPath.trust(root) for root in usable_roots]
    try:
        root, rel = Root.locate(directories, os.path.abspath(candidate), replaced_files="owner-only")
        if strict_roots:
            return root.path_for_subprocess(rel).value
        root.stat(rel)
        resolved = resolve_trusted(os.path.abspath(candidate))[0]
        # `stat` stops at a missing name, and a symlink's target can have a `..` after one. The names compare exactly,
        # because `locate` equates some that a Windows disk keeps apart.
        tops = [PurePath(resolve_trusted(directory.value)[0]).parts for directory in directories]
        if any(PurePath(resolved).parts[: len(top)] == top for top in tops):
            return resolved
    except SecureFSError as e:
        if e.code == "not-found":
            raise UploadRefusedError("file_upload path does not exist") from e
        raise UploadOutsideRootsError() from e
    raise UploadOutsideRootsError()


def download_dir_conflicts(download_dir: str, upload_roots: Sequence[str]) -> bool:
    """Whether `download_dir` is inside (or contains) an upload root, which opens the download-then-upload
    loop: a page-triggered download written into an upload root is readable back through
    `file_upload`. Symlinks are followed as far as the path exists, so a `download_dir` that is a
    symlink into an upload root, or the other way round, is caught as well as the literal nesting."""
    in_download_dir = inside_any([TrustedPath.trust(download_dir)])
    in_upload_root = inside_any(map(TrustedPath.trust, upload_roots))
    return any(map(in_upload_root, resolve_trusted(download_dir))) or any(
        in_download_dir(place) for root in upload_roots for place in resolve_trusted(root)
    )


class BetaLocalFilePolicy:
    """The file policy the SDK ships: `file_upload` may read paths that exist under `upload_roots` (a symlink has
    to be relative and stay in its root, and a `..` component is refused outright) and may name the document
    ids listed in `upload_document_ids` (none by default), and a `download_completed` path reaches
    the model only with `expose_download_paths=True` and only when it lies inside `download_dir`.

    Keep the roots to one dedicated directory holding only the task's files, and put
    `download_dir` outside every upload root and outside anything another tool can reach. The
    driver chooses where downloads are written. This object only controls what the model may see.
    """

    def __init__(
        self,
        *,
        upload_roots: Sequence[str | os.PathLike[str]] = (),
        upload_document_ids: Iterable[str] = (),
        download_dir: str | os.PathLike[str] | None = None,
        expose_download_paths: bool = False,
    ) -> None:
        if isinstance(upload_roots, (str, bytes, os.PathLike)):
            raise ToolsetConfigError("upload_roots must be a sequence of paths, not a single path")
        if isinstance(upload_document_ids, (str, bytes)):
            raise ToolsetConfigError("upload_document_ids must be a sequence of ids, not a single id")

        self._upload_document_ids = frozenset(upload_document_ids)  # read once: a generator is spent after one pass

        roots = [os.fspath(root) for root in upload_roots]
        if any(not root.strip() for root in roots):
            # Anchoring an empty entry would silently make it the working directory.
            raise ToolsetConfigError("upload_roots entries must not be empty")

        directory = None if download_dir is None else os.fspath(download_dir)
        if directory is not None and not directory.strip():
            raise ToolsetConfigError("download_dir must not be empty")

        # Anchored once, here: re-resolving a relative root against the working directory at check
        # time would move the containment boundary.
        self._upload_roots: list[str] = [os.path.abspath(root) for root in roots]
        self._download_dir: str | None = None if directory is None else os.path.abspath(directory)
        self._expose = expose_download_paths is True  # a truthy non-bool that got past the types exposes nothing

        try:
            conflicts = self._download_dir is not None and download_dir_conflicts(
                self._download_dir, self._upload_roots
            )
        except SecureFSError as e:
            raise ToolsetConfigError(f"download_dir or an upload root does not resolve on disk: {e}") from e
        if conflicts:
            raise ToolsetConfigError(
                f"download_dir {self._download_dir!r} must be outside every upload root, otherwise a page-triggered "
                "download landing in an upload root can be read back through file_upload"
            )

    @property
    def upload_roots(self) -> Sequence[str]:
        return tuple(self._upload_roots)

    @property
    def upload_document_ids(self) -> frozenset[str]:
        return self._upload_document_ids

    @property
    def download_dir(self) -> str | None:
        return self._download_dir

    @property
    def expose_download_paths(self) -> bool:
        return self._expose

    def resolve_upload_paths(self, context: BetaURLContext, paths: Sequence[str]) -> list[str]:  # noqa: ARG002
        return [beta_check_upload_path(path, self._upload_roots) for path in paths]

    def resolve_upload_documents(self, context: BetaURLContext, document_ids: Sequence[str]) -> list[str]:  # noqa: ARG002
        for doc in document_ids:
            if doc not in self._upload_document_ids:
                # Named by neither id nor count: the refusal must not tell a steering page which ids exist.
                raise UploadRefusedError("document not in the upload allowlist")
        return list(document_ids)

    def is_path_visible(self, path: str) -> bool:
        if not self._expose or self._download_dir is None or not os.path.isabs(path):
            return False
        try:
            beta_check_upload_path(path, [self._download_dir], strict_roots=False)
        except UploadRefusedError:
            # Outside the quarantine directory, or through a symlink that leads out of it: the event still reaches the
            # model, without the path.
            return False
        return True
