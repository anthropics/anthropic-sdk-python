from __future__ import annotations

import re
import ast
import sys
import subprocess
from pathlib import Path

import pytest

SRC = Path(__file__).parent.parent / "src" / "anthropic"

# The files, below SRC, that may call the methods of `Path` themselves.
# `lib/_files.py` reads the directory that a caller picked, with every file and directory that it links to.
LET_OFF = ["_secure_fs.py", "_secure_process.py", "lib/_files.py"]

# ruff bans a class as a whole or not at all, so the calls that `Path` makes are known by their names. The names that
# other classes have too come with the number of arguments that `Path` takes.
ONLY_PATH_HAS = {
    "chmod", "exists", "glob", "hardlink_to", "is_file", "is_symlink", "iterdir", "lchmod", "lstat", "mkdir",
    "read_bytes", "read_text", "readlink", "rglob", "rmdir", "samefile", "symlink_to", "touch", "unlink", "write_bytes",
    "write_text",
}  # fmt: skip
OTHERS_HAVE_TOO = {"replace": 1, "resolve": 0, "stat": 0}

RAW_CALLS = """\
import os
import shutil  # banned
import subprocess  # banned
from os import stat as look  # banned
from os import kill as signal  # banned
from asyncio import subprocess as processes  # banned
from pathlib import Path, PurePath
from zipfile import ZipFile

open("x")  # banned
os.open("x", os.O_RDONLY)  # banned
os.system("x")  # banned
path.read_text()  # banned
path.open("rb")  # banned
path.stat()  # banned
ZipFile("x")  # banned

os.path.join("x", "y")
os.getpid()
PurePath("x")
Path("x").name
root.stat(path)
ZipFile(io.BytesIO(b"")).open(entry)
"""


def lines_refused_by_ruff_in(path: str) -> list[int]:
    ruff = [sys.executable, "-m", "ruff", "check", "--select=TID251,PTH123", "--output-format=concise", "--exit-zero"]
    found = subprocess.run(
        [*ruff, "--stdin-filename", path, "-"],
        input=RAW_CALLS,
        cwd=Path(__file__).parent.parent,
        capture_output=True,
        text=True,
        check=True,
    )
    return sorted({int(line) for line in re.findall(r"^[^:]+:(\d+):", found.stdout, re.MULTILINE)})


def lines_with_raw_calls(source: str) -> list[int]:
    return [node.lineno for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Call) and is_raw(node)]


def is_raw(call: ast.Call) -> bool:
    name = name_of(call)
    if name == "ZipFile":
        return [name_of(arg) for arg in call.args[:1]] != ["BytesIO"]
    if not isinstance(call.func, ast.Attribute):
        return False
    if name == "open":
        return all(isinstance(arg, ast.Constant) for arg in call.args)

    return name in ONLY_PATH_HAS or OTHERS_HAVE_TOO.get(name) == len(call.args)


def name_of(call: ast.expr) -> str:
    return ast.unparse(call.func).rpartition(".")[2] if isinstance(call, ast.Call) else ""


def test_only_the_files_let_off_make_raw_calls() -> None:
    raw = [
        f"{path.relative_to(SRC).as_posix()}:{line}"
        for path in SRC.rglob("*.py")
        if path.relative_to(SRC).as_posix() not in LET_OFF
        for line in lines_with_raw_calls(path.read_text(encoding="utf-8"))
    ]

    assert raw == [], "Use `_secure_fs` instead"


def test_refuses_the_lines_marked_banned_and_allows_the_others() -> None:
    banned = [i for i, line in enumerate(RAW_CALLS.splitlines(), 1) if line.endswith("# banned")]

    refused = {*lines_refused_by_ruff_in("src/anthropic/raw_calls.py"), *lines_with_raw_calls(RAW_CALLS)}
    assert sorted(refused) == banned


@pytest.mark.parametrize("own_file", ["_secure_fs.py", "_secure_process.py"])
def test_allows_them_in(own_file: str) -> None:
    assert lines_refused_by_ruff_in("src/anthropic/" + own_file) == []
