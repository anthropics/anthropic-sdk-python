from __future__ import annotations

import os
import re
import sys
import json
import time
import signal
import threading
import subprocess
from typing import Any
from pathlib import Path
from functools import partial
from contextlib import asynccontextmanager
from unittest.mock import Mock
from collections.abc import Callable, Awaitable, Coroutine, AsyncGenerator

import anyio
import pytest

from anthropic import _secure_process as S
from anthropic._secure_fs import Root

from .run_case import LONG, Box, plant, trust, anywhere, run_case

TABLE: Any = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))
CASES = [(area, case) for area in ("args", "env", "programs", "clean", "marker") for case in TABLE[area]]

# The tests read /proc and have only been run on Linux.
pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="needs Linux")


def is_running(pid: int) -> bool:
    try:
        stat = Path(f"/proc/{pid}/stat").read_text(encoding="latin-1")
    except OSError:
        return False
    return stat[stat.rindex(")") + 2] not in "ZX"


@pytest.fixture
def base(tmp_path: Path) -> str:
    return os.path.realpath(tmp_path)


@pytest.fixture
def basic(base: str) -> dict[str, Any]:
    return {"cwd": trust(base), "timeout": LONG, "max_bytes": 1000, "exits": {0: "ok"}}


async def script(base: str, body: str) -> S.Program:
    return await anywhere.at(plant(base + "/bin/script", body))


@asynccontextmanager
async def session_of(program: S.Program, cwd: str, env: S.Env | None = None) -> AsyncGenerator[S.Session]:
    session = await S.Session.start(program, S.args(""), env=env or S.Exactly({}), cwd=trust(cwd))
    try:
        yield session
    finally:
        await session.close()


@asynccontextmanager
async def shell(cwd: str, env: S.Env | None = None) -> AsyncGenerator[S.Session]:
    async with session_of(await anywhere.at("/bin/sh"), cwd, env) as session:
        yield session


limits: dict[str, Any] = {"max_bytes": 100, "timeout": LONG}


def end(marker: str) -> str:
    """What ends an exchange of a shell."""
    return f"echo {marker} $?; echo {marker} >&2\n"


async def until(fact: Callable[[], bool]) -> None:
    with anyio.fail_after(LONG):
        while not fact():
            await anyio.sleep(0.01)


async def written(path: str, lines: int = 1) -> list[str]:
    """What the file holds, once it holds that many lines."""
    await until(lambda: os.path.exists(path) and Path(path).read_text().count("\n") == lines)
    return Path(path).read_text().split("\n")


async def failure(call: Awaitable[object]) -> S.SecureProcessError:
    with pytest.raises(S.SecureProcessError) as raised:
        await call
    return raised.value


async def needs(name: Any) -> None:
    if await anywhere.find(name) is None:
        pytest.skip(f"no {name} on the PATH")


@pytest.fixture(scope="module")
async def box(tmp_path_factory: pytest.TempPathFactory) -> AsyncGenerator[Box]:
    base = os.path.realpath(tmp_path_factory.mktemp("box"))
    async with shell(base) as session:
        yield Box(base, TABLE["tree"], session)


@pytest.mark.parametrize(("area", "case"), CASES, ids=lambda value: value if isinstance(value, str) else value["name"])
async def test_the_shared_table(area: str, case: Any, box: Box) -> None:
    got, want = await run_case(area, case, box)

    assert got == want


async def test_what_path_for_subprocess_returns_is_a_working_directory_or_an_argument(
    base: str, basic: dict[str, Any]
) -> None:
    plant(base + "/work/tool", "true")
    root = Root.at(trust(base), replaced_files="owner-only")
    work = root.path_for_subprocess("work")
    tool = root.path_for_subprocess("work/tool")

    program = await script(base, 'pwd; echo "$1"')

    result = await S.run(program, S.args("{}", tool), **dict(basic, cwd=work))
    other = await failure(S.run(program, S.args("{}", tool), **dict(basic, cwd=Mock(value=base))))

    assert vars(result) == {"exit": "ok", "stdout": f"{base}/work\n{base}/work/tool\n"}
    assert str(other) == "script not an argument this module accepts: cwd is not a TrustedPath or a SubprocessPath"


