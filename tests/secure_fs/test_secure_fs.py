from __future__ import annotations

import os
import sys
import json
import stat
import time
import errno
import shutil
import asyncio
from typing import Any
from pathlib import Path
from functools import partial
from contextlib import ExitStack, contextmanager
from unittest.mock import patch
from collections.abc import Callable, Generator, AsyncIterator

import anyio
import pytest

from anthropic import _secure_fs as S

from .flavors import Flavor, Handle, as_async
from .run_case import mode_of, run_case, snapshot, open_descriptors

TABLE: Any = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))

NONE: Any = {"max_entries": None, "max_total_bytes": None}
TEMP_PREFIX = ".secure-fs-tmp-"

# The tests need fifos, mode bits and names that are not UTF-8, and have only been run on Linux.
pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="has only been run on Linux")

trust = S.TrustedPath.trust


@pytest.mark.parametrize("case", TABLE["cases"], ids=lambda case: case["name"])
def test_case(case: Any, flavor: Flavor, monkeypatch: pytest.MonkeyPatch) -> None:
    unmet = [
        *(["not-root-user"] if os.geteuid() == 0 else []),
        *(["anchored-lookup", "anchored-times"] if flavor.lookup == "portable" else ["portable-lookup"]),
    ]
    for need in case.get("requires", []):
        if need in unmet:
            pytest.skip("needs " + need)

    run_case(case, TABLE["fixtures"], flavor, monkeypatch)


def test_a_config_file_that_the_root_user_owns_is_read() -> None:
    try:
        st = os.stat("/etc/hostname")
    except OSError:
        pytest.skip("no /etc/hostname")
    if not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
        pytest.skip("no /etc/hostname that only the root user can write")

    assert S.read_config_file(trust(Path("/etc/hostname"))) == Path("/etc/hostname").read_bytes()


