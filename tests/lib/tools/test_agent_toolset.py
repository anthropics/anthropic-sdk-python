from __future__ import annotations

import os
import re
import sys
import time
import base64
import shutil
import signal
import threading
import subprocess
from types import SimpleNamespace
from typing import Any, cast
from pathlib import Path
from functools import partial
from collections.abc import Iterator, AsyncIterator
from typing_extensions import Required, get_args, get_origin, get_type_hints

import anyio
import pytest
import anyio.to_thread

from anthropic import NotGiven, not_given
from anthropic._compat import PYDANTIC_V1
from anthropic.lib.tools import ToolError
from anthropic.lib.tools.agent_toolset import (
    _MEDIA_SIGNATURES,
    DEFAULT_MAX_IMAGE_BASE64_BYTES,
    BashSession,
    AgentToolContext,
    _save_output,
    resolve_path,
    beta_bash_tool,
    beta_edit_tool,
    beta_glob_tool,
    beta_grep_tool,
    beta_read_tool,
    beta_write_tool,
    _reject_read_only,
    beta_agent_toolset_20260401,
)
from anthropic.lib.tools._beta_functions import aclose_runnable_tool
from anthropic.types.beta.beta_base64_pdf_source_param import BetaBase64PDFSourceParam
from anthropic.types.beta.beta_base64_image_source_param import BetaBase64ImageSourceParam

needs_pydantic_v2 = pytest.mark.skipif(PYDANTIC_V1, reason="tool functions are only supported with pydantic v2")


@pytest.mark.parametrize(
    ("description", "p", "expect_error"),
    [
        ("relative path inside workdir resolves", "a/b.txt", False),
        ("dot-dot that stays inside workdir resolves", "a/../b.txt", False),
        ("dot-dot that escapes workdir is rejected", "../etc/passwd", True),
        ("absolute path outside workdir is rejected", "/etc/passwd", True),
    ],
)
def test_resolve_path(tmp_path: Path, description: str, p: str, expect_error: bool) -> None:
    env = AgentToolContext(workdir=str(tmp_path))
    if expect_error:
        with pytest.raises(ValueError):
            resolve_path(env, p)
    else:
        assert resolve_path(env, p), description


@pytest.mark.parametrize("value", [True, False])
def test_unrestricted_paths_is_rejected_with_guidance(tmp_path: Path, value: bool) -> None:
    with pytest.raises(TypeError, match="unrestricted_paths is no longer supported.*allowed_roots"):
        AgentToolContext(workdir=str(tmp_path), unrestricted_paths=value)


def test_resolve_path_absolute_inside_workdir(tmp_path: Path) -> None:
    """An absolute path that canonicalises inside the workdir is permitted in
    confined mode — the containment check is what guards the jail, not the
    absolute/relative spelling. Regression for anthropics/anthropic-sdk-go#368.
    """
    env = AgentToolContext(workdir=str(tmp_path))
    (tmp_path / "a.txt").write_text("x")
    assert resolve_path(env, str(tmp_path / "a.txt")) == tmp_path / "a.txt"
    assert resolve_path(env, str(tmp_path)) == tmp_path
    sub = tmp_path / "sub"
    sub.mkdir()
    assert resolve_path(env, str(sub / "b.txt")) == sub / "b.txt"
    # Still rejected: absolute outside, and absolute-that-symlinks-outside.
    with pytest.raises(ValueError, match="outside the session's working directory"):
        resolve_path(env, "/etc/passwd")
    if sys.platform != "win32":
        (tmp_path / "out").symlink_to("/etc/passwd")
        with pytest.raises(ValueError, match="outside the session's working directory"):
            resolve_path(env, str(tmp_path / "out"))


needs_symlinks = pytest.mark.skipif(sys.platform == "win32", reason="symlink fixtures need a POSIX filesystem")


def _symlink_fixture(tmp_path: Path) -> Path:
    """Workdir with two symlink cycles, a link that escapes, and a link whose
    target spells its way through a cycle to the escaping link."""
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("SECRET")
    work = tmp_path / "work"
    work.mkdir()
    (work / "loop_a").symlink_to("loop_b")
    (work / "loop_b").symlink_to("loop_a")
    (work / "self").symlink_to("self")
    (work / "evil_link").symlink_to(outside / "secret.txt")
    (work / "L").symlink_to("loop_a/../evil_link")
    return work


_LOOP_INPUTS = ["loop_a", "loop_a/child.txt", "self", "self/x"]


@needs_symlinks
@pytest.mark.parametrize("p", _LOOP_INPUTS)
def test_resolve_path_rejects_symlink_loop(tmp_path: Path, p: str) -> None:
    work = _symlink_fixture(tmp_path)
    env = AgentToolContext(workdir=str(work))
    started = time.monotonic()
    with pytest.raises(ValueError, match=rf'^path "{re.escape(p)}": too many levels of symbolic links$') as exc_info:
        resolve_path(env, p)
    assert time.monotonic() - started < 2
    assert str(tmp_path) not in str(exc_info.value)


@needs_symlinks
def test_resolve_path_dotdot_is_lexical_before_symlinks(tmp_path: Path) -> None:
    """`a/../b` never touches `a`, so a cycle at `a` cannot carry `b`
    past the containment check on any interpreter."""
    work = _symlink_fixture(tmp_path)
    env = AgentToolContext(workdir=str(work))
    for p in ("loop_a/../evil_link", "self/../evil_link"):
        with pytest.raises(ValueError, match="outside the session's working directory"):
            resolve_path(env, p)
    with pytest.raises(ValueError, match="too many levels of symbolic links|outside the session's working directory"):
        resolve_path(env, "L")
    (work / "ok.txt").write_text("ok")
    assert resolve_path(env, "loop_a/../ok.txt") == work / "ok.txt"


@needs_symlinks
def test_resolve_path_rejects_symlink_escape_live_and_dangling(tmp_path: Path) -> None:
    work = _symlink_fixture(tmp_path)
    (work / "dangle_out").symlink_to(tmp_path / "outside" / "nope")
    env = AgentToolContext(workdir=str(work))
    for p in ("evil_link", "dangle_out"):
        with pytest.raises(ValueError, match="outside the session's working directory"):
            resolve_path(env, p)


def test_resolve_path_allowed_roots(tmp_path: Path) -> None:
    """A path inside an allowed root resolves; one outside the workdir and
    every allowed root is refused, and the refusal names no internal options."""
    work = tmp_path / "work"
    work.mkdir()
    mount = tmp_path / "mount"
    mount.mkdir()
    env = AgentToolContext(workdir=str(work), allowed_roots=[mount])
    assert resolve_path(env, str(mount / "note.md")) == mount / "note.md"
    assert resolve_path(env, "inside.txt") == work / "inside.txt"
    with pytest.raises(ValueError, match="outside the session's working directory and its other permitted directories"):
        resolve_path(env, str(tmp_path / "elsewhere" / "x"))
    with pytest.raises(ValueError, match="outside the session's working directory and its other permitted directories"):
        resolve_path(env, "../elsewhere/x")


def test_resolve_path_symlink_out_of_allowed_root_is_rejected(tmp_path: Path) -> None:
    """Symlinks are canonicalised before the containment check, so a link
    inside an allowed root cannot reach outside it."""
    if sys.platform == "win32":
        pytest.skip("symlinks need privileges on windows")
    work = tmp_path / "work"
    work.mkdir()
    mount = tmp_path / "mount"
    mount.mkdir()
    (mount / "leak").symlink_to("/etc/passwd")
    env = AgentToolContext(workdir=str(work), allowed_roots=[mount])
    with pytest.raises(ValueError, match="outside the session's working directory and its other permitted directories"):
        resolve_path(env, str(mount / "leak"))


def test_resolve_path_segment_aware_sibling(tmp_path: Path) -> None:
    """A sibling directory sharing a prefix (workdir vs workdir2) must not satisfy the jail."""
    root = tmp_path / "work"
    root.mkdir()
    env = AgentToolContext(workdir=str(root))
    with pytest.raises(ValueError):
        resolve_path(env, "../work2/file")


@needs_pydantic_v2
def test_agent_toolset_names_and_type(tmp_path: Path) -> None:
    env = AgentToolContext(workdir=str(tmp_path))
    names = [t.name for t in beta_agent_toolset_20260401(env)]
    assert names == ["bash", "read", "write", "edit", "glob", "grep"]


@needs_pydantic_v2
async def test_agent_toolset_filter_and_extend(tmp_path: Path) -> None:
    """The list returned by beta_agent_toolset_20260401 is a plain list that callers can filter or extend."""
    env = AgentToolContext(workdir=str(tmp_path))
    subset = [t for t in beta_agent_toolset_20260401(env) if t.name not in ("bash", "grep")]
    assert [t.name for t in subset] == ["read", "write", "edit", "glob"]
    extended = [*subset, beta_read_tool(env)]
    assert extended[-1].name == "read"


@needs_pydantic_v2
async def test_read_write_edit_roundtrip(tmp_path: Path) -> None:
    env = AgentToolContext(workdir=str(tmp_path))

    msg = await beta_write_tool(env).call({"file_path": "f.txt", "content": "hello world"})
    assert isinstance(msg, str)
    assert "wrote" in msg

    text = await beta_read_tool(env).call({"file_path": "f.txt"})
    assert text == "hello world"

    await beta_edit_tool(env).call({"file_path": "f.txt", "old_string": "world", "new_string": "there"})
    assert (tmp_path / "f.txt").read_text() == "hello there"


@needs_pydantic_v2
async def test_read_view_range(tmp_path: Path) -> None:
    (tmp_path / "f.txt").write_bytes(b"a\nb\nc\nd\n")
    env = AgentToolContext(workdir=str(tmp_path))
    out = await beta_read_tool(env).call({"file_path": "f.txt", "view_range": [2, 3]})
    assert out == "b\nc"


@needs_pydantic_v2
@pytest.mark.parametrize(
    ("view_range", "want"),
    [
        ([2, 2], "line2"),
        ([2, 0], "line2\nline3"),
        ([10, 12], ""),
        ([3, 1], ""),
        ([], "line1\nline2\nline3"),
    ],
)
async def test_read_view_range_edges(tmp_path: Path, view_range: list[int], want: str) -> None:
    (tmp_path / "a.txt").write_bytes(b"line1\nline2\nline3")
    env = AgentToolContext(workdir=str(tmp_path))
    assert await beta_read_tool(env).call({"file_path": "a.txt", "view_range": view_range}) == want


@needs_pydantic_v2
async def test_read_view_range_wrong_arity_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("line1\nline2\nline3")
    env = AgentToolContext(workdir=str(tmp_path))
    with pytest.raises(ToolError) as exc_info:
        await beta_read_tool(env).call({"file_path": "a.txt", "view_range": [2]})
    assert str(exc_info.value) == "read: view_range must be [start_line, end_line]"


@needs_pydantic_v2
async def test_read_preserves_crlf_line_endings(tmp_path: Path) -> None:
    (tmp_path / "crlf.txt").write_bytes(b"line1\r\nline2\r\nline3\r\n")
    env = AgentToolContext(workdir=str(tmp_path))
    assert await beta_read_tool(env).call({"file_path": "crlf.txt"}) == "line1\r\nline2\r\nline3\r\n"
    out = await beta_read_tool(env).call({"file_path": "crlf.txt", "view_range": [1, 2]})
    assert out == "line1\r\nline2\r"


@needs_pydantic_v2
async def test_read_preserves_lone_cr(tmp_path: Path) -> None:
    (tmp_path / "cr.txt").write_bytes(b"a\rb\rc\r")
    env = AgentToolContext(workdir=str(tmp_path))
    assert await beta_read_tool(env).call({"file_path": "cr.txt"}) == "a\rb\rc\r"
    assert await beta_read_tool(env).call({"file_path": "cr.txt", "view_range": [1, 1]}) == "a\rb\rc\r"
    assert await beta_read_tool(env).call({"file_path": "cr.txt", "view_range": [2, 2]}) == ""


