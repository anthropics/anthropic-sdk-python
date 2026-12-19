"""The one way to start a process and to signal one. There is no shell, no bare program name, no inherited environment
and no call without a time limit and a cap on the output. What starts or waits is async.
POSIX only: on Windows every start is refused.
"""

from __future__ import annotations

import os
import re
import sys
import time
import errno as errnos
import atexit
import signal as signals
import secrets
import threading
import subprocess
from typing import IO, Generic, Literal, TypeVar, NamedTuple
from functools import partial
from contextlib import suppress
from collections.abc import Mapping, Callable, Sequence
from typing_extensions import LiteralString

import anyio
from anyio.to_thread import run_sync

from ._secure_fs import Key, TrustedPath, SecureFSError, SubprocessPath, construct, inside_any, resolve_trusted

_T = TypeVar("_T")
_Word = TypeVar("_Word", bound=str)

SecureProcessErrorCode = Literal["invalid-argument", "cannot-start", "timed-out", "unexpected-exit", "killed", "closed"]

MESSAGES: dict[SecureProcessErrorCode, str] = {
    "invalid-argument": "not an argument this module accepts",
    "cannot-start": "could not be started",
    "timed-out": "ran longer than its time limit",
    "unexpected-exit": "ended with an exit code that is not expected",
    "killed": "was ended by a signal",
    "closed": "is not running any more",
}


class SecureProcessError(Exception):
    code: SecureProcessErrorCode

    exit_code: int | None
    """Of `unexpected-exit`."""

    stderr: str
    """Bounded and terminal-safe. It may contain host paths."""

    output: str
    """What stdout brought before an exchange failed or a run hit its time limit. Bounded and terminal-safe."""

    def __init__(
        self,
        code: SecureProcessErrorCode,
        program: str,
        *,
        fact: str | int | None = None,
        detail: str | None = None,
        stderr: str = "",
        output: str = "",
    ) -> None:
        """
        Args:
            program: The file name only. Empty in `args`.
            fact: The exit code, the signal or the errno.
        """
        super().__init__(
            (f"{program} " if program else "")
            + MESSAGES[code]
            + (f" ({fact})" if fact is not None else "")
            + (f": {detail}" if detail else "")
        )
        self.code = code
        self.exit_code = fact if isinstance(fact, int) else None
        self.stderr = stderr
        self.output = output


class Program:
    """A program file to run. Only `Programs` makes one."""

    def __init__(self, _key: Key, *, file: str, argv0: str, name: str) -> None:
        self._file = file  # what the kernel gets, every link followed
        self._argv0 = argv0  # what the program is told its name is
        self._name = name  # for messages


class Programs:
    """Makes every `Program`, none from a directory that untrusted parties can write. It looks at no `#!` line and no
    cwd. To pyright a path or a name is literal text. Nothing looks at run time."""

    def __init__(self, _key: Key, dirs: Sequence[TrustedPath]) -> None:
        self._not_inside = dirs

    @staticmethod
    def not_inside(dirs: Sequence[TrustedPath]) -> Programs:
        """`dirs`: what untrusted parties can write, such as the workdir."""
        return Programs(construct, dirs)

    async def at(self, path: LiteralString) -> Program:
        """A fixed absolute path, such as `/bin/bash`. It must not lead into a not_inside directory or through a link in
        one."""
        return await run_sync(self._at, path)

    async def find(self, name: LiteralString) -> Program | None:
        """The first program of that name on the host PATH, or `None`. What `at` would refuse is passed over."""
        return await run_sync(self._find, name)

    def _at(self, path: str) -> Program:
        name = os.path.basename(path)
        if not path.startswith("/"):
            raise invalid("the program is not an absolute path", name)
        untrusted = self._untrusted(name)
        try:
            places = places_of(path)
        except (OSError, SecureFSError) as error:
            raise cannot_start(name, errno_of(error)) from None
        if untrusted(places):
            raise invalid("the program is inside a not_inside directory, or a link on the way to it is", name)
        return Program(construct, file=places[0], argv0=path, name=name)

    def _find(self, name: str) -> Program | None:
        untrusted = self._untrusted(name)
        for dir in kept_entries("PATH", os.environ.get("PATH", "")):
            try:
                places = places_of(dir + "/" + name)
            except (OSError, SecureFSError):
                continue
            if not untrusted(places) and os.path.isfile(places[0]) and os.access(places[0], os.X_OK):
                return Program(construct, file=places[0], argv0=name, name=name)
        return None

    def _untrusted(self, name: str) -> Callable[[list[str]], bool]:
        """Whether one of these places is inside one of the directories."""
        try:
            inside = inside_any(self._not_inside)
        except SecureFSError:
            raise invalid("a not_inside directory could not be resolved", name) from None
        return lambda places: any(map(inside, places))


