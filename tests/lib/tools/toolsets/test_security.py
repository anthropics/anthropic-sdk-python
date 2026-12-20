from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

from anthropic.tools import (
    ToolError,
    ToolsetConfigError,
)
from anthropic.tools.browser import (
    BetaURLContext,
    BetaLocalFilePolicy,
    beta_check_upload_path,
)

# The refusal texts the model reads for an upload path; pinned because they must never name a root.
UPLOAD_OUTSIDE_ROOTS = "file_upload path is outside the configured upload roots"
UPLOAD_NO_ROOTS = "file_upload has no configured upload roots"
UPLOAD_EMPTY_PATH = "file_upload path is empty or contains a NUL byte"
UPLOAD_MISSING = "file_upload path does not exist"
UPLOAD_DOTDOT = "file_upload path must not contain a '..' component"


def test_upload_path_table(tmp_path: Path) -> None:
    root = tmp_path / "srv" / "upload"
    root.mkdir(parents=True)
    (root / "ok.txt").write_text("x")
    (tmp_path / "srv" / "uploads-old").mkdir()
    (tmp_path / "srv" / "uploads-old" / "x").write_text("x")
    (tmp_path / "secret").write_text("s")
    os.symlink(tmp_path / "secret", root / "link-out")
    os.symlink(root / "link-out", root / "chain")
    os.symlink("missing/../../secret", root / "dangling")
    roots = [str(root)]

    assert beta_check_upload_path(str(root / "ok.txt"), roots) == str((root / "ok.txt").resolve())
    assert beta_check_upload_path(str(root), roots) == str(root.resolve())
    assert beta_check_upload_path(str(root / "."), roots) == str(root.resolve())
    assert beta_check_upload_path(str(root / "ok.txt"), [str(tmp_path / "nope"), str(root)]) == str(
        (root / "ok.txt").resolve()
    )

    for bad in [
        str(tmp_path / "srv" / "uploads-old" / "x"),
        str(root / "link-out"),
        str(root / "chain"),
        "relative/path.txt",
    ]:
        with pytest.raises(ToolError) as info:
            beta_check_upload_path(bad, roots)
        assert info.value.content == UPLOAD_OUTSIDE_ROOTS, bad
    for missing in [root / "new" / "file.bin", root / "dangling"]:
        with pytest.raises(ToolError) as info:
            beta_check_upload_path(missing, roots)
        assert info.value.content == UPLOAD_MISSING, missing
    for dots in [str(root / ".." / "uploads-old" / "x"), str(root / ".." / ".." / "secret")]:
        with pytest.raises(ToolError) as info:
            beta_check_upload_path(dots, roots)
        assert info.value.content == UPLOAD_DOTDOT, dots

    with pytest.raises(ToolError) as info:
        beta_check_upload_path(str(root / "ok.txt"), [])
    assert info.value.content == UPLOAD_NO_ROOTS
    for invalid in ["", "a\x00b"]:
        with pytest.raises(ToolError) as info:
            beta_check_upload_path(invalid, roots)
        assert info.value.content == UPLOAD_EMPTY_PATH


def test_upload_sibling_prefix_is_not_a_root_match(tmp_path: Path) -> None:
    (tmp_path / "upload").mkdir()
    (tmp_path / "upload-evil").mkdir()
    (tmp_path / "upload-evil" / "x").write_text("x")
    with pytest.raises(ToolError):
        beta_check_upload_path(str(tmp_path / "upload-evil" / "x"), [str(tmp_path / "upload")])


def test_upload_dotdot_component_is_refused(tmp_path: Path) -> None:
    """A `..` component is refused before resolution, so it cannot survive into the
    not-yet-existing tail and let a lexical containment check pass a path that denotes a file
    outside the root."""
    root = tmp_path / "srv" / "upload"
    root.mkdir(parents=True)
    (tmp_path / "secret").write_text("s")
    for bad in [
        str(root / "ghost" / ".." / ".." / ".." / "secret"),
        str(root / "ghost" / ".." / ".." / "secret"),
        str(root / "a" / "b" / ".." / ".." / ".." / "secret"),
        str(root / "ghost" / ".." / "file.bin"),
    ]:
        with pytest.raises(ToolError) as info:
            beta_check_upload_path(bad, [str(root)])
        assert info.value.content == UPLOAD_DOTDOT, bad