@needs_pydantic_v2
async def test_edit_preserves_crlf_line_endings(tmp_path: Path) -> None:
    path = tmp_path / "crlf.txt"
    path.write_bytes(b"line1\r\nline2\r\nline3\r\n")
    env = AgentToolContext(workdir=str(tmp_path))
    await beta_edit_tool(env).call({"file_path": "crlf.txt", "old_string": "line2", "new_string": "LINE2"})
    assert path.read_bytes() == b"line1\r\nLINE2\r\nline3\r\n"


@needs_pydantic_v2
async def test_write_preserves_content_bytes(tmp_path: Path) -> None:
    env = AgentToolContext(workdir=str(tmp_path))
    await beta_write_tool(env).call({"file_path": "w.txt", "content": "a\r\nb\nc\r"})
    assert (tmp_path / "w.txt").read_bytes() == b"a\r\nb\nc\r"


@needs_pydantic_v2
async def test_edit_takes_a_file_that_is_too_large_to_read_whole(tmp_path: Path) -> None:
    (tmp_path / "big.txt").write_bytes(b"a" * 110_000 + b"b")
    env = AgentToolContext(workdir=str(tmp_path))
    await beta_edit_tool(env).call({"file_path": "big.txt", "old_string": "b", "new_string": ""})
    assert await beta_read_tool(env).call({"file_path": "big.txt"}) == "a" * 110_000


@needs_pydantic_v2
async def test_read_rejects_oversized_file(tmp_path: Path) -> None:
    (tmp_path / "big.txt").write_bytes(b"a" * 110_001)
    env = AgentToolContext(workdir=str(tmp_path))
    with pytest.raises(ToolError, match="exceeds") as exc_info:
        await beta_read_tool(env).call({"file_path": "big.txt"})
    assert "view_range" in str(exc_info.value)
    assert "bash" not in str(exc_info.value)


@needs_pydantic_v2
async def test_read_oversized_file_view_range_wrong_arity_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "big.txt").write_bytes(b"a" * (257 * 1024))
    env = AgentToolContext(workdir=str(tmp_path))
    with pytest.raises(ToolError) as exc_info:
        await beta_read_tool(env).call({"file_path": "big.txt", "view_range": [2]})
    assert str(exc_info.value) == "read: view_range must be [start_line, end_line]"


@needs_pydantic_v2
@pytest.mark.parametrize(
    ("view_range", "want"),
    [
        ([2, 2], "line2"),
        ([2, 0], "line2\nline3\n"),
        ([10, 12], ""),
        ([3, 1], ""),
    ],
)
async def test_read_view_range_streams_file_over_cap(tmp_path: Path, view_range: list[int], want: str) -> None:
    (tmp_path / "a.txt").write_bytes(b"line1\nline2\nline3\n")
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=16)
    assert await beta_read_tool(env).call({"file_path": "a.txt", "view_range": view_range}) == want


@needs_pydantic_v2
async def test_read_view_range_over_cap_rejects_oversized_slice(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_bytes(b"line1\nline2\nline3\n")
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=16)
    with pytest.raises(ToolError, match="exceeds") as exc_info:
        await beta_read_tool(env).call({"file_path": "a.txt", "view_range": [1, 3]})
    assert "Narrow the view_range" in str(exc_info.value)
    assert "bash" not in str(exc_info.value)


@needs_pydantic_v2
async def test_read_view_range_over_cap_single_long_line(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_bytes(b"x" * 100 + b"\nok\n")
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=16)
    with pytest.raises(ToolError, match="cannot return part of a line"):
        await beta_read_tool(env).call({"file_path": "a.txt", "view_range": [1, 1]})
    assert await beta_read_tool(env).call({"file_path": "a.txt", "view_range": [2, 2]}) == "ok"


@needs_pydantic_v2
async def test_read_view_range_over_cap_preserves_crlf_line_endings(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_bytes(b"line1\r\nline2\r\nline3\r\n")
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=16)
    assert await beta_read_tool(env).call({"file_path": "a.txt", "view_range": [1, 2]}) == "line1\r\nline2\r"


@needs_pydantic_v2
async def test_read_view_range_over_cap_preserves_lone_cr(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_bytes(b"a\rb\rc\r")
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=4)
    with pytest.raises(ToolError, match="cannot return part of a line"):
        await beta_read_tool(env).call({"file_path": "a.txt", "view_range": [1, 1]})
    assert await beta_read_tool(env).call({"file_path": "a.txt", "view_range": [2, 2]}) == ""

    (tmp_path / "b.txt").write_bytes(b"a\rb\rc\r\n0123456789\n")
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=16)
    assert await beta_read_tool(env).call({"file_path": "b.txt", "view_range": [1, 1]}) == "a\rb\rc\r"
    assert await beta_read_tool(env).call({"file_path": "b.txt", "view_range": [3, 3]}) == ""


@needs_pydantic_v2
async def test_read_view_range_over_cap_crosses_chunk_boundaries(tmp_path: Path) -> None:
    rows = [f"row{i:04d}" + "." * 90 for i in range(1, 5001)]
    (tmp_path / "big.txt").write_bytes("".join(row + "\n" for row in rows).encode())
    env = AgentToolContext(workdir=str(tmp_path))
    out = await beta_read_tool(env).call({"file_path": "big.txt", "view_range": [1000, 1002]})
    assert out == "\n".join(rows[999:1002])


@needs_pydantic_v2
async def test_read_rejects_directory(tmp_path: Path) -> None:
    (tmp_path / "sub").mkdir()
    env = AgentToolContext(workdir=str(tmp_path))
    with pytest.raises(ToolError, match="not a regular file"):
        await beta_read_tool(env).call({"file_path": "sub"})


@needs_pydantic_v2
async def test_edit_rejects_oversized_file(tmp_path: Path) -> None:
    (tmp_path / "big.txt").write_bytes(b"a" * (257 * 1024))
    env = AgentToolContext(workdir=str(tmp_path))
    with pytest.raises(ToolError, match="exceeds") as exc_info:
        await beta_edit_tool(env).call({"file_path": "big.txt", "old_string": "a", "new_string": "b"})
    assert "bash" not in str(exc_info.value)


@needs_pydantic_v2
async def test_edit_rejects_directory(tmp_path: Path) -> None:
    (tmp_path / "sub").mkdir()
    env = AgentToolContext(workdir=str(tmp_path))
    with pytest.raises(ToolError, match="not a regular file"):
        await beta_edit_tool(env).call({"file_path": "sub", "old_string": "a", "new_string": "b"})


@needs_pydantic_v2
async def test_edit_normal_within_limit(tmp_path: Path) -> None:
    (tmp_path / "f.txt").write_text("hello world")
    env = AgentToolContext(workdir=str(tmp_path))
    await beta_edit_tool(env).call({"file_path": "f.txt", "old_string": "world", "new_string": "there"})
    assert (tmp_path / "f.txt").read_text() == "hello there"


@needs_pydantic_v2
async def test_edit_custom_max_bytes_rejects_below_cap(tmp_path: Path) -> None:
    (tmp_path / "f.txt").write_bytes(b"OLD" + b"\x00" * 2000)
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=1024)
    with pytest.raises(ToolError, match="exceeds") as exc_info:
        await beta_edit_tool(env).call({"file_path": "f.txt", "old_string": "OLD", "new_string": "NEW"})
    assert "bash" not in str(exc_info.value)


@needs_pydantic_v2
async def test_edit_custom_max_bytes_allows_above_default(tmp_path: Path) -> None:
    (tmp_path / "f.txt").write_bytes(b"OLD" + b"\x00" * (257 * 1024))
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=512 * 1024)
    await beta_edit_tool(env).call({"file_path": "f.txt", "old_string": "OLD", "new_string": "NEW"})
    assert (tmp_path / "f.txt").read_bytes()[:3] == b"NEW"


@needs_pydantic_v2
async def test_edit_uncapped_allows_oversized(tmp_path: Path) -> None:
    (tmp_path / "f.txt").write_bytes(b"OLD" + b"\x00" * (257 * 1024))
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=None)
    await beta_edit_tool(env).call({"file_path": "f.txt", "old_string": "OLD", "new_string": "NEW"})


@needs_pydantic_v2
@pytest.mark.parametrize(
    ("max_file_bytes", "seed", "new_string", "message"),
    [
        pytest.param(11, "é-é-", "ééb", "2 replacements would make f.txt 12 bytes", id="one byte over a custom cap"),
        pytest.param(not_given, "é" * 512, "b" * 513, "exceeds 262144-byte limit", id="over the default cap"),
    ],
)
async def test_edit_replace_all_refuses_a_result_over_the_cap(
    tmp_path: Path, max_file_bytes: int | NotGiven, seed: str, new_string: str, message: str
) -> None:
    (tmp_path / "f.txt").write_bytes(seed.encode())
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=max_file_bytes)

    with pytest.raises(ToolError, match=message):
        await beta_edit_tool(env).call(
            {"file_path": "f.txt", "old_string": "é", "new_string": new_string, "replace_all": True}
        )

    assert (tmp_path / "f.txt").read_bytes().decode() == seed


@needs_pydantic_v2
@pytest.mark.parametrize(
    ("max_file_bytes", "seed", "new_string", "replace_all", "want"),
    [
        pytest.param(12, "é-é-", "ééb", True, "ééb-ééb-", id="at the cap"),
        pytest.param(None, "é" * 512, "b" * 513, True, "b" * 512 * 513, id="no cap"),
        pytest.param(4, "é-", "bbbb", True, "bbbb-", id="single match over the cap"),
        pytest.param(4, "é-", "bbbb", False, "bbbb-", id="over the cap without replace_all"),
    ],
)
async def test_edit_writes_a_result_the_cap_allows(
    tmp_path: Path, max_file_bytes: int | None, seed: str, new_string: str, replace_all: bool, want: str
) -> None:
    (tmp_path / "f.txt").write_bytes(seed.encode())
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=max_file_bytes)

    await beta_edit_tool(env).call(
        {"file_path": "f.txt", "old_string": "é", "new_string": new_string, "replace_all": replace_all}
    )

    assert (tmp_path / "f.txt").read_bytes().decode() == want


@needs_pydantic_v2
async def test_edit_rejects_directory_even_when_uncapped(tmp_path: Path) -> None:
    (tmp_path / "sub").mkdir()
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=None)
    with pytest.raises(ToolError, match="not a regular file"):
        await beta_edit_tool(env).call({"file_path": "sub", "old_string": "a", "new_string": "b"})


@needs_pydantic_v2
async def test_read_custom_max_bytes_rejects_below_cap(tmp_path: Path) -> None:
    (tmp_path / "f.txt").write_bytes(b"a" * 2000)
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=1024)
    with pytest.raises(ToolError, match="exceeds") as exc_info:
        await beta_read_tool(env).call({"file_path": "f.txt"})
    assert "view_range" in str(exc_info.value)
    assert "bash" not in str(exc_info.value)


@needs_pydantic_v2
async def test_read_uncapped_allows_oversized(tmp_path: Path) -> None:
    (tmp_path / "big.txt").write_bytes(b"a" * (257 * 1024))
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=None)
    await beta_read_tool(env).call({"file_path": "big.txt"})


@needs_pydantic_v2
async def test_read_rejects_directory_even_when_uncapped(tmp_path: Path) -> None:
    (tmp_path / "sub").mkdir()
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=None)
    with pytest.raises(ToolError, match="not a regular file"):
        await beta_read_tool(env).call({"file_path": "sub"})


def _media_type_literal_values(typed_dict: type, key: str) -> set[str]:
    """Extract the values of a `Required[Literal[...]]` TypedDict field."""
    hint = get_type_hints(typed_dict, include_extras=True)[key]
    if get_origin(hint) is Required:
        (hint,) = get_args(hint)
    values = get_args(hint)
    assert values, f"expected a Literal for {typed_dict.__name__}.{key}"
    return set(values)