async def test_an_expected_exit_code_comes_back_as_the_callers_word_and_any_other_raises_with_a_terminal_safe_stderr(
    base: str, basic: dict[str, Any]
) -> None:
    program = await script(base, 'printf "\\033[31mproblem\\n" >&2; exit "$1"')
    basic["exits"] = {0: "found", 1: "nothing"}

    result = await S.run(program, S.args("1"), **basic)
    error = await failure(S.run(program, S.args("3"), **basic))

    assert vars(result) == {"exit": "nothing", "stdout": ""}
    assert (error.code, error.exit_code) == ("unexpected-exit", 3)
    assert str(error) == "script ended with an exit code that is not expected (3)"
    assert error.stderr == "problem\n"


async def test_the_end_by_a_signal_is_not_an_exit_code(base: str, basic: dict[str, Any]) -> None:
    error = await failure(S.run(await script(base, "kill -KILL $$"), S.args(""), **basic))

    assert error.code == "killed"
    assert "(SIGKILL)" in str(error)


async def test_a_lost_exit_status_is_killed_and_not_a_success(
    base: str, basic: dict[str, Any], request: pytest.FixtureRequest
) -> None:
    basic["exits"] = {0: "found", 1: "nothing"}
    request.addfinalizer(partial(signal.signal, signal.SIGCHLD, signal.signal(signal.SIGCHLD, signal.SIG_IGN)))

    error = await failure(S.run(await script(base, "exit 1"), S.args(""), **basic))

    assert error.code == "killed"
    assert str(error).endswith("(unknown)")


async def test_a_child_process_that_run_starts_reads_nothing_from_stdin(basic: dict[str, Any]) -> None:
    result = await S.run(await anywhere.at("/bin/cat"), S.args(""), **basic)

    assert vars(result) == {"exit": "ok", "stdout": ""}


async def test_at_the_time_limit_the_child_and_its_children_are_gone_and_the_error_has_what_was_read_terminal_safe(
    base: str, basic: dict[str, Any]
) -> None:
    program = await script(base, '/bin/sleep 60 & printf "\\033[31m$!\\n"; wait')

    error = await failure(S.run(program, S.args(""), **dict(basic, timeout=5.0)))

    assert error.code == "timed-out"
    assert re.fullmatch(r"\d+\n", error.output)
    await until(lambda: not is_running(int(error.output)))


async def test_at_the_cap_the_child_is_stopped_and_the_result_has_a_head_and_no_stdout(
    base: str, basic: dict[str, Any]
) -> None:
    program = await script(base, "echo $$ > pid; while :; do echo 123456789; done")

    cut = await S.run(program, S.args(""), **dict(basic, max_bytes=15))

    assert vars(cut) == {"head": "123456789\n12345"}
    assert not is_running(int((await written(base + "/pid"))[0]))


async def test_after_the_exit_of_the_child_its_output_is_read_to_the_end_of_the_pipes_for_at_most_2_s_and_never_past_the_time_limit(
    base: str, basic: dict[str, Any]
) -> None:
    await needs("setsid")
    holder = 'echo $$ > "$0"; while kill -0 "$1" 2> /dev/null; do /bin/sleep 0.01; done; echo late; exec /bin/sleep 30'
    program = await script(
        base, f'setsid /bin/sh -c \'{holder}\' "$1" $$ & until [ -s "$1" ]; do /bin/sleep 0.01; done; echo bye'
    )

    result = await S.run(program, S.args("one"), **basic)
    start = time.monotonic()
    error = await failure(S.run(program, S.args("two"), **dict(basic, timeout=1.0)))
    took = time.monotonic() - start
    # On a slow machine the second background process can be gone already, or its file missing.
    await S.run(await script(base, "kill -KILL $(cat one two); true"), S.args(""), **basic)

    assert vars(result) == {"exit": "ok", "stdout": "bye\nlate\n"}
    assert error.code == "timed-out"
    assert took < 2


