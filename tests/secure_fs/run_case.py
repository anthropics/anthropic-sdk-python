"""Does what one case of `cases.json` says."""

from __future__ import annotations

import os
import re
import json
import stat
import shutil
import tempfile
import traceback
import subprocess
from typing import Any
from pathlib import Path
from contextlib import suppress
from urllib.parse import unquote_to_bytes
from collections.abc import Iterator

import pytest

from anthropic import _secure_fs as S

from .flavors import Flavor, Handle

Json = Any

TEMP_NAME = re.compile(r"\.secure-fs-tmp-[0-9a-f]{16}")


class Mismatch(Exception):
    pass


def show(value: object) -> str:
    text = json.dumps(value, default=str, ensure_ascii=False)
    return text[:300] + "..." if len(text) > 300 else text


def same(got: object, want: object, what: str) -> None:
    if got != want:
        raise Mismatch(f"{what}: expected {show(want)}, got {show(got)}")


def has_content(c: Json) -> bool:
    return "text" in c or "hex" in c


def bytes_of(c: Json) -> bytes:
    return (bytes.fromhex(c["hex"]) if "hex" in c else c.get("text", "").encode()) * c.get("times", 1)


def expect_bytes(got: bytes, want: Json, what: str) -> None:
    if got != bytes_of(want):
        raise Mismatch(f"{what}: expected {show(want)}, got {len(got)} bytes {got[:40]!r}")


def mode_of(st: os.stat_result) -> str:
    return f"{st.st_mode & 0o7777:o}"


def fill(value: Json, base: str) -> Json:
    """Replaces the placeholder in every string of a case."""
    return json.loads(json.dumps(value).replace("${BASE}", base))


def lstat_if_there(at: bytes) -> os.stat_result | None:
    try:
        return os.lstat(at)
    except FileNotFoundError:
        return None


def kind_at(st: os.stat_result | None) -> str:
    if st is None:
        return "missing"
    kinds = {stat.S_IFREG: "file", stat.S_IFDIR: "dir", stat.S_IFLNK: "link"}
    return kinds.get(stat.S_IFMT(st.st_mode), "other")


def snapshot(at: bytes) -> list[tuple[str, str]]:
    """Every entry at and below a path: its name, then its kind, mode, and content or link target."""
    out: list[tuple[str, str]] = []
    pending = [(at, ".")]
    while pending:
        at, shown = pending.pop()
        st = lstat_if_there(at)
        kind = kind_at(st)
        if st is None:
            out.append((shown, "missing"))
        elif kind == "link":
            out.append((shown, "link " + os.readlink(at).decode("latin-1")))
        elif kind == "file":
            out.append((shown, f"file {mode_of(st)} {Path(os.fsdecode(at)).read_bytes().hex()}"))
        elif kind == "other":
            out.append((shown, "other " + mode_of(st)))
        else:
            out.append((shown, "dir " + mode_of(st)))
            pending += [(at + b"/" + name, shown + "/" + name.decode("latin-1")) for name in os.listdir(at)]
    return sorted(out)


def make_dirs(at: bytes) -> None:
    # Not os.makedirs, which gives the mode to the last directory only.
    if not os.path.isdir(at):
        make_dirs(os.path.dirname(at))
        os.mkdir(at, 0o755)