def test_binary_media_types_track_generated_api_types() -> None:
    """Pin the read tool's media types to the codegen'd media-type literals.

    When a spec change adds or removes a supported image/document media type,
    this fails to force the read tool (and its size caps) to be revisited.
    """
    supported = _media_type_literal_values(BetaBase64ImageSourceParam, "media_type") | _media_type_literal_values(
        BetaBase64PDFSourceParam, "media_type"
    )
    assert set(_MEDIA_SIGNATURES) == supported


# Real magic bytes, which the tool checks.
_JPEG_BYTES = b"\xff\xd8\xff\xe0" + b"\x00" * 32
_PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
_PDF_BYTES = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"


@needs_pydantic_v2
@pytest.mark.parametrize(
    ("filename", "data", "kind", "media_type"),
    [
        ("slide.jpg", _JPEG_BYTES, "image", "image/jpeg"),
        ("slide.JPEG", _JPEG_BYTES, "image", "image/jpeg"),
        ("chart.png", _PNG_BYTES, "image", "image/png"),
        ("doc.pdf", _PDF_BYTES, "document", "application/pdf"),
        ("loop.gif", b"GIF89a\xff", "image", "image/gif"),
        ("photo.webp", b"RIFF\x24\x00\x00\x00WEBPVP8 \xff", "image", "image/webp"),
        ("jpeg-named.png", _JPEG_BYTES, "image", "image/jpeg"),
        ("pdf-named.png", _PDF_BYTES, "document", "application/pdf"),
    ],
)
async def test_read_binary_returns_content_block(
    tmp_path: Path, filename: str, data: bytes, kind: str, media_type: str
) -> None:
    """Images/PDFs come back as base64 content blocks, not UnicodeDecodeError."""
    (tmp_path / filename).write_bytes(data)
    env = AgentToolContext(workdir=str(tmp_path))
    result = await beta_read_tool(env).call({"file_path": filename})
    assert not isinstance(result, str)
    (block,) = [cast("dict[str, Any]", b) for b in result]
    assert block["type"] == kind
    source = block["source"]
    assert source["type"] == "base64"
    assert source["media_type"] == media_type
    assert base64.standard_b64decode(source["data"]) == data


@needs_pydantic_v2
async def test_read_binary_not_subject_to_text_cap(tmp_path: Path) -> None:
    """An image over the 256 KiB text default still reads (the API media caps govern)."""
    (tmp_path / "big.png").write_bytes(_PNG_BYTES + b"\x00" * (300 * 1024))
    env = AgentToolContext(workdir=str(tmp_path))
    result = await beta_read_tool(env).call({"file_path": "big.png"})
    assert not isinstance(result, str)
    (block,) = [cast("dict[str, Any]", b) for b in result]
    assert block["type"] == "image"


@needs_pydantic_v2
async def test_read_binary_honors_explicit_cap(tmp_path: Path) -> None:
    (tmp_path / "big.png").write_bytes(_PNG_BYTES + b"\x00" * 2048)
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=1024)
    with pytest.raises(ToolError, match="exceeds"):
        await beta_read_tool(env).call({"file_path": "big.png"})


@needs_pydantic_v2
async def test_read_binary_rejects_over_media_cap(tmp_path: Path) -> None:
    """An image whose base64 form would exceed the default per-image cap is rejected up front."""
    raw_cap = (DEFAULT_MAX_IMAGE_BASE64_BYTES // 4) * 3
    (tmp_path / "huge.png").write_bytes(_PNG_BYTES.ljust(raw_cap + 1, b"\x00"))
    env = AgentToolContext(workdir=str(tmp_path), max_file_bytes=None)
    with pytest.raises(ToolError, match="exceeds"):
        await beta_read_tool(env).call({"file_path": "huge.png"})


@needs_pydantic_v2
async def test_read_binary_custom_media_caps(tmp_path: Path) -> None:
    """The media caps are configurable: a small custom cap rejects, a larger/disabled one permits."""
    (tmp_path / "img.png").write_bytes(_PNG_BYTES + b"\x00" * 2048)  # ~2 KiB raw
    (tmp_path / "doc.pdf").write_bytes(_PDF_BYTES + b"\x00" * 2048)

    # The image cap is on the base64 form (4/3 of raw), so 1 KiB rejects ~2 KiB raw.
    tight = AgentToolContext(workdir=str(tmp_path), max_image_base64_bytes=1024, max_pdf_bytes=1024)
    with pytest.raises(ToolError, match="exceeds"):
        await beta_read_tool(tight).call({"file_path": "img.png"})
    with pytest.raises(ToolError, match="exceeds"):
        await beta_read_tool(tight).call({"file_path": "doc.pdf"})

    # A larger cap (or `None` to disable) admits the same files.
    loose = AgentToolContext(workdir=str(tmp_path), max_image_base64_bytes=1024 * 1024, max_pdf_bytes=None)
    for name, kind in (("img.png", "image"), ("doc.pdf", "document")):
        result = await beta_read_tool(loose).call({"file_path": name})
        assert not isinstance(result, str)
        (block,) = [cast("dict[str, Any]", b) for b in result]
        assert block["type"] == kind


@needs_pydantic_v2
async def test_read_binary_rejects_view_range(tmp_path: Path) -> None:
    (tmp_path / "slide.jpg").write_bytes(_JPEG_BYTES)
    env = AgentToolContext(workdir=str(tmp_path))
    with pytest.raises(ToolError, match="view_range is not supported"):
        await beta_read_tool(env).call({"file_path": "slide.jpg", "view_range": [1, 2]})


@needs_pydantic_v2
@pytest.mark.parametrize("content", ["version https://git-lfs.github.com/spec/v1\n", ""], ids=["LFS pointer", "empty"])
async def test_read_reads_other_content_in_a_media_file_as_text(tmp_path: Path, content: str) -> None:
    (tmp_path / "chart.png").write_text(content)
    env = AgentToolContext(workdir=str(tmp_path))
    assert await beta_read_tool(env).call({"file_path": "chart.png"}) == content


@needs_pydantic_v2
async def test_read_applies_view_range_to_text_in_a_media_file(tmp_path: Path) -> None:
    (tmp_path / "chart.png").write_text("one\ntwo\nthree\n")
    env = AgentToolContext(workdir=str(tmp_path))
    assert await beta_read_tool(env).call({"file_path": "chart.png", "view_range": [2, 2]}) == "two"


@needs_pydantic_v2
@pytest.mark.parametrize("name", ["blob.bin", "photo.png"])
async def test_read_undecodable_binary_raises_tool_error(tmp_path: Path, name: str) -> None:
    """Non-image/PDF binary surfaces a clean ToolError, not a raw UnicodeDecodeError."""
    (tmp_path / name).write_bytes(b"\xff\xfe\x00\x01")
    env = AgentToolContext(workdir=str(tmp_path))
    with pytest.raises(ToolError, match="not valid UTF-8"):
        await beta_read_tool(env).call({"file_path": name})


@needs_pydantic_v2
async def test_edit_binary_raises_tool_error(tmp_path: Path) -> None:
    (tmp_path / "blob.bin").write_bytes(b"\xff\xfe\x00\x01")
    env = AgentToolContext(workdir=str(tmp_path))
    with pytest.raises(ToolError, match="not valid UTF-8"):
        await beta_edit_tool(env).call({"file_path": "blob.bin", "old_string": "a", "new_string": "b"})


@needs_pydantic_v2
def test_text_io_is_utf8_under_ascii_locale(tmp_path: Path) -> None:
    """Text I/O is explicitly UTF-8: an ASCII-locale host (LANG=C) must not
    mislabel valid UTF-8 as binary. Runs in a subprocess because the locale
    default is fixed at interpreter startup."""
    import subprocess

    (tmp_path / "notes.txt").write_bytes("café — naïve\n".encode("utf-8"))
    script = "\n".join(
        [
            "import sys, anyio",
            "from anthropic.lib.tools.agent_toolset import (",
            "    AgentToolContext, beta_edit_tool, beta_read_tool)",
            f"ctx = AgentToolContext(workdir={str(tmp_path)!r})",
            "async def main():",
            "    text = await beta_read_tool(ctx).call({'file_path': 'notes.txt'})",
            "    sys.stdout.buffer.write(text.encode('utf-8'))",
            "    await beta_edit_tool(ctx).call(",
            "        {'file_path': 'notes.txt', 'old_string': 'caf\\u00e9', 'new_string': 'th\\u00e9'})",
            "anyio.run(main)",
        ]
    )
    proc = subprocess.run(
        [sys.executable, "-c", script],
        env={**os.environ, "LC_ALL": "C", "LANG": "C", "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0"},
        capture_output=True,
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", errors="replace")
    assert proc.stdout.decode("utf-8") == "café — naïve\n"
    assert (tmp_path / "notes.txt").read_text(encoding="utf-8") == "thé — naïve\n"


@pytest.mark.parametrize(
    ("description", "args", "want_error"),
    [
        (
            "edit fails when old_string is absent from the file",
            {"file_path": "f.txt", "old_string": "nope", "new_string": "x"},
            True,
        ),
        (
            "edit fails when old_string is non-unique and replace_all is false",
            {"file_path": "f.txt", "old_string": "ab", "new_string": "x"},
            True,
        ),
        (
            "edit succeeds on non-unique old_string when replace_all is true",
            {"file_path": "f.txt", "old_string": "ab", "new_string": "x", "replace_all": True},
            False,
        ),
    ],
)
@needs_pydantic_v2
async def test_edit_uniqueness(tmp_path: Path, description: str, args: dict[str, object], want_error: bool) -> None:
    (tmp_path / "f.txt").write_text("ab ab")
    env = AgentToolContext(workdir=str(tmp_path))
    tool = beta_edit_tool(env)
    if want_error:
        with pytest.raises(ToolError):
            await tool.call(args)
    else:
        assert await tool.call(args), description


@needs_pydantic_v2
async def test_glob_mtime_order(tmp_path: Path) -> None:
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("a")
    b.write_text("b")
    os.utime(a, (1, 1))
    os.utime(b, (2, 2))
    env = AgentToolContext(workdir=str(tmp_path))
    res = await beta_glob_tool(env).call({"pattern": "*.txt"})
    assert isinstance(res, str)
    lines = res.splitlines()
    assert lines[0].endswith("b.txt") and lines[1].endswith("a.txt")


@needs_pydantic_v2
async def test_glob_with_path(tmp_path: Path) -> None:
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "a.txt").write_text("a")
    (tmp_path / "b.txt").write_text("b")
    env = AgentToolContext(workdir=str(tmp_path))
    res = await beta_glob_tool(env).call({"pattern": "*.txt", "path": "sub"})
    assert isinstance(res, str)
    assert res.endswith("a.txt")
    assert "b.txt" not in res


@needs_pydantic_v2
@pytest.mark.skipif(sys.platform == "win32", reason="the stand-in rg is a shell script")
@pytest.mark.parametrize("relative_entry", [".", "", "bin"])
async def test_grep_ignores_relative_path_entries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, relative_entry: str
) -> None:
    for directory, output in [("cwd", "relative"), ("cwd/bin", "relative"), ("system", "absolute")]:
        rg = tmp_path / directory / "rg"
        rg.parent.mkdir()
        rg.write_text(f"#!/bin/sh\necho {output}\n")
        rg.chmod(0o755)
    work = tmp_path / "work"
    work.mkdir()
    (work / "x.txt").write_text("needle\n")
    monkeypatch.chdir(tmp_path / "cwd")
    grep = beta_grep_tool(AgentToolContext(workdir=str(work)))

    monkeypatch.setenv("PATH", os.pathsep.join([relative_entry, str(tmp_path / "no-rg")]))
    assert await grep.call({"pattern": "needle"}) == f"{work.resolve() / 'x.txt'}:1:needle"

    monkeypatch.setenv("PATH", os.pathsep.join([relative_entry, str(tmp_path / "system")]))
    assert await grep.call({"pattern": "needle"}) == "absolute\n"


