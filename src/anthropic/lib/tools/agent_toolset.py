"""Reference implementations of the `agent_toolset_20260401` tools — `bash`,
`read`, `write`, `edit`, `glob`, `grep` — plus the workdir/skills
`AgentToolContext`.

This sits next to the other `lib/tools` helpers (the Messages tool runner, the
memory tool, …). Importing it pulls in `subprocess` etc., so it is kept out of
`anthropic.lib.tools.__init__` — depend on it explicitly
(`from anthropic.lib.tools.agent_toolset import beta_agent_toolset_20260401`).

The result of `beta_agent_toolset_20260401` is a plain
`list[BetaAsyncFunctionTool]` — *async* function tools, so it is for the
**async** runners only: `client.beta.sessions.events.tool_runner(...)` (the
`SessionToolRunner`, always async) for a managed-agents session, or — via the
`anthropic.lib.environments.EnvironmentWorker` — the self-hosted
environment worker. The sync `Anthropic` `messages.tool_runner` accepts
`BetaRunnableTool`, which excludes the async function tools this returns, so
it cannot consume this toolset.

Warning: `bash` is **stateful**: it owns a persistent `/bin/bash` subprocess that
is only torn down by its `close` cleanup hook. Only `SessionToolRunner`
(and the `EnvironmentWorker` built on it) invoke that hook. The Messages
`client.beta.messages.tool_runner(...)` does **not** call `close`, so
handing this toolset to the Messages tool runner leaks the bash subprocess
(one orphaned shell per run). Run stateful tools under
`client.beta.sessions.events.tool_runner(...)` / the environment worker,
or drop `bash` from the toolset before using the Messages tool runner.

Trust model: the file tools confine to `workdir` plus any `allowed_roots`
(symlink-aware) and are safe without a sandbox; `bash` is unrestricted and
should run inside one. See `AgentToolContext`.
"""

from __future__ import annotations

import os
import re
import uuid
import errno
import base64
import codecs
import shutil
import signal
import logging
import tempfile
import selectors
import threading
import subprocess
from stat import S_ISLNK, S_ISREG
from types import FrameType
from typing import IO, TYPE_CHECKING, Any, List, Optional, NamedTuple, cast
from pathlib import Path, PurePath, PurePosixPath
from weakref import WeakSet
from functools import partial
from itertools import chain, islice
from contextlib import ExitStack, AsyncExitStack, closing, suppress, contextmanager, asynccontextmanager
from dataclasses import field, dataclass
from collections.abc import Mapping, Callable, Iterable, Iterator, Awaitable, AsyncIterator

import anyio
import anyio.lowlevel
from anyio.to_thread import run_sync

from ._files import read_line_range, read_text_exact, write_text_exact
from ._skills import _within, download_session_skills
from ..._types import NotGiven, not_given
from ..._utils import is_given
from ._memories import MemoryWriteError
from ._file_store import fold, is_inside
from ...types.beta import (
    BetaManagedAgentsAgentToolset20260401BashInput,
    BetaManagedAgentsAgentToolset20260401EditInput,
    BetaManagedAgentsAgentToolset20260401GlobInput,
    BetaManagedAgentsAgentToolset20260401GrepInput,
    BetaManagedAgentsAgentToolset20260401ReadInput,
    BetaManagedAgentsAgentToolset20260401WriteInput,
)
from ._deprecations import reject_unrestricted_paths
from ._tool_dispatch import current_session_thread
from ._beta_functions import (
    ToolError,
    BetaContent,
    BetaAsyncFunctionTool,
    BetaFunctionToolResultType,
    beta_async_tool,
)

if TYPE_CHECKING:
    from ..._client import AsyncAnthropic
    from ...types.beta import BetaManagedAgentsSession

__all__ = [
    "AgentToolContext",
    "BashSession",
    "BashResult",
    "resolve_path",
    "beta_agent_toolset_20260401",
    "beta_bash_tool",
    "beta_read_tool",
    "beta_write_tool",
    "beta_edit_tool",
    "beta_glob_tool",
    "beta_grep_tool",
]

BASH_OUTPUT_LIMIT = 30_000
BASH_DEFAULT_TIMEOUT = 295.0
_BASH_SAVED_OUTPUT_BYTES = 32 * 1024 * 1024
_BASH_EXIT_DRAIN = 0.2
DEFAULT_MAX_FILE_BYTES = 256 * 1024
# The API cuts a longer result without saying how to read the rest.
_DEFAULT_MAX_READ_BYTES = 110_000
# Default image/PDF caps for the binary `read` path (overridable on
# `AgentToolContext`, same shape as `max_file_bytes`). The API
# enforces a per-image limit on the *encoded* (base64) form and a total
# request-size limit that the raw-PDF cap stays under after the ~4/3 base64
# inflation; an oversized block would be rejected at request time, so reject
# it here with a clear error instead. The spec doesn't publish these limits, so
# they can't be codegen'd; if the API raises them, the only cost of these going
# stale is rejecting a file early that the API would now accept — bump them
# here (or override them on the context) when that happens.
DEFAULT_MAX_IMAGE_BASE64_BYTES = 5 * 1024 * 1024
DEFAULT_MAX_PDF_BYTES = 20 * 1024 * 1024
READ_IMAGE_MAX_BASE64_BYTES = DEFAULT_MAX_IMAGE_BASE64_BYTES  # For backwards compat only.
READ_PDF_MAX_BYTES = DEFAULT_MAX_PDF_BYTES  # For backwards compat only.
_MEDIA_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf")
# The first bytes of each media type that `read` returns as a base64 content
# block. A test pins the keys to the media types of the generated API types.
_MEDIA_SIGNATURES = {
    "image/png": rb"\x89PNG\r\n\x1a\n",
    "image/jpeg": rb"\xff\xd8\xff",
    "image/gif": rb"GIF8[79]a",
    "image/webp": rb"(?s)RIFF.{4}WEBP",
    "application/pdf": rb"%PDF-",
}
GREP_OUTPUT_LIMIT = 100 * 1024
GREP_MAX_LINE_LENGTH = 2000
_GREP_CPU_SECONDS = 30
GLOB_RESULT_LIMIT = 200
WALK_MAX_ENTRIES = 50_000
_ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")


def _resolve_max_bytes(configured: int | None | NotGiven, default: int = DEFAULT_MAX_FILE_BYTES) -> int | None:
    """Resolve a configured cap to an effective size limit.

    `not_given` selects `default`; `None` disables the size check
    (uncapped); a positive int is the cap. Governs only the size guard — callers
    still reject non-regular files.
    """
    return configured if is_given(configured) else default


log = logging.getLogger("anthropic.lib.tools.agent_toolset")


def _default_bash_env() -> dict[str, str]:
    """The default environment of the bash subprocess, and the environment of
    `rg`, with the runner's own credentials scrubbed.

    The bash tool runs model-issued commands, so it must never inherit the
    runner's `ANTHROPIC_*` variables (API key, environment key, per-work
    session tokens): a prompt-injected `echo $ANTHROPIC_API_KEY` would
    otherwise land the credential straight in the session transcript. Passing
    an explicit `env` to `AgentToolContext` does NOT add to this
    default — it FULLY REPLACES it. The provided mapping becomes the entire
    bash environment verbatim; nothing here is merged in, so callers who want
    the scrubbed process environment plus extras must build that mapping
    themselves.
    """
    return {k: v for k, v in os.environ.items() if not k.upper().startswith("ANTHROPIC_")}