class Args:
    """An argument list that only `args` can build."""

    def __init__(self, _key: Key, list: tuple[str, ...]) -> None:
        self._list = list


def args(template: LiteralString, *values: str | TrustedPath | SubprocessPath) -> Args:
    """The literal text is split on whitespace and trusted. Each `{}` takes a value, which is one argument and meets no
    shell. A value that starts with `-` is refused unless literal text is attached in front of it: `--regexp={}`."""
    literals = template.split("{}")
    if len(literals) != len(values) + 1:
        raise invalid(f"the template has {len(literals) - 1} places for {len(values)} values")

    built: list[str] = []
    for i, literal in enumerate(literals):
        words = re.split(r"[ \t\n\v\f\r]+", literal)
        # The first word touches the value before it, the last word touches the value after it.
        if i > 0 and (words.pop(0) != "" or (not words and i < len(values))):
            raise invalid(f"value {i} must be followed by whitespace")
        prefix = words.pop() if i < len(values) else ""
        built += [word for word in words if word != ""]
        if i == len(values):
            break

        value = values[i]
        position = f"value {i + 1}"
        text = value.value if isinstance(value, (TrustedPath, SubprocessPath)) else value
        # A value from JSON that nobody looked at can be a number or a list, and the rules below are about strings.
        if not isinstance(text, str):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise invalid(f"{position} is not a string, a TrustedPath or a SubprocessPath")
        if "\0" in text:
            raise invalid(f"{position} contains a NUL")
        if re.search("[\ud800-\udfff]", text):
            raise invalid(f"{position} is not Unicode text")
        # With nothing but dashes in front, the value would choose the option.
        if re.fullmatch("-+", prefix):
            raise invalid(f"{position} would name the option itself")
        if prefix == "" and text.startswith("-"):
            raise invalid(f"{position} starts with '-'. Attach it to literal text, as in --option={{}} or ./{{}}")
        built.append(prefix + text)
    return Args(construct, tuple(built))


class HostWithout(NamedTuple):
    """The host's variables without `names`. An entry is a name, or a prefix that ends in `*`. This is no boundary."""

    names: list[str]
    add: Mapping[str, str] | None = None


class Exactly(NamedTuple):
    """These, and a PATH if they have none. Here and in `add`, an empty name, `=` in a name and a NUL are refused."""

    vars: Mapping[str, str]


Env = HostWithout | Exactly
"""What the child of a session sees. PATH and the loader's variables lose their empty and relative entries.
What a program reads for itself (PYTHONPATH, BASH_ENV) is handed on."""


class RunResult(Generic[_Word]):
    """The child process ran to its end. Not a tuple, so that nobody unpacks it without a look at which result it is."""

    def __init__(self, *, exit: _Word, stdout: str) -> None:
        self.exit = exit
        self.stdout = stdout


class Truncated:
    """A cut result has a `head` and no `stdout`, so that it cannot be read as a whole one."""

    def __init__(self, *, head: str) -> None:
        self.head = head