@pytest.mark.parametrize(("reader", "expected"), [("another user", "insecure-permissions"), ("the root user", "ok")])
def test_a_config_file_that_someone_else_owns(
    reader: str, expected: str, base: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner = os.geteuid()
    if owner == 0 and reader != "the root user":
        pytest.skip("a file that the root user owns is fine for everyone")
    Path(base + "/config").touch(0o644)
    monkeypatch.setattr(os, "geteuid", lambda: 0 if reader == "the root user" else owner + 1)

    assert outcome(partial(S.read_config_file, trust(base + "/config"))) == expected


def test_a_not_found_that_the_block_of_read_stream_raises_does_not_mean_that_there_is_no_file(root: Handle) -> None:
    raised = S.SecureFSError("not-found", "elsewhere")

    with pytest.raises(S.SecureFSError) as caught:
        root.read_stream("a.txt", raising=raised)

    assert caught.value is raised


def test_what_path_for_subprocess_returns_is_no_trusted_path(root: Handle, base: str) -> None:
    found = root.path_for_subprocess("")

    assert found.value == base + "/root"
    with pytest.raises(AttributeError):
        S.Root.at(found, replaced_files="owner-only")


# No type checker looks at a name that was parsed from JSON. The list is ".." as bytes.
@pytest.mark.parametrize("name", [46, True, None, [46, 46], {}], ids=repr)
def test_as_a_name_or_a_path_is_a_mistake_in_the_program_and_nothing_is_touched(
    name: Any, root: Handle, flavor: Flavor, base: str
) -> None:
    before = snapshot(os.fsencode(base))

    for call in (
        partial(root.ensure_root, name),
        partial(root.create_root, name),
        partial(root.write_tree, name, [], **NONE),
        partial(root.write_tree, "no-string", [S.TreeDir(name)], **NONE),
        partial(trust(base + "/root").child, name),
        partial(root.read, name, max_bytes=1000),
        partial(root.read_stream, name),
        partial(root.stat, name),
        partial(root.collect, name),
        partial(root.write, name, "x", if_exists="refuse"),
        partial(root.remove, name),
        partial(root.remove_tree, name),
        partial(root.rename, name, "no-string"),
        partial(root.rename, "a.txt", name),
        partial(root.path_for_subprocess, name),
        partial(flavor.locate, [trust(base + "/root")], name, replaced_files="owner-only"),
    ):
        with pytest.raises((TypeError, AttributeError)):
            call()

    assert snapshot(os.fsencode(base)) == before


def test_read_only_a_path_through_a_link_whose_target_is_not_valid_utf8_refuses_every_change(
    root: Handle, base: str
) -> None:
    os.symlink(b"./", os.fsencode(base) + b"/root/\xc3\x28")
    os.symlink(b"\xc3\x28", base + "/root/to-odd")
    guarded = root.with_read_only([trust(base + "/root/to-odd")])

    outcomes = [
        outcome(partial(guarded.write, "unrelated", "X", if_exists="replace")),
        outcome(partial(guarded.ensure_root, "unrelated")),
        outcome(partial(guarded.read, "a.txt", max_bytes=1000)),
        outcome(partial(guarded.read, "to-odd/a.txt", max_bytes=1000)),
        # A string holds any bytes here, so the link is followed.
        outcome(partial(S.inside_any, [trust(base + "/root/to-odd")])),
    ]

    assert outcomes == ["read-only", "read-only", "ok", "invalid-path", "ok"]
    assert not os.path.exists(base + "/root/unrelated")
    assert S.inside_any([trust(base + os.fsdecode(b"/\xffABC"))])(base + os.fsdecode(b"/\xffabc/x"))


def test_remove_tree_an_entry_that_someone_else_removes_first_is_no_failure_and_the_rest_goes(
    root: Handle, base: str
) -> None:
    Path(base + "/root/d/g").touch()

    def remove_first(op: str, args: tuple[Any, ...], _: int) -> None:
        if op == "stat" and os.path.basename(args[0]) == "f":
            Path(base + "/root/d/f").unlink(missing_ok=True)

    with with_calls(remove_first):
        root.remove_tree("d")

    assert not os.path.exists(base + "/root/d")


def test_the_temporary_file_of_a_replacing_write_is_owner_only_until_it_has_the_old_mode(
    root: Handle, base: str
) -> None:
    os.chmod(base + "/root/d/f", 0o664)
    seen: list[str] = []

    def look(op: str, _: object, __: int) -> None:
        if op in ("fchmod", "write"):
            [temp] = [name for name in os.listdir(base + "/root/d") if name.startswith(TEMP_PREFIX)]
            seen.append(f"{op} {mode_of(os.lstat(f'{base}/root/d/{temp}'))}")

    with with_calls(look):
        root.write("d/f", "y", if_exists="replace")

    assert seen == ["fchmod 600", "write 664"]
    assert mode_of(os.lstat(base + "/root/d/f")) == "664"


@pytest.mark.parametrize(
    ("op", "number"),
    [
        ("fsync", errno.EINVAL),
        ("fsync", errno.ENOTSUP),
        ("fsync", errno.EOPNOTSUPP),
        ("fsync", errno.ENOSYS),
        ("fchmod", errno.ENOTSUP),
    ],
)
def test_a_disk_that_cannot_do_a_step_is_written_all_the_same(op: str, number: int, root: Handle, base: str) -> None:
    os.chmod(base + "/root/a.txt", 0o644)

    with with_calls(failing(op, number)):
        root.write("a.txt", "new", if_exists="replace")

    assert Path(base + "/root/a.txt").read_text() == "new"


@pytest.mark.parametrize(("op", "number"), [("fsync", errno.EIO), ("write", errno.ENOSPC), ("replace", errno.EIO)])
def test_a_replacing_write_that_fails_leaves_the_old_file_and_nothing_else(
    op: str, number: int, root: Handle, base: str
) -> None:
    before, open_before = snapshot(os.fsencode(base)), open_descriptors(base)

    with with_calls(failing(op, number)):
        failed = outcome(partial(root.write, "a.txt", "new", if_exists="replace"))

    assert failed == "io " + errno.errorcode[number]
    assert [snapshot(os.fsencode(base)), open_descriptors(base)] == [before, open_before]


# Each call of the module, with the entry of root/d that it is about.
OPS: dict[str, tuple[str, Callable[[Handle], object]]] = {
    "read": ("f", lambda root: root.read("d/f", max_bytes=1000)),
    "read_stream": ("f", lambda root: root.read_stream("d/f")),
    "stat": ("f", lambda root: root.stat("d/f")),
    "walk, skip": ("t", lambda root: root.collect("d", if_unlistable="skip")),
    "walk, refuse": ("t", lambda root: root.collect("d", if_unlistable="refuse")),
    "write, refuse": ("w", lambda root: root.write("d/w", "DATA", if_exists="refuse")),
    "write, replace": ("g", lambda root: root.write("d/g", "DATA", if_exists="replace")),
    "remove": ("h", lambda root: root.remove("d/h")),
    "remove_tree": ("t", lambda root: root.remove_tree("d/t")),
    "rename, from": ("m", lambda root: root.rename("d/m", "got")),
    "rename, to": ("n", lambda root: root.rename("top", "d/n")),
    "create_root": ("c", lambda root: root.ensure_root("d").create_root("c")),
    "ensure_root": ("e", lambda root: root.ensure_root("d").ensure_root("e").ensure_root("e")),
    "write_tree": (
        "i",
        lambda root: root.ensure_root("d").write_tree(
            "i", [S.TreeFile("a/b", True, "DATA"), S.TreeFile("c", False, "DATA")], **NONE
        ),
    ),
    "destroy": ("o", lambda root: root.ensure_root("d").create_root("o").destroy()),
    "path_for_subprocess": ("f", lambda root: root.path_for_subprocess("d/f") and None),
}


@pytest.mark.parametrize(
    ("swapped", "name"),
    [
        (swapped, name)
        for swapped in ("the parent", "the entry", "the temporary name")
        for name in OPS
        if swapped != "the temporary name" or name in ("write, replace", "write_tree")
    ],
)
def test_a_link_that_leaves_put_there_right_before_any_one_os_call(swapped: str, name: str, base: str) -> None:
    """The portable lookup holds nothing in place, so there a swapped directory wins."""
    entry, run = OPS[name]
    dir, parent, outside = base + "/root", base + "/root/d", base + "/outside"
    root = Handle(S.Root.at(trust(dir), replaced_files="keep-permissions"), None)

    def fill(dir: str, tag: str) -> None:
        os.makedirs(dir + "/t/u")
        for name in ("f", "g", "h", "m", "t/u/x"):
            Path(f"{dir}/{name}").write_text(tag)

    def renew() -> None:
        shutil.rmtree(dir, ignore_errors=True)
        fill(parent, "inside")
        # A mode that nothing outside has, so a mode that was set outside shows.
        os.chmod(parent + "/g", 0o640)
        Path(dir + "/top").write_text("in")

    def swap_before(k: int, _: str, __: object, n: int) -> None:
        if n != k:
            return
        if swapped == "the parent":
            os.rename(parent, parent + ".was")
            return os.symlink("../outside", parent)
        temps = [name for name in os.listdir(parent) if name.startswith(TEMP_PREFIX)]
        for name in [entry] if swapped == "the entry" else temps:
            # A link to a directory where a directory stood. One to a file would only be ENOTDIR.
            alike = "t" if os.path.isdir(f"{parent}/{name}") else "f"
            if alike == "t":
                shutil.rmtree(f"{parent}/{name}")
            else:
                Path(f"{parent}/{name}").unlink(missing_ok=True)
            os.symlink("../../outside/" + (entry if swapped == "the entry" else alike), f"{parent}/{name}")

    fill(outside, "OUTSIDE")
    Path(outside + "/only-outside").touch()
    before, calls, wins = snapshot(os.fsencode(outside)), 0, list[int]()

    def count(_: str, __: object, n: int) -> None:
        nonlocal calls
        calls = n

    renew()
    open_before = open_descriptors(base)
    with with_calls(count):
        run(root)

    for k in range(1, calls + 1):
        renew()
        value = None
        with with_calls(partial(swap_before, k)):
            try:
                value = run(root)
            except S.SecureFSError:
                pass
        from_outside = any(mark in repr(value) for mark in ("OUTSIDE", "only-outside", f"size={len('OUTSIDE')},"))
        temp_left = swapped != "the temporary name" and TEMP_PREFIX in repr(snapshot(os.fsencode(dir)))
        if snapshot(os.fsencode(outside)) != before or temp_left or from_outside:
            wins.append(k)

    assert [wins, open_descriptors(base)] == [[], open_before]


async def test_what_read_stream_hands_over_can_seek(base: str) -> None:
    Path(base + "/f").write_text("abcd")

    with S.Root.at(trust(base), replaced_files="owner-only").read_stream("f") as opened:
        assert opened is not None
        file = opened.content
        blocking = [file.read(), file.seek(0), file.read(), file.seek(-2, os.SEEK_END), file.read()]
    async with S.AsyncRoot.at(trust(base), replaced_files="owner-only").read_stream("f") as opened:
        assert opened is not None
        file = opened.content
        awaited = [await file.read(), await file.seek(0), await file.read(), await file.seek(-2, 2), await file.read()]

    assert blocking == awaited == [b"abcd", 0, b"abcd", 2, b"cd"]


async def test_a_canceled_call_removes_what_it_wrote(base: str) -> None:
    Path(base + "/f").write_text("old")
    os.makedirs(base + "/d/e/g")
    root = S.AsyncRoot.at(trust(base), replaced_files="owner-only")

    async def stuck_stream() -> AsyncIterator[bytes]:
        yield b"new"
        await anyio.sleep_forever()

    async def stuck_entries() -> AsyncIterator[S.TreeEntry]:
        yield S.TreeFile("x/y", False, "c")
        await anyio.sleep_forever()

    async def stuck_visit(entry: S.Entry) -> S.Verdict:
        if entry.path == "d/e/g":
            await anyio.sleep_forever()
        return None

    async def stuck_reader() -> None:
        async with root.read_stream("f"):
            await anyio.sleep_forever()

    open_before = open_descriptors(base)

    for call in (
        lambda: root.write("f", S.AsyncStreamedData(stuck_stream(), None), if_exists="replace"),
        lambda: root.write("new", S.AsyncStreamedData(stuck_stream(), None), if_exists="refuse"),
        lambda: root.write_tree("t", stuck_entries(), **NONE),
        lambda: root.walk("", stuck_visit, if_unlistable="refuse", max_entries=None, max_depth=None),
        stuck_reader,
    ):
        with anyio.move_on_after(0.1) as scope:
            await call()
        assert scope.cancelled_caught

    assert [sorted(os.listdir(base)), Path(base + "/f").read_text(), open_descriptors(base)] == [
        ["d", "f"],
        "old",
        open_before,
    ]


async def test_a_call_that_asyncio_itself_cancels_ends_as_canceled_and_removes_what_it_wrote(base: str) -> None:
    Path(base + "/f").write_text("old")
    root = S.AsyncRoot.at(trust(base), replaced_files="owner-only")

    async def visit(_: S.Entry) -> S.Verdict:
        return None

    def slow(op: str, _: object, __: int) -> None:
        if op in ("write", "scandir"):
            time.sleep(0.2)

    open_before = open_descriptors(base)

    for call in (
        lambda: root.write("f", S.AsyncStreamedData(as_async([b"new"]), None), if_exists="replace"),
        lambda: root.write_tree("t", as_async([S.TreeFile("x", False, "c")]), **NONE),
        lambda: root.walk("", visit, if_unlistable="refuse", max_entries=None, max_depth=None),
    ):
        with with_calls(slow), pytest.raises(asyncio.TimeoutError):
            await asyncio.wait_for(call(), 0.05)

    assert [os.listdir(base), Path(base + "/f").read_text(), open_descriptors(base)] == [["f"], "old", open_before]


@pytest.mark.parametrize("kind", ["absolute", "relative", "child", "from_env"])
async def test_uploads_and_downloads_go_up_from_where_a_link_leads(
    kind: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "real/dir").mkdir(parents=True)
    (tmp_path / "link").symlink_to("real/dir")
    monkeypatch.setenv("SECURE_FS_FILE", "link/../f")
    monkeypatch.chdir(tmp_path)
    path = {
        "absolute": trust(tmp_path / "link/../f"),
        "relative": trust("link/../f"),
        "child": trust("link/..").child("f"),
        "from_env": S.TrustedPath.from_env("SECURE_FS_FILE"),
    }[kind]
    assert path is not None
    monkeypatch.chdir(tmp_path / "real/dir")

    S.write_download_file(path, [b"sync"], if_exists="replace")
    with S.open_upload_file(path) as file:
        assert file.read() == (tmp_path / "real/f").read_bytes() == b"sync"

    await S.async_write_download_file(path, as_async([b"async"]), if_exists="replace")
    async with await S.async_open_upload_file(path) as async_file:
        assert await async_file.read() == (tmp_path / "real/f").read_bytes() == b"async"


async def test_a_canceled_download_leaves_nothing_open(base: str) -> None:
    async def stuck_stream() -> AsyncIterator[bytes]:
        yield b"ab"
        await anyio.sleep_forever()

    open_before = open_descriptors(base)

    with anyio.move_on_after(0.1) as scope:
        await S.async_write_download_file(trust(base + "/saved"), stuck_stream(), if_exists="refuse")

    assert [scope.cancelled_caught, open_descriptors(base)] == [True, open_before]


async def test_a_visitor_can_await_the_root_it_is_walking(base: str) -> None:
    os.mkdir(base + "/a")
    Path(base + "/a/f").write_text("needle")
    Path(base + "/b").write_text("hay")
    root = S.AsyncRoot.at(trust(base), replaced_files="keep-permissions")
    hits: list[str] = []

    async def visit(entry: S.Entry) -> S.Verdict:
        if entry.kind == "file" and await root.read(entry.path, max_bytes=100) == b"needle":
            hits.append(entry.path)
        return None

    await root.walk("", visit, if_unlistable="skip", max_entries=None, max_depth=None)

    assert hits == ["a/f"]


def outcome(call: Callable[[], object]) -> str:
    """`ok`, or the code of the refusal, with its errno if it has one."""
    try:
        call()
    except S.SecureFSError as error:
        return f"{error.code} {error.errno}" if error.errno else error.code
    return "ok"


Before = Callable[[str, "tuple[Any, ...]", int], None]
OS_CALLS = (
    "open", "stat", "fstat", "scandir", "readlink", "mkdir", "unlink", "rmdir", "replace", "fsync", "fchmod", "read",
    "write",
)  # fmt: skip


@contextmanager
def with_calls(before: Before) -> Generator[None, None, None]:
    """Every file system call of the module goes through `os`. `before` runs right before each one.

    It can change the disk, or raise what the call is to fail with.
    """
    n = 0

    def hooked(op: str, real: Callable[..., Any]) -> Callable[..., Any]:
        def call(*args: Any, **kwargs: Any) -> Any:
            nonlocal n
            if sys._getframe(1).f_globals.get("__name__") == S.__name__:
                n += 1
                before(op, args, n)
            return real(*args, **kwargs)

        return call

    with ExitStack() as stack:
        for op in OS_CALLS:
            stack.enter_context(patch.object(os, op, hooked(op, getattr(os, op))))
        yield


def failing(op: str, number: int) -> Before:
    """The first call of `op` fails with the errno."""
    done = False

    def before(name: str, _: object, __: int) -> None:
        nonlocal done
        if name == op and not done:
            done = True
            raise OSError(number, "made up")

    return before