class Sandbox:
    """The temp directory of one case, and what the runner itself does to the disk."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.monkeypatch = monkeypatch
        self.base = os.path.realpath(tempfile.mkdtemp(prefix="secure-fs-"))
        self.roots: dict[str, Handle] = {}
        self.planted: set[str] = set()  # temp names the case itself put there
        self.before: dict[str, list[tuple[str, str]]] = {}

    def at(self, relative: str) -> str:
        return self.base + "/" + relative

    def make(self, entry: Json) -> None:
        at = (
            os.fsencode(self.base + "/") + unquote_to_bytes(entry["rawPath"])
            if "rawPath" in entry
            else os.fsencode(self.at(entry["path"]))
        )
        make_dirs(at[: at.rindex(b"/")])
        if "path" in entry and TEMP_NAME.fullmatch(os.path.basename(entry["path"])):
            self.planted.add("./" + entry["path"])
        kind = entry["kind"]
        if kind == "link":
            return os.symlink(os.fsencode(entry["target"]), at)
        if kind == "hard-link":
            return os.link(os.fsencode(self.at(entry["target"])), at)
        if kind == "dir":
            make_dirs(at)
        elif kind == "file":
            Path(os.fsdecode(at)).write_bytes(bytes_of(entry))
        elif kind == "fifo":
            os.mkfifo(at)
        else:
            raise Mismatch("unknown kind " + show(entry))
        os.chmod(at, int(entry.get("mode", "755" if kind == "dir" else "644"), 8))

    def host(self, step: Json) -> None:
        what = step["host"]
        if what == "add":
            for entry in step["entries"]:
                self.make(entry)
        elif what == "remove":
            at = self.at(step["path"])
            shutil.rmtree(at) if os.path.isdir(at) and not os.path.islink(at) else os.unlink(at)
        elif what == "rename":
            os.rename(self.at(step["from"]), self.at(step["to"]))
        elif what == "chmod":
            os.chmod(self.at(step["path"]), int(step["mode"], 8))
        elif what == "umask":
            os.umask(int(step["mode"], 8))
        elif what == "set-env":
            self.monkeypatch.setenv(step["name"], step["value"])
        elif what == "unset-env":
            self.monkeypatch.delenv(step["name"], raising=False)
        else:
            raise Mismatch("unknown host step " + show(step))

    def during(self, steps: list[Json]) -> None:
        """What the runner's own code does in the middle of a call."""
        for step in steps:
            if "host" in step:
                self.host(step)
            else:
                for a in step["check"]:
                    self.check(a)

    def check(self, a: Json) -> None:
        at = self.at(a["path"])
        what = f"{a['path']} is {a['is']}"
        if a["is"] == "unchanged":
            return same(snapshot(os.fsencode(at)), self.before[a["path"]], what)
        st = lstat_if_there(os.fsencode(at))
        same(kind_at(st), a["is"], what)
        if "mode" in a:
            assert st is not None
            same(mode_of(st), a["mode"], "mode of " + a["path"])
        if has_content(a):
            expect_bytes(Path(at).read_bytes(), a, "content of " + a["path"])
        if "names" in a:
            same(sorted(os.listdir(at)), a["names"], "names in " + a["path"])
        if "target" in a:
            same(os.readlink(at), a["target"], "target of " + a["path"])

    def leftover_temp_names(self) -> list[str]:
        names = [name for name, _ in snapshot(os.fsencode(self.base))]
        return [name for name in names if TEMP_NAME.fullmatch(os.path.basename(name)) and name not in self.planted]

    def dispose(self) -> None:
        try:
            shutil.rmtree(self.base)
        except OSError:
            # A case can leave a directory with mode 0, and a broken module a tree too deep for rmtree's recursion.
            subprocess.run(["chmod", "-R", "u+rwx", self.base], check=True)
            subprocess.run(["rm", "-rf", self.base], check=True)


def from_utf16(units: str) -> str:
    """A string from its UTF-16 units in hex, for strings that JSON cannot be trusted to hold."""
    return bytes.fromhex(units).decode("utf-16-be", "surrogatepass")


def trusted(t: Json) -> S.TrustedPath | None:
    at: S.TrustedPath | None
    if "trust" in t:
        at = S.TrustedPath.trust(t["trust"])
    elif "fromEnv" in t:
        at = S.TrustedPath.from_env(t["fromEnv"])
    elif t.get("home"):
        at = S.TrustedPath.home()
    else:
        raise Mismatch("unknown trusted path " + show(t))
    for name in [*t.get("child", []), *map(from_utf16, t.get("childUtf16", []))]:
        assert at is not None
        at = at.child(name)
    return at


def surely(path: S.TrustedPath | None) -> S.TrustedPath:
    assert path is not None
    return path