def _fs_reason(e: OSError) -> str:
    """Map a filesystem `OSError` to a consistent, runtime-independent phrase.

    The raw `OSError` string is platform-specific (`[Errno 2] ENOENT: ...`)
    and can embed a host path; normalise the common cases so the model sees the
    same wording everywhere and never the runner's absolute paths.
    """
    if isinstance(e, FileNotFoundError):
        return "no such file or directory"
    if isinstance(e, NotADirectoryError):
        return "not a directory"
    if isinstance(e, IsADirectoryError):
        return "is a directory"
    if isinstance(e, PermissionError):
        return "permission denied"
    if isinstance(e, FileExistsError):
        return "file already exists"
    if e.errno == errno.ELOOP:
        return "too many levels of symbolic links"
    return (e.strerror or "i/o error").lower()


def _fs_error(op: str, file_path: str, e: OSError) -> ToolError:
    return ToolError(f"{op}: {file_path}: {_fs_reason(e)}")


def _empty_skill_dirs() -> list[Path]:
    return []


@dataclass
class AgentToolContext:
    """Workdir + path-policy for the agent toolset.

    Trust model — two tiers:

    - The file tools (`beta_read_tool`, `beta_write_tool`,
      `beta_edit_tool`, `beta_glob_tool`, `beta_grep_tool`)
      resolve paths against `workdir` and reject anything outside `workdir`
      and `allowed_roots`. `resolve_path` follows every symlink
      (including the leaf, even a dangling one) before the check and returns
      that canonical path for the operation, so a symlink inside the workdir
      that points outside it can neither pass the check nor be followed
      afterwards — a real boundary, consistent with the memory tool, so the
      file tools are safe to use without a sandbox. `read` and `grep` can
      also read the files in which `bash` saved a long output.
    - `beta_bash_tool` runs an unrestricted `/bin/bash` regardless of
      the path policy. Confinement for it must come from the OS layer
      (e.g. a self-hosted environment runner).

    Attributes:
        workdir: Base directory for resolving relative tool paths. Defaults to
            `os.getcwd` captured when the context is constructed (TS
            parity: `process.cwd()` at construction), so a `chdir` between
            constructing this context and the first tool call does not move
            where paths resolve. Pass an explicit path to override.
        unrestricted_paths: Deprecated and no longer accepted. The file tools
            are always confined to `workdir` plus `allowed_roots`, which is
            neither of the two behaviors this flag used to select, so passing
            either value raises `TypeError` explaining what to do
            instead. The parameter itself will be removed in a future release.
        allowed_roots: Directories outside `workdir` that the file tools may
            also reach. The environment worker sets this to the session's
            memory-store folders, so memories mounted outside the working
            directory stay readable and writable. Does **not** constrain
            `beta_bash_tool`.
        env: Optional environment for the bash subprocess. When unset, the bash
            tool inherits the process environment with the runner's
            `ANTHROPIC_*` credentials scrubbed. When provided, it FULLY
            REPLACES that default environment — the mapping is used verbatim
            and is NOT merged with or added to the scrubbed process
            environment. To keep the defaults plus extra vars, build the
            combined mapping yourself before passing it.
        max_file_bytes: Size cap for a whole-file `read` and for `edit`,
            which both load the whole file into memory. A `replace_all`
            edit of two or more matches is also refused when its result would
            exceed the cap. A `read` with
            `view_range` on a larger file streams it and applies the cap to
            the selected lines instead. `not_given` (default) uses the
            built-in caps, 110,000 bytes for `read` and 256 KiB for `edit`; a
            positive int sets a custom cap for both; `None`
            disables the cap entirely. Disabling it reintroduces the OOM risk on
            a model-controlled path, so pass `None` only when the sandbox can
            absorb arbitrarily large files. The non-regular-file (FIFO/device)
            guard always applies regardless of this value. Image/PDF files,
            which `read` returns as base64 content blocks, are not subject to
            the default (`max_image_base64_bytes` /
            `max_pdf_bytes` govern instead), but an explicit positive cap
            binds them too.
        max_image_base64_bytes: Cap on the *base64-encoded* size of an image
            `read` returns as a content block. `not_given` (default)
            uses the built-in 5 MiB cap — a memory bound plus the API's
            per-image limit; a positive int overrides it; `None` disables it
            (only `max_file_bytes` / the API's own limit then apply).
        max_pdf_bytes: Cap on the raw size of a PDF `read` returns as a
            document block. `not_given` (default) uses the built-in 20 MiB
            cap; a positive int overrides it; `None` disables it.
    """

    # `default_factory` (not a literal "." ) so the cwd is snapshotted at
    # *construction* time, not resolved lazily at first use — a chdir in
    # between must not change where tools resolve paths (TS parity).
    workdir: str | os.PathLike[str] = field(default_factory=os.getcwd)
    unrestricted_paths: bool | NotGiven = not_given
    allowed_roots: list[Path] = field(default_factory=list[Path])
    # When `client` and `session` are both set, entering the context
    # manager downloads each of the session agent's skills into
    # `{workdir}/skills/<name>/` before any tool runs.
    client: AsyncAnthropic | None = None
    # The already-fetched session. A session's resources cannot change while it
    # runs, so the caller fetches it once and shares that snapshot with the
    # memory-store download; the two can then never disagree about them.
    session: BetaManagedAgentsSession | None = None
    # Deprecated: `setup_skills` fetches the session itself when given only
    # an id, one extra round trip per context. Prefer `session`. Kept for
    # callers written before `session` existed; ignored when `session` is
    # set.
    session_id: str | None = None
    env: Optional[Mapping[str, str]] = None
    max_file_bytes: int | None | NotGiven = not_given
    max_image_base64_bytes: int | None | NotGiven = not_given
    max_pdf_bytes: int | None | NotGiven = not_given
    # Resolved directories the write and edit tools refuse to modify. The
    # worker sets this to the roots of read-only memory stores so the agent
    # sees the error at write time instead of the change silently never
    # syncing; the mechanism is generic to any directory.
    read_only_roots: list[Path] = field(default_factory=list[Path])
    _bash: BashSession | None = field(default=None, init=False, repr=False)
    # Set by the environment worker. It returns `False` for a path outside the memory folders.
    _write_memory_file: Callable[[Path, str, str | None], Awaitable[bool]] | None = field(
        default=None, init=False, repr=False, compare=False
    )
    # Set by the environment worker. It returns a note that lists the memory files that are still not saved.
    _save_memory_files: Callable[[], Awaitable[str | None]] | None = field(
        default=None, init=False, repr=False, compare=False
    )
    # Whoever started a shell keeps it alive and closes it.
    _shells: WeakSet[BashSession] = field(default_factory=lambda: WeakSet(), init=False, repr=False, compare=False)
    # Skill directories downloaded by `setup_skills`; removed again on
    # `__aexit__` so a context doesn't leave downloaded skills behind.
    _skill_dirs: list[Path] = field(default_factory=_empty_skill_dirs, init=False, repr=False)

    def __post_init__(self) -> None:
        reject_unrestricted_paths(self.unrestricted_paths)

    async def bash(self) -> BashSession:
        if self._bash is None:
            self._bash = await self._start_shell()
        return self._bash

    async def _start_shell(self) -> BashSession:
        shell = await BashSession.start(self.workdir, env=self.env)
        self._shells.add(shell)
        return shell

    def _saved_output_dirs(self) -> list[Path]:
        return [directory for shell in self._shells if (directory := shell._saved_output_dir) is not None]

    async def close(self) -> None:
        if self._bash is not None:
            await self._bash.close()
            self._bash = None

    async def setup_skills(self) -> None:
        """Download the skills of the session's agent and its subagents into `{workdir}/skills/<name>/`.

        No-op unless `client` is set together with `session` (or
        the deprecated `session_id`). The download + safe archive
        extraction lives in `anthropic.lib.tools._skills`.
        """
        if self.client is None or (self.session is None and self.session_id is None):
            return
        self._skill_dirs = await download_session_skills(
            self.client, session=self.session, session_id=self.session_id, workdir=self.workdir
        )

    async def _cleanup_skills(self) -> None:
        """Remove the skill directories `setup_skills` downloaded.

        Only the directories this context created are removed — a pre-existing
        `{workdir}/skills` tree is left untouched.
        """
        for skill_dir in self._skill_dirs:
            try:
                # `shutil.rmtree` is blocking; keep it off the event loop.
                await run_sync(partial(shutil.rmtree, skill_dir, ignore_errors=True))
            except Exception as e:
                log.warning("failed to remove downloaded skill dir %s: %s", skill_dir, e)
        self._skill_dirs = []

    async def __aenter__(self) -> AgentToolContext:
        await self.setup_skills()
        return self

    async def __aexit__(self, *exc: object) -> None:
        try:
            await self.close()
        finally:
            await self._cleanup_skills()