def test_a_single_path_string_is_a_config_error() -> None:
    """`Sequence[str]` is structurally satisfied by `str`, so this type-checks clean.

    Iterating one would walk characters: the `"/"` element is a parent of every
    absolute path and approves everything — a fail-open in the default-deny direction.
    """
    with pytest.raises(ToolsetConfigError):
        beta_check_upload_path("/etc/passwd", "/srv/uploads")


def test_a_symlink_in_a_root_has_to_be_relative_and_stay_in_the_root(tmp_path: Path) -> None:
    root = tmp_path / "upload"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    os.symlink(outside / "gone.txt", root / "dangling")
    os.symlink(root / "b", root / "a")
    os.symlink(root / "a", root / "b")
    os.symlink("c", root / "c")
    (root / "file.txt").write_text("x")
    os.symlink(root / "file.txt", root / "absolute")
    os.symlink("file.txt", root / "relative")
    policy = BetaLocalFilePolicy(download_dir=str(root), expose_download_paths=True)

    assert beta_check_upload_path(str(root / "relative"), [str(root)]) == str(root.resolve() / "file.txt")
    assert policy.is_path_visible(str(root / "relative"))
    os.symlink("../outside", root / "out")
    for refused in ["dangling", "a", "c", "absolute", "out"]:
        assert not policy.is_path_visible(str(root / refused))
        with pytest.raises(ToolError) as info:
            beta_check_upload_path(str(root / refused), [str(root)])
        assert info.value.content == UPLOAD_OUTSIDE_ROOTS


def test_without_strict_roots_neither_the_path_nor_the_root_has_to_exist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "upload"
    missing = root / "new" / "file.bin"
    assert beta_check_upload_path(missing, [root], strict_roots=False) == str(missing.resolve())

    root.mkdir()
    os.symlink("new.txt", root / "relative")
    os.symlink(root / "new.txt", root / "absolute")
    os.symlink("missing/../../secret", root / "out")
    os.symlink("missing/../../UPLOAD/secret", root / "look-alike")
    os.symlink("upload", tmp_path / "link-in")
    assert beta_check_upload_path(root / "relative", [root], strict_roots=False) == str(root.resolve() / "new.txt")
    for refused in [root / "absolute", root / "out", root / "look-alike", tmp_path / "link-in" / "new.txt"]:
        with pytest.raises(ToolError) as info:
            beta_check_upload_path(refused, [root], strict_roots=False)
        assert info.value.content == UPLOAD_OUTSIDE_ROOTS, refused
    with pytest.raises(ToolError) as info:
        beta_check_upload_path(root / ".." / "upload" / "new.txt", [root], strict_roots=False)
    assert info.value.content == UPLOAD_DOTDOT

    monkeypatch.setattr(os.path, "normcase", str.lower)  # as on Windows
    with pytest.raises(ToolError) as info:
        beta_check_upload_path(tmp_path / "UPLOAD" / "new.txt", [root], strict_roots=False)
    assert info.value.content == UPLOAD_OUTSIDE_ROOTS


def test_upload_root_that_does_not_exist_grants_nothing(tmp_path: Path) -> None:
    # A root that does not resolve on disk must grant no containment (default-deny); otherwise a
    # symlink planted in the root's parent chain escapes the gate.
    missing = tmp_path / "nope"
    with pytest.raises(ToolError):
        beta_check_upload_path(str(missing / "file.bin"), [str(missing)])

    # Same when the missing root sits behind a symlink whose target exists but the leaf does not.
    link = tmp_path / "link"
    link.symlink_to(tmp_path)  # link -> an existing dir, but 'uploads' under it does not exist
    with pytest.raises(ToolError):
        beta_check_upload_path(str(link / "uploads" / "file.bin"), [str(link / "uploads")])