def call(step: Json, flavor: Flavor, root: Handle | None, box: Sandbox) -> object:
    """Makes the call a step describes."""
    name = step["call"]
    if "pathUtf16" in step:
        step = {**step, "path": from_utf16(step["pathUtf16"])}
    if name == "trusted-path":
        return trusted(step["trusted"])
    if name == "root-at":
        return flavor.at(surely(trusted(step["dir"])), replaced_files=step["replacedFiles"])
    if name == "root-ensure":
        return flavor.ensure(surely(trusted(step["dir"])), replaced_files=step["replacedFiles"])
    if name == "locate":
        dirs = [surely(trusted(dir)) for dir in step["dirs"]]
        found, rest = flavor.locate(dirs, step["path"], replaced_files=step["replacedFiles"])
        if "as" in step:
            box.roots[step["as"]] = found
        return rest
    if name == "read-secret-file":
        return S.read_secret_file(surely(trusted(step["file"])))
    if name == "read-config-file":
        return S.read_config_file(surely(trusted(step["file"])))
    if name == "read-unchecked-file":
        return S.read_unchecked_file(surely(trusted(step["file"])))
    if name == "write-secret-file":
        return S.write_secret_file(surely(trusted(step["file"])), bytes_of(step))
    if name == "open-upload-file":
        return flavor.upload(surely(trusted(step["file"])))
    if name == "write-download-file":
        return flavor.download(surely(trusted(step["file"])), [bytes_of(step)], if_exists=step["ifExists"])
    if name == "inside-any":
        return S.inside_any([surely(trusted(dir)) for dir in step["dirs"]])(step["resolved"])
    if name == "name-accepted":
        return S.name_problem(step["name"], windows=step["windows"]) is None
    if name == "same-name":
        return S.fold_name(step["a"], windows=step["windows"]) == S.fold_name(step["b"], windows=step["windows"])

    assert root is not None
    if name == "read":
        return root.read(step["path"], max_bytes=step["maxBytes"])
    if name == "read-stream":
        return root.read_stream(step["path"], read=step.get("readChunks") is not False)
    if name == "stat":
        return root.stat(step["path"])
    if name == "walk":
        entries: list[S.Entry] = []

        def visit(entry: S.Entry) -> S.Verdict:
            entries.append(entry)
            if entry.path == step.get("duringAt"):
                box.during(step["during"])
            if entry.path == step.get("stopAt"):
                return "stop"
            return "skip" if entry.path in step.get("skipAt", []) else None

        root.walk(
            step["path"],
            visit,
            if_unlistable=step["ifUnlistable"],
            max_entries=step.get("maxEntries"),
            max_depth=step.get("maxDepth"),
        )
        return entries
    if name == "write":
        if "chunks" not in step:
            data = step["text"] * step.get("times", 1) if "text" in step else bytes_of(step)
            return root.write(step["path"], data, if_exists=step["ifExists"])

        def chunks() -> Iterator[bytes]:
            for chunk in step["chunks"]:
                yield chunk.encode()
            box.during(step.get("during", []))

        return root.write(step["path"], S.StreamedData(chunks(), step["maxBytes"]), if_exists=step["ifExists"])
    if name == "remove":
        return root.remove(step["path"])
    if name == "remove-tree":
        return root.remove_tree(step["path"])
    if name == "rename":
        return root.rename(step["from"], step["to"])
    if name == "write-tree":

        def tree() -> Iterator[S.TreeEntry]:
            for e in step["entries"]:
                if "host" in e or "check" in e:
                    box.during([e])
                elif e["kind"] == "dir":
                    yield S.TreeDir(e["path"])
                else:
                    yield S.TreeFile(e["path"], e["executable"], bytes_of(e))

        return root.write_tree(
            step["path"], tree(), max_entries=step["maxEntries"], max_total_bytes=step["maxTotalBytes"]
        )
    if name == "ensure-root":
        return root.ensure_root(step["path"])
    if name == "create-root":
        return root.create_root(step["path"])
    if name == "with-read-only":
        return root.with_read_only([surely(trusted(dir)) for dir in step["dirs"]])
    if name == "path-for-subprocess":
        return root.path_for_subprocess(step["path"]).value
    if name == "destroy":
        return root.destroy()
    raise Mismatch("unknown call " + show(step))


def expect_info(got: Any, want: Json, box: Sandbox, what: str) -> None:
    if "size" in want:
        same(got.size, want["size"], "size of " + what)
    if "executable" in want:
        same(got.executable, want["executable"], "executable bit of " + what)
    if "sameTimesAs" in want:
        st = os.lstat(box.at(want["sameTimesAs"]))
        same([got.mtime_ns, got.ctime_ns], [st.st_mtime_ns, st.st_ctime_ns], "times of " + what)