_MAX_SYMLINK_HOPS = 40
_MISSING_ERRNOS = (errno.ENOENT, errno.ENOTDIR)


def _symlink_loop_error() -> OSError:
    return OSError(errno.ELOOP, os.strerror(errno.ELOOP))


def _canonicalize(path: Path) -> Path:
    """Return `path` with `.`/`..` collapsed lexically and every symlink
    followed, or raise `OSError` — the same outcome on every supported Python,
    and never a partly resolved path.

    Trailing components that do not exist yet are kept as spelled, so a new
    file under new directories still canonicalises; a dangling symlink met on
    the way is read and followed by hand, and more than `_MAX_SYMLINK_HOPS`
    such hops count as a loop. Non-strict `Path.resolve()` is avoided because
    its symlink-loop handling differs between CPython versions.
    """
    prefix = Path(os.path.normpath(str(path)))
    missing_tail: list[str] = []
    hops = 0
    while True:
        try:
            return prefix.resolve(strict=True).joinpath(*reversed(missing_tail))
        except RuntimeError:
            # CPython < 3.13 reports a symlink loop from `resolve(strict=True)` this way.
            raise _symlink_loop_error() from None
        except OSError as e:
            if e.errno not in _MISSING_ERRNOS:
                raise
            unresolved = e
        try:
            is_symlink = S_ISLNK(os.lstat(prefix).st_mode)
        except OSError as e:
            if e.errno not in _MISSING_ERRNOS or prefix.parent == prefix:
                raise
            missing_tail.append(prefix.name)
            prefix = prefix.parent
            continue
        if not is_symlink:
            raise unresolved
        hops += 1
        if hops > _MAX_SYMLINK_HOPS:
            raise _symlink_loop_error()
        parent = os.path.realpath(prefix.parent, strict=True)
        prefix = Path(os.path.normpath(os.path.join(parent, os.readlink(prefix), *reversed(missing_tail))))
        missing_tail.clear()


def resolve_path(ctx: AgentToolContext, p: str) -> Path:
    """Resolve `p` against the workdir; reject results outside the permitted roots.

    The permitted roots are `workdir` plus each entry of `allowed_roots`.
    Absolute and relative inputs go through the same canonicalise-then-contain
    check — an absolute path that lands inside a permitted root is accepted,
    only paths that resolve *outside* all of them are rejected. `.` and `..`
    components are collapsed lexically first; then every symlink (including the
    leaf, even a dangling one) is followed before the containment check, so a
    symlink under the workdir that targets `/etc` is rejected — and the
    resolved path is what the tool then operates on, so it can't be followed
    afterwards either. A symlink loop or an unreadable component rejects the
    path outright rather than falling back to an unresolved path. See the trust
    model on `AgentToolContext`.
    """
    candidate = Path(p)
    root = Path(ctx.workdir).resolve()
    try:
        full = _canonicalize(candidate if candidate.is_absolute() else root / candidate)
    except OSError as e:
        raise ValueError(f'path "{p}": {_fs_reason(e)}') from e
    if _within(full, root) or any(_within(full, Path(r).resolve()) for r in ctx.allowed_roots):
        return full
    others = " and its other permitted directories" if ctx.allowed_roots else ""
    raise ValueError(f'path "{p}" is outside the session\'s working directory{others}')


def _resolve_readable_path(ctx: AgentToolContext, p: str) -> Path:
    with suppress(OSError):
        full = _canonicalize(Path(ctx.workdir).resolve() / p)
        if any(_within(full, root) for root in ctx._saved_output_dirs()):
            return full
    return resolve_path(ctx, p)


def _reject_read_only(ctx: AgentToolContext, target: Path, *, op: str, file_path: str) -> None:
    """Raise `ToolError` when `target` falls under a read-only root.

    Roots resolve at check time, exactly like `allowed_roots` in
    `resolve_path` — a symlinked entry must not grant access on one
    side while its write protection misses on the other. The directories of
    saved `bash` outputs do not, because a command can replace them.
    """
    resolved = ((root, Path(root).resolve()) for root in ctx.read_only_roots)
    for root, real in (*resolved, *((root, root) for root in ctx._saved_output_dirs())):
        try:
            # Not `_within`: a refusal must not depend on how the path is spelled.
            inside = is_inside(target, real)
        except OSError as e:
            raise ToolError(f"{op}: {file_path}: cannot check read-only directory {root}: {_fs_reason(e)}") from e
        if inside:
            raise ToolError(f"{op}: {file_path} is inside read-only directory {root}")


async def _write_text(
    ctx: AgentToolContext, target: Path, text: str, *, op: str, file_path: str, replacing: str | None = None
) -> None:
    try:
        if ctx._write_memory_file is None or not await ctx._write_memory_file(target, text, replacing):
            target.parent.mkdir(parents=True, exist_ok=True)
            write_text_exact(target, text)
    except OSError as e:
        raise _fs_error(op, file_path, e) from e
    except MemoryWriteError as e:
        raise ToolError(f"{op}: {file_path}: {e}") from e