@needs_pydantic_v2
@pytest.mark.skipif(sys.platform == "win32", reason="the stand-in rg is a shell script")
@pytest.mark.parametrize(("os_name", "expected"), [("posix", "rg"), ("nt", "rg.exe")])
async def test_grep_runs_the_rg_named_for_the_platform(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, os_name: str, expected: str
) -> None:
    for name in ("rg", "rg.exe", "rg.cmd"):
        rg = tmp_path / name
        rg.write_text(f"#!/bin/sh\necho {name}\n")
        rg.chmod(0o755)
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setattr("anthropic.lib.tools.agent_toolset.os", SimpleNamespace(**{**vars(os), "name": os_name}))
    res = await beta_grep_tool(AgentToolContext(workdir=str(work))).call({"pattern": "x"})
    assert res == f"{expected}\n"


RG_DIRS_IN_REACH = [
    "work/bin",
    "WORK/bin",
    "work\u200c/bin",
    "work/.\u200c.",
    "work/.\u200c",
    "work/\u200c",
    "allowed/bin",
    "cafe\u0301/bin",
]


@needs_pydantic_v2
@needs_symlinks
@pytest.mark.parametrize(
    "entry",
    [*RG_DIRS_IN_REACH, "linked-dir", "linked-file"],
)
async def test_grep_passes_over_an_rg_inside_the_workdir_or_an_allowed_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, entry: str
) -> None:
    for directory in (*RG_DIRS_IN_REACH, "system"):
        rg = tmp_path / directory / "rg"
        rg.parent.mkdir(parents=True, exist_ok=True)
        rg.write_text(f"#!/bin/sh\necho {rg.parent.name}\n")
        rg.chmod(0o755)
    work = tmp_path / "work"
    (work / "x.txt").write_text("needle\n")
    (tmp_path / "linked-dir").symlink_to(work / "bin")
    (tmp_path / "linked-file").mkdir()
    (tmp_path / "linked-file" / "rg").symlink_to(work / "bin" / "rg")
    (tmp_path / "allowed-link").symlink_to(tmp_path / "allowed")
    allowed_roots = [tmp_path / "allowed-link", tmp_path / "caf\u00e9"]
    grep = beta_grep_tool(AgentToolContext(workdir=str(work), allowed_roots=allowed_roots))

    monkeypatch.setenv("PATH", str(tmp_path / entry))
    assert await grep.call({"pattern": "needle"}) == f"{work.resolve() / 'x.txt'}:1:needle"

    monkeypatch.setenv("PATH", os.pathsep.join([str(tmp_path / entry), str(tmp_path / "system")]))
    assert await grep.call({"pattern": "needle"}) == "system\n"


@needs_pydantic_v2
@pytest.mark.skipif(sys.platform == "win32", reason="the stand-in rg is a shell script")
async def test_grep_passes_over_an_rg_in_a_top_level_folder_with_an_invisible_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rg = tmp_path / "rg"
    rg.write_text("#!/bin/sh\necho planted\n")
    rg.chmod(0o755)
    (tmp_path / "x.txt").write_text("needle\n")
    realpath = os.path.realpath

    def moved(path: Any, **options: Any) -> str:
        return "/\u200c/rg" if str(path) == str(rg) else realpath(path, **options)

    monkeypatch.setattr(os.path, "realpath", moved)
    monkeypatch.setenv("PATH", str(tmp_path))
    grep = beta_grep_tool(AgentToolContext(workdir="/"))
    assert await grep.call({"pattern": "needle", "path": str(tmp_path / "x.txt")}) != "planted\n"


@needs_pydantic_v2
@needs_symlinks
async def test_grep_runs_no_rg_when_an_allowed_root_cannot_be_resolved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rg = tmp_path / "system" / "rg"
    rg.parent.mkdir()
    rg.write_text("#!/bin/sh\necho outside\n")
    rg.chmod(0o755)
    work = tmp_path / "work"
    work.mkdir()
    (work / "x.txt").write_text("needle\n")
    (tmp_path / "loop").symlink_to("loop")
    monkeypatch.setenv("PATH", str(rg.parent))
    grep = beta_grep_tool(AgentToolContext(workdir=str(work), allowed_roots=[tmp_path / "loop"]))
    assert await grep.call({"pattern": "needle"}) == f"{work.resolve() / 'x.txt'}:1:needle"


@needs_pydantic_v2
@pytest.mark.skipif(sys.platform == "win32", reason="the stand-in rg is a shell script")
async def test_grep_does_not_pass_anthropic_variables_to_rg(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    rg = tmp_path / "system" / "rg"
    rg.parent.mkdir()
    rg.write_text('#!/bin/sh\necho "[$ANTHROPIC_API_KEY] [$KEPT]"\n')
    rg.chmod(0o755)
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.setenv("PATH", str(rg.parent))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-key")
    monkeypatch.setenv("KEPT", "kept")
    assert await beta_grep_tool(AgentToolContext(workdir=str(work))).call({"pattern": "x"}) == "[] [kept]\n"


@needs_pydantic_v2
async def test_grep_finds_match(tmp_path: Path) -> None:
    (tmp_path / "x.txt").write_text("foo\nbar\nbaz\n")
    env = AgentToolContext(workdir=str(tmp_path))
    res = await beta_grep_tool(env).call({"pattern": "ba.", "path": "."})
    assert isinstance(res, str)
    assert "bar" in res and "baz" in res


@needs_pydantic_v2
async def test_grep_single_file_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Fallback walker must handle a file path, not just directories."""
    (tmp_path / "x.txt").write_text("alpha\nbeta\n")
    env = AgentToolContext(workdir=str(tmp_path))
    monkeypatch.setattr("shutil.which", lambda _name: None)  # type: ignore[arg-type]
    res = await beta_grep_tool(env).call({"pattern": "beta", "path": "x.txt"})
    assert isinstance(res, str)
    assert "beta" in res
    assert res != "no matches"


@needs_pydantic_v2
@pytest.mark.skipif(not hasattr(signal, "setitimer"), reason="needs interval timers")
async def test_grep_walk_stops_a_backtracking_pattern(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "x.txt").write_text("a" * 28 + "b\n")
    monkeypatch.setattr("shutil.which", lambda _name: None)  # type: ignore[arg-type]
    monkeypatch.setattr("anthropic.lib.tools.agent_toolset._GREP_CPU_SECONDS", 0.2)
    grep = beta_grep_tool(AgentToolContext(workdir=str(tmp_path)))

    for _ in range(2):
        with pytest.raises(ToolError, match="grep: timed out after 0.2s"):
            await grep.call({"pattern": "^(a+)+$"})
        assert signal.getsignal(signal.SIGVTALRM) is signal.SIG_DFL
        assert signal.getitimer(signal.ITIMER_VIRTUAL) == (0, 0)


@needs_pydantic_v2
@pytest.mark.skipif(not hasattr(signal, "setitimer"), reason="needs interval timers")
async def test_grep_walk_leaves_the_hosts_signal_alone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "x.txt").write_text("beta\n")
    monkeypatch.setattr("shutil.which", lambda _name: None)  # type: ignore[arg-type]
    grep = beta_grep_tool(AgentToolContext(workdir=str(tmp_path)))

    def handler(_signum: int, _frame: object) -> None: ...

    signal.setitimer(signal.ITIMER_VIRTUAL, 1000)
    try:
        assert "beta" in str(await grep.call({"pattern": "beta"}))
        assert signal.getitimer(signal.ITIMER_VIRTUAL)[0] > 900

        signal.setitimer(signal.ITIMER_VIRTUAL, 0)
        signal.signal(signal.SIGVTALRM, handler)
        assert "beta" in str(await grep.call({"pattern": "beta"}))
        assert signal.getsignal(signal.SIGVTALRM) is handler
    finally:
        signal.setitimer(signal.ITIMER_VIRTUAL, 0)
        signal.signal(signal.SIGVTALRM, signal.SIG_DFL)


@needs_pydantic_v2
@pytest.mark.parametrize("error", [AttributeError, getattr(signal, "ItimerError", OSError)], ids=["windows", "refused"])
async def test_grep_walk_works_without_interval_timers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, error: type[Exception]
) -> None:
    def getitimer(_which: int) -> None:
        raise error

    (tmp_path / "x.txt").write_text("beta\n")
    monkeypatch.setattr("shutil.which", lambda _name: None)  # type: ignore[arg-type]
    monkeypatch.setattr(signal, "getitimer", getitimer, raising=False)
    grep = beta_grep_tool(AgentToolContext(workdir=str(tmp_path)))
    assert "beta" in str(await grep.call({"pattern": "beta"}))


@needs_pydantic_v2
async def test_grep_walk_works_off_the_main_thread(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "x.txt").write_text("beta\n")
    monkeypatch.setattr("shutil.which", lambda _name: None)  # type: ignore[arg-type]
    grep = beta_grep_tool(AgentToolContext(workdir=str(tmp_path)))
    result = await anyio.to_thread.run_sync(lambda: anyio.run(grep.call, {"pattern": "beta"}))
    assert "beta" in str(result)


@pytest.mark.skipif(sys.platform == "win32", reason="bash session requires /bin/bash")
async def test_bash_session_persistence(tmp_path: Path) -> None:
    s = await BashSession.start(str(tmp_path))
    try:
        out, code = await s.exec("export FOO=bar; echo set")
        assert (out, code) == ("set", 0)
        out, code = await s.exec("echo $FOO")
        assert (out, code) == ("bar", 0)
    finally:
        await s.close()


@pytest.mark.skipif(sys.platform == "win32", reason="bash session requires /bin/bash")
async def test_bash_timeout(tmp_path: Path) -> None:
    s = await BashSession.start(str(tmp_path))
    try:
        with pytest.raises(TimeoutError):
            await s.exec("sleep 5", timeout=0.2)
        assert s.closed
    finally:
        await s.close()


@pytest.mark.skipif(sys.platform == "win32", reason="bash session requires /bin/bash")
async def test_bash_sentinel_not_spoofable(tmp_path: Path) -> None:
    """A command that prints a hardcoded marker can't truncate output or spoof the exit code."""
    s = await BashSession.start(str(tmp_path))
    try:
        out, code = await s.exec("printf '__ANT_CMD_DONE__7\\nafter\\n'; (exit 3)")
        assert "__ANT_CMD_DONE__7" in out
        assert "after" in out
        assert code == 3
    finally:
        await s.close()


@pytest.mark.skipif(sys.platform == "win32", reason="bash session requires /bin/bash")
async def test_bash_stdin_redirect(tmp_path: Path) -> None:
    """A stdin-reading command gets immediate EOF instead of hanging until timeout."""
    s = await BashSession.start(str(tmp_path))
    try:
        out, code = await s.exec("cat; echo done", timeout=2.0)
        assert out == "done"
        assert code == 0
    finally:
        await s.close()


@pytest.mark.skipif(sys.platform == "win32", reason="bash session requires /bin/bash")
async def test_bash_session_closed_property(tmp_path: Path) -> None:
    """`closed` is the inverse of the old `alive` (TS parity) and there is
    no `alive` attribute any more."""
    s = await BashSession.start(str(tmp_path))
    assert s.closed is False
    assert not hasattr(s, "alive")
    await s.close()
    assert s.closed is True
    # A closed session refuses further commands rather than silently hanging.
    with pytest.raises(RuntimeError, match="terminated"):
        await s.exec("echo nope")


HOW_TO_RESTART = (
    "Call bash with restart set to true to start a new one. It starts in the original working directory, "
    "without the old shell's variables, activated environments and background jobs."
)
SHELL_GONE = f"[The shell is gone. {HOW_TO_RESTART}]"
COMMAND_NOT_RUN = f"[This command did not run, because the shell is gone. {HOW_TO_RESTART}]"
SHELL_STATE = 'echo "$PWD [$X]"'


@pytest.fixture
def ctx(tmp_path: Path) -> AgentToolContext:
    return AgentToolContext(workdir=tmp_path)


@pytest.fixture
async def bash(ctx: AgentToolContext) -> AsyncIterator[Any]:
    if PYDANTIC_V1 or sys.platform == "win32":
        pytest.skip("needs pydantic v2 and /bin/bash")
    tool = beta_bash_tool(ctx)
    yield tool
    await aclose_runnable_tool(tool)


async def error_of(tool: Any, **input: object) -> str:
    with pytest.raises(ToolError) as exc_info:
        await tool.call(input)
    return cast(str, exc_info.value.content)


async def result_of(tool: Any, **input: object) -> tuple[str, bool]:
    try:
        return await tool.call(input), False
    except ToolError as e:
        return cast(str, e.content), True


def is_running(pid: object) -> bool:
    return subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True).stdout.strip()[:1] not in b"Z"