def expect_value(step: Json, got: Any, box: Sandbox) -> None:
    want = step["expect"]
    if "error" in want:
        raise Mismatch(f"expected {show(want)}, but it succeeded with {show(got)}")
    if want.get("absent"):
        return same(got, None, "absent")
    if want.get("ok"):
        if step["call"] == "trusted-path":
            same(isinstance(got, S.TrustedPath), True, "a trusted path")
        return None
    if got is None:
        raise Mismatch(f"expected {show(want)}, got absent")
    if "root" in want:
        same(
            ("owned" if got.owned else "plain") if isinstance(got, Handle) else repr(got),
            want["root"],
            "kind of root",
        )
    elif "string" in want:
        same(got, want["string"], "string")
    elif "boolean" in want:
        same(got, want["boolean"], "boolean")
    elif "stat" in want:
        same(got.kind, want["stat"]["kind"], "kind")
        expect_info(got, want["stat"], box, step["path"])
    elif "entries" in want:
        same([f"{e.kind} {e.path}" for e in got], [f"{e['kind']} {e['path']}" for e in want["entries"]], "entries")
        for listed, entry in zip(got, want["entries"], strict=True):
            expect_info(listed, entry, box, entry["path"])
    elif has_content(want) or "size" in want:
        if "size" in want:
            same(got[0], want["size"], "reported size")
        if has_content(want):
            expect_bytes(got[1] if step["call"] == "read-stream" else got, want, "content")
    else:
        raise Mismatch("unknown expectation " + show(want))


def expect_error(step: Json, error: Exception, box: Sandbox) -> None:
    want = step["expect"]
    if not isinstance(error, S.SecureFSError):
        raise error
    message = str(error)
    same(error.code, want.get("error"), f"error code ({message.replace(box.base, '<BASE>')})")
    if "errno" in want:
        same(error.errno, want["errno"], "errno")
    if "errorPath" in want:
        same(error.path, want["errorPath"], "path on the error")
    # An OS error that is chained to the module's own would print its host path below it.
    if "on" in step and box.base in "".join(traceback.format_exception(error)) + repr(error):
        raise Mismatch("host path in the message: " + message)
    for part in want.get("messageHas", []):
        if part not in message:
            raise Mismatch(f"the message lacks {show(part)}: {message}")
    for part in want.get("messageLacks", []):
        if part in message:
            raise Mismatch(f"the message has {show(part)}: {message}")


def open_descriptors(base: str) -> int:
    # Only those that lead below base. The process has others, and tests that ran before may close theirs at any time.
    count = 0
    for fd in os.listdir("/proc/self/fd"):
        with suppress(FileNotFoundError):
            count += os.readlink("/proc/self/fd/" + fd).startswith(base)
    return count


def run_step(step: Json, flavor: Flavor, box: Sandbox) -> None:
    if "host" in step or "check" in step:
        return box.during([step])
    if "on" in step and step["on"] not in box.roots:
        raise Mismatch("no root is called " + step["on"])
    try:
        got = call(step, flavor, box.roots.get(step.get("on")), box)
    except Exception as error:
        return expect_error(step, error, box)
    expect_value(step, got, box)
    if "as" in step and isinstance(got, Handle):
        box.roots[step["as"]] = got


def run_case(c: Json, fixtures: Json, flavor: Flavor, monkeypatch: pytest.MonkeyPatch) -> None:
    box = Sandbox(monkeypatch)
    try:
        tree = fill([entry for name in c["fixtures"] for entry in fixtures[name]] + c.get("tree", []), box.base)
        steps = fill(c["steps"], box.base)
        # No case changes anything outside its roots.
        after = [*fill(c.get("after", []), box.base), {"path": "outside", "is": "unchanged"}]
        for entry in tree:
            box.make(entry)
        for a in [a for step in steps for a in step.get("check", [])] + after:
            if a["is"] == "unchanged":
                box.before[a["path"]] = snapshot(os.fsencode(box.at(a["path"])))
        open_before = open_descriptors(box.base)
        for i, step in enumerate(steps):
            try:
                run_step(step, flavor, box)
            except Exception as error:
                raise Mismatch(f"step {i + 1} {show(c['steps'][i])}") from error
        for a in after:
            box.check(a)
        same(open_descriptors(box.base), open_before, "open descriptors")
        same(box.leftover_temp_names(), [], "temp names left behind")
    finally:
        box.dispose()