def _file_tools_may_reach(ctx: AgentToolContext, path: str) -> bool:
    """True when `path` resolves to somewhere inside `workdir` or `allowed_roots`,
    and when it or one of those directories cannot be resolved."""
    try:
        real = Path(os.path.realpath(path, strict=True))
        # `realpath` is what `resolve_path` compares with; `_canonicalize` raises where `realpath` gave up.
        roots = [_canonicalize(Path(os.path.realpath(root))) for root in (ctx.workdir, *ctx.allowed_roots)]
    except OSError:
        return True
    folded = PurePath(fold(str(real)))
    return any(real.is_relative_to(root) or folded.is_relative_to(fold(str(root))) for root in roots)


class BashResult(NamedTuple):
    """Result of `BashSession.exec` — the captured output and exit code.

    A `NamedTuple` so it unpacks positionally (`out, code = await s.exec(...)`)
    and reads by name (`result.output` / `result.exit_code`) interchangeably.
    """

    output: str
    """The command's stdout and then its stderr, or stderr first if it failed, without ANSI escapes.
    After `BASH_OUTPUT_LIMIT` characters it ends with the path of a file that has all of it."""

    exit_code: int
    """The command's exit status, or the shell's when the command ended the shell."""


class BashSession:
    """A persistent `/bin/bash` process; cwd, env and jobs survive across calls.

    Warning: `BashSession` is **stateful and not safe to share concurrently**.
    Interleaved `exec` calls would race for the same pipes, and one shell
    shared by several sessions mixes their state. Use one `AgentToolContext`
    per session. `beta_bash_tool` runs the calls for one shell in turn.
    """

    def __init__(self, proc: subprocess.Popen[bytes], *, watchdog: subprocess.Popen[bytes] | None) -> None:
        """Use `BashSession.start` to construct — `__init__` takes an
        already-spawned process and is intended for internal use."""
        self._proc = proc
        self._reader = _BashReader(proc)
        self._saved_output_dir: Path | None = None
        self._stale_saved_output_dirs: list[Path] = []
        """Directories whose removal failed and should be retried later."""

        self._group: int | None = proc.pid
        """`None` once it was killed, because the id can then be reused."""

        self._reaper = threading.Thread(target=self._kill_after_exit, args=(watchdog,), daemon=True)
        self._reaper.start()

        self._keeps_saved_output = True
        """`False` once `close` was called, which can be while a command runs."""

    @classmethod
    async def start(cls, workdir: str | os.PathLike[str], *, env: Optional[Mapping[str, str]] = None) -> BashSession:
        base = dict(env) if env is not None else _default_bash_env()
        # Not in a thread, where a cancelled task would lose the shell. `asyncio` starts its processes the same way.
        proc = subprocess.Popen(
            ["/bin/bash", "--noprofile", "--norc"],
            bufsize=0,
            cwd=workdir,
            env={**base, "PS1": "", "PS2": "", "TERM": "dumb", "HISTFILE": ""},
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            # A process group of its own, which `close` kills.
            start_new_session=True,
        )
        assert proc.stdin is not None
        os.set_blocking(proc.stdin.fileno(), False)
        watchdog = None
        # `exec` reports a shell that has already ended.
        with suppress(OSError):
            proc.stdin.write(_BASH_SETUP)
            # It kills the group when our process dies, which ends its input.
            watchdog = subprocess.Popen(
                ["/bin/bash", "--noprofile", "--norc", "-c", f"read; kill -KILL -- -{proc.pid}"],
                cwd="/",
                env={},
                stdin=subprocess.PIPE,
                # It only holds the read ends, so that no command gets SIGPIPE and goes on when our process dies.
                stdout=proc.stdout,
                stderr=proc.stderr,
                # What kills our process group must not kill it.
                start_new_session=True,
            )
        return cls(proc, watchdog=watchdog)

    @property
    def closed(self) -> bool:
        """Whether the underlying bash process has exited / been torn down.

        Inverse of "alive". Named `closed` (not `alive`) to match the TS
        `BashSession.closed` boolean — porting code between the two SDKs
        should not have to flip the sense of this check.
        """
        return self._group is None or self._proc.returncode is not None

    async def exec(self, cmd: str, timeout: float = BASH_DEFAULT_TIMEOUT) -> BashResult:
        """Run `cmd` in the shell.

        A timeout or a cancellation kills the shell and everything it started, and so does a command that ends the
        shell. A session whose shell has ended still needs `close`, which removes its output file.

        Raises:
          TimeoutError: if the command ran for `timeout` seconds. The message has the output so far.
          RuntimeError: if the shell had already ended.
        """
        if self.closed:
            raise RuntimeError("bash session terminated; restart required")
        # Per-call nonce so a command that prints a fixed marker can't spoof the
        # exit-code framing. The split keeps the literal out of what we
        # write to stdin — only the shell's printf reassembles it.
        sentinel = f"__ANT_CMD_{uuid.uuid4().hex}_DONE__"
        report = f"\\builtin printf '\\n%s%s%d\\n' {sentinel[:8]} {sentinel[8:]}"
        quoted = cmd.replace("'", "'\\''")
        wrapped = (
            # `eval` keeps most syntax errors from ending the shell, and its braces keep any of the command from running
            # then. A final backslash needs both newlines. The assignment keeps `set -e` from failing `false && x`.
            f"\\builtin unset __ant_status; {{ \\builtin eval '{{ :\n{quoted}\n\n}}\n__ant_status=$?'; }} "
            # A command that reads stdin gets EOF, and one that redirects the shell's output does so for this call only.
            # The status is 1 for a shell that ends here because it could not get its input back.
            '</dev/null >&30 2>&31; ! \\builtin : "${__ant_status=$?}"\n'
            # On a line of its own, because after `set -m` an interrupt drops the rest of the line. The assignment fails
            # in bash 5.3 after `a=(1`, as would every later one. `\builtin` skips functions and aliases.
            f'__ant_status=${{__ant_status-$?}} && {report} "$__ant_status" >&31 && {report} 0 >&30 || \\builtin exit\n'
        ).encode()
        # A call that is already cancelled leaves the shell alone.
        await anyio.lowlevel.checkpoint()

        output = self._reader.output = _BashOutput(sentinel)
        try:
            with anyio.fail_after(timeout):
                await self._send(wrapped)
                delay = 0.0001
                while output.exit_code is None and self._reaper.is_alive():
                    await anyio.sleep(delay := min(delay * 2, 0.01))
        except TimeoutError as e:
            await self._kill_unless_ended(output)
            text, _ = await self._finish(output, -1, stderr_end=f"\ncommand timed out after {timeout:g}s\n")
            raise TimeoutError(text) from e
        except BaseException:
            # Otherwise the next call would read this command's output.
            await self._kill_unless_ended(output)
            await self._finish(output, -1)
            raise

        if output.exit_code is not None:
            return await self._finish(output, output.exit_code)
        # The command ended the shell, as `exit` does.
        await self._kill()
        return await self._finish(output, self._proc.returncode)

    async def close(self) -> None:
        """Kill the shell and everything it started, and remove its output file."""
        self._keeps_saved_output = False
        await self._kill()
        with anyio.CancelScope(shield=True):
            await run_sync(self._remove_saved_output)

    async def _send(self, data: bytes) -> None:
        assert self._proc.stdin is not None
        rest = memoryview(data)
        with suppress(BrokenPipeError):
            while not self.closed and (rest := rest[self._proc.stdin.write(rest) or 0 :]):
                await anyio.sleep(0.001)

    async def _finish(self, output: _BashOutput, exit_code: int, *, stderr_end: str = "") -> BashResult:
        def finish() -> str:
            self._reader.drop_output()
            text = output.finish(
                exit_code,
                stderr_end=stderr_end,
                create_file=self._replace_saved_output,
                cleanup_file=self._remove_saved_output,
            )
            if not self._keeps_saved_output:
                self._remove_saved_output()
            return text

        text = ""
        with anyio.CancelScope(shield=True):
            text = await run_sync(finish)
        return BashResult(text, exit_code)

    async def _kill_unless_ended(self, output: _BashOutput) -> None:
        # After SIGINT in `$(...)`, bash 5.1 and later still run the outer command, with that part empty.
        if output.exit_code is None:
            await self._kill()

    async def _kill(self) -> None:
        assert self._proc.stdin is not None
        self._kill_group()
        self._proc.stdin.close()
        with anyio.CancelScope(shield=True):
            await run_sync(self._reaper.join, 2)

    def _kill_after_exit(self, watchdog: subprocess.Popen[bytes] | None) -> None:
        self._proc.wait()
        # A background job can keep the pipe open after the shell has ended.
        self._reader.thread.join(_BASH_EXIT_DRAIN)
        self._kill_group()
        if watchdog:
            with watchdog:
                watchdog.kill()

    def _kill_group(self) -> None:
        group, self._group = self._group, None
        if group is not None:
            with suppress(ProcessLookupError, PermissionError):
                os.killpg(group, signal.SIGKILL)

    def _replace_saved_output(self) -> IO[bytes]:
        self._remove_saved_output()
        # Only the parent is resolved: a command can replace the new directory with a symlink to `/` at any time.
        parent = os.path.realpath(tempfile.gettempdir())
        directory = Path(tempfile.mkdtemp(prefix="bash-output-", dir=parent))
        try:
            file = tempfile.NamedTemporaryFile(suffix=".txt", dir=directory, delete=False)
        except BaseException:
            with suppress(OSError):
                directory.rmdir()
            if directory.exists() or directory.is_symlink():
                self._stale_saved_output_dirs.append(directory)
            raise
        self._saved_output_dir = directory
        return file

    def _remove_saved_output(self) -> None:
        directories = self._stale_saved_output_dirs
        self._stale_saved_output_dirs = []
        if self._saved_output_dir is not None:
            directories.append(self._saved_output_dir)
            self._saved_output_dir = None

        for directory in directories:
            with suppress(OSError):
                directory.rmdir()
            if directory.exists() or directory.is_symlink():
                shutil.rmtree(directory, ignore_errors=True)
                # A command can have replaced it with a symlink, which `rmtree` refuses.
                with suppress(OSError):
                    directory.unlink()
            if directory.exists() or directory.is_symlink():
                self._stale_saved_output_dirs.append(directory)