async def until_ended(pid: object) -> None:
    with anyio.fail_after(5):
        while is_running(pid):
            await anyio.sleep(0.01)


@pytest.mark.parametrize(
    "command",
    [
        "sleep 60; touch after",
        "sleep 60 || touch after",
        "sleep 60 | cat; touch after",
        "while :; do :; done; touch after",
        "for i in 1 2; do sleep 60; touch after; done",
        "(sleep 60; touch after); touch after",
        "x=$(sleep 60); touch after",
        "sleep 60 & wait; touch after",
        "f() { sleep 60; touch after; }; g() { f; touch after; }; g; touch after",
        "f() { sleep 60; }; f; (touch after)",
        "echo 'sleep 60; touch after' > sourced; . ./sourced; touch after",
        "set -e; sleep 60; touch after",
        "(trap '' INT; sleep 60; touch after)",
        "exec sleep 60",
        "bash -c 'trap \"exit 0\" INT; while :; do sleep 0.01; done'; touch after",
    ],
)
async def test_bash_timeout_kills_the_command_and_its_shell(bash: Any, tmp_path: Path, command: str) -> None:
    (tmp_path / "sub").mkdir()
    job = await bash.call({"command": "cd sub; X=lost; sleep 60 & echo $!"})

    error = await error_of(bash, command=f"echo so far; echo err >&2; {command}", timeout_ms=300)

    assert error == f"err\n\ncommand timed out after 0.3s\n\nso far\n{SHELL_GONE}"
    await until_ended(job)
    assert not (tmp_path / "sub" / "after").exists()


async def cancel(tool: Any, command: str) -> None:
    with anyio.move_on_after(0.3) as scope:
        await tool.call({"command": command})
    assert scope.cancelled_caught


async def test_bash_cancellation_kills_the_command(bash: Any, tmp_path: Path) -> None:
    await cancel(bash, "sh -c 'echo $$ > child; exec sleep 60'; echo stale")

    await until_ended((tmp_path / "child").read_text().strip())


@pytest.mark.parametrize("restart_with", [None, "true"])
@pytest.mark.parametrize("end", ["timeout", "cancellation", "exit", "killed"])
async def test_bash_refuses_every_command_after_the_shell_ended_until_a_restart(
    bash: Any, tmp_path: Path, end: str, restart_with: str | None
) -> None:
    shell = await bash.call({"command": "X=lost; cd /; echo $$"})

    if end == "timeout":
        await error_of(bash, command="sleep 60", timeout_ms=100)
    elif end == "cancellation":
        await cancel(bash, "sleep 60")
    elif end == "exit":
        await bash.call({"command": "exit 0"})
    else:
        os.kill(int(shell), signal.SIGKILL)
        await until_ended(shell)
        await anyio.sleep(0.1)

    assert [await error_of(bash, command=f"touch {tmp_path}/ran") for _ in range(2)] == [COMMAND_NOT_RUN] * 2
    assert await error_of(bash) == "bash: command is required"
    await bash.call({"command": restart_with, "restart": True})
    assert await bash.call({"command": f"{SHELL_STATE}; ls"}) == f"{tmp_path} []"


WORKER_SCRIPT = (
    "import sys, anyio\n"
    "from anthropic.lib.tools.agent_toolset import AgentToolContext, beta_bash_tool\n"
    "async def main():\n"
    "    await beta_bash_tool(AgentToolContext()).call({'command': sys.argv[1]})\n"
    "    await anyio.sleep(60)\n"
    "anyio.run(main)\n"
)


@needs_pydantic_v2
@pytest.mark.skipif(sys.platform == "win32", reason="bash session requires /bin/bash")
@pytest.mark.parametrize("command", ["sleep 60; touch after", "sleep 60 &"])
async def test_bash_command_dies_with_the_worker(tmp_path: Path, command: str) -> None:
    command = command.replace("sleep 60", "sh -c 'echo $$ > tmp; mv tmp child; exec sleep 60'")
    with subprocess.Popen([sys.executable, "-c", WORKER_SCRIPT, command], cwd=tmp_path) as worker:
        try:
            with anyio.fail_after(30):
                while not (tmp_path / "child").exists():
                    await anyio.sleep(0.01)
            await anyio.sleep(0.5)
            assert is_running((tmp_path / "child").read_text().strip())
        finally:
            worker.kill()

    await until_ended((tmp_path / "child").read_text().strip())
    assert not (tmp_path / "after").exists()


@needs_pydantic_v2
@pytest.mark.skipif(sys.platform == "win32", reason="bash session requires /bin/bash")
async def test_bash_command_gets_no_sigpipe_when_the_worker_dies(tmp_path: Path) -> None:
    command = (
        'pgrep -f "KILL -- -$$\\$" >watchdog; kill -STOP $(<watchdog); '
        "echo $$ >shell; : >running; yes >&2 || : >continued"
    )
    with subprocess.Popen([sys.executable, "-c", WORKER_SCRIPT, command], cwd=tmp_path) as worker:
        try:
            with anyio.fail_after(30):
                while not (tmp_path / "running").exists():
                    await anyio.sleep(0.01)
        finally:
            worker.kill()
    await anyio.sleep(0.3)
    os.kill(int((tmp_path / "watchdog").read_text()), signal.SIGCONT)

    await until_ended((tmp_path / "shell").read_text().strip())
    assert not (tmp_path / "continued").exists()


@needs_pydantic_v2
def test_bash_process_that_got_the_id_of_an_ended_shell_survives_the_worker(tmp_path: Path) -> None:
    in_namespace = ["unshare", "-Urpf", "--kill-child", "--mount-proc"]
    choose_id = [*in_namespace, "sh", "-c", "echo 99 >/proc/sys/kernel/ns_last_pid"]
    if sys.platform != "linux" or subprocess.run(choose_id, capture_output=True).returncode != 0:
        pytest.skip("needs a PID namespace to choose the next id")
    script = """
        "$0" -c "$1" 'echo $$ >tmp; mv tmp shell; (sleep 0.1; kill -9 $$) &' & worker=$!
        until [ -e shell ]; do sleep 0.01; done; id=$(<shell)
        while [ -e /proc/$id ]; do sleep 0.01; done; sleep 0.05
        echo $((id - 1)) >/proc/sys/kernel/ns_last_pid; setsid sleep 60 &
        kill -9 $worker; sleep 0.5; kill $id; wait $id; echo $?
    """

    status = subprocess.check_output([*in_namespace, "bash", "-c", script, sys.executable, WORKER_SCRIPT], cwd=tmp_path)

    assert int(status) == 128 + signal.SIGTERM


async def test_bash_watchdog_is_invisible(bash: Any) -> None:
    assert await bash.call({"command": 'jobs; wait; echo "[$!]"', "timeout_ms": 5000}) == "[]"


@pytest.mark.parametrize("end", ["exit 0", "set -e; false", "kill -9 $$", "trap 'exit 0' TERM; kill 0"])
async def test_bash_kills_the_jobs_of_a_shell_that_ended(bash: Any, end: str) -> None:
    output, _ = await result_of(bash, command=f"trap '' TERM; sleep 60 & echo $!; {end}")

    await until_ended(output.partition("\n")[0])


async def test_bash_kills_the_jobs_of_a_shell_that_was_killed_between_calls(bash: Any) -> None:
    shell, job = (await bash.call({"command": "sleep 60 & echo $$ $!"})).split()

    os.kill(int(shell), signal.SIGKILL)

    await until_ended(job)


async def test_bash_kills_the_jobs_of_a_shell_that_ended_after_its_watchdog(bash: Any) -> None:
    job = await bash.call({"command": 'sleep 60 & echo $!; kill -9 $(pgrep -f "KILL -- -$$\\$"); sleep 0.2'})

    await result_of(bash, command="exit")

    await until_ended(job)


async def test_bash_leaves_no_process_behind(bash: Any) -> None:
    def processes_naming(pid: str) -> list[str]:
        lines = subprocess.check_output(["ps", "-eww", "-o", "pid=,pgid=,args="], text=True).splitlines()
        # Another process can have the same number among its arguments, so of those only the watchdog's last one counts.
        return [line for line in lines if pid in line.split()[:2] or line.endswith(f" -{pid}")]

    shell = await bash.call({"command": "echo $$"})
    assert len(processes_naming(shell)) == 2

    await aclose_runnable_tool(bash)

    assert processes_naming(shell) == []


async def test_bash_does_not_pass_on_histfile(bash: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HISTFILE", "/history")

    assert await bash.call({"command": "env | grep ^HISTFILE="}) == "HISTFILE="


@pytest.mark.parametrize(
    "command",
    [
        "touch ran &&",
        "touch ran |",
        "touch ran\necho )",
        "touch ran\nif true; then",
        "touch ran\necho 'open",
        "touch ran\necho $(",
        "touch ran\na=(1 2",
        "cat > ran <<END\nno end",
    ],
)
async def test_bash_runs_nothing_of_a_malformed_command(bash: Any, tmp_path: Path, command: str) -> None:
    error = await error_of(bash, command=command, timeout_ms=5000)

    assert "timed out" not in error
    assert os.listdir(tmp_path) == []
    assert await result_of(bash, command="X=1; echo $X") in [("1", False), (COMMAND_NOT_RUN, True)]


@pytest.mark.parametrize("failure", ["D=${a.b}", "echo $((1/0))"])
async def test_bash_runs_nothing_after_an_expansion_that_failed(bash: Any, tmp_path: Path, failure: str) -> None:
    await error_of(bash, command=f"{failure}\ntouch ran")

    assert os.listdir(tmp_path) == []


@pytest.mark.parametrize("name", ["eval", "command", "unset", "printf", "exit"])
@pytest.mark.parametrize("hide", ["{}() {{ :; }}", "shopt -s expand_aliases; alias {}=:"], ids=["function", "alias"])
async def test_bash_runs_commands_after_a_function_or_alias_hides_a_builtin(bash: Any, hide: str, name: str) -> None:
    await bash.call({"command": hide.format(name), "timeout_ms": 5000})

    assert await error_of(bash, command="echo out; false", timeout_ms=5000) == "out"


@pytest.mark.parametrize("state", ["trap 'echo kept' ERR", "set -- kept"])
async def test_bash_keeps_traps_and_arguments(bash: Any, state: str) -> None:
    await bash.call({"command": state})

    assert await error_of(bash, command='printf %s "$1"; false') == "kept"


async def test_bash_fires_a_return_trap_once(bash: Any) -> None:
    assert await bash.call({"command": "f() { trap 'echo fired' RETURN; }; f"}) == "fired"


async def test_bash_allexport_does_not_export_the_command(bash: Any) -> None:
    await bash.call({"command": "set -a"})

    assert await bash.call({"command": "env | grep -c of-the-command ||:"}) == "0"


async def test_bash_keeps_a_variable_made_with_declare(bash: Any) -> None:
    await bash.call({"command": "declare X=kept"})

    assert await bash.call({"command": "echo $X"}) == "kept"


@pytest.mark.parametrize("stop", ["timeout", "cancellation"])
@pytest.mark.parametrize(
    "command",
    [
        'rm -rf "data/$(sleep 60)"',
        ': > "data/file$(sleep 60)"',
        "(bash -c 'trap \"exit 1\" INT; while :; do sleep 0.01; done'; rm data/file)",
        "trap : INT; sleep 60; rm data/file",
    ],
)
async def test_bash_runs_nothing_more_of_a_stopped_command(bash: Any, tmp_path: Path, command: str, stop: str) -> None:
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "file").write_text("kept")

    if stop == "timeout":
        await error_of(bash, command=command, timeout_ms=300)
    else:
        await cancel(bash, command)
    await anyio.sleep(0.1)

    assert (tmp_path / "data" / "file").read_text() == "kept"