async def canceled(call: Callable[[], Coroutine[Any, Any, object]], started: str) -> int:
    """Cancels the call once its child has written its number, which is returned when the cancellation has gone on."""
    async with anyio.create_task_group() as tasks:
        tasks.start_soon(call)
        await written(started)
        tasks.cancel_scope.cancel()
    return int((await written(started))[0])


async def test_a_cancellation_that_has_fired_starts_nothing_and_a_later_one_stops_the_child(
    base: str, basic: dict[str, Any]
) -> None:
    program = await script(base, "echo $$ > started; exec /bin/sleep 60")
    call = partial(S.run, program, S.args(""), **basic)

    with anyio.CancelScope() as before:
        before.cancel()
        await call()
    started_before = os.path.exists(base + "/started")
    pid = await canceled(call, base + "/started")

    assert not started_before
    assert not is_running(pid)


async def test_a_stop_needs_no_new_thread_because_a_command_can_use_up_the_processes_that_the_user_may_have(
    base: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    job = "echo $$ >> pids; exec /bin/sleep 60\n"
    async with shell(base), shell(base) as one, shell(base) as other:
        async with anyio.create_task_group() as limited, anyio.create_task_group() as canceled:
            limited.start_soon(failure, one.exchange(lambda _: job, **dict(limits, timeout=5.0)))
            canceled.start_soon(failure, other.exchange(lambda _: job, **limits))
            await written(base + "/pids", 2)
            monkeypatch.setattr(threading.Thread, "start", Mock(side_effect=RuntimeError("can't start new thread")))
            canceled.cancel_scope.cancel()

    pids = map(int, Path(base + "/pids").read_text().split())
    assert not any(map(is_running, pids))


async def test_a_child_that_the_system_starts_but_not_its_threads_is_stopped(
    base: str, basic: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    program = await script(base, "exec /bin/sleep 60")
    started: list[subprocess.Popen[bytes]] = []

    class Last(subprocess.Popen[bytes]):
        def __init__(self, *args: Any, **options: Any) -> None:
            super().__init__(*args, **options)
            started.append(self)
            monkeypatch.setattr(threading.Thread, "start", Mock(side_effect=RuntimeError("can't start new thread")))

    monkeypatch.setattr(subprocess, "Popen", Last)

    with pytest.raises(RuntimeError):
        await S.run(program, S.args(""), **basic)

    for proc in started:
        with proc:
            assert not is_running(proc.pid)


async def test_a_missing_working_directory_is_told_apart_from_a_missing_program(
    base: str, basic: dict[str, Any]
) -> None:
    program = await script(base, "true")

    no_directory = await failure(S.run(program, S.args(""), **dict(basic, cwd=trust(base + "/missing"))))
    os.remove(base + "/bin/script")
    no_program = await failure(S.run(program, S.args(""), **basic))

    assert (no_directory.code, no_program.code) == ("cannot-start", "cannot-start")
    assert "the working directory is missing" in str(no_directory)
    assert "the working directory is missing" not in str(no_program)


async def test_a_session_answers_calls_one_at_a_time(base: str) -> None:
    answers: dict[str, Any] = {}

    async def say(word: str) -> None:
        job = f"echo {word}; echo not {word} >&2; "
        answers[word] = vars(await session.exchange(lambda marker: job + end(marker), **limits))

    async with shell(base) as session, anyio.create_task_group() as tasks:
        tasks.start_soon(say, "one")
        tasks.start_soon(say, "two")

    assert answers == {
        "one": {"stdout": "one\n", "stderr": "not one\n", "rest": " 0"},
        "two": {"stdout": "two\n", "stderr": "not two\n", "rest": " 0"},
    }


async def test_a_time_limit_closes_the_session_and_stops_what_the_shell_started_also_outside_its_group(
    base: str,
) -> None:
    await needs("setsid")
    job = "setsid /bin/sh -c 'setsid /bin/sleep 60 & printf \"\\033[31m$!\\n\"; wait' & wait\n"
    async with shell(base, S.HostWithout([])) as session:
        error = await failure(session.exchange(lambda _: job, **dict(limits, timeout=5.0)))
        next = await failure(session.exchange(lambda _: "", max_bytes=100, timeout=0.5))

    assert error.code == "timed-out"
    assert re.fullmatch(r"\d+\n", error.output)
    assert not is_running(int(error.output))
    assert session.closed
    assert next.code == "closed"


async def test_a_shell_that_ends_in_the_middle_of_an_exchange_is_an_error_with_what_it_said(base: str) -> None:
    says = 'printf "a\\033[31mb\\n"; printf "c\\033[31md\\n" >&2; '
    async with shell(base) as session, shell(base) as other:
        error = await failure(session.exchange(lambda _: says + "exit 3\n", **limits))
        killed = await failure(other.exchange(lambda _: says + "kill -KILL $$\n", **limits))

    assert (error.code, error.exit_code, error.output, error.stderr) == ("unexpected-exit", 3, "ab\n", "cd\n")
    assert session.closed
    assert (killed.code, killed.exit_code, killed.output, killed.stderr) == ("killed", None, "ab\n", "cd\n")
    assert "(SIGKILL)" in str(killed)


async def test_a_close_in_the_middle_of_an_exchange_is_not_an_exit(base: str) -> None:
    errors: list[S.SecureProcessError] = []

    async def exchange() -> None:
        errors.append(await failure(session.exchange(lambda _: "echo > here\n", **limits)))

    async with shell(base) as session, anyio.create_task_group() as tasks:
        tasks.start_soon(exchange)
        await written(base + "/here")
        await session.close()

    assert [(error.code, error.exit_code) for error in errors] == [("closed", None)]


async def test_input_for_a_child_that_never_reads_does_not_outlast_the_time_limit(base: str) -> None:
    async with session_of(await script(base, "exec /bin/sleep 60"), base) as session:
        error = await failure(session.exchange(lambda _: "x" * (4 << 20), max_bytes=10, timeout=1.0))

    assert error.code == "timed-out"


async def test_a_session_that_cannot_start_says_so_at_the_start(base: str) -> None:
    sh = await anywhere.at("/bin/sh")

    error = await failure(S.Session.start(sh, S.args(""), env=S.Exactly({}), cwd=trust(base + "/missing")))

    assert error.code == "cannot-start"
    assert str(error) == "sh could not be started (ENOENT): the working directory is missing"


async def test_an_empty_or_relative_path_entry_is_not_searched_although_the_working_directory_has_the_program(
    base: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    plant(base + "/tool", "true")
    monkeypatch.chdir(base)
    monkeypatch.setenv("PATH", ":.:")

    assert await anywhere.find("tool") is None


@pytest.mark.parametrize("value", [5, float("nan"), True, None, {}, "a\ud800b"])
def test_args_refuses_this_in_the_place_of_a_string(value: Any) -> None:
    for template in ("{}", "--option={}"):
        with pytest.raises(S.SecureProcessError) as raised:
            S.args(template, value)

        assert raised.value.code == "invalid-argument"


@pytest.mark.parametrize("values", [[], ["a", "b"]])
def test_a_template_has_as_many_places_as_values(values: list[str]) -> None:
    with pytest.raises(S.SecureProcessError) as raised:
        S.args("x {}", *values)

    assert raised.value.code == "invalid-argument"


async def test_timeout_and_max_bytes_are_checked_before_anything_starts(base: str, basic: dict[str, Any]) -> None:
    program = await script(base, "echo > started")
    input = Mock(return_value="")
    wrong: list[dict[str, Any]] = [
        *({"timeout": bad} for bad in (0, -1, 0.0005, float("nan"), 2**31 / 1000, "10", None, True)),
        *({"max_bytes": bad} for bad in (-1, 2.5, float("nan"), "10", None, True)),
    ]

    errors: list[S.SecureProcessError] = []
    async with shell(base) as session:
        for limit in wrong:
            errors.append(await failure(S.run(program, S.args(""), **(basic | limit))))
            errors.append(await failure(session.exchange(input, **(limits | limit))))

    assert [error.code for error in errors] == ["invalid-argument" for _ in errors]
    assert not os.path.exists(base + "/started")
    input.assert_not_called()


async def test_on_windows_every_start_is_refused(
    base: str, basic: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    program = await script(base, "true")
    monkeypatch.setattr(sys, "platform", "win32")

    errors = [
        await failure(S.run(program, S.args(""), **basic)),
        await failure(S.Session.start(program, S.args(""), env=S.Exactly({}), cwd=trust(base))),
    ]

    assert [(error.code, str(error)) for error in errors] == [
        ("cannot-start", "script could not be started: Windows is not supported"),
        ("cannot-start", "script could not be started: Windows is not supported"),
    ]


async def test_a_cancellation_that_has_fired_leaves_the_session_usable_and_a_later_one_closes_it(base: str) -> None:
    input = Mock(return_value="")
    async with shell(base) as session:
        with anyio.CancelScope() as before:
            before.cancel()
            await session.exchange(input, **limits)
        half_pair = await failure(session.exchange(lambda _: "\ud800", **limits))
        pid = await canceled(
            lambda: session.exchange(lambda _: "echo $$ > pid; /bin/sleep 60\n", **limits), base + "/pid"
        )

        input.assert_not_called()
        assert str(half_pair) == "sh not an argument this module accepts: input is not Unicode text"
        assert session.closed
        assert not is_running(pid)


async def test_a_stop_sends_nothing_but_sigkill_to_the_group_and_to_each_process_by_its_own_number(
    base: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    async with shell(base) as session:
        answer = await session.exchange(
            lambda marker: f"/bin/sh -c 'echo $PPID $$; {end(marker)} exec /bin/sleep 60' &\n", **limits
        )
        leader, job = map(int, vars(answer)["stdout"].split())
        kill = Mock(wraps=os.kill)
        monkeypatch.setattr(os, "kill", kill)

        await session.close()

    sent = [call.args for call in kill.call_args_list if call.args[1] != 0]
    assert {(pid, signal.SIGKILL) for pid in (-leader, job)} <= set(sent)
    assert {number for _, number in sent} == {signal.SIGKILL}


async def test_a_stop_finds_a_process_in_the_session_of_the_child_that_has_left_the_group_and_lost_its_parent(
    base: str,
) -> None:
    await needs("timeout")
    async with shell(base, S.HostWithout([])) as session:
        # timeout makes a group of its own, and the shell in brackets is gone at once.
        await session.exchange(
            lambda marker: '(timeout 60 /bin/sh -c "echo \\$\\$ > pid; exec /bin/sleep 60" &); ' + end(marker), **limits
        )
        pid = int((await written(base + "/pid"))[0])

        await session.close()

    assert not is_running(pid)


async def test_a_stop_finds_what_starts_while_it_lists_the_processes(base: str) -> None:
    await needs("timeout")
    async with shell(base, S.HostWithout([])) as session:
        job = 'timeout 60 /bin/sh -c "echo > late; echo > ready; while :; do (sleep 0.3; echo >> late) & /bin/true; done" & '
        await session.exchange(lambda marker: job + end(marker), **limits)
        await written(base + "/ready")

        await session.close()

        before = os.path.getsize(base + "/late")
        await anyio.sleep(0.6)
    assert os.path.getsize(base + "/late") == before


async def test_a_proc_of_another_pid_namespace_is_not_used_so_nobody_outside_the_group_gets_a_signal(
    base: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    await needs("setsid")
    async with shell(base, S.HostWithout([])) as session:
        await session.exchange(
            lambda marker: 'setsid /bin/sh -c "echo \\$\\$ > pid; exec /bin/sleep 60" & ' + end(marker), **limits
        )
        pid = int((await written(base + "/pid"))[0])
        monkeypatch.setattr(os, "readlink", Mock(return_value="1"))

        await session.close()

    running = is_running(pid)
    os.kill(pid, signal.SIGKILL)
    assert running


def python(code: str, returncode: int = 0) -> str:
    """What a program of its own prints, for a test about the end of the host."""
    prelude = "import os, time, threading, anyio\nfrom anthropic import _secure_process as S\n"
    ended = subprocess.run([sys.executable, "-c", prelude + code], capture_output=True, text=True, timeout=LONG)
    assert (ended.returncode, ended.stderr) == (returncode, "")
    return ended.stdout


async def test_when_the_host_process_exits_the_children_and_what_they_started_are_stopped_also_outside_the_group(
    base: str,
) -> None:
    await needs("setsid")
    python(f"""
async def main():
    sh = await S.Programs.not_inside([]).at("/bin/sh")
    session = await S.Session.start(sh, S.args(""), env=S.HostWithout([]), cwd=S.TrustedPath.trust("{base}"))
    job = 'echo $$ > pids; setsid /bin/sh -c "echo \\\\$\\\\$ >> pids; exec /bin/sleep 60" & '
    await session.exchange(lambda marker: job + f"echo {{marker}}; echo {{marker}} >&2\\n", max_bytes=100, timeout=20)
    while open("{base}/pids").read().count("\\n") < 2: time.sleep(0.001)

anyio.run(main)
""")
    pids = [int(pid) for pid in (await written(base + "/pids", 2))[:2]]

    await until(lambda: not any(map(is_running, pids)))


async def test_when_the_host_process_exits_a_child_process_whose_start_is_in_progress_is_stopped(base: str) -> None:
    python(f"""
class Slow(S.subprocess.Popen):
    def __init__(self, *args, **options):
        super().__init__(*args, **options)
        while not os.path.exists("{base}/started"): time.sleep(0.001)
        time.sleep(0.3)

async def main():
    sh = await S.Programs.not_inside([]).at("/bin/sh")
    argv = S.args("-c {{}}", "echo $$ > {base}/started; exec /bin/sleep 60")
    await S.run(sh, argv, cwd=S.TrustedPath.trust("/"), timeout=20, max_bytes=9, exits={{}})

S.subprocess.Popen = Slow
threading.Thread(target=anyio.run, args=[main], daemon=True).start()
while not os.path.exists("{base}/started"): time.sleep(0.001)
""")

    pid = int((await written(base + "/started"))[0])
    await until(lambda: not is_running(pid))


async def test_when_a_signal_kills_the_host_process_the_child_is_stopped(base: str) -> None:
    python(
        f"""
async def main():
    sh = await S.Programs.not_inside([]).at("/bin/sh")
    session = await S.Session.start(sh, S.args(""), env=S.Exactly({{}}), cwd=S.TrustedPath.trust("{base}"))
    end = lambda marker: f"echo $$ > pid; echo {{marker}}; echo {{marker}} >&2; exec /bin/sleep 60\\n"
    await session.exchange(end, max_bytes=100, timeout=20)
    os.kill(os.getpid(), 9)

anyio.run(main)
""",
        -signal.SIGKILL,
    )
    pid = int((await written(base + "/pid"))[0])

    await until(lambda: not is_running(pid))


@pytest.mark.filterwarnings("ignore:.*fork:DeprecationWarning")  # Python warns of a fork in a process with threads
async def test_a_forked_copy_of_the_host_process_sends_no_signal(base: str) -> None:
    async with shell(base) as session:
        start = time.monotonic()
        copy = os.fork()
        if copy == 0:
            anyio.run(session.close)
            S.stop_all()
            os._exit(0)
        os.waitpid(copy, 0)
        took = time.monotonic() - start

        answer = await session.exchange(end, **limits)

    assert took < 1
    assert vars(answer) == {"stdout": "", "stderr": "", "rest": " 0"}