# Commands get the pipes from 30 and 31, numbers that scripts rarely use. They are copies of 10 and 11, where the shell
# saves 1 and 2 inside the braces, so the programs that it runs do not get them. The shell's own output drops what
# traps and `set -xv` print around a command, and the NUL ends what it printed at its start, such as a locale warning.
_BASH_SETUP = (
    b"exec 10>&- 11>&-; { exec 30>&10 31>&11; } >/dev/null 2>&1; exec >/dev/null 2>&1; command printf '\\0' >&31\n"
)


class _BashReader:
    """Also reads between commands, when a background job would block on a full pipe."""

    def __init__(self, proc: subprocess.Popen[bytes]) -> None:
        self.output: _BashOutput | None = None
        """`None` between commands, when the output is dropped."""

        self._lock = threading.Lock()
        """Keeps `thread` from adding to an output that is finished."""

        self.thread = threading.Thread(target=self._read, args=(proc.stdout, proc.stderr), daemon=True)
        self.thread.start()

    def drop_output(self) -> None:
        with self._lock:
            self.output = None

    def _read(self, stdout: IO[bytes], stderr: IO[bytes]) -> None:
        is_set_up = False
        with stdout, stderr, selectors.PollSelector() as pipes:
            pipes.register(stdout, selectors.EVENT_READ)
            pipes.register(stderr, selectors.EVENT_READ)
            # A process that left the shell's group survives the kill, and would get SIGPIPE from a closed pipe.
            while pipes.get_map():
                for pipe, _ in pipes.select():
                    if not (chunk := os.read(pipe.fd, 65536)):
                        pipes.unregister(pipe.fd)
                    if pipe.fileobj is stderr and not is_set_up:
                        is_set_up = b"\0" in chunk
                        chunk = chunk.partition(b"\0")[2]
                    with self._lock:
                        if self.output is not None:
                            (self.output.stderr if pipe.fileobj is stderr else self.output.stdout).add(chunk)


class _BashOutput:
    def __init__(self, sentinel: str) -> None:
        self.stdout = _BashStream(sentinel)
        self.stderr = _BashStream(sentinel)

    @property
    def exit_code(self) -> int | None:
        return None if self.stdout.status is None else self.stderr.status

    def finish(
        self,
        exit_code: int,
        *,
        stderr_end: str,
        create_file: Callable[[], IO[bytes]],
        cleanup_file: Callable[[], None],
    ) -> str:
        with closing(self.stdout), closing(self.stderr):
            self.stdout.finish()
            self.stderr.finish(stderr_end)
            # A long text loses its end, and the reason for a failure is usually in stderr.
            first, second = (self.stdout, self.stderr) if exit_code == 0 else (self.stderr, self.stdout)
            separator = "\n" if self.stderr.start else ""

            start = first.start + separator + second.start
            code_units = start.encode("utf-16-le")
            if len(code_units) <= 2 * BASH_OUTPUT_LIMIT:
                return _ANSI.sub("", start).rstrip("\n")

            kept = code_units[: 2 * BASH_OUTPUT_LIMIT].decode("utf-16-le", errors="ignore")
            cut_lines = 1 + first.line_breaks + len(separator) + second.line_breaks - kept.count("\n")
            saved = _save_output(create_file, chain(first.texts(), [separator], second.texts()), cleanup_file)
            return f"{_ANSI.sub('', kept)}\n\n... [{cut_lines} lines truncated] {saved}..."