@pytest.mark.parametrize("running", [None, "sleep 0.5"], ids=["already cancelled", "waiting its turn"])
async def test_bash_cancellation_before_the_command_is_sent_keeps_the_shell(
    bash: Any, tmp_path: Path, running: str | None
) -> None:
    await bash.call({"command": "X=kept"})

    async with anyio.create_task_group() as tg:
        if running:
            tg.start_soon(bash.call, {"command": running})
            await anyio.sleep(0.1)
        with anyio.move_on_after(0.1 if running else 0):
            await bash.call({"command": "touch ran"})

    assert await bash.call({"command": f"{SHELL_STATE}; ls"}) == f"{tmp_path} [kept]"


async def test_bash_restart_that_is_cancelled_as_its_turn_comes_keeps_the_shell(bash: Any) -> None:
    scope = anyio.CancelScope()

    async def run_and_cancel() -> None:
        await bash.call({"command": "X=kept; sleep 0.3"})
        scope.cancel()

    async with anyio.create_task_group() as tg:
        tg.start_soon(run_and_cancel)
        await anyio.sleep(0.1)
        with scope:
            await bash.call({"restart": True})

    assert await bash.call({"command": "echo $X"}) == "kept"


async def test_bash_runs_the_command_after_a_shell_that_could_not_start(bash: Any, ctx: AgentToolContext) -> None:
    workdir, ctx.workdir = ctx.workdir, "/no/such/directory"
    with pytest.raises(FileNotFoundError):
        await bash.call({"command": "true"})
    ctx.workdir = workdir

    assert await bash.call({"command": "echo after"}) == "after"


@pytest.mark.skipif(sys.platform == "win32", reason="bash session requires /bin/bash")
async def test_bash_session_that_is_already_cancelled_sends_nothing(tmp_path: Path) -> None:
    s = await BashSession.start(tmp_path)
    try:
        with anyio.CancelScope() as scope:
            scope.cancel()
            await s.exec("touch ran")

        assert await s.exec("ls") == ("", 0)
    finally:
        await s.close()