async def run(
    program: Program,
    args: Args,
    *,
    cwd: TrustedPath | SubprocessPath,
    timeout: float,
    max_bytes: int,
    exits: Mapping[int, _Word],
) -> RunResult[_Word] | Truncated:
    """Starts the program with an empty stdin, a short list of variables and a fixed PATH, and waits for its end.

    Args:
        timeout: In seconds.
        max_bytes: The cap on stdout. At the cap the child is stopped, and the result is the head.
        exits: The expected exit codes, and what each one means: `{0: "found", 1: "nothing"}`. Any other one raises.
    """
    name = program._name
    check_timeout(timeout, name)
    check_max_bytes(max_bytes, name)
    child = Child(is_session=False)
    stdout = Head(max_bytes)
    stderr = Head(STDERR_MAX_BYTES)

    def call() -> RunResult[_Word] | Truncated:
        # stderr is read to the end even when full, so that a noisy child never blocks on a full pipe.
        child.start(program, args, env=minimal_env(), cwd=cwd, takes=[stdout.add, stderr.add])
        with child.changed:
            in_time = child.wait_for_end(timeout, lambda: stdout.overflowed)
            child.stop()

            if not in_time:
                raise SecureProcessError("timed-out", name, stderr=stderr.text(), output=stdout.text())
            if stdout.overflowed:
                return Truncated(head=stdout.text())
            if isinstance(child.end, str):
                raise SecureProcessError("killed", name, fact=child.end, stderr=stderr.text())
            if child.end not in exits:
                raise SecureProcessError("unexpected-exit", name, fact=child.end, stderr=stderr.text())
            return RunResult(exit=exits[child.end], stdout=stdout.text())

    return await in_thread(call, child)


class Exchange:
    """The whole answer. Not a tuple, for the reason that `RunResult` gives."""

    def __init__(self, *, stdout: str, stderr: str, rest: str) -> None:
        self.stdout = stdout
        self.stderr = stderr
        self.rest = rest  # what follows the marker on its line of stdout


class TruncatedExchange:
    """The cap counts for each stream, and the head is kept."""

    def __init__(self, *, stdout_head: str, stderr_head: str, rest: str) -> None:
        self.stdout_head = stdout_head
        self.stderr_head = stderr_head
        self.rest = rest


class Session:
    """A program that stays, such as a shell, and answers one exchange after the other."""

    def __init__(self, _key: Key, name: str, child: Child) -> None:
        self._name = name
        self._child = child
        self._waiting: tuple[Answer, Answer] | None = None  # stdout and stderr of the exchange in flight
        self._turn = anyio.Lock()

    @staticmethod
    async def start(program: Program, args: Args, *, env: Env, cwd: TrustedPath | SubprocessPath) -> Session:
        """Raises if the child cannot be started."""
        child = Child(is_session=True)
        session = Session(construct, program._name, child)
        takes = [partial(session._take, 0), partial(session._take, 1)]
        await in_thread(partial(child.start, program, args, env=session_env(env), cwd=cwd, takes=takes), child)
        return session

    @property
    def has_watchdog(self) -> bool:
        """Whether a watchdog started for this session."""
        return self._child.watchdog is not None

    @property
    def closed(self) -> bool:
        """True from a time limit, a cancellation, `close` or the exit of the child on."""
        return self._child.stopped or self._child.exited

    async def exchange(
        self, input: Callable[[str], str], *, max_bytes: int, timeout: float
    ) -> Exchange | TruncatedExchange:
        """Writes what `input` returns, then reads stdout and stderr, each up to the marker and the end of its line.
        Calls run one at a time. A time limit, a cancellation or the end of the child closes the session."""
        async with self._turn:
            check_timeout(timeout, self._name)
            check_max_bytes(max_bytes, self._name)
            # Fresh for every call, and nothing in it needs quoting in a shell. This rules out a match by accident, not
            # one on purpose: the child can read the marker, and so can whatever an earlier call left running.
            marker = "end-" + secrets.token_hex(16)
            text = input(marker)
            if re.search("[\ud800-\udfff]", text):
                raise invalid("input is not Unicode text", self._name)
            stdout, stderr = Answer(marker, max_bytes), Answer(marker, max_bytes)
            return await in_thread(partial(self._exchange, stdout, stderr, text.encode(), timeout), self._child)

    async def close(self) -> None:
        """Stops the child and what it started, any number of times. Returns once they are gone, and never raises."""
        await stop(self._child)

    def _exchange(self, stdout: Answer, stderr: Answer, data: bytes, timeout: float) -> Exchange | TruncatedExchange:
        child = self._child
        with child.changed:
            if self.closed:
                child.stop()
                raise SecureProcessError("closed", self._name)

            self._waiting = (stdout, stderr)
            # On a thread of its own: a child that does not read must not hold up the caller.
            child.thread(child.write, data)
            in_time = child.wait_for_end(timeout, lambda: stdout.rest is not None and stderr.rest is not None)
            # Its output ends here.
            self._waiting = None
            by_itself = in_time and not child.stopped
            rest = None if stderr.rest is None else stdout.rest
            if rest is None:
                # The caller hears why once the stop is over.
                child.stop()

        # A long text takes a while, and neither the stop nor a reader waits for it.
        out, err = stdout.text(), stderr.text()
        if rest is None:
            if not by_itself:
                raise SecureProcessError("closed" if in_time else "timed-out", self._name, stderr=err, output=out)
            why = "killed" if isinstance(child.end, str) else "unexpected-exit"
            raise SecureProcessError(why, self._name, fact=child.end, stderr=err, output=out)
        if stdout.output.overflowed or stderr.output.overflowed:
            return TruncatedExchange(stdout_head=out, stderr_head=err, rest=rest)
        return Exchange(stdout=out, stderr=err, rest=rest)

    def _take(self, stream: int, chunk: bytes) -> None:
        # Output that nobody waits for, such as a background job's, is dropped, so that its writer never blocks.
        if self._waiting is not None:
            self._waiting[stream].add(chunk)


