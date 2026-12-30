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
import base64
import signal
import logging
from types import FrameType
from typing import TYPE_CHECKING, Any, List, Optional, NamedTuple, cast
from fnmatch import fnmatch
from pathlib import Path, PurePath, PurePosixPath
from weakref import WeakSet
from functools import partial
from itertools import takewhile
from contextlib import AsyncExitStack, suppress, contextmanager, asynccontextmanager
from dataclasses import field, dataclass
from collections.abc import Mapping, Callable, Iterator, Sequence, Awaitable, AsyncIterator
from typing_extensions import deprecated

import anyio
import anyio.lowlevel
from anyio.to_thread import run_sync

from ._files import read_line_range
from ._skills import remove_skills, download_session_skills
from ..._types import NotGiven, not_given
from ..._utils import is_given
from ._memories import MemoryWriteError
from ..._secure_fs import Root, Entry, Verdict, OwnedRoot, TrustedPath, SecureFSError, inside_any, resolve_trusted
from ...types.beta import (
    BetaManagedAgentsAgentToolset20260401BashInput,
    BetaManagedAgentsAgentToolset20260401EditInput,
    BetaManagedAgentsAgentToolset20260401GlobInput,
    BetaManagedAgentsAgentToolset20260401GrepInput,
    BetaManagedAgentsAgentToolset20260401ReadInput,
    BetaManagedAgentsAgentToolset20260401WriteInput,
)
from ..._exceptions import AnthropicError
from ._deprecations import reject_unrestricted_paths
from ._tool_dispatch import current_session_thread
from ._beta_functions import (
    ToolError,
    BetaContent,
    BetaAsyncFunctionTool,
    BetaFunctionToolResultType,
    beta_async_tool,
)
from ..._secure_process import (
    Exactly,
    Program,
    Session,
    Programs,
    Truncated,
    HostWithout,
    TruncatedExchange,
    SecureProcessError,
    run,
    args,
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
# All of it is in memory until the command ends.
_BASH_SAVED_OUTPUT_BYTES = 8 * 1024 * 1024
# Where bash looks for programs without a `PATH`.
_BASH_DEFAULT_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
_BASH_START_TIMEOUT = 30.0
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
_GREP_TIMEOUT = 60.0
_GREP_CPU_SECONDS = 30
GLOB_RESULT_LIMIT = 200
GLOB_MAX_BRACE_EXPANSIONS = 64
WALK_MAX_ENTRIES = 50_000


def _resolve_max_bytes(configured: int | None | NotGiven, default: int = DEFAULT_MAX_FILE_BYTES) -> int | None:
    """Resolve a configured cap to an effective size limit.

    `not_given` selects `default`; `None` disables the size check
    (uncapped); a positive int is the cap. Governs only the size guard — callers
    still reject non-regular files.
    """
    return configured if is_given(configured) else default


log = logging.getLogger("anthropic.lib.tools.agent_toolset")


def _empty_skill_dirs() -> list[Path]:
    return []


@dataclass
class AgentToolContext:
    """Workdir + path-policy for the agent toolset.

    Trust model — two tiers:

    - The file tools (`beta_read_tool`, `beta_write_tool`,
      `beta_edit_tool`, `beta_glob_tool`, `beta_grep_tool`)
      resolve paths against `workdir` and reject anything outside `workdir`
      and `allowed_roots`. They follow a relative symlink that stays inside
      its directory, and refuse any other, so they are safe to use without a
      sandbox. `glob` does not enter a symlink that a wildcard matches.
      `read` and `grep` can also read the files in which `bash` saved a long
      output.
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
            memory-store folders outside `workdir`, so memories mounted there
            stay readable and writable. Does **not** constrain
            `beta_bash_tool`.
        env: Optional environment for the bash subprocess. When unset, the bash
            tool inherits the process environment with the runner's
            `ANTHROPIC_*` credentials scrubbed. When provided, it FULLY
            REPLACES that default environment — the mapping is used verbatim
            and is NOT merged with or added to the scrubbed process
            environment. To keep the defaults plus extra vars, build the
            combined mapping yourself before passing it. Either way, `PATH` and
            the loader's variables, such as `LD_LIBRARY_PATH`, lose their empty
            and relative entries.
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
    _bash_lock: anyio.Lock = field(default_factory=anyio.Lock, init=False, repr=False, compare=False)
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
        async with self._bash_lock:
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
        with anyio.CancelScope(shield=True):
            async with self._bash_lock:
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
        if self._skill_dirs:
            await run_sync(remove_skills, self.workdir, self._skill_dirs)
        self._skill_dirs = []

    async def __aenter__(self) -> AgentToolContext:
        await self.setup_skills()
        return self

    async def __aexit__(self, *exc: object) -> None:
        try:
            await self.close()
        finally:
            await self._cleanup_skills()


@deprecated("Whoever opens the path it returns looks it up again, and a symlink can have changed by then.")
def resolve_path(ctx: AgentToolContext, p: str) -> Path:
    """Resolve `p` against `workdir`, follow every symlink, and raise `ValueError` if the result is outside `workdir`
    and `allowed_roots`."""
    try:
        real = _real_path(ctx, p)
        _locate(ctx, real)
    except SecureFSError as e:
        raise ValueError(str(e)) from e
    return Path(real)


def _real_path(ctx: AgentToolContext, p: str) -> str:
    return resolve_trusted(os.path.abspath(os.path.join(ctx.workdir, p)))[0]


def _locate(ctx: AgentToolContext, p: str) -> tuple[Root, str]:
    """The permitted directory that `p` is in, and the way from there."""
    return Root.locate(_trusted(ctx.workdir, *ctx.allowed_roots), p, replaced_files="keep-permissions")


def _locate_readable(ctx: AgentToolContext, p: str) -> tuple[Root, str]:
    for directory in ctx._saved_output_dirs():
        real = _real_path(ctx, p)
        if Path(real).is_relative_to(directory):
            return Root.locate(_trusted(directory), real, replaced_files="keep-permissions")
    return _locate(ctx, p)


def _trusted(*directories: str | os.PathLike[str]) -> list[TrustedPath]:
    return [TrustedPath.trust(directory) for directory in directories]


@contextmanager
def _refused_by(tool: str) -> Iterator[None]:
    """Where the file system module refuses something, `tool` fails with its own name and the module's message."""
    try:
        yield
    except (SecureFSError, ValueError) as e:  # The OS functions raise `ValueError` for a path with a NUL.
        raise ToolError(f"{tool}: {e}") from e


def _read_bytes(root: Root, path: str, max_bytes: int | None) -> bytes:
    content = root.read(path, max_bytes=max_bytes)
    if content is None:
        raise SecureFSError("not-found", path)
    return content


async def _write_text(
    ctx: AgentToolContext, file_path: str, text: str, *, op: str, replacing: str | None = None
) -> None:
    root, path = _locate(ctx, file_path)
    read_only = _trusted(*ctx.read_only_roots, *ctx._saved_output_dirs())
    if ctx._write_memory_file is not None:
        real = _real_path(ctx, file_path)
        try:
            if not inside_any(read_only)(real) and await ctx._write_memory_file(Path(real), text, replacing):
                return
        except MemoryWriteError as e:
            raise ToolError(f"{op}: {file_path}: {e}") from e
    await run_sync(partial(root.with_read_only(read_only).write, path, text, if_exists="replace"))


class BashResult(NamedTuple):
    """Result of `BashSession.exec` — the captured output and exit code.

    A `NamedTuple` so it unpacks positionally (`out, code = await s.exec(...)`)
    and reads by name (`result.output` / `result.exit_code`) interchangeably.
    """

    output: str
    """The command's stdout and then its stderr, or stderr first if it failed, without escape sequences and control
    characters. After `BASH_OUTPUT_LIMIT` characters it ends with the path of a file that has all of it."""

    exit_code: int
    """The command's exit status, or the shell's when the command ended the shell. -1 if a signal ended it."""


class BashSession:
    """A persistent `/bin/bash` process; cwd, env and jobs survive across calls.

    Warning: `BashSession` is **stateful and not safe to share concurrently**.
    One shell shared by several sessions mixes their state. Use one
    `AgentToolContext` per session. `beta_bash_tool` runs the calls for one
    shell in turn.
    """

    def __init__(self, session: Session) -> None:
        """Use `BashSession.start` to construct — `__init__` is intended for internal use."""
        self._session = session
        self._saved_output: OwnedRoot | None = None
        self._saved_output_dir: Path | None = None

        self._keeps_saved_output = True
        """`False` once `close` was called, which can be while a command runs."""

    @classmethod
    async def start(cls, workdir: str | os.PathLike[str], *, env: Optional[Mapping[str, str]] = None) -> BashSession:
        cwd = TrustedPath.trust(workdir)
        add = {"PS1": "", "PS2": "", "TERM": "dumb", "HISTFILE": "", "PWD": cwd.value}
        try:
            bash = await Programs.not_inside([]).at("/bin/bash")
            # A command that prints the credentials of this process would put them into the transcript.
            credentials = [name for name in os.environ if name.upper().startswith("ANTHROPIC_")]
            session = await Session.start(
                bash,
                args("--noprofile --norc"),
                env=HostWithout(credentials, add)
                if env is None
                else Exactly({"PATH": _BASH_DEFAULT_PATH, **env, **add}),
                cwd=cwd,
            )
            try:
                # The answer has what the shell printed at its start, such as a locale warning.
                await session.exchange(
                    lambda marker: f"{_BASH_SETUP}; {_bash_report(marker, '0')}\n",
                    max_bytes=0,
                    timeout=_BASH_START_TIMEOUT,
                )
            except BaseException:
                # A cancellation can come before the exchange, which then leaves the shell running.
                await session.close()
                raise
        except SecureProcessError as e:
            if e.code == "invalid-argument":
                raise ValueError(str(e)) from e
            raise AnthropicError(f"{cwd.value}: {e}") from e
        return cls(session)

    @property
    def closed(self) -> bool:
        """Whether the underlying bash process has exited / been torn down.

        Inverse of "alive". Named `closed` (not `alive`) to match the TS
        `BashSession.closed` boolean — porting code between the two SDKs
        should not have to flip the sense of this check.
        """
        return self._session.closed

    async def exec(self, cmd: str, timeout: float = BASH_DEFAULT_TIMEOUT) -> BashResult:
        """Run `cmd` in the shell.

        A timeout or a cancellation stops the shell and everything it started, and so does a command that ends the
        shell. A session whose shell has ended still needs `close`, which removes its output file.

        Raises:
          TimeoutError: if the command ran for `timeout` seconds. The message has the output so far.
          RuntimeError: if the shell had already ended, or `close` was called meanwhile.
          ValueError: if `timeout` is less than a millisecond or more than 24 days.
        """
        if self.closed:
            raise RuntimeError("bash session terminated; restart required")
        try:
            answer = await self._session.exchange(
                partial(_bash_script, cmd), max_bytes=_BASH_SAVED_OUTPUT_BYTES, timeout=timeout
            )
        except SecureProcessError as e:
            if e.code == "closed":
                raise RuntimeError("bash session terminated; restart required") from e
            if e.code == "invalid-argument":
                raise ValueError(str(e)) from e
            if e.code == "timed-out":
                stderr = f"{e.stderr}\ncommand timed out after {timeout:g}s\n"
                raise TimeoutError((await self._result(-1, e.output, stderr)).output) from e
            # The command ended the shell, as `exit` does.
            return await self._result(-1 if e.exit_code is None else e.exit_code, e.output, e.stderr)

        exit_code = int(answer.rest)
        if isinstance(answer, TruncatedExchange):
            return await self._result(exit_code, answer.stdout_head, answer.stderr_head, cut=True)
        return await self._result(exit_code, answer.stdout, answer.stderr)

    async def close(self) -> None:
        """Stop the shell and everything it started, and remove its output file."""
        self._keeps_saved_output = False
        with anyio.CancelScope(shield=True):
            await self._session.close()
            await run_sync(self._remove_saved_output)

    async def _result(self, exit_code: int, stdout: str, stderr: str, *, cut: bool = False) -> BashResult:
        # A long text loses its end, and the reason for a failure is usually in stderr.
        first, second = (stdout, stderr) if exit_code == 0 else (stderr, stdout)
        whole = first + ("\n" if stderr else "") + second
        code_units = whole[:BASH_OUTPUT_LIMIT].encode("utf-16-le")[: 2 * BASH_OUTPUT_LIMIT]
        kept = code_units.decode("utf-16-le", errors="ignore")
        if kept == whole and not cut:
            return BashResult(whole.rstrip("\n"), exit_code)

        output = ""
        with anyio.CancelScope(shield=True):
            output = await run_sync(self._shorten, whole, kept, cut)
        return BashResult(output, exit_code)

    def _shorten(self, whole: str, kept: str, cut: bool) -> str:
        data = whole.encode()
        cut = cut or len(data) >= _BASH_SAVED_OUTPUT_BYTES
        # `read` refuses half a character.
        path = self._save_output(data[:_BASH_SAVED_OUTPUT_BYTES].decode(errors="ignore"))

        at_least = "at least " if cut else ""
        cut_lines = 1 + whole.count("\n", len(kept))
        what = f"First {_BASH_SAVED_OUTPUT_BYTES >> 20} MiB of output" if cut else "Full output"
        saved = f"{what} saved to: {path} — use read with view_range to read specific portions. " if path else ""
        return f"{kept}\n\n... [{at_least}{cut_lines} lines truncated] {saved}..."

    def _save_output(self, text: str) -> Path | None:
        self._remove_saved_output()
        temp_dir = TrustedPath.from_env("TMPDIR") or TrustedPath.trust("/tmp")
        try:
            temp_root = Root.at(temp_dir, replaced_files="owner-only")
            root = self._saved_output = temp_root.create_root(f"bash-output-{uuid.uuid4().hex}")
            directory = self._saved_output_dir = Path(root.path_for_subprocess("").value)
            root.write("output.txt", text, if_exists="refuse")
        except SecureFSError:
            self._remove_saved_output()
            return None
        if not self._keeps_saved_output:
            self._remove_saved_output()
        return directory / "output.txt"

    def _remove_saved_output(self) -> None:
        root, self._saved_output, self._saved_output_dir = self._saved_output, None, None
        if root is not None:
            with suppress(SecureFSError):
                root.destroy()


# Commands get the pipes from 30 and 31, numbers that scripts rarely use. They are copies of 10 and 11, where the shell
# saves 1 and 2 inside the braces, so the programs that it runs do not get them. The shell's own output drops what
# traps and `set -xv` print around a command.
_BASH_SETUP = "exec 10>&- 11>&-; { exec 30>&10 31>&11; } >/dev/null 2>&1; exec >/dev/null 2>&1"


def _bash_script(cmd: str, marker: str) -> str:
    quoted = cmd.replace("'", "'\\''")
    report = _bash_report(marker, '"$__ant_status"')
    return (
        # `eval` keeps most syntax errors from ending the shell, and its braces keep any of the command from running
        # then. A final backslash needs both newlines. The assignment keeps `set -e` from failing `false && x`.
        f"\\builtin unset __ant_status; {{ \\builtin eval '{{ :\n{quoted}\n\n}}\n__ant_status=$?'; }} "
        # A command that reads stdin gets EOF, and one that redirects the shell's output does so for this call only.
        # The status is 1 for a shell that ends here because it could not get its input back.
        '</dev/null >&30 2>&31; ! \\builtin : "${__ant_status=$?}"\n'
        # On a line of its own, because after `set -m` an interrupt drops the rest of the line. The assignment fails
        # in bash 5.3 after `a=(1`, as would every later one.
        f"__ant_status=${{__ant_status-$?}} && {report} || \\builtin exit\n"
    )


def _bash_report(marker: str, status: str) -> str:
    # The split keeps a DEBUG trap from printing the marker. `\builtin` skips functions and aliases.
    report = f"\\builtin printf '%s%s%d\\n' {marker[:8]} {marker[8:]} {status}"
    return f"{report} >&31 && {report} >&30"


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


def _read_binary_block(
    root: Root, path: str, file_path: str, size: int, media_type: str, ctx: AgentToolContext
) -> BetaContent:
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
    data = base64.standard_b64encode(_read_bytes(root, path, limit)).decode("ascii")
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
        with _refused_by("read"):
            return await run_sync(_read, ctx, file_path, view_range)

    return read


def _read(ctx: AgentToolContext, file_path: str, view_range: list[int] | None) -> BetaFunctionToolResultType:
    root, path = _locate_readable(ctx, file_path)
    if view_range and len(view_range) != 2:
        raise ToolError("read: view_range must be [start_line, end_line]")

    media_type = None
    if Path(root.path_for_subprocess(path).value).suffix.lower() in _MEDIA_EXTENSIONS:
        # A block whose bytes are not of its media type fails every request that carries it.
        with root.read_stream(path) as file:
            head = file.content.read(12) if file else b""
        media_type = next((media for media, sig in _MEDIA_SIGNATURES.items() if re.match(sig, head)), None)
    stat = root.stat(path)
    size = stat.size if stat else 0
    if media_type is not None:
        # Images/PDFs come back as content blocks (hosted-toolset
        # parity) — decoding them as text raises UnicodeDecodeError.
        if view_range:
            raise ToolError("read: view_range is not supported for image/PDF files")
        return [_read_binary_block(root, path, file_path, size, media_type, ctx)]

    limit = _resolve_max_bytes(ctx.max_file_bytes, _DEFAULT_MAX_READ_BYTES)
    try:
        if limit is not None and size > limit:
            if not view_range:
                raise ToolError(
                    f"read: {file_path} is {size} bytes, exceeds {limit}-byte limit. "
                    "Use the view_range parameter to read specific line ranges, e.g. view_range: [1, 500]."
                )
            with root.read_stream(path) as file:
                if file is None:
                    raise SecureFSError("not-found", path)
                return read_line_range(file.content, file_path, view_range[0], view_range[1], limit)
        text = _read_bytes(root, path, limit).decode("utf-8")
    except UnicodeDecodeError as e:
        raise ToolError(
            f"read: {file_path}: not valid UTF-8 text (binary files are only supported for image/PDF extensions)"
        ) from e
    if not view_range:
        return text
    start_line, end_line = view_range
    lines = text.split("\n")
    start = max(0, start_line - 1)
    end = end_line if end_line > 0 else len(lines)
    return "\n".join(lines[start:end])


def beta_write_tool(ctx: AgentToolContext) -> BetaAsyncFunctionTool[Any]:
    @beta_async_tool(name="write", input_schema=BetaManagedAgentsAgentToolset20260401WriteInput)
    async def write(file_path: str, content: str) -> str:
        """Write a file, creating parent directories as needed."""
        with _refused_by("write"):
            await run_sync(partial(Root.ensure, TrustedPath.trust(ctx.workdir), replaced_files="keep-permissions"))
            await _write_text(ctx, file_path, content, op="write")
        return f"wrote {len(content)} bytes to {file_path}"

    return write


def beta_edit_tool(ctx: AgentToolContext) -> BetaAsyncFunctionTool[Any]:
    @beta_async_tool(name="edit", input_schema=BetaManagedAgentsAgentToolset20260401EditInput)
    async def edit(file_path: str, old_string: str, new_string: str, replace_all: Optional[bool] = None) -> str:
        """Replace text in a file by exact string match."""
        limit = _resolve_max_bytes(ctx.max_file_bytes)
        with _refused_by("edit"):
            root, path = _locate(ctx, file_path)
            try:
                content = await run_sync(_read_bytes, root, path, limit)
                text = content.decode("utf-8")
            except SecureFSError as e:
                if e.code != "too-large":
                    raise
                raise ToolError(
                    f"edit: {file_path} exceeds {limit}-byte limit. "
                    "The edit tool loads the whole file and cannot modify a file this large."
                ) from e
            except UnicodeDecodeError as e:
                raise ToolError(f"edit: {file_path}: not valid UTF-8 text (cannot edit binary files)") from e
            count = text.count(old_string)
            if count == 0:
                raise ToolError(f"edit: old_string not found in {file_path}")
            if not replace_all and count > 1:
                raise ToolError(f"edit: old_string appears {count} times in {file_path} (must be unique)")
            if count > 1 and limit is not None:
                size = len(content) + count * (len(new_string.encode("utf-8")) - len(old_string.encode("utf-8")))
                if size > limit:
                    raise ToolError(
                        f"edit: {count} replacements would make {file_path} {size} bytes, exceeds {limit}-byte limit."
                    )
            updated = text.replace(old_string, new_string) if replace_all else text.replace(old_string, new_string, 1)
            await _write_text(ctx, file_path, updated, op="edit", replacing=text)
        return f"edited {file_path} ({count if replace_all else 1} replacement(s))"

    return edit


def beta_glob_tool(ctx: AgentToolContext) -> BetaAsyncFunctionTool[Any]:
    @beta_async_tool(name="glob", input_schema=BetaManagedAgentsAgentToolset20260401GlobInput)
    async def glob(pattern: str, path: Optional[str] = None) -> str:
        """List files matching a glob pattern, newest first."""
        patterns = _expand_brace_alternatives(pattern)
        for expanded in patterns:
            if PurePath(expanded).is_absolute():
                raise ToolError("glob: absolute pattern not permitted; pass a relative pattern (and optionally path)")
            if ".." in PurePath(expanded).parts:
                raise ToolError("glob: '..' is not permitted in the pattern")
        matches: dict[str, int] = {}

        with _refused_by("glob"):
            root, rel = _locate(ctx, path or ".")
            for expanded in patterns:
                if len(matches) >= WALK_MAX_ENTRIES:
                    break
                parts = PurePath(expanded).parts
                # The directories that the pattern starts with are not matched, so one can be a symlink.
                named = tuple(takewhile(lambda part: not re.search(r"[*?[]", part), parts[:-1]))
                parts = parts[len(named) :]
                if parts[-1:] == ("**",):
                    parts = (*parts, "*")
                search = os.path.join(root.path_for_subprocess(rel).value, *named)
                directory = os.path.join(rel, *named)
                found = root.stat(directory)
                if found is None or found.kind != "dir":
                    continue

                def visit(
                    entry: Entry,
                    parts: tuple[str, ...] = parts,
                    search: str = search,
                    directory: str = directory,
                    expanded: str = expanded,
                ) -> Verdict:
                    names = entry.path[len(directory) :].lstrip("/").split("/")
                    lengths = _matching_prefixes(parts, names)
                    if len(parts) in lengths and (entry.kind == "dir" or not expanded.endswith("/")):
                        # The module refuses a link that leads out, and finds nothing at one that leads nowhere.
                        with suppress(SecureFSError):
                            stat = root.stat(entry.path) if entry.kind == "link" else entry
                            if stat:
                                matches[os.path.join(search, *names)] = stat.mtime_ns
                    if len(matches) >= WALK_MAX_ENTRIES:
                        return "stop"
                    return None if lengths - {len(parts)} else "skip"

                await run_sync(
                    partial(root.walk, directory, visit, if_unlistable="skip", max_entries=None, max_depth=128)
                )
        if not matches:
            return "no matches"
        ordered = sorted(matches.items(), key=lambda match: match[1], reverse=True)
        return "\n".join(match for match, _ in ordered[:GLOB_RESULT_LIMIT])

    return glob


def _expand_brace_alternatives(pattern: str) -> list[str]:
    """Expand doublestar ``{alt1,alt2}`` groups, including nested groups.

    Braces inside a ``[...]`` character class and groups without a top-level
    comma stay literal. Brace ranges such as ``{1..3}`` are rejected so the
    caller can retry with explicit alternatives instead of reading a silent
    "no matches" as "the files do not exist".
    """
    start = None
    depth = 0
    class_end = None
    commas: list[int] = []
    for index, char in enumerate(pattern):
        if class_end is not None:
            if index == class_end:
                class_end = None
            continue
        if char == "[":
            # Match fnmatch: a `]` right after `[` or `[!` is a literal member
            # of the class, and a `[` with no closing `]` is itself literal.
            end = index + 1
            if end < len(pattern) and pattern[end] == "!":
                end += 1
            if end < len(pattern) and pattern[end] == "]":
                end += 1
            while end < len(pattern) and pattern[end] != "]":
                end += 1
            if end < len(pattern):
                class_end = end
        elif char == "{":
            if depth == 0:
                start, commas = index, []
            depth += 1
        elif char == "}" and depth:
            depth -= 1
            if depth == 0 and start is not None:
                if not commas:
                    inner = pattern[start + 1 : index]
                    if re.fullmatch(r"-?\d+\.\.-?\d+", inner):
                        raise ToolError(
                            f"glob: brace range '{{{inner}}}' is not supported; list the alternatives, e.g. {{1,2,3}}"
                        )
                    # A literal group; keep scanning for a later expandable one.
                    start = None
                    continue
                alternatives = []
                bounds = [start, *commas, index]
                for low, high in zip(bounds, bounds[1:], strict=False):
                    alternatives.append(pattern[low + 1 : high])
                expanded: list[str] = []
                for alternative in alternatives:
                    expanded.extend(_expand_brace_alternatives(pattern[:start] + alternative + pattern[index + 1 :]))
                    if len(expanded) > GLOB_MAX_BRACE_EXPANSIONS:
                        raise ToolError(f"glob: pattern expands to more than {GLOB_MAX_BRACE_EXPANSIONS} alternatives")
                return expanded
        elif char == "," and depth == 1:
            commas.append(index)
    return [pattern]


def _matching_prefixes(parts: Sequence[str], names: Sequence[str]) -> set[int]:
    """The lengths of the prefixes of `parts`, a glob pattern, that match `names`."""
    lengths: set[int] = set()
    counts = {0}  # of names that the parts so far can match
    for length, part in enumerate(parts, 1):
        if part == "**":
            counts = set(range(min(counts), len(names) + 1))
        else:
            counts = {n + 1 for n in counts if n < len(names) and fnmatch(names[n], part)}
        if not counts:
            break
        if len(names) in counts:
            lengths.add(length)
    return lengths


def beta_grep_tool(ctx: AgentToolContext) -> BetaAsyncFunctionTool[Any]:
    """Searches with the first `rg` on `PATH` that resolves to somewhere outside
    `workdir` and `allowed_roots`, or with a built-in search when there is none.
    `rg` runs for at most 60 seconds, and of the variables of the process it gets
    only the locale, `TZ` and `TMPDIR`.
    """

    @beta_async_tool(name="grep", input_schema=BetaManagedAgentsAgentToolset20260401GrepInput)
    async def grep(pattern: str, path: Optional[str] = None) -> str:
        """Search file contents for a regular expression."""
        with _refused_by("grep"):
            root, rel = _locate_readable(ctx, path or ".")
            search = root.path_for_subprocess(rel).value

        rg = None
        with suppress(SecureProcessError):
            rg = await Programs.not_inside(_trusted(ctx.workdir, *ctx.allowed_roots)).find("rg")
        if rg and (found := await _run_ripgrep(rg, pattern, search)) is not None:
            return found

        try:
            rx = re.compile(pattern)
        except re.error as e:
            raise ToolError(f"grep: invalid regex: {e}") from e
        with _refused_by("grep"), _walk_deadline():
            return _walk_grep(rx, root, rel, search)

    return grep


async def _run_ripgrep(rg: Program, pattern: str, search: str) -> str | None:
    """`None` if `rg` is a script that cannot find its program, such as a version manager's."""
    # `rg` 13 and older drop every leading `=` of the pattern.
    if pattern.startswith("="):
        pattern = f"[=]{pattern[1:]}"
    try:
        result = await run(
            rg,
            args("--no-config -n --no-heading --regexp={} -- {}", pattern, search),
            cwd=TrustedPath.trust("/"),
            timeout=_GREP_TIMEOUT,
            max_bytes=GREP_OUTPUT_LIMIT,
            exits={0: "matches", 1: "no matches", 126: "not found", 127: "not found"},
        )
    except SecureProcessError as e:
        raise ToolError(f"grep: {e}\n{e.stderr}{e.output}".rstrip()) from e

    if isinstance(result, Truncated):
        return f"{result.head}\n[output truncated at {GREP_OUTPUT_LIMIT} bytes]"
    if result.exit == "not found":
        return None
    return result.stdout if result.exit == "matches" else result.exit


@contextmanager
def _walk_deadline() -> Iterator[None]:
    """Stop a walk that uses `_GREP_CPU_SECONDS`, if this thread can take a signal that the host leaves unused."""

    def expire(_signum: int, frame: FrameType | None) -> None:
        # Raised elsewhere, it could be swallowed or skip the disarm. Wait for a tick.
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


def _walk_grep(rx: re.Pattern[str], root: Root, rel: str, search: str) -> str:
    hits: list[str] = []
    budget = GREP_OUTPUT_LIMIT
    seen = 0

    def push(line: str) -> bool:
        nonlocal budget
        budget -= len(line) + 1
        if budget < 0:
            hits.append(f"[output truncated at {GREP_OUTPUT_LIMIT} bytes]")
            return False
        hits.append(line)
        return True

    def scan(path: str, shown: str) -> bool:
        with suppress(SecureFSError), root.read_stream(path) as file:
            if file is None or b"\x00" in file.content.read(512):
                return True
            file.content.seek(0)
            for i, raw in enumerate(file.content, 1):
                # Cap line length: `pattern` is model-supplied and Python's
                # `re` backtracks, so a pathological pattern against a very
                # long line is a ReDoS.
                if len(raw) > GREP_MAX_LINE_LENGTH:
                    continue
                line = raw.decode(errors="replace").rstrip("\r\n")
                if rx.search(line) and not push(f"{shown}:{i}:{line}"):
                    return False
        return True

    def visit(entry: Entry) -> Verdict:
        nonlocal seen
        if entry.kind != "file":
            return "skip" if PurePosixPath(entry.path).name in (".git", "node_modules") else None
        seen += 1
        shown = os.path.join(search, PurePosixPath(entry.path).relative_to(rel))
        return None if seen <= WALK_MAX_ENTRIES and scan(entry.path, shown) else "stop"

    stat = root.stat(rel)
    if stat and stat.kind == "file":
        scan(rel, search)
    else:
        root.walk(rel, visit, if_unlistable="skip", max_entries=None, max_depth=128)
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