def test_all_blank_upload_roots_report_no_configured_roots() -> None:
    # A non-empty list whose entries are all blank configures no usable root, so report that rather
    # than blaming the path.
    for roots in ([""], ["  "], ["", "  "]):
        with pytest.raises(ToolError, match="no configured upload roots"):
            beta_check_upload_path("/x/f", roots)


def test_local_file_policy_resolves_uploads_under_its_roots(tmp_path: Path) -> None:
    root = tmp_path / "uploads"
    root.mkdir()
    (root / "form.pdf").write_text("x")

    ctx = BetaURLContext(member="file_upload")
    policy = BetaLocalFilePolicy(upload_roots=[str(root)])

    assert policy.resolve_upload_paths(ctx, [str(root / "form.pdf")]) == [str(root / "form.pdf")]

    with pytest.raises(ToolError, match="outside the configured upload roots"):
        policy.resolve_upload_paths(ctx, [str(tmp_path / "secret")])
    with pytest.raises(ToolError, match="must not contain a '..' component"):
        policy.resolve_upload_paths(ctx, [str(root / ".." / "secret")])

    # No roots configured: every path-bearing upload is refused.
    with pytest.raises(ToolError, match="no configured upload roots"):
        BetaLocalFilePolicy().resolve_upload_paths(ctx, [str(root / "form.pdf")])


def test_local_file_policy_vets_document_ids_against_its_allowlist() -> None:
    # Document ids (Files API files) are denied unless listed, like paths outside the upload roots; the refusal
    # names no id, and a listed id passes through unchanged.
    ctx = BetaURLContext(member="file_upload")

    with pytest.raises(ToolError, match="not in the upload allowlist"):
        BetaLocalFilePolicy().resolve_upload_documents(ctx, ["file_abc"])

    policy = BetaLocalFilePolicy(upload_document_ids=["file_abc", "file_def"])
    assert policy.resolve_upload_documents(ctx, ["file_def"]) == ["file_def"]

    with pytest.raises(ToolError) as caught:
        policy.resolve_upload_documents(ctx, ["file_def", "file_xyz"])
    assert "file_xyz" not in str(caught.value)
    assert policy.upload_document_ids == frozenset({"file_abc", "file_def"})

    lazy = BetaLocalFilePolicy(upload_document_ids=(d for d in ["file_abc"]))  # any iterable, read once
    assert lazy.resolve_upload_documents(ctx, ["file_abc"]) == ["file_abc"]

    with pytest.raises(ToolsetConfigError):
        BetaLocalFilePolicy(upload_document_ids="file_abc")