async def in_thread(call: Callable[[], _T], child: Child) -> _T:
    """Runs blocking code about one child on another thread. An error or a cancellation stops the child first."""
    try:
        # A limiter of its own: a call can last as long as its time limit, and must not use up the threads that short
        # calls share.
        return await run_sync(call, abandon_on_cancel=True, limiter=anyio.CapacityLimiter(1))
    except (Exception, anyio.get_cancelled_exc_class()):
        await stop(child)
        raise


async def stop(child: Child) -> None:
    """Without a new thread: a command can use up the processes that the user may have, and a thread counts as one."""
    with anyio.CancelScope(shield=True):
        while not child.stop(timeout=0):
            await anyio.sleep(POLL)


live: set[Child] = set()


@atexit.register
def stop_all() -> None:
    """The children have a session of their own, so the end of the host does not reach them by itself. This hook stops
    them, and the watchdogs do if a signal kills the host: a signal handler would change what the signal does to it."""
    sweep(list(live), lists=LINUX and bool(live))


def sweep(children: list[Child], *, lists: bool) -> None:
    """A listing misses what starts while it is made. So on Linux another one follows until it adds nothing, because a
    process that got SIGKILL starts no more."""
    end = time.monotonic() + REAP
    more = True
    while more:
        table = process_table() if lists else []
        more = any([child.sweep(table) for child in children]) and LINUX and time.monotonic() < end


Take = Callable[[bytes], None]


