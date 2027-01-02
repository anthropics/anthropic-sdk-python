from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from anthropic.lib._files import async_files_from_dir, files_from_dir

pytestmark = pytest.mark.skipif(
    sys.platform == "win32", reason="creating symlinks requires elevated privileges on Windows"
)


def test_files_from_dir_stops_at_a_symlink_cycle(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("hello")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "b.txt").write_text("world")
    # A symlink back to the directory being collected used to recurse until the
    # OS refused to resolve the path.
    os.symlink(tmp_path, sub / "loop")

    files = files_from_dir(tmp_path)

    assert sorted(name for name, _ in files) == [f"{tmp_path.name}/a.txt", f"{tmp_path.name}/sub/b.txt"]


@pytest.mark.asyncio
async def test_async_files_from_dir_stops_at_a_symlink_cycle(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("hello")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "b.txt").write_text("world")
    os.symlink(tmp_path, sub / "loop")

    files = await async_files_from_dir(tmp_path)

    assert sorted(name for name, _ in files) == [f"{tmp_path.name}/a.txt", f"{tmp_path.name}/sub/b.txt"]


def test_files_from_dir_follows_a_symlinked_directory(tmp_path: Path) -> None:
    shared = tmp_path / "shared"
    shared.mkdir()
    (shared / "c.txt").write_text("shared")
    root = tmp_path / "root"
    root.mkdir()
    (root / "a.txt").write_text("hello")
    # A symlink that is not a cycle is still followed, as it was before.
    os.symlink(shared, root / "linked")

    files = files_from_dir(root)

    assert sorted(name for name, _ in files) == ["root/a.txt", "root/linked/c.txt"]