class _BashStream:
    def __init__(self, sentinel: str) -> None:
        self.status: int | None = None

        self.start = ""
        """All of the text, or more than `BASH_OUTPUT_LIMIT` characters of it."""

        self.line_breaks = 0

        self._sentinel = sentinel
        self._decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")

        self._pending = ""
        """The latest text, which may be the start of the sentinel."""

        self._rest: IO[bytes] | OSError | None = None
        """What follows `start`, or why it was not kept."""

    def add(self, chunk: bytes) -> None:
        if self.status is not None:
            return

        self._pending += self._decoder.decode(chunk)
        before, found, after = self._pending.partition(self._sentinel)
        if not found:
            keep = len("\n" + self._sentinel)
            text, self._pending = self._pending[:-keep], self._pending[-keep:]
            self._keep(text)
        elif "\n" in after:
            # A background job can print between the shell's newline and the sentinel.
            self._pending = before.removesuffix("\n")
            self._decoder.reset()
            self.status = int(after.partition("\n")[0])

    def finish(self, end: str = "") -> None:
        self._keep(self._pending + self._decoder.decode(b"", final=True) + end)

    def texts(self) -> Iterator[str]:
        yield self.start
        if isinstance(self._rest, OSError):
            raise self._rest
        if self._rest is not None:
            self._rest.seek(0)
            yield from codecs.iterdecode(iter(partial(self._rest.read, 65536), b""), "utf-8")

    def close(self) -> None:
        if self._rest is not None and not isinstance(self._rest, OSError):
            with suppress(OSError):
                self._rest.close()

    def _keep(self, text: str) -> None:
        self.line_breaks += text.count("\n")
        if len(self.start) <= BASH_OUTPUT_LIMIT:
            self.start += text
        elif not isinstance(self._rest, OSError):
            try:
                self._rest = self._rest or tempfile.TemporaryFile()
                if self._rest.tell() < _BASH_SAVED_OUTPUT_BYTES:
                    self._rest.write(text.encode())
            except OSError as e:
                self.close()
                self._rest = e


def _save_output(create_file: Callable[[], IO[bytes]], texts: Iterable[str], cleanup_file: Callable[[], None]) -> str:
    """Returns the sentence that names the file, which is empty if it could not be written."""
    saved, bytes_left = "Full output", _BASH_SAVED_OUTPUT_BYTES
    try:
        with create_file() as file, ExitStack() as on_error:
            on_error.callback(os.unlink, file.name)
            for data in map(str.encode, texts):
                # `read` refuses half a character.
                file.write(data[:bytes_left].decode(errors="ignore").encode())
                bytes_left -= len(data)
                if bytes_left < 0:
                    saved = f"First {_BASH_SAVED_OUTPUT_BYTES >> 20} MiB of output"
                    break
            file.flush()
            on_error.pop_all()
    except OSError:
        cleanup_file()
        return ""
    return f"{saved} saved to: {file.name} — use read with view_range to read specific portions. "


_BASH_HOW_TO_RESTART = (
    "Call bash with restart set to true to start a new one. It starts in the original working directory, "
    "without the old shell's variables, activated environments and background jobs."
)
_BASH_SHELL_GONE = f"[The shell is gone. {_BASH_HOW_TO_RESTART}]"
_BASH_COMMAND_NOT_RUN = f"[This command did not run, because the shell is gone. {_BASH_HOW_TO_RESTART}]"


class _ThreadShell:
    def __init__(self) -> None:
        self.lock = anyio.Lock()
        """Held for one call."""

        self.session: BashSession | None = None


def beta_bash_tool(ctx: AgentToolContext) -> BetaAsyncFunctionTool[Any]:
    @asynccontextmanager
    async def bash_tool() -> AsyncIterator[Callable[..., Awaitable[str]]]:
        """Run a bash command in a persistent shell. State (cwd, env vars) persists across calls."""
        # A shell stays here after it was closed, so that later calls are refused.
        shells: dict[tuple[str, str | None] | None, _ThreadShell] = {}

        # `Optional[...]` (not `| None`) because `@beta_async_tool`
        # evaluates these annotations at runtime via pydantic, and PEP 604 union
        # syntax can't be `eval`'d under Python 3.9 — our minimum version.
        async def bash(
            command: Optional[str] = None, restart: Optional[bool] = None, timeout_ms: Optional[int] = None
        ) -> str:
            timeout = BASH_DEFAULT_TIMEOUT
            if timeout_ms is not None and timeout_ms > 0:
                timeout = min(timeout_ms / 1000.0, timeout)

            thread_id, exit_stack = current_session_thread.get() or (None, tool_exit_stack)
            shell = shells.setdefault(thread_id, _ThreadShell())
            async with shell.lock:
                # The lock can pass to a call that was cancelled at the same moment.
                await anyio.lowlevel.checkpoint_if_cancelled()
                if restart:
                    if shell.session is not None:
                        await shell.session.close()
                        shell.session = None
                    if not command:
                        return "bash session restarted"
                if not command:
                    raise ToolError("bash: command is required")
                if shell.session is None:
                    shell.session = await ctx._start_shell()
                    exit_stack.push_async_callback(shell.session.close)
                elif shell.session.closed:
                    raise ToolError(_BASH_COMMAND_NOT_RUN)
                try:
                    out, code = await shell.session.exec(command, timeout=timeout)
                except TimeoutError as e:
                    out, code = str(e), -1
                except RuntimeError as e:
                    out, code = f"bash: {e}", -1
                if shell.session.closed:
                    out = f"{out or '(no output)'}\n{_BASH_SHELL_GONE}"

            if ctx._save_memory_files is not None and (note := await ctx._save_memory_files()):
                out = f"{out or '(no output)'}\n{note}"
            if code != 0:
                # The API refuses an error result with no content.
                raise ToolError(out or "(no output)")
            return out

        async with AsyncExitStack() as tool_exit_stack:
            yield bash

    # `@beta_async_tool` detects the async context manager, enters it lazily
    # on first call to obtain the `bash` callable, and drives its `__aexit__`
    # on the tool-runner cleanup path. The `cast` is only to satisfy the
    # decorator's "async function" overload — the runtime object is the
    # context-manager factory the decorator expects.
    return beta_async_tool(
        name="bash",
        input_schema=BetaManagedAgentsAgentToolset20260401BashInput,
    )(cast(Any, bash_tool))