class Child:
    """One spawned process and what it started. Its threads do the waiting, and a caller waits on `changed` only."""

    def __init__(self, *, is_session: bool) -> None:
        # stdin is a pipe, and a stop also finds what has left the group. Else stdin is empty.
        self.is_session = is_session
        self.owner = os.getpid()  # after a fork of the host the child belongs to the process that started it
        self.changed = threading.Condition()  # guards everything below
        self.proc: subprocess.Popen[bytes] | None = None
        self.watchdog: subprocess.Popen[bytes] | None = None  # kills the group once this process is gone
        self.stopped = False  # somebody asked for the end: a time limit, a cap, close, a cancellation
        # True from the moment the child itself is gone, even if something else still holds its pipes.
        self.exited = False
        self.gone = True  # there is no child yet, or the stop is over
        self.end: int | str = "unknown"  # an exit code, or the name of a signal
        self.found: dict[int, Proc] = {}  # what the sweep signaled, by pid
        self.open_pipes = 0

    def start(
        self, program: Program, args: Args, *, env: dict[str, str], cwd: TrustedPath | SubprocessPath, takes: list[Take]
    ) -> None:
        """`takes`: who gets the chunks of stdout and of stderr, under the lock."""
        if sys.platform == "win32":
            raise cannot_start(program._name, detail="Windows is not supported")
        if not isinstance(cwd, (TrustedPath, SubprocessPath)):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise invalid("cwd is not a TrustedPath or a SubprocessPath", program._name)
        with self.changed:
            if self.stopped:
                raise cannot_start(program._name)
            # On the list before the spawn, so that the exit hook knows of a start in progress.
            live.add(self)
            self.gone = False
        try:
            # Before the child, because its stop must not need a new thread.
            self.thread(self.stop_tree)
            proc = subprocess.Popen(
                [program._argv0, *args._list],
                executable=program._file,
                cwd=cwd.value,
                env=env,
                stdin=subprocess.PIPE if self.is_session else subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=0,
                # A new session: the child leads a group that can be signaled as one, and has no terminal to prompt on.
                start_new_session=True,
            )
        except BaseException as error:
            with self.changed:
                self.gone = True
                self.changed.notify_all()
            live.discard(self)
            # Any other error, such as the one of a fork while Python ends, leaves as it is.
            if not isinstance(error, (OSError, ValueError)):
                raise
            # ENOENT does not say which of the two is missing.
            missing = None if os.path.isdir(cwd.value) else "the working directory is missing"
            # Python's own error names the path, so only its errno is kept.
            raise cannot_start(program._name, errno_of(error), missing) from None

        with self.changed:
            self.proc = proc
            self.open_pipes = 2
            self.changed.notify_all()
            # Its stdin ends once this process and its forked copies have, whatever ends them. It keeps the output open,
            # because a pipe that nobody reads ends a writer with SIGPIPE, and the shell that started it then goes on.
            # If it cannot start, the child runs without one.
            with suppress(Exception):
                self.watchdog = subprocess.Popen(
                    ["/bin/sh", "-c", "read _; kill -KILL -$0", str(proc.pid)],
                    cwd="/",
                    env={},
                    stdin=subprocess.PIPE,
                    stdout=proc.stdout,
                    stderr=proc.stderr,
                    start_new_session=True,
                )
            self.thread(self.reap)
            for pipe, take in zip([proc.stdout, proc.stderr], takes, strict=True):
                self.thread(self.read, pipe, take)

    def wait_for_end(self, timeout: float, done: Callable[[], bool]) -> bool:
        """Under the lock. Until the child is gone and its output has been read, or somebody stops it or `done` says so.
        False: the time is over."""
        end = time.monotonic() + timeout
        self.changed.wait_for(lambda: self.exited or self.stopped or done(), timeout)
        # What the child wrote last is still in the pipes, and they end once it is read. Only a process that no sweep
        # finds can keep them open. The stop of what the child left behind is waited for here too.
        left = min(DRAIN, end - time.monotonic())
        self.changed.wait_for(lambda: (self.open_pipes == 0 and self.gone) or self.stopped or done(), left)
        return time.monotonic() < end

    def stop(self, timeout: float | None = None) -> bool:
        """Stops the child and what it started, any number of times, and waits until that is over. False: it is not."""
        # A forked copy of the host has no thread that would notice the end of the child.
        if self.owner != os.getpid():
            return True
        with self.changed:
            self.stopped = True
            self.changed.notify_all()
            return self.changed.wait_for(lambda: self.gone, timeout)

    def sweep(self, table: list[Proc]) -> bool:
        """Sends SIGKILL to the group and to every process in the table that descends from the leader or (Linux) is in its
        session. For a Session, returns whether one of them is new."""
        # Before the lock: one that another thread held at the fork never opens in the copy.
        if self.owner != os.getpid():
            return False
        with self.changed:
            # The exit hook can come during a start. The spawn and the note of it are two steps on another thread, which
            # stands still once Python has ended, so a hook that does not wait leaves a child that nobody knows of.
            self.changed.wait_for(lambda: self.proc is not None or self.gone, REAP)
            if self.proc is None or self.gone:
                return False
            leader = self.proc.pid
            # Until the leader is reaped the number is ours. After that it stays reserved while its group or its session
            # has members, so a process that answers to it now is a stranger.
            ours = not self.exited or not send(leader, 0)
            found: dict[int, Proc] = {}
            before = -1
            while before != len(found):
                before = len(found)
                for proc in table:
                    if proc.ppid in found or (ours and leader in (proc.ppid, proc.session)):
                        found[proc.pid] = proc
            earlier = self.found
            self.found = {**earlier, **found}
            # To each by its own number as well, or one that leaves the group right after the listing would get none.
            # One that belongs to another user does not count: it goes on, and so would the listings.
            targets = [-leader, *found] if ours else []
            sent = {pid for pid in targets if send(pid, signals.SIGKILL) or not send(pid, 0)}
            if self.watchdog:
                self.watchdog.kill()
            return self.is_session and bool(sent & found.keys() - earlier.keys())

    def reap(self) -> None:
        assert self.proc is not None
        try:
            code = os.waitstatus_to_exitcode(os.waitpid(self.proc.pid, 0)[1])
        except ChildProcessError:
            code = None  # the host ignores SIGCHLD, which Popen takes for exit code 0
        self.proc.returncode = code or 0  # so that Popen neither waits again nor warns
        names = {-signal.value: signal.name for signal in signals.Signals}
        with self.changed:
            self.end = "unknown" if code is None else code if code >= 0 else names.get(code, str(-code))
            self.exited = True
            self.changed.notify_all()

    def read(self, pipe: IO[bytes], take: Take) -> None:
        """To the end, whoever listens: a writer would die of a broken pipe, and the shell that started it would go on. A
        process that no sweep finds can hold the pipe open, and this thread then stays with it."""
        with pipe:
            while chunk := pipe.read(READ_CHUNK_BYTES):
                with self.changed:
                    take(chunk)
                    self.changed.notify_all()
        with self.changed:
            self.open_pipes -= 1
            self.changed.notify_all()

    def write(self, data: bytes) -> None:
        assert self.proc is not None and self.proc.stdin is not None
        try:
            view = memoryview(data)
            while view:
                view = view[self.proc.stdin.write(view) :]
        except (OSError, ValueError):
            pass  # the child went away, which the thread that waits for it reports

    def stop_tree(self) -> None:
        with self.changed:
            self.changed.wait_for(lambda: self.gone or (self.proc is not None and (self.stopped or self.exited)))
        if self.proc is None:
            return  # it could not be started
        # Once a parent is gone, nothing leads to a child that left the group, and a ps has nothing to go by.
        sweep([self], lists=self.is_session and (LINUX or not self.exited))
        # So that the leader and what was listed are gone when the call returns. A process that is stuck in the kernel
        # does not die on time, and the caller's time limit still has to hold.
        end = time.monotonic() + REAP
        with self.changed:
            while self.left() and time.monotonic() < end:
                self.changed.wait(POLL)
        live.discard(self)
        with self.changed:
            self.gone = True
            self.changed.notify_all()
        if self.proc.stdin:
            self.proc.stdin.close()
        if self.watchdog:
            self.watchdog.communicate()  # it has no time limit, and nobody waits for this thread any more

    def left(self) -> bool:
        """Whether the leader, or something that the sweep signaled, is still running."""
        assert self.proc is not None

        def runs(known: Proc) -> bool:
            # A process that has ended answers to signal 0 until it is reaped, and in a container nobody may ever reap
            # it. So Linux looks at the state.
            if not LINUX:
                return send(known.pid, 0)
            proc = read_proc(known.pid)
            return proc is not None and proc.start == known.start and not proc.over

        return not self.exited or any(map(runs, self.found.values())) or (not LINUX and send(-self.proc.pid, 0))

    def thread(self, target: Callable[..., None], *args: object) -> None:
        threading.Thread(target=target, args=args, daemon=True).start()