def test_local_file_policy_download_visibility(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    downloads = tmp_path / "downloads"
    downloads.mkdir()

    assert BetaLocalFilePolicy(download_dir=str(downloads)).is_path_visible(str(downloads / "a.bin")) is False

    exposing = BetaLocalFilePolicy(download_dir=str(downloads), expose_download_paths=True)
    assert exposing.is_path_visible(str(downloads / "a.bin")) is True
    assert exposing.is_path_visible(str(downloads / "sub" / "not-yet.bin")) is True

    # A server-suggested name that climbs out, or a path elsewhere, stays hidden.
    assert exposing.is_path_visible(str(downloads / ".." / "a.bin")) is False
    assert exposing.is_path_visible("/etc/passwd") is False

    monkeypatch.chdir(downloads)
    assert exposing.is_path_visible("a.bin") is False


def test_local_file_policy_construction_rules(tmp_path: Path) -> None:
    # with no download_dir there is nothing to expose
    assert BetaLocalFilePolicy(expose_download_paths=True).is_path_visible(str(tmp_path / "f.bin")) is False

    # a string from an environment variable ("false") is truthy: anything but True exposes nothing
    lenient = BetaLocalFilePolicy(download_dir=str(tmp_path), expose_download_paths="true")  # pyright: ignore[reportArgumentType]
    assert lenient.is_path_visible(str(tmp_path / "f.bin")) is False

    with pytest.raises(ToolsetConfigError, match="not a single path"):
        BetaLocalFilePolicy(upload_roots="/srv/uploads")
    with pytest.raises(ToolsetConfigError, match="must not be empty"):
        BetaLocalFilePolicy(upload_roots=[""])
    with pytest.raises(ToolsetConfigError, match="must not be empty"):
        BetaLocalFilePolicy(download_dir=" ")

    # The download-then-upload loop: a download directory inside (or containing) an upload root.
    with pytest.raises(
        ToolsetConfigError, match=f"download_dir {re.escape(repr(str(tmp_path / 'dl')))} must be outside"
    ):
        BetaLocalFilePolicy(upload_roots=[str(tmp_path)], download_dir=str(tmp_path / "dl"))
    with pytest.raises(ToolsetConfigError, match="outside every upload root"):
        BetaLocalFilePolicy(upload_roots=[str(tmp_path / "up")], download_dir=str(tmp_path))
    # On a disk that ignores letter case (macOS by default) a case variant names the same directory, so it is refused
    # everywhere.
    with pytest.raises(ToolsetConfigError, match="outside every upload root"):
        BetaLocalFilePolicy(upload_roots=[str(tmp_path / "Uploads")], download_dir=str(tmp_path / "uploads" / "dl"))
    # The same disk ignores the Unicode form of a name too, so a decomposed spelling of a composed root is refused.
    with pytest.raises(ToolsetConfigError, match="outside every upload root"):
        BetaLocalFilePolicy(
            upload_roots=[str(tmp_path / "t\u00e9l\u00e9")], download_dir=str(tmp_path / "te\u0301le\u0301")
        )
    # An older macOS disk also ignores some invisible characters.
    with pytest.raises(ToolsetConfigError, match="outside every upload root"):
        BetaLocalFilePolicy(upload_roots=[str(tmp_path / "up")], download_dir=str(tmp_path / "up\u200c" / "dl"))
    for name in (".\u200c.", ".\u200c", "\u200c"):
        for root in (str(tmp_path), os.path.abspath(os.sep)):
            with pytest.raises(ToolsetConfigError, match="outside every upload root"):
                BetaLocalFilePolicy(upload_roots=[root], download_dir=os.path.join(root, name, "dl"))

    # A download_dir that is a symlink into an upload root is the same loop by another spelling.
    uploads = tmp_path / "uploads"
    (uploads / "dl").mkdir(parents=True)
    link = tmp_path / "downloads"
    link.symlink_to(uploads / "dl")
    with pytest.raises(ToolsetConfigError, match="outside every upload root"):
        BetaLocalFilePolicy(upload_roots=[str(uploads)], download_dir=str(link))

    # ... and so is an upload root that is a symlink into the download directory.
    real_downloads = tmp_path / "real_downloads"
    real_downloads.mkdir()
    root_link = tmp_path / "root_link"
    root_link.symlink_to(real_downloads)
    with pytest.raises(ToolsetConfigError, match="outside every upload root"):
        BetaLocalFilePolicy(upload_roots=[str(root_link)], download_dir=str(real_downloads / "sub"))

    loop = tmp_path / "loop"
    loop.symlink_to(loop)
    with pytest.raises(ToolsetConfigError, match="does not resolve"):
        BetaLocalFilePolicy(upload_roots=[str(uploads)], download_dir=str(loop))

    policy = BetaLocalFilePolicy(upload_roots=[str(tmp_path / "up")], download_dir=str(tmp_path / "dl"))
    assert policy.upload_roots == (str(tmp_path / "up"),) and policy.download_dir == str(tmp_path / "dl")