def _read_binary_block(target: Path, file_path: str, size: int, media_type: str, ctx: AgentToolContext) -> BetaContent:
    """Read an image/PDF as a base64 `image`/`document` content block.

    The text cap does not apply here — its default would reject most
    real images. Instead the media caps (`max_image_base64_bytes` /
    `max_pdf_bytes`, defaulting to the API's own limits) govern, checked
    against the stat size before opening (same OOM rationale as the text path)
    and tightened by an *explicitly* configured `max_file_bytes` — an
    explicit cap is a memory bound and binds every read.
    """
    # The image cap is on the encoded form: n raw bytes -> 4*ceil(n/3) base64.
    if media_type == "application/pdf":
        limit = _resolve_max_bytes(ctx.max_pdf_bytes, DEFAULT_MAX_PDF_BYTES)
    else:
        b64_cap = _resolve_max_bytes(ctx.max_image_base64_bytes, DEFAULT_MAX_IMAGE_BASE64_BYTES)
        limit = (b64_cap // 4) * 3 if b64_cap is not None else None
    if is_given(ctx.max_file_bytes) and ctx.max_file_bytes is not None:
        limit = ctx.max_file_bytes if limit is None else min(limit, ctx.max_file_bytes)
    if limit is not None and size > limit:
        raise ToolError(f"read: {file_path} is {size} bytes, exceeds {limit}-byte limit for image/PDF files.")
    data = base64.standard_b64encode(target.read_bytes()).decode("ascii")
    if media_type == "application/pdf":
        return {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": data}}
    return {
        "type": "image",
        "source": {"type": "base64", "media_type": cast(Any, media_type), "data": data},
    }


def beta_read_tool(ctx: AgentToolContext) -> BetaAsyncFunctionTool[Any]:
    @beta_async_tool(name="read", input_schema=BetaManagedAgentsAgentToolset20260401ReadInput)
    async def read(file_path: str, view_range: Optional[List[int]] = None) -> BetaFunctionToolResultType:
        """Read a file rooted at the working directory."""
        try:
            target = _resolve_readable_path(ctx, file_path)
        except ValueError as e:
            raise ToolError(f"read: {e}") from e
        if view_range and len(view_range) != 2:
            raise ToolError("read: view_range must be [start_line, end_line]")
        try:
            # stat() before any open(): the size cap stops a multi-GB file from
            # OOM'ing the runner, and is_file() rejects FIFOs/devices/dirs
            # without opening them (open() on an unconnected FIFO blocks).
            st = target.stat()
            if not S_ISREG(st.st_mode):
                raise ToolError(f"read: {file_path}: not a regular file")
            media_type = None
            if target.suffix.lower() in _MEDIA_EXTENSIONS:
                # A block whose bytes are not of its media type fails every request that carries it.
                with target.open("rb") as f:
                    head = f.read(12)
                media_type = next((media for media, sig in _MEDIA_SIGNATURES.items() if re.match(sig, head)), None)
            if media_type is not None:
                # Images/PDFs come back as content blocks (hosted-toolset
                # parity) — read_text() on them raises UnicodeDecodeError.
                if view_range:
                    raise ToolError("read: view_range is not supported for image/PDF files")
                return [_read_binary_block(target, file_path, st.st_size, media_type, ctx)]
            limit = _resolve_max_bytes(ctx.max_file_bytes, _DEFAULT_MAX_READ_BYTES)
            if limit is not None and st.st_size > limit:
                if not view_range:
                    raise ToolError(
                        f"read: {file_path} is {st.st_size} bytes, exceeds {limit}-byte limit. "
                        "Use the view_range parameter to read specific line ranges, e.g. view_range: [1, 500]."
                    )
                return await run_sync(partial(read_line_range, target, file_path, view_range[0], view_range[1], limit))
            # Explicit UTF-8: the locale default varies by host (ASCII under
            # LANG=C), which would mislabel valid UTF-8 as binary below.
            text = read_text_exact(target)
        except ToolError:
            raise
        except UnicodeDecodeError as e:
            raise ToolError(
                f"read: {file_path}: not valid UTF-8 text (binary files are only supported for image/PDF extensions)"
            ) from e
        except OSError as e:
            raise _fs_error("read", file_path, e) from e
        if not view_range:
            return text
        start_line, end_line = view_range
        lines = text.split("\n")
        start = max(0, start_line - 1)
        end = end_line if end_line > 0 else len(lines)
        return "\n".join(lines[start:end])

    return read


def beta_write_tool(ctx: AgentToolContext) -> BetaAsyncFunctionTool[Any]:
    @beta_async_tool(name="write", input_schema=BetaManagedAgentsAgentToolset20260401WriteInput)
    async def write(file_path: str, content: str) -> str:
        """Write a file, creating parent directories as needed."""
        try:
            target = resolve_path(ctx, file_path)
        except ValueError as e:
            raise ToolError(f"write: {e}") from e
        _reject_read_only(ctx, target, op="write", file_path=file_path)
        await _write_text(ctx, target, content, op="write", file_path=file_path)
        return f"wrote {len(content)} bytes to {file_path}"

    return write


def beta_edit_tool(ctx: AgentToolContext) -> BetaAsyncFunctionTool[Any]:
    @beta_async_tool(name="edit", input_schema=BetaManagedAgentsAgentToolset20260401EditInput)
    async def edit(file_path: str, old_string: str, new_string: str, replace_all: Optional[bool] = None) -> str:
        """Replace text in a file by exact string match."""
        try:
            target = resolve_path(ctx, file_path)
        except ValueError as e:
            raise ToolError(f"edit: {e}") from e
        _reject_read_only(ctx, target, op="edit", file_path=file_path)
        try:
            # stat() before any open(): the size cap stops a multi-GB file from
            # OOM'ing the runner, and is_file() rejects FIFOs/devices/dirs
            # without opening them (open() on an unconnected FIFO blocks). Same
            # guard as the read tool — edit reads the whole file too.
            st = target.stat()
            if not S_ISREG(st.st_mode):
                raise ToolError(f"edit: {file_path}: not a regular file")
            limit = _resolve_max_bytes(ctx.max_file_bytes)
            if limit is not None and st.st_size > limit:
                raise ToolError(
                    f"edit: {file_path} is {st.st_size} bytes, exceeds {limit}-byte limit. "
                    "The edit tool loads the whole file and cannot modify a file this large."
                )
            text = read_text_exact(target)
        except ToolError:
            raise
        except UnicodeDecodeError as e:
            raise ToolError(f"edit: {file_path}: not valid UTF-8 text (cannot edit binary files)") from e
        except OSError as e:
            raise _fs_error("edit", file_path, e) from e
        count = text.count(old_string)
        if count == 0:
            raise ToolError(f"edit: old_string not found in {file_path}")
        if not replace_all and count > 1:
            raise ToolError(f"edit: old_string appears {count} times in {file_path} (must be unique)")
        if count > 1 and limit is not None:
            size = st.st_size + count * (len(new_string.encode("utf-8")) - len(old_string.encode("utf-8")))
            if size > limit:
                raise ToolError(
                    f"edit: {count} replacements would make {file_path} {size} bytes, exceeds {limit}-byte limit."
                )
        updated = text.replace(old_string, new_string) if replace_all else text.replace(old_string, new_string, 1)
        await _write_text(ctx, target, updated, op="edit", file_path=file_path, replacing=text)
        return f"edited {file_path} ({count if replace_all else 1} replacement(s))"

    return edit


def _mtime_or_zero(p: Path) -> float:
    try:
        return p.stat().st_mtime
    except OSError:
        return 0.0


def _confined(matches: Iterable[Path], root: Path) -> Iterator[Path]:
    """Yield the matches whose canonical path is inside `root`; a match that
    cannot be canonicalised (symlink loop, unreadable) is dropped, not raised."""
    for match in matches:
        try:
            canonical = _canonicalize(match)
        except OSError:
            continue
        if _within(canonical, root):
            yield match


def beta_glob_tool(ctx: AgentToolContext) -> BetaAsyncFunctionTool[Any]:
    @beta_async_tool(name="glob", input_schema=BetaManagedAgentsAgentToolset20260401GlobInput)
    async def glob(pattern: str, path: Optional[str] = None) -> str:
        """List files matching a glob pattern, newest first."""
        if Path(pattern).is_absolute():
            raise ToolError("glob: absolute pattern not permitted; pass a relative pattern (and optionally path)")
        # `Path.glob` honours literal `..` segments, so a pattern like
        # `../../etc/*` would escape the workdir before resolve_path() is
        # ever consulted — reject it up front.
        if ".." in PurePosixPath(pattern).parts:
            raise ToolError("glob: '..' is not permitted in the pattern")
        if path:
            try:
                root = resolve_path(ctx, path)
            except ValueError as e:
                raise ToolError(f"glob: {e}") from e
        else:
            root = Path(ctx.workdir).resolve()
        try:
            # islice caps the materialised match list so a pattern that matches
            # an enormous tree can't OOM the runner.
            matches = list(islice(root.glob(pattern), WALK_MAX_ENTRIES))
        except (ValueError, OSError) as e:
            raise ToolError(f"glob: {e}") from e
        # Post-filter: a symlink traversed mid-pattern (glob follows symlinks
        # for non-`**` segments) must not let a result escape the search root.
        matches = list(_confined(matches, root))
        if not matches:
            return "no matches"
        matches.sort(key=_mtime_or_zero, reverse=True)
        return "\n".join(str(m) for m in matches[:GLOB_RESULT_LIMIT])

    return glob


def beta_grep_tool(ctx: AgentToolContext) -> BetaAsyncFunctionTool[Any]:
    """Searches with the first `rg` on `PATH` that resolves to somewhere outside
    `workdir` and `allowed_roots`, or with a built-in search when there is none.
    `rg` does not get the `ANTHROPIC_*` variables of the process.
    """

    @beta_async_tool(name="grep", input_schema=BetaManagedAgentsAgentToolset20260401GrepInput)
    async def grep(pattern: str, path: Optional[str] = None) -> str:
        """Search file contents for a regular expression."""
        try:
            search = _resolve_readable_path(ctx, path) if path else Path(ctx.workdir).resolve()
        except ValueError as e:
            raise ToolError(f"grep: {e}") from e

        # Given a bare name, `shutil.which` looks in the current directory first on Windows.
        rg_name = "rg.exe" if os.name == "nt" else "rg"
        candidates = (
            shutil.which(os.path.join(entry, rg_name)) for entry in os.get_exec_path() if Path(entry).is_absolute()
        )
        if rg := next((rg for rg in candidates if rg and not _file_tools_may_reach(ctx, rg)), None):
            # `check=False` because ripgrep exits 1 on "no matches", which
            # isn't an error for us — we surface it as a friendly string.
            result = await anyio.run_process(
                [rg, "--no-config", "-n", "--no-heading", "-e", pattern, "--", str(search)],
                check=False,
                env=_default_bash_env(),
            )
            if result.returncode == 1:
                return "no matches"
            if result.returncode != 0:
                raise ToolError(f"grep: rg failed: {result.stderr.decode(errors='replace')}")
            out = result.stdout.decode(errors="replace")
            if len(out) > GREP_OUTPUT_LIMIT:
                out = out[:GREP_OUTPUT_LIMIT] + f"\n[output truncated at {GREP_OUTPUT_LIMIT} bytes]"
            return out

        try:
            rx = re.compile(pattern)
        except re.error as e:
            raise ToolError(f"grep: invalid regex: {e}") from e
        with _walk_deadline():
            return _walk_grep(rx, search)

    return grep


@contextmanager
def _walk_deadline() -> Iterator[None]:
    """Stop a walk that uses `_GREP_CPU_SECONDS`, if this thread can take a signal that the host leaves unused."""

    def expire(_signum: int, frame: FrameType | None) -> None:
        # Raised elsewhere, it could be swallowed, skip the disarm, or crash `os.walk` on Python 3.12. Wait for a tick.
        if frame and frame.f_code in _walk_grep.__code__.co_consts:
            raise ToolError(f"grep: timed out after {_GREP_CPU_SECONDS}s")

    armed = False
    with suppress(AttributeError, ValueError, getattr(signal, "ItimerError", OSError)):  # no timer, or off main thread
        if signal.getsignal(signal.SIGVTALRM) is signal.SIG_DFL and not any(signal.getitimer(signal.ITIMER_VIRTUAL)):
            signal.signal(signal.SIGVTALRM, expire)
            armed = signal.getsignal(signal.SIGVTALRM) is expire
    try:
        if armed:
            signal.setitimer(signal.ITIMER_VIRTUAL, _GREP_CPU_SECONDS, 0.1)
        yield
    finally:
        if armed:
            signal.setitimer(signal.ITIMER_VIRTUAL, 0)
            # A pending tick would kill the process under SIG_DFL. SIG_IGN discards it.
            signal.signal(signal.SIGVTALRM, signal.SIG_IGN)
            signal.signal(signal.SIGVTALRM, signal.SIG_DFL)


def _walk_grep(rx: re.Pattern[str], search: Path) -> str:
    hits: list[str] = []
    budget = GREP_OUTPUT_LIMIT

    def push(line: str) -> bool:
        nonlocal budget
        budget -= len(line) + 1
        if budget < 0:
            hits.append(f"[output truncated at {GREP_OUTPUT_LIMIT} bytes]")
            return False
        hits.append(line)
        return True

    def scan(full: Path) -> bool:
        try:
            with full.open("rb") as f:
                if b"\x00" in f.read(512):
                    return True
                f.seek(0)
                for i, raw in enumerate(f, 1):
                    # Cap line length: `pattern` is model-supplied and Python's
                    # `re` backtracks, so a pathological pattern against a very
                    # long line is a ReDoS.
                    if len(raw) > GREP_MAX_LINE_LENGTH:
                        continue
                    line = raw.decode(errors="replace").rstrip("\r\n")
                    if rx.search(line) and not push(f"{full}:{i}:{line}"):
                        return False
        except OSError:
            pass
        return True

    if search.is_file():
        scan(search)
    else:
        seen = 0
        for dirpath, dirnames, filenames in os.walk(search):
            # Never descend into a symlinked directory: a symlink in the workdir
            # pointing at `/` would otherwise let grep walk straight out of it.
            dirnames[:] = [
                d for d in dirnames if d not in (".git", "node_modules") and not (Path(dirpath) / d).is_symlink()
            ]
            for name in filenames:
                full = Path(dirpath) / name
                # Likewise skip symlinked files — a symlink to /etc/shadow must
                # not be read through just because it lives inside the workdir.
                # A FIFO or a device can block a read forever.
                if full.is_symlink() or not full.is_file():
                    continue
                seen += 1
                if seen > WALK_MAX_ENTRIES or not scan(full):
                    return "\n".join(hits) if hits else "no matches"
    return "\n".join(hits) if hits else "no matches"


def beta_agent_toolset_20260401(ctx: AgentToolContext) -> list[BetaAsyncFunctionTool[Any]]:
    """Return the `agent_toolset_20260401` implementations bound to `ctx`.

    The result is a plain list of `anthropic.lib.tools.BetaAsyncFunctionTool`
    instances — *async* function tools, so it is for the **async** runners only:
    the `AsyncAnthropic` `client.beta.messages.tool_runner` and
    `client.beta.sessions.events.tool_runner` (always async). The sync
    `Anthropic` `messages.tool_runner` takes `BetaRunnableTool`, which
    excludes the async function tools this returns. Filter or extend it before
    passing it on:

    ```py
    tools = [*beta_agent_toolset_20260401(ctx), my_custom_tool]
    tools = [t for t in beta_agent_toolset_20260401(ctx) if t.name != "grep"]
    ```
    """
    return [
        beta_bash_tool(ctx),
        beta_read_tool(ctx),
        beta_write_tool(ctx),
        beta_edit_tool(ctx),
        beta_glob_tool(ctx),
        beta_grep_tool(ctx),
    ]