class Proc(NamedTuple):
    """`start` tells a process from a later one with the same pid. `over`: it has ended and only waits to be reaped."""

    pid: int
    ppid: int
    session: int
    start: bytes
    over: bool


def read_proc(pid: int | str) -> Proc | None:
    try:
        with open(f"/proc/{pid}/stat", "rb") as file:
            # The name, in brackets, can hold anything. After the last bracket come the state, the parent, the group and
            # the session. The start time is the 20th.
            fields = file.read().rpartition(b")")[2].split()
    except OSError:
        return None  # it is gone
    return Proc(int(pid), int(fields[1]), int(fields[3]), fields[19], fields[0] in (b"Z", b"X"))


def process_table() -> list[Proc]:
    """On Linux from /proc, which starts no process. Elsewhere from one ps."""
    try:
        if LINUX:
            # A /proc that was mounted for another pid namespace has other numbers for the same processes, so a signal
            # would go to a stranger.
            if os.readlink("/proc/self") != str(os.getpid()):
                return []
            return [proc for name in os.listdir("/proc") if name.isdigit() and (proc := read_proc(name))]
        # Some ps read "pid=,ppid=" as one column with a heading, so each has its own -o.
        listed = subprocess.run(
            ["/bin/ps", "-A", "-o", "pid=", "-o", "ppid=", "-o", "lstart="],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=PS,
            env={"LC_ALL": "C", "TZ": "UTC"},
            cwd="/",
        ).stdout
    except subprocess.TimeoutExpired as slow:
        listed = slow.stdout or b""
    except OSError:
        return []
    lines = re.findall(rb"^\s*(\d+)\s+(\d+)\s+(.+)$", listed, re.MULTILINE)
    return [Proc(int(pid), int(ppid), -1, start, False) for pid, ppid, start in lines]