async def test_bash_close_does_not_signal_the_group_of_a_killed_shell_again(
    bash: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    await error_of(bash, command="sleep 60", timeout_ms=100)
    signalled: list[int] = []

    def killpg(group: int, _: int) -> None:
        signalled.append(group)

    monkeypatch.setattr("os.killpg", killpg)

    await aclose_runnable_tool(bash)

    assert signalled == []


@pytest.mark.parametrize(
    ("timeout_ms", "seconds"), [(None, "0.2"), (0, "0.2"), (-5, "0.2"), (100, "0.1"), (60_000, "0.2")]
)
async def test_bash_timeout_ms_is_limited_by_the_default(
    bash: Any, monkeypatch: pytest.MonkeyPatch, timeout_ms: int | None, seconds: str
) -> None:
    monkeypatch.setattr("anthropic.lib.tools.agent_toolset.BASH_DEFAULT_TIMEOUT", 0.2)

    error = await error_of(bash, command="sleep 60", timeout_ms=timeout_ms)

    assert error == f"\ncommand timed out after {seconds}s\n{SHELL_GONE}"


@pytest.mark.parametrize(
    ("command", "output", "is_error", "keeps_shell"),
    [
        ("echo out; echo err >&2; echo out", "out\nout\n\nerr", False, True),
        ("echo out; echo err >&2; echo out; (exit 7)", "err\n\nout\nout", True, True),
        ("echo err >&2", "\nerr", False, True),
        ("echo err >&2; false", "err", True, True),
        ("false", "(no output)", True, True),
        ("set -e; false && echo unreached", "(no output)", True, True),
        ("echo out \\", "out", False, True),
        ("# only a comment", "", False, True),
        ("printf() { :; }; echo out", "out", False, True),
        ("exec >/dev/null 2>&1 31>&1; echo hidden", "", False, True),
        ("sh -c '[ -e /dev/fd/30 ] || [ -e /dev/fd/31 ]' || echo out", "out", False, True),
        ("ulimit -n 20; echo out; false", "out", True, True),
        ('echo out; exec 2>/dev/null; for fd in {3..40}; do eval "exec $fd>&-"; done; false', "out", True, False),
        ("[ -t 0 ] || [ -t 1 ] || [ -t 2 ] || read line 2>/dev/null </dev/tty || echo out", "out", False, True),
        ("printf 'é%.0s' {1..29999}; echo", "é" * 29_999, False, True),
        ("printf 'é%.0s' {1..30000}", "é" * 30_000, False, True),
        ("echo out; exit 0", "out", False, False),
        ("exit 0", "(no output)", False, False),
        ("echo out; echo err >&2; exit 3", "err\n\nout", True, False),
        ("echo out; set -e; false", "out", True, False),
        ("set -e; trap 'echo out' EXIT; false", "out", True, False),
        ("echo out; kill -9 $$", "out", True, False),
        ("echo out; exec false", "out", True, False),
        ("echo out; sleep 60 & exit 3", "out", True, False),
    ],
    ids=lambda value: str(value)[:30],
)
async def test_bash_returns_the_output_and_says_if_the_shell_is_gone(
    bash: Any, command: str, output: str, is_error: bool, keeps_shell: bool
) -> None:
    notice = "" if keeps_shell else f"\n{SHELL_GONE}"
    assert await result_of(bash, command=command, timeout_ms=5000) == (output + notice, is_error)
    after = ("out\n\nerr", False) if keeps_shell else (COMMAND_NOT_RUN, True)
    assert await result_of(bash, command="echo out; echo err >&2") == after


async def test_bash_waits_for_a_command_that_replaced_the_shell_and_closed_its_output(
    bash: Any, tmp_path: Path
) -> None:
    output = await bash.call({"command": "echo so far; exec sh -c 'sleep 2.5; echo done' >out 2>&1"})

    assert output == f"so far\n{SHELL_GONE}"
    assert (tmp_path / "out").read_text() == "done\n"


@pytest.mark.skipif(sys.platform == "win32", reason="bash session requires /bin/bash")
async def test_context_bash_keeps_an_ended_shell(ctx: AgentToolContext) -> None:
    try:
        assert await (await ctx.bash()).exec("exit 3") == ("", 3)
        with pytest.raises(RuntimeError, match="restart required"):
            await (await ctx.bash()).exec("true")
    finally:
        await ctx.close()


@pytest.mark.parametrize(
    "command",
    ["if then", "echo 'open", "f() {", "}", ")\n" + "x" * 200_000, "cat <<E\nno end"],
    ids=lambda command: command[:20],
)
async def test_bash_keeps_the_shell_after_an_odd_command(bash: Any, tmp_path: Path, command: str) -> None:
    await bash.call({"command": "X=kept"})

    await result_of(bash, command=command, timeout_ms=5000)

    assert await bash.call({"command": SHELL_STATE}) == f"{tmp_path} [kept]"


@pytest.mark.skipif(sys.platform == "win32", reason="bash session requires /bin/bash")
@pytest.mark.parametrize("command", ["IFS=1; (exit 10)", "set -e; (exit 10) && true", "exit 10"])
async def test_bash_reports_the_exit_code(tmp_path: Path, command: str) -> None:
    s = await BashSession.start(str(tmp_path))
    try:
        assert await s.exec("true") == ("", 0)
        assert await s.exec(command) == ("", 10)
    finally:
        await s.close()


@pytest.mark.parametrize("trace", ["set -x", "trap 'echo $BASH_COMMAND' DEBUG"])
async def test_bash_reports_the_exit_code_under_a_trace(bash: Any, trace: str) -> None:
    await bash.call({"command": trace, "timeout_ms": 3000})

    assert not re.search("timed out|__ANT_CMD_", await error_of(bash, command="false", timeout_ms=3000))


async def test_bash_returns_only_what_the_command_prints_to_stderr(
    bash: Any, ctx: AgentToolContext, tmp_path: Path
) -> None:
    (tmp_path / "env").write_text("echo starting >&2")
    ctx.env = {**os.environ, "BASH_ENV": str(tmp_path / "env")}

    assert await bash.call({"command": "echo out"}) == "out"
    await bash.call({"command": "set -xv"})
    assert "printf" not in await bash.call({"command": "true"})


@pytest.mark.parametrize("end", ["close", "restart"])
async def test_bash_background_job_runs_until_close_or_restart(bash: Any, end: str) -> None:
    job = await bash.call({"command": "sleep 60 & echo $!"})
    await bash.call({"command": "true"})
    assert is_running(job)

    if end == "close":
        await aclose_runnable_tool(bash)
    else:
        assert await bash.call({"restart": True}) == "bash session restarted"

    await until_ended(job)


async def test_bash_runs_concurrent_calls_in_turn(bash: Any) -> None:
    outputs: list[object] = []

    async def call(**input: object) -> None:
        outputs.append(await bash.call(input))

    await call(command="X=first")
    async with anyio.create_task_group() as tg:
        tg.start_soon(partial(call, command="sleep 0.3; echo $X"))
        await anyio.sleep(0.1)
        tg.start_soon(partial(call, command="echo ${X-second}", restart=True))

    assert outputs == ["", "first", "second"]


async def test_bash_drops_what_a_background_job_prints_between_calls(bash: Any, tmp_path: Path) -> None:
    await bash.call({"command": "(until [ -e go ]; do sleep 0.01; done; seq 200000; touch done) &"})

    (tmp_path / "go").touch()
    with anyio.fail_after(10):
        while not (tmp_path / "done").exists():
            await anyio.sleep(0.01)
    await anyio.sleep(0.1)

    assert await bash.call({"command": "echo now"}) == "now"


async def test_bash_close_does_not_wait_for_a_process_that_left_the_group(bash: Any) -> None:
    threads = set(threading.enumerate())
    job = await bash.call({"command": "set -m; sleep 60 & echo $!"})
    readers = [thread for thread in set(threading.enumerate()) - threads if "_read" in thread.name]
    try:
        with anyio.fail_after(10):
            await aclose_runnable_tool(bash)
    finally:
        os.kill(int(job), signal.SIGKILL)

    assert len(readers) == 1
    await anyio.to_thread.run_sync(readers[0].join, 5)
    assert not readers[0].is_alive()


async def test_bash_process_that_survives_the_kill_can_still_print(bash: Any, tmp_path: Path) -> None:
    command = 'set -m; : >"made_$(sleep 3; echo log >&2; echo all)" & wait'

    await result_of(bash, command=command, timeout_ms=200)

    with anyio.fail_after(10):
        while not (made := [path.name for path in tmp_path.glob("made_*")]):
            await anyio.sleep(0.01)
    assert made == ["made_all"]


async def test_bash_does_not_get_credentials_in_any_letter_case(bash: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-key")
    monkeypatch.setenv("anthropic_api_key", "fake-key")
    monkeypatch.setenv("KEPT", "kept")

    assert await bash.call({"command": 'echo "[$ANTHROPIC_API_KEY$anthropic_api_key] $KEPT"'}) == "[] kept"


def saved_path(output: str) -> Path:
    match = re.search(r" saved to: (/.*) — ", output)
    assert match, output[-200:]
    return Path(match[1])


def test_bash_saved_output_file_creation_failure_removes_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = BashSession.__new__(BashSession)
    session._saved_output_dir = None
    session._stale_saved_output_dirs = []
    monkeypatch.setattr("anthropic.lib.tools.agent_toolset.tempfile.gettempdir", lambda: str(tmp_path))

    def fail_to_create_file(**_kwargs: object) -> None:
        raise OSError("too many open files")

    monkeypatch.setattr("anthropic.lib.tools.agent_toolset.tempfile.NamedTemporaryFile", fail_to_create_file)
    with pytest.raises(OSError, match="too many open files"):
        session._replace_saved_output()

    assert session._saved_output_dir is None
    assert not list(tmp_path.glob("bash-output-*"))


def test_bash_saved_output_cleanup_retries_directories(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    session = BashSession.__new__(BashSession)
    session._saved_output_dir = tmp_path / "bash-output-old"
    session._stale_saved_output_dirs = []
    session._saved_output_dir.mkdir()
    (session._saved_output_dir / "output.txt").write_text("saved output")
    real_rmtree = shutil.rmtree
    fail_first_removal = True

    def leave_directory_once(path: str | os.PathLike[str], *, ignore_errors: bool = False) -> None:
        nonlocal fail_first_removal
        if fail_first_removal:
            fail_first_removal = False
            return
        real_rmtree(path, ignore_errors=ignore_errors)

    monkeypatch.setattr("anthropic.lib.tools.agent_toolset.shutil.rmtree", leave_directory_once)
    stale_directory = session._saved_output_dir
    session._remove_saved_output()

    assert session._saved_output_dir is None
    assert session._stale_saved_output_dirs == [stale_directory]
    assert stale_directory.exists()

    session._remove_saved_output()

    assert session._stale_saved_output_dirs == []
    assert not stale_directory.exists()


def test_bash_failed_output_save_removes_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    session = BashSession.__new__(BashSession)
    session._saved_output_dir = None
    session._stale_saved_output_dirs = []
    monkeypatch.setattr("anthropic.lib.tools.agent_toolset.tempfile.gettempdir", lambda: str(tmp_path))

    def fail_after_partial_write() -> Iterator[str]:
        yield "partial output"
        raise OSError("file size limit exceeded")

    assert _save_output(session._replace_saved_output, fail_after_partial_write(), session._remove_saved_output) == ""

    assert session._saved_output_dir is None
    assert not list(tmp_path.glob("bash-output-*"))


SEQ = "".join(f"{n}\n" for n in range(1, 50_001))


@pytest.mark.parametrize(
    ("command", "whole", "kept"),
    [
        ("seq 50000; echo err >&2", f"{SEQ}\nerr\n", 30_000),
        ("seq 50000; echo err >&2; false", f"err\n\n{SEQ}", 30_000),
        ("seq 50000 >&2; echo out", f"out\n\n{SEQ}", 30_000),
        ("seq 50000 >&2; echo out; exit 1", f"{SEQ}\nout\n", 30_000),
        ("seq 50000 >&2; seq 50000 | tr 1 x; false", f"{SEQ}\n{SEQ.replace('1', 'x')}", 30_000),
        ("seq 50000; echo err >&2; sleep 60", f"err\n\ncommand timed out after 1s\n\n{SEQ}", 30_000),
        ("printf 'x%.0s' {1..29999}; printf y >&2", "x" * 29_999 + "\ny", 30_000),
        ("printf 'x%.0s' {1..29990}; yes '' | head -200", "x" * 29_990 + "\n" * 200, 30_000),
        ("printf '😀%.0s' {1..15001}", "😀" * 15_001, 15_000),
        ("printf x; printf '😀%.0s' {1..15000}", "x" + "😀" * 15_000, 15_000),
    ],
    ids=lambda value: str(value)[:40],
)
async def test_bash_long_output_is_cut_and_saved(bash: Any, command: str, whole: str, kept: int) -> None:
    output, _ = await result_of(bash, command=command, timeout_ms=1000)

    path = saved_path(output)
    cut_lines = 1 + whole[kept:].count("\n")
    assert output.removesuffix(f"\n{SHELL_GONE}") == (
        f"{whole[:kept]}\n\n... [{cut_lines} lines truncated] "
        f"Full output saved to: {path} — use read with view_range to read specific portions. ..."
    )
    assert path.read_text() == whole


async def test_bash_output_file_is_private_and_readable_until_close(bash: Any, ctx: AgentToolContext) -> None:
    path = saved_path(await bash.call({"command": "seq 50000; exit 0"}))

    await error_of(bash, command="true")
    assert (path.stat().st_mode & 0o777, path.parent.stat().st_mode & 0o777) == (0o600, 0o700)
    assert await beta_read_tool(ctx).call({"file_path": str(path), "view_range": [49_999, 50_000]}) == "49999\n50000"
    assert "49999" in str(await beta_grep_tool(ctx).call({"pattern": "^49999$", "path": str(path)}))
    relative = os.path.relpath(path, os.path.realpath(ctx.workdir))
    assert await beta_read_tool(ctx).call({"file_path": relative, "view_range": [1, 1]}) == "1"

    await aclose_runnable_tool(bash)
    assert not path.parent.exists()


@pytest.mark.parametrize("temp_dir_in_workdir", [False, True])
async def test_bash_output_file_is_only_readable(
    bash: Any, ctx: AgentToolContext, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, temp_dir_in_workdir: bool
) -> None:
    if temp_dir_in_workdir:
        monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    path = saved_path(await bash.call({"command": "seq 10000"}))
    (path.parent / "link").symlink_to("/etc/passwd")
    (tmp_path / "other").mkdir()

    await error_of(beta_write_tool(ctx), file_path=str(path), content="")
    await error_of(beta_write_tool(ctx), file_path=str(path.parent / "new"), content="")
    await error_of(beta_edit_tool(ctx), file_path=str(path), old_string="9999", new_string="")
    assert "outside" in await error_of(beta_read_tool(ctx), file_path=str(path.parent / "link"))
    other_ctx = AgentToolContext(workdir=tmp_path / "other")
    assert "outside" in await error_of(beta_read_tool(other_ctx), file_path=str(path), view_range=[1, 1])


async def test_bash_output_directory_replaced_by_a_symlink_is_not_readable(
    bash: Any, ctx: AgentToolContext, tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    outside = tmp_path_factory.mktemp("outside")
    (outside / "secret").write_text("secret")
    replaced = outside.with_suffix(".link")
    replaced.symlink_to(outside)
    monkeypatch.setattr("tempfile.mkdtemp", lambda **_: str(replaced))  # type: ignore[arg-type]

    assert saved_path(await bash.call({"command": "seq 50000"})).parent == replaced

    for path in (replaced / "secret", outside / "secret"):
        assert "outside the" in await error_of(beta_read_tool(ctx), file_path=str(path))
        assert "outside the" in await error_of(beta_grep_tool(ctx), pattern="secret", path=str(path))


async def test_bash_output_directory_replaced_by_a_symlink_does_not_block_writes(
    bash: Any, ctx: AgentToolContext, tmp_path: Path
) -> None:
    directory = saved_path(await bash.call({"command": "seq 50000"})).parent
    await bash.call({"command": f"rm -r {directory}; ln -s {tmp_path} {directory}"})

    await beta_write_tool(ctx).call({"file_path": "new", "content": "kept"})
    await aclose_runnable_tool(bash)

    assert not directory.is_symlink()
    assert (tmp_path / "new").read_text() == "kept"


@pytest.mark.parametrize("restart", [False, True])
async def test_bash_keeps_only_the_latest_output_file(bash: Any, restart: bool) -> None:
    first = saved_path(await bash.call({"command": "seq 50000"}))
    second = saved_path(await bash.call({"command": "seq 50000", "restart": restart}))

    assert (first.parent.exists(), second.exists()) == (False, True)


@pytest.mark.skipif(sys.platform == "win32", reason="bash session requires /bin/bash")
async def test_bash_close_during_a_command_leaves_no_output_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    s = await BashSession.start(tmp_path)

    async with anyio.create_task_group() as tg:
        tg.start_soon(s.exec, "seq 50000; sleep 60")
        await anyio.sleep(0.3)
        await s.close()

    assert os.listdir(tmp_path) == []


@pytest.mark.parametrize("command", ["printf x; yes é | head -c 39999999", "yes é | head -c 39999999 >&2"])
async def test_bash_output_file_is_bounded(bash: Any, command: str) -> None:
    output = await bash.call({"command": command})

    assert "... [13318335 lines truncated] First 32 MiB of output saved to: " in output
    assert len(saved_path(output).read_text().encode()) == 32 * 1024 * 1024 - 1


async def test_bash_long_output_is_cut_when_it_cannot_be_saved(bash: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("tempfile.tempdir", "/nonexistent")

    output = await bash.call({"command": "seq 50000"})

    assert output == f"{SEQ[:30_000]}\n\n... [43780 lines truncated] ..."


async def test_bash_removes_an_output_file_that_could_not_be_completed(
    bash: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path / "late"))

    output = await bash.call({"command": "seq 50000; sleep 0.3; mkdir late"})

    assert output.endswith(" lines truncated] ...")
    assert list(tmp_path.rglob("*.txt")) == []


@needs_pydantic_v2
async def test_read_through_symlink_escape_is_rejected(tmp_path: Path) -> None:
    """resolve_path realpaths, so a symlink that escapes the workdir is caught."""
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("secret")
    work = tmp_path / "work"
    work.mkdir()
    (work / "escape").symlink_to(outside)
    env = AgentToolContext(workdir=str(work))
    with pytest.raises(ToolError, match="outside the session's working directory"):
        await beta_read_tool(env).call({"file_path": "escape/secret.txt"})


@needs_pydantic_v2
@needs_symlinks
async def test_read_symlink_loop_is_rejected(tmp_path: Path) -> None:
    work = _symlink_fixture(tmp_path)
    env = AgentToolContext(workdir=str(work))
    with pytest.raises(ToolError) as exc_info:
        await beta_read_tool(env).call({"file_path": "loop_a"})
    assert str(exc_info.value) == 'read: path "loop_a": too many levels of symbolic links'
    for p in ("loop_a/../evil_link", "L"):
        with pytest.raises(ToolError) as exc_info:
            await beta_read_tool(env).call({"file_path": p})
        assert "SECRET" not in str(exc_info.value)


@needs_pydantic_v2
@needs_symlinks
async def test_write_under_symlink_loop_creates_nothing(tmp_path: Path) -> None:
    work = _symlink_fixture(tmp_path)
    before = sorted(os.listdir(work))
    env = AgentToolContext(workdir=str(work))
    with pytest.raises(ToolError, match="too many levels of symbolic links"):
        await beta_write_tool(env).call({"file_path": "loop_a/child.txt", "content": "x"})
    assert sorted(os.listdir(work)) == before


@needs_pydantic_v2
@needs_symlinks
async def test_write_through_dangling_symlink_inside_workdir(tmp_path: Path) -> None:
    """A dangling link whose target is inside the workdir is followed: the
    target and its missing parent directory are created."""
    env = AgentToolContext(workdir=str(tmp_path))
    (tmp_path / "d").symlink_to(tmp_path / "newdir" / "f.txt")
    await beta_write_tool(env).call({"file_path": "d", "content": "via link"})
    assert (tmp_path / "newdir" / "f.txt").read_text() == "via link"


def _missing_target_fixture(tmp_path: Path) -> Path:
    """Workdir with two links to `deep/t`, which doesn't exist. With `..`
    collapsed by name, both targets read as `t`, whose entries link outside."""
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("SECRET")
    work = tmp_path / "work"
    (work / "deep" / "dir").mkdir(parents=True)
    (work / "s").symlink_to("deep/dir")
    (work / "deep" / "dir" / "relative").symlink_to("../t")
    (work / "spelled").symlink_to("s/../t")
    (work / "t").mkdir()
    (work / "t" / "leaf").symlink_to(outside / "secret.txt")
    (work / "t" / "d").symlink_to(outside)
    return work


@needs_pydantic_v2
@needs_symlinks
@pytest.mark.parametrize(
    ("make_tool", "tool_input"),
    [
        (beta_read_tool, {"file_path": "spelled/leaf"}),
        (beta_read_tool, {"file_path": "spelled/d/secret.txt"}),
        (beta_edit_tool, {"file_path": "spelled/leaf", "old_string": "SECRET", "new_string": "x"}),
        (beta_edit_tool, {"file_path": "spelled/d/secret.txt", "old_string": "SECRET", "new_string": "x"}),
        (beta_write_tool, {"file_path": "spelled/leaf", "content": "x"}),
        (beta_write_tool, {"file_path": "spelled/d/new.txt", "content": "x"}),
        (beta_write_tool, {"file_path": "spelled/d/missing/new.txt", "content": "x"}),
        (beta_grep_tool, {"pattern": "SECRET", "path": "spelled/leaf"}),
        (beta_grep_tool, {"pattern": "SECRET", "path": "spelled/d"}),
        (beta_glob_tool, {"pattern": "*", "path": "spelled/d"}),
    ],
)
async def test_symlink_escape_after_dangling_symlink_is_rejected(
    tmp_path: Path, make_tool: Any, tool_input: dict[str, str]
) -> None:
    env = AgentToolContext(workdir=str(_missing_target_fixture(tmp_path)))

    with pytest.raises(ToolError, match="outside the session's working directory"):
        await make_tool(env).call(tool_input)

    assert os.listdir(tmp_path / "outside") == ["secret.txt"]
    assert (tmp_path / "outside" / "secret.txt").read_text() == "SECRET"


@needs_pydantic_v2
@needs_symlinks
@pytest.mark.parametrize("rest", ["leaf", "d/new.txt"])
async def test_write_resolves_dangling_symlink_from_its_real_directory(tmp_path: Path, rest: str) -> None:
    work = _missing_target_fixture(tmp_path)
    env = AgentToolContext(workdir=str(work))

    await beta_write_tool(env).call({"file_path": f"s/relative/{rest}", "content": "x"})

    assert (work / "deep" / "t" / rest).read_text() == "x"
    assert os.listdir(tmp_path / "outside") == ["secret.txt"]
    assert (tmp_path / "outside" / "secret.txt").read_text() == "SECRET"


@needs_pydantic_v2
@needs_symlinks
@pytest.mark.parametrize("rest", ["leaf", "d/secret.txt"])
async def test_read_resolves_dangling_symlink_from_its_real_directory(tmp_path: Path, rest: str) -> None:
    env = AgentToolContext(workdir=str(_missing_target_fixture(tmp_path)))

    with pytest.raises(ToolError, match="no such file or directory"):
        await beta_read_tool(env).call({"file_path": f"s/relative/{rest}"})


@needs_pydantic_v2
@needs_symlinks
async def test_read_follows_symlink_chain_inside_workdir(tmp_path: Path) -> None:
    (tmp_path / "real.txt").write_text("payload")
    (tmp_path / "c2").symlink_to("real.txt")
    (tmp_path / "c1").symlink_to("c2")
    (tmp_path / "c0").symlink_to("c1")
    env = AgentToolContext(workdir=str(tmp_path))
    assert await beta_read_tool(env).call({"file_path": "c0"}) == "payload"


@needs_pydantic_v2
async def test_write_creates_deeply_nested_missing_directories(tmp_path: Path) -> None:
    """Missing path components are not symlink hops, so any depth is allowed."""
    env = AgentToolContext(workdir=str(tmp_path))
    rel = "/".join(f"d{i}" for i in range(50)) + "/f.txt"
    await beta_write_tool(env).call({"file_path": rel, "content": "deep"})
    assert (tmp_path / rel).read_text() == "deep"


@needs_pydantic_v2
async def test_read_under_unreadable_directory_reports_permission_denied(tmp_path: Path) -> None:
    if os.name != "posix":
        pytest.skip("chmod semantics only apply on POSIX")
    if os.geteuid() == 0:
        pytest.skip("root bypasses POSIX mode bits")
    noperm = tmp_path / "noperm"
    noperm.mkdir()
    noperm.chmod(0)
    env = AgentToolContext(workdir=str(tmp_path))
    try:
        with pytest.raises(ToolError) as exc_info:
            await beta_read_tool(env).call({"file_path": "noperm/x"})
    finally:
        noperm.chmod(0o700)
    assert str(exc_info.value) == 'read: path "noperm/x": permission denied'


@needs_pydantic_v2
async def test_glob_rejects_dotdot_pattern(tmp_path: Path) -> None:
    """`Path.glob` honours literal `..` segments — the tool must reject a
    pattern that would walk out of the workdir before it ever runs."""
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("secret")
    work = tmp_path / "work"
    work.mkdir()
    env = AgentToolContext(workdir=str(work))
    with pytest.raises(ToolError, match=r"\.\."):
        await beta_glob_tool(env).call({"pattern": "../outside/*.txt"})


@needs_pydantic_v2
async def test_glob_post_filters_symlink_escape(tmp_path: Path) -> None:
    """A symlink traversed mid-pattern must not let a glob result escape the workdir."""
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("secret")
    work = tmp_path / "work"
    work.mkdir()
    (work / "escape").symlink_to(outside)
    env = AgentToolContext(workdir=str(work))
    res = await beta_glob_tool(env).call({"pattern": "escape/*.txt"})
    assert res == "no matches"


@needs_pydantic_v2
@needs_symlinks
async def test_glob_drops_matches_that_cannot_be_canonicalised(tmp_path: Path) -> None:
    work = _symlink_fixture(tmp_path)
    (work / "ok.txt").write_text("ok")
    env = AgentToolContext(workdir=str(work))
    res = await beta_glob_tool(env).call({"pattern": "*"})
    assert isinstance(res, str)
    assert [Path(line).name for line in res.splitlines()] == ["ok.txt"]


@needs_pydantic_v2
async def test_grep_skips_symlinked_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The fallback walker must not read through a symlink that escapes the workdir."""
    secret = tmp_path / "secret.txt"
    secret.write_text("TOPSECRET")
    work = tmp_path / "work"
    work.mkdir()
    (work / "leak").symlink_to(secret)
    (work / "real.txt").write_text("ordinary\n")
    env = AgentToolContext(workdir=str(work))
    monkeypatch.setattr("shutil.which", lambda _name: None)  # type: ignore[arg-type]
    res = await beta_grep_tool(env).call({"pattern": "TOPSECRET"})
    assert res == "no matches"


@needs_pydantic_v2
@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="needs FIFOs")
async def test_grep_without_rg_reads_only_regular_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "x.txt").write_text("needle\n")
    os.mkfifo(tmp_path / "pipe")
    monkeypatch.setenv("PATH", "")
    # Holding both ends open lets a reader in, so reading the FIFO fails this test rather than hanging it.
    pipe = os.open(tmp_path / "pipe", os.O_RDWR | os.O_NONBLOCK)
    try:
        os.write(pipe, b"needle\n" * 100)
        res = await beta_grep_tool(AgentToolContext(workdir=str(tmp_path))).call({"pattern": "needle"})
        assert res == f"{tmp_path.resolve() / 'x.txt'}:1:needle"
        assert os.read(pipe, 1024) == b"needle\n" * 100
    finally:
        os.close(pipe)


@needs_pydantic_v2
@needs_symlinks
async def test_grep_ignores_the_ripgrep_config_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    secret = tmp_path / "secret.txt"
    secret.write_text("TOPSECRET")
    work = tmp_path / "work"
    work.mkdir()
    (work / "leak").symlink_to(secret)
    config = tmp_path / "ripgreprc"
    config.write_text("--follow\n")
    monkeypatch.setenv("RIPGREP_CONFIG_PATH", str(config))
    res = await beta_grep_tool(AgentToolContext(workdir=str(work))).call({"pattern": "TOPSECRET"})
    assert res == "no matches"


@needs_pydantic_v2
@pytest.mark.skipif(sys.platform == "win32", reason="the stand-in rg is a shell script")
async def test_grep_passes_no_config_to_rg(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    rg = tmp_path / "bin" / "rg"
    rg.parent.mkdir()
    rg.write_text("#!/bin/sh\nprintf '%s\\n' \"$@\"\n")
    rg.chmod(0o755)
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.setenv("PATH", str(rg.parent))
    res = await beta_grep_tool(AgentToolContext(workdir=str(work))).call({"pattern": "x"})
    args = str(res).splitlines()
    assert "--no-config" in args[: args.index("-e")]


@needs_pydantic_v2
async def test_file_tools_confinement_matrix(tmp_path: Path) -> None:
    """The full path policy through the real tools: the workdir works, a memory
    folder mounted outside it works, a read-only memory folder reads but
    refuses writes, and everywhere else is refused."""
    work = tmp_path / "work"
    work.mkdir()
    mount = tmp_path / "mnt" / "notes"
    mount.mkdir(parents=True)
    ro = tmp_path / "mnt" / "facts"
    ro.mkdir(parents=True)
    (ro / "facts.md").write_text("immutable")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("secret")

    env = AgentToolContext(workdir=str(work), allowed_roots=[mount, ro], read_only_roots=[ro.resolve()])
    read = beta_read_tool(env)
    write = beta_write_tool(env)
    edit = beta_edit_tool(env)

    await write.call({"file_path": "w.txt", "content": "in workdir"})
    assert (work / "w.txt").read_text() == "in workdir"

    await write.call({"file_path": str(mount / "note.md"), "content": "remembered"})
    assert await read.call({"file_path": str(mount / "note.md")}) == "remembered"
    await edit.call({"file_path": str(mount / "note.md"), "old_string": "remembered", "new_string": "edited"})
    assert (mount / "note.md").read_text() == "edited"

    assert await read.call({"file_path": str(ro / "facts.md")}) == "immutable"
    with pytest.raises(ToolError, match="read-only"):
        await write.call({"file_path": str(ro / "facts.md"), "content": "x"})
    with pytest.raises(ToolError, match="read-only"):
        await edit.call({"file_path": str(ro / "facts.md"), "old_string": "immutable", "new_string": "x"})
    assert (ro / "facts.md").read_text() == "immutable"

    with pytest.raises(ToolError, match="outside the session's working directory and its other permitted directories"):
        await read.call({"file_path": str(outside / "secret.txt")})
    with pytest.raises(ToolError, match="outside the session's working directory and its other permitted directories"):
        await write.call({"file_path": str(outside / "new.txt"), "content": "x"})
    assert not (outside / "new.txt").exists()


@needs_pydantic_v2
async def test_glob_and_grep_reach_an_allowed_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    work = tmp_path / "work"
    work.mkdir()
    mount = tmp_path / "mnt" / "notes"
    mount.mkdir(parents=True)
    (mount / "note.md").write_text("remembered fact")
    env = AgentToolContext(workdir=str(work), allowed_roots=[mount])

    res = await beta_glob_tool(env).call({"pattern": "*.md", "path": str(mount)})
    assert res == str(mount / "note.md")

    monkeypatch.setattr("shutil.which", lambda _name: None)  # type: ignore[arg-type]
    res = await beta_grep_tool(env).call({"pattern": "remembered", "path": str(mount)})
    assert isinstance(res, str)
    assert "note.md" in res


def test_a_symlinked_read_only_root_still_refuses_writes(tmp_path: Path) -> None:
    """allowed_roots entries resolve at check time, so read_only_roots must
    too — the same symlinked path must not grant access on one side while
    its write protection misses on the other."""
    if sys.platform == "win32":
        pytest.skip("symlinks need privileges on windows")
    work = tmp_path / "work"
    work.mkdir()
    real = tmp_path / "real-store"
    real.mkdir()
    link = tmp_path / "link-store"
    link.symlink_to(real)
    env = AgentToolContext(workdir=str(work), allowed_roots=[link], read_only_roots=[link])

    target = resolve_path(env, str(link / "note.md"))
    assert target == real / "note.md"
    with pytest.raises(ToolError, match="read-only"):
        _reject_read_only(env, target, op="write", file_path=str(link / "note.md"))