def send(pid: int, signal: int) -> bool:
    """False: it did not get the signal. With 0, which only asks: nobody is there."""
    if abs(pid) <= 1:  # 0 is this process's own group, 1 is init, -1 is everything this user runs
        return False
    try:
        os.kill(pid, signal)
    except PermissionError:
        return signal == 0  # somebody is there, and belongs to another user
    except OSError:
        return False
    return True


def minimal_env() -> dict[str, str]:
    """A short allow-list and a fixed PATH. No HOME."""
    names = ("LANG", "LC_ALL", "LC_CTYPE", "TZ", "TMPDIR")
    return {"PATH": FALLBACK_PATH, **{name: os.environ[name] for name in names if name in os.environ}}


def session_env(env: Env) -> dict[str, str]:
    for name, value in (env.vars if isinstance(env, Exactly) else env.add or {}).items():
        if not name or re.search("[=\0]", name) or "\0" in value:
            raise invalid("a variable has an empty name, '=' or a NUL in its name, or a NUL in its value")
    if isinstance(env, Exactly):
        given = env.vars
    else:
        host = {
            name: value
            for name, value in os.environ.items()
            if not any(name.startswith(entry[:-1]) if entry.endswith("*") else name == entry for entry in env.names)
        }
        given = {**host, **(env.add or {})}

    vars = {"PATH": FALLBACK_PATH}
    for name, value in given.items():
        if name == "PATH" or LOADER_PATH.fullmatch(name) or LOADER_FILES.fullmatch(name):
            value = ":".join(kept_entries(name, value))
            if not value:
                continue  # a variable of the loader's of which nothing is left is not passed on
        vars[name] = value
    return vars


# Where the loader looks for the libraries of a program, and which files it pulls in, before the program runs a line of
# its own. The DYLD_ names are those of macOS.
LOADER_PATH = re.compile(r"(LD_LIBRARY|DYLD_([A-Z]+_)?(LIBRARY|FRAMEWORK))_PATH")
LOADER_FILES = re.compile(r"LD_PRELOAD|LD_AUDIT|DYLD_INSERT_LIBRARIES")


def kept_entries(name: str, value: str) -> list[str]:
    """An empty or relative entry means the working directory. glibc takes `;` in its search path too, ` ` in
    LD_PRELOAD. It looks for a file name with no slash on that path, not in the working directory, so it stays."""
    between = "[:;]" if LOADER_PATH.fullmatch(name) else "[: ]" if name == "LD_PRELOAD" else ":"
    bare = name in ("LD_PRELOAD", "LD_AUDIT")
    return [
        entry for entry in re.split(between, value) if entry.startswith("/") or (bare and entry and "/" not in entry)
    ]


# String sequences (DCS, SOS, OSC, PM, APC) end at BEL, at ST or with their line, so none swallows the rest.
# Every ESC and C1 character is matched by some branch, so the text that is left cannot form a sequence again.
UNPRINTABLE = re.compile(
    "|".join(
        [
            r"\x1b[PX\]^_][^\x07\x1b\x9c\n]*(?:\x07|\x1b\\|\x9c)?",
            r"\x1b\[[0-?]*[ -/]*[@-~]",  # CSI
            r"\x1b[ -/]*[0-~]",  # every other escape
            r"[\x00-\x08\x0b-\x1f\x7f-\x9f]",  # control characters, except tab and newline
        ]
    )
)


def to_text(data: bytes) -> str:
    return UNPRINTABLE.sub("", data.decode("utf-8", "replace"))


class Head:
    """Keeps the first bytes and counts the rest as overflow."""

    def __init__(self, max_bytes: int) -> None:
        self.data = bytearray()
        self.max_bytes = max_bytes
        self.overflowed = False

    def add(self, chunk: bytes) -> None:
        room = self.max_bytes - len(self.data)
        self.overflowed = self.overflowed or len(chunk) > room
        self.data += chunk[:room]

    def text(self) -> str:
        return to_text(bytes(self.data))


class Answer:
    """What one stream brings of an exchange."""

    def __init__(self, marker: str, max_bytes: int) -> None:
        self.marker = marker.encode()
        self.output = Head(max_bytes)  # what came before the marker
        self.held = b""  # from the marker on. Until it comes, the last bytes, which may be its start
        self.rest: str | None = None  # what follows the marker on its line, once the line is over

    def add(self, chunk: bytes) -> None:
        if self.rest is not None:
            return
        data = self.held + chunk
        at = data.find(self.marker)
        before = at if at >= 0 else max(0, len(data) - len(self.marker) + 1)
        self.output.add(data[:before])
        self.held = data[before:]
        line, newline, _ = self.held[len(self.marker) :][:REST_MAX_BYTES].partition(b"\n")
        if newline or len(line) == REST_MAX_BYTES:
            self.rest = to_text(line)

    def text(self) -> str:
        """The output. If the marker never came, all that did."""
        if self.marker not in self.held:
            self.output.add(self.held)
        return self.output.text()


def check_timeout(timeout: object, program: str) -> None:
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or not 0.001 <= timeout <= MAX_TIMEOUT:
        raise invalid(f"timeout must be a number of seconds from 0.001 to {MAX_TIMEOUT}", program)


def check_max_bytes(max_bytes: object, program: str) -> None:
    """0 is a cap like any other."""
    if type(max_bytes) is not int or max_bytes < 0:
        raise invalid("max_bytes must be a whole number that is not negative", program)


def invalid(detail: str, program: str = "") -> SecureProcessError:
    return SecureProcessError("invalid-argument", program, detail=detail)


def cannot_start(program: str, errno: str | None = None, detail: str | None = None) -> SecureProcessError:
    return SecureProcessError("cannot-start", program, fact=errno, detail=detail)


def errno_of(error: Exception) -> str | None:
    errno = getattr(error, "errno", None)
    return errno if isinstance(error, SecureFSError) else errnos.errorcode.get(errno or 0)


def places_of(path: str) -> list[str]:
    """Where a path leads, then where each link on the way sits. Fails if nothing is there."""
    os.stat(path)
    return resolve_trusted(path)


LINUX = sys.platform == "linux"
STDERR_MAX_BYTES = 8 * 1024
REST_MAX_BYTES = 1024
READ_CHUNK_BYTES = 64 * 1024
# In seconds, like the four below.
MAX_TIMEOUT = (2**31 - 1) / 1000
DRAIN = 2.0  # how long a process outside the group may hold the pipes open after the child has exited
REAP = 2.0  # how long what got SIGKILL has to disappear before the call returns without it
POLL = 0.02  # how often that wait looks whether they are gone
PS = 0.5  # how long the listing may take where it needs a process of its own
# The PATH of every child process of run, and of a session with nothing left of its own. To glibc and to bash an
# empty PATH means the working directory, and without one bash takes the PATH it was built with.
FALLBACK_PATH = "/usr/bin:/bin"
