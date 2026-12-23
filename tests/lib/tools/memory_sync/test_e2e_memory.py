from __future__ import annotations

import json
import shutil
import subprocess
from typing import Any
from pathlib import Path
from collections.abc import Callable

import anyio
import pytest
from pytest import param

from anthropic import AsyncAnthropic
from anthropic._compat import PYDANTIC_V1
from anthropic._secure_fs import Root, SecureFSError
from anthropic.lib.environments import EnvironmentWorker
from anthropic.lib.tools._memories import MARKER_PATH
from anthropic.lib.tools.agent_toolset import BashResult, AgentToolContext

from ._fake_anthropic import created, deleted, updated
from .._fake_sessions_api import CHILD, Call, Step, requiring_action
from ..test_session_runner import ENDED_TURN, about
from ...environments._schedules import run
from ...environments.test_poller import NO_CLIENT_RETRIES
from ...environments.test_worker import IDS, DISPATCHED, capturing, requeued_and_claimed
from ...environments._fake_work_api import Fault, Trace, FakeApi, secret_of

REPLACED: list[Step] = [(5, "remove_memory_file", "note.md"), (5, "write_memory_file", "new.md", "new")]
REMOVED_LAST: Step = (45, "remove_memory_file", "note.md")
NOT_SAVED = "not saved to memory, so the change was not made"
NOT_CONFIRMED = "the memory store did not confirm the change, so read the file again before you retry"
NO_ANSWER = f"{NOT_CONFIRMED}: no answer within 30 seconds"
NOT_YET = "not uploaded yet, and the upload will be tried again"
CHANGED_BY_ANOTHER_SESSION = (
    "another session changed this memory, so the next sync replaces this file with that version. "
    "Then read the file and make your change again"
)
NEEDS_PYDANTIC_V2 = pytest.mark.skipif(PYDANTIC_V1, reason="tool functions are only supported with pydantic v2")
WITH_TOKEN = IDS | {"work_secret": secret_of("token_0")}


@pytest.fixture
def notes(tmp_path: Path) -> Path:
    return tmp_path / "notes"


def attached(notes: Path, access: str = "read_write") -> Step:
    return (0, "attach_memory", {"note.md": "v1"}, notes, access)


def edit(at: float, text: str = "edit") -> Step:
    return (at, "write_memory_file", "note.md", text)


def short_turn(at: float) -> list[Step]:
    return [(at, "start_turn"), (at, "end_turn")]


def accepting_8_bytes(api: FakeApi) -> list[Step]:
    api.memory.max_content_bytes = 8
    return []


def written_by_another_session(name: str) -> Callable[[FakeApi], list[Step]]:
    def write(api: FakeApi) -> list[Step]:
        api.memory.write(name, "theirs")
        return []

    return write


def texts_sent(trace: Trace) -> list[list[str]]:
    events = [json.loads(request.http.content)["events"][0] for request in trace.of("send")]
    return [[block["text"] for block in event["content"]] for event in events]


def errors_sent(trace: Trace) -> list[bool]:
    return [json.loads(request.http.content)["events"][0]["is_error"] for request in trace.of("send")]


def writing(path: Path, content: str, id: str = "a") -> Call:
    return Call(id, "write", extra={"input": {"file_path": str(path), "content": content}})


def reading(path: Path) -> Call:
    return Call("read", "read", extra={"input": {"file_path": str(path)}})


def running(command: str, id: str = "a") -> Call:
    return Call(id, "bash", extra={"input": {"command": command}})


def note_about(*lines: str) -> str:
    return (
        "[These memory files are not saved, so each one is the only copy of its current content, including anything "
        "you merged into it from files you deleted. That content is lost if the session ends first. Each line says why. "
        "Fix what you can, for example by splitting a file that is too large. "
        "A file is listed again only if it or its reason changes.\n" + "\n".join(lines) + "]"
    )


@pytest.fixture
def in_notes(notes: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Runs commands in `notes` while the virtual clock stands still."""

    class Shell:
        closed = False

        async def exec(self, cmd: str, **_: object) -> BashResult:
            done = subprocess.run(["bash", "-c", cmd], cwd=notes, capture_output=True, text=True)
            return BashResult(done.stdout, done.returncode)

        async def close(self) -> None:
            pass

    async def start(_ctx: AgentToolContext) -> Shell:
        return Shell()

    monkeypatch.setattr(AgentToolContext, "_start_shell", start)


@pytest.mark.parametrize("access, read_only", [("read_write", False), ("read_only", True)])
def test_file_tools_are_given_the_memory_folders(notes: Path, access: str, read_only: bool) -> None:
    contexts: list[AgentToolContext] = []

    run([attached(notes, access)], until=5, tools=capturing(contexts))

    (env,) = contexts
    assert env.allowed_roots == [notes]
    assert (notes.resolve() in env.read_only_roots) == read_only


def test_store_without_a_mount_path_is_downloaded_to_the_workdir(tmp_path: Path) -> None:
    contexts: list[AgentToolContext] = []

    def unmounted(api: FakeApi) -> list[Step]:
        store = {"memory_store_id": "memstore_notes", "access": "read_only"}
        api.session.resources = [{"type": "memory_store", **store}]
        return []

    run([(0, unmounted)], until=5, tools=capturing(contexts), workdir=tmp_path)

    assert contexts[0].read_only_roots == [(tmp_path / "memory" / "memstore_notes").resolve()]
    assert contexts[0].allowed_roots == []


@NEEDS_PYDANTIC_V2
def test_file_tools_do_not_follow_a_link_that_replaces_a_memory_folder_in_the_workdir(tmp_path: Path) -> None:
    notes = tmp_path / "work" / "notes"
    (tmp_path / "secret").write_text("secret")

    def replace(_api: FakeApi) -> list[Step]:
        shutil.rmtree(notes)
        notes.symlink_to(tmp_path)
        return []

    calls = requiring_action(reading(tmp_path / "secret"), at=2)

    trace = run([attached(notes), (1, replace), *calls], until=5, tools=None, workdir=tmp_path / "work")

    assert texts_sent(trace) == [[f'read: path leads outside the root: "{tmp_path / "secret"}"']]


def test_session_is_read_once_for_skills_and_memory(notes: Path) -> None:
    trace = run([attached(notes), (0, "attach_skills", "one")], until=5)

    helpers = [request.http.headers["x-stainless-helper"] for request in trace.of("get")]
    assert helpers.count("environments-worker") == 1


@pytest.mark.parametrize(
    "interval, uploads", [(10, [20, 40, 60, 70]), (30, [40, 70]), (300, [70])], ids=["10", "30", "300"]
)
def test_memory_is_synced_after_a_call_once_the_interval_has_passed(
    notes: Path, interval: float, uploads: list[float]
) -> None:
    calls = requiring_action(*(Call(f"call_{n}", seconds=20) for n in range(3)))
    edits = [edit(at, f"edit at {at}") for at in (10, 30, 50, 65)]

    trace = run([attached(notes), *calls, *edits], memory_sync_interval=interval, until=70)

    assert trace.times("memory_write") == about(uploads)
    assert trace.api.memory.files == {"note.md": "edit at 65"}


@NEEDS_PYDANTIC_V2
@pytest.mark.parametrize("name", ["note.md", "new.md", "a\\b.md"])
def test_write_is_saved_before_its_result_and_without_a_listing(notes: Path, name: str) -> None:
    trace = run([attached(notes), *requiring_action(writing(notes / name, "v2"), at=2)], until=5, tools=None)

    kinds = [request.kind for request in trace.of("memory_read", "memory_write", "send") if 1 < request.at < 5]
    assert kinds == ["memory_write", "send"]
    assert trace.api.memory.files[name] == "v2"
    assert texts_sent(trace) == [[f"wrote 2 bytes to {notes / name}"]]


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("in_notes")
@pytest.mark.parametrize("name", ["note.md", "new.md"])
def test_file_that_bash_changed_is_saved_before_the_result_and_without_a_listing(notes: Path, name: str) -> None:
    calls = requiring_action(running(f"printf v2 >{name}; printf done"), at=2)

    trace = run([attached(notes), *calls], until=5, tools=None, workdir=notes.parent)

    kinds = [request.kind for request in trace.of("memory_read", "memory_write", "send") if 1 < request.at < 5]
    assert kinds == ["memory_write", "send"]
    assert trace.api.memory.files[name] == "v2"
    assert texts_sent(trace) == [["done"]]


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("in_notes")
def test_bash_results_name_a_refused_file_once_for_each_content(notes: Path) -> None:
    commands = [
        "printf 123456789 >note.md; exit 1",
        "printf same",
        "printf 0 >>note.md; printf longer",
        "printf 12345678 >note.md; printf fixed",
    ]
    calls = requiring_action(*(running(command, id=str(n)) for n, command in enumerate(commands)), at=2)

    trace = run([attached(notes), (0, accepting_8_bytes), *calls], until=5, tools=None, workdir=notes.parent)

    note = note_about(f"{notes / 'note.md'}: refused")
    assert texts_sent(trace) == [[f"(no output)\n{note}"], ["same"], [f"longer\n{note}"], ["fixed"]]
    assert errors_sent(trace) == [True, False, False, False]
    assert len(trace.times("memory_write")) == 3


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("in_notes")
def test_bash_result_names_a_file_again_when_a_sync_finds_the_reason(notes: Path) -> None:
    steps = [
        (0, accepting_8_bytes),
        (1, "fail", "a", "memory_write", 503, 2),
        *requiring_action(running("printf 123456789 >note.md"), at=20),
        (22, "process_input"),
        (22, "emit_calls", running("true", "b")),
        (22, "require_action"),
    ]

    trace = run([attached(notes), *steps], until=25, tools=None, workdir=notes.parent, client_options=NO_CLIENT_RETRIES)

    assert texts_sent(trace) == [
        [f"(no output)\n{note_about(f'{notes}/note.md: {why}')}"] for why in (NOT_YET, "refused")
    ]


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("in_notes")
@pytest.mark.parametrize("exit_code", [0, 1])
def test_file_that_is_not_saved_is_named_again_after_a_call_that_is_interrupted_during_the_upload(
    notes: Path, exit_code: int
) -> None:
    calls = requiring_action(running(f"echo >note.md; printf done; exit {exit_code}"), at=2)
    steps = [(1, "fail", "a", "memory_write", "hang", 99), *calls, (4, "interrupt")]
    next_call = requiring_action(running("true", "b"), at=8)

    trace = run([attached(notes), *steps, *next_call], until=20, tools=None, workdir=notes.parent)

    note = note_about(f"{notes}/note.md: {NOT_YET}")
    stopped = "tool 'bash' was stopped, and may have already done some or all of its work"
    assert texts_sent(trace) == [[stopped if exit_code else f"done\n{note}"], [f"(no output)\n{note}"]]


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("in_notes")
@pytest.mark.parametrize(
    "access, steps, command, line",
    [
        param("read_write", [], r"printf '\xff' >new.md", "new.md: the file is not valid utf-8", id="binary"),
        param("read_only", [], "echo >new.md", "new.md: the memory store is read-only", id="read_only"),
        param(
            "read_write",
            [],
            f"rm {MARKER_PATH}; echo >new.md",
            f"new.md: the folder cannot sync without its original {MARKER_PATH} file",
            id="no_marker",
        ),
        param("read_write", [(1, "fail", "a", "memory_write", 403, 2)], "echo >new.md", "new.md: injected", id="403"),
        param(
            "read_write",
            [(1, "fail", "a", "memory_write", "html_413", 2)],
            "echo >new.md",
            "new.md: status 413",
            id="413_from_a_proxy",
        ),
        param("read_write", [(1, "fail", "a", "memory_write", 429, 2)], "echo >new.md", f"new.md: {NOT_YET}", id="429"),
        param("read_write", [(1, "fail", "a", "memory_write", 503, 2)], "echo >new.md", f"new.md: {NOT_YET}", id="503"),
    ],
)
def test_bash_result_says_why_a_file_is_not_saved(
    notes: Path, access: str, steps: list[Step], command: str, line: str
) -> None:
    calls = requiring_action(running(command), at=2)

    trace = run(
        [attached(notes, access), *steps, *calls],
        until=5,
        tools=None,
        workdir=notes.parent,
        client_options=NO_CLIENT_RETRIES,
    )

    assert texts_sent(trace) == [[f"(no output)\n{note_about(f'{notes}/{line}')}"]]


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("in_notes")
@pytest.mark.parametrize("name", ["note.md", "new.md"])
def test_bash_upload_does_not_overwrite_another_session(notes: Path, name: str) -> None:
    steps = [(1, written_by_another_session(name)), *requiring_action(running(f"echo mine >{name}"), at=2)]

    trace = run([attached(notes), *steps], until=5, tools=None, workdir=notes.parent)

    assert trace.api.memory.files[name] == "theirs"
    assert texts_sent(trace) == [[f"(no output)\n{note_about(f'{notes / name}: {CHANGED_BY_ANOTHER_SESSION}')}"]]


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("in_notes")
def test_bash_result_names_ten_files_at_a_time_by_their_mount_path(tmp_path: Path, notes: Path) -> None:
    workdir = tmp_path / "workdir"
    workdir.mkdir()
    (tmp_path / "link").symlink_to(tmp_path)
    mount = tmp_path / "link" / notes.name
    calls = requiring_action(running("for n in {10..21}; do printf 123456789 >$n; done"), running("true", "b"), at=2)

    trace = run([attached(mount), (0, accepting_8_bytes), *calls], until=5, tools=None, workdir=workdir)

    named = [f"{mount}/{n}: refused" for n in range(10, 22)]
    notes_sent = [
        note_about(*named[:10], "and 2 more files, which the next bash results list"),
        note_about(*named[10:]),
    ]
    assert texts_sent(trace) == [[f"(no output)\n{note}"] for note in notes_sent]


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("in_notes")
def test_bash_result_waits_five_seconds_for_an_upload_once(notes: Path) -> None:
    calls = requiring_action(running("touch {10..21}"), running("true", "b"), at=2)
    steps = [(1, "fail", "a", "memory_write", "hang", 99), *calls]

    trace = run([attached(notes), *steps], until=10, tools=None, workdir=notes.parent)

    assert trace.times("send") == about([7, 7])
    named = [f"{notes}/{n}: {NOT_YET}" for n in range(10, 22)]
    later = "and 2 more files, which the next bash results list"
    assert texts_sent(trace) == [[f"(no output)\n{note_about(*lines)}"] for lines in ([*named[:10], later], named[10:])]


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("in_notes")
@pytest.mark.parametrize("first", ["true", "printf 123456789 >note.md"])
def test_bash_call_that_has_nothing_to_upload_does_not_wait_for_a_sync(notes: Path, first: str) -> None:
    calls = requiring_action(running(first), running("true", id="b"), at=20)
    steps = [(0, accepting_8_bytes), (19, "fail", "a", "memory_read", "hang"), *calls]

    trace = run([attached(notes), *steps], until=25, tools=None, workdir=notes.parent)

    assert trace.times("send") == about([20, 20])


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("in_notes")
def test_bash_result_says_that_the_folder_cannot_be_read(notes: Path) -> None:
    calls = requiring_action(running("cd ..; rm -r notes; touch notes"), at=2)

    trace = run([attached(notes), *calls], until=5, tools=None, workdir=notes.parent)

    assert texts_sent(trace) == [
        [f"(no output)\n{note_about(f'{notes}: the folder or a file in it cannot be read, so it cannot sync')}"]
    ]


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("in_notes")
def test_bash_upload_waits_for_a_sync(notes: Path) -> None:
    calls = requiring_action(running("true"), running("echo >note.md", id="b"), at=20)
    steps = [(19, "fail", "a", "memory_read", "hang"), *calls]

    trace = run([attached(notes), *steps], until=30, tools=None, workdir=notes.parent)

    assert trace.times("send") == about([20, 25])
    assert trace.times("memory_write") == about([30])


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("in_notes")
@pytest.mark.parametrize("name", ["note.md", "new.md"])
def test_bash_result_does_not_name_a_file_that_was_saved_without_a_response(notes: Path, name: str) -> None:
    steps = [(1, "fail", "a", "memory_write", "reset", 1, True), *requiring_action(running(f"echo >{name}"), at=2)]

    trace = run([attached(notes), *steps], until=5, tools=None, workdir=notes.parent, client_options=NO_CLIENT_RETRIES)

    assert texts_sent(trace) == [["(no output)"]]


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("in_notes")
def test_bash_change_is_saved_when_it_is_made_again_after_a_conflict(notes: Path) -> None:
    calls = [
        *requiring_action(running("printf mine >note.md"), at=2),
        (4, "process_input"),
        (4, "emit_calls", running("printf mine >note.md", "b")),
        (4, "require_action"),
    ]

    trace = run(
        [attached(notes), (1, written_by_another_session("note.md")), *calls],
        until=25,
        tools=None,
        workdir=notes.parent,
    )

    assert texts_sent(trace)[1] == ["(no output)"]
    assert trace.api.memory.files == {"note.md": "mine"}


@NEEDS_PYDANTIC_V2
def test_write_keeps_the_mode_of_the_file(notes: Path) -> None:
    modes: list[int] = []

    def executable(_api: FakeApi) -> list[Step]:
        (notes / "note.md").chmod(0o755)
        return []

    def look(_api: FakeApi) -> list[Step]:
        modes.append((notes / "note.md").stat().st_mode & 0o777)
        return []

    calls = requiring_action(writing(notes / "note.md", "v2"), at=2)

    run([attached(notes), (1, executable), *calls, (4, look)], until=5, tools=None)

    assert modes == [0o755]


def test_only_the_requests_of_a_sync_get_a_short_timeout(notes: Path) -> None:
    trace = run([attached(notes), *requiring_action(Call("a", seconds=20)), edit(5)], until=30)

    first, *later = [request.http.extensions["timeout"]["read"] for request in trace.of("memory_read")]
    assert first == 600
    assert later and set(later) == {30}


@NEEDS_PYDANTIC_V2
def test_write_outside_the_memory_folders_sends_no_memory_request(notes: Path, tmp_path: Path) -> None:
    call = writing(tmp_path / "other.md", "v1")

    trace = run([attached(notes), *requiring_action(call)], until=5, tools=None, workdir=tmp_path)

    assert (tmp_path / "other.md").read_text() == "v1"
    assert trace.times("memory_write") == []


@NEEDS_PYDANTIC_V2
def test_write_below_a_memory_file_is_not_saved(notes: Path) -> None:
    path = notes / "note.md" / "new.md"

    trace = run([attached(notes), *requiring_action(writing(path, "v1"))], until=5, tools=None)

    assert texts_sent(trace) == [[f'write: {path}: {NOT_SAVED}: not a directory: "note.md/new.md"']]
    assert trace.times("memory_write") == []


@NEEDS_PYDANTIC_V2
@pytest.mark.parametrize(
    "tool, input, name, read",
    [
        ("write", {"content": "123456789"}, "new.md", "no such file or directory"),
        ("write", {"content": "123456789"}, "note.md", "v1"),
        ("edit", {"old_string": "v1", "new_string": "123456789"}, "note.md", "v1"),
    ],
)
def test_write_that_the_store_refuses_fails_and_changes_nothing(
    notes: Path, tool: str, input: dict[str, str], name: str, read: str
) -> None:
    call = Call("a", tool, extra={"input": {"file_path": str(notes / name), **input}})
    calls = requiring_action(call, reading(notes / name))

    trace = run([attached(notes), (0, accepting_8_bytes), *calls], until=5, tools=None)

    assert errors_sent(trace)[0]
    assert texts_sent(trace)[0] == [f"{tool}: {notes / name}: {NOT_SAVED}: refused"]
    assert read in texts_sent(trace)[1][0]
    assert len(trace.api.memory.received) == 1


@NEEDS_PYDANTIC_V2
@pytest.mark.parametrize(
    "fault, error", [(403, f"{NOT_SAVED}: injected"), (503, f"{NOT_CONFIRMED}: injected"), ("hang", NO_ANSWER)]
)
def test_write_fails_when_its_upload_fails(notes: Path, fault: Fault, error: str) -> None:
    calls = requiring_action(writing(notes / "note.md", "v2"), reading(notes / "note.md"), at=2)
    steps = [attached(notes), (1, "fail", "a", "memory_write", fault), *calls]

    trace = run(steps, until=40, tools=None, client_options=NO_CLIENT_RETRIES)

    assert texts_sent(trace) == [[f"write: {notes / 'note.md'}: {error}"], ["v1"]]
    assert trace.api.memory.files == {"note.md": "v1"}


@NEEDS_PYDANTIC_V2
def test_memory_folder_is_reached_by_a_mount_path_through_a_link(tmp_path: Path, notes: Path) -> None:
    workdir = tmp_path / "workdir"
    workdir.mkdir()
    (tmp_path / "link").symlink_to(tmp_path)
    note = tmp_path / "link" / notes.name / "note.md"
    calls = requiring_action(reading(note), writing(note, "v2"), at=2)

    trace = run([attached(note.parent), *calls], until=5, tools=None, workdir=workdir)

    assert texts_sent(trace)[0] == ["v1"]
    assert trace.api.memory.files == {"note.md": "v2"}


@NEEDS_PYDANTIC_V2
@pytest.mark.parametrize("name", ["note.md", "new.md"])
@pytest.mark.parametrize("retried", [False, True])
def test_write_that_was_saved_without_a_response_stays_saved(notes: Path, name: str, retried: bool) -> None:
    calls = [writing(notes / name, "v2"), *[writing(notes / name, "v2", id="b")] * retried]
    lost_response = (1, "fail", "a", "memory_write", "reset", 1, True)
    steps = [attached(notes), lost_response, *requiring_action(*calls, at=2), (5, "terminate")]

    trace = run(steps, until=10, tools=None, client_options=NO_CLIENT_RETRIES)

    assert errors_sent(trace) == [True, *[False] * retried]
    assert trace.api.memory.files == {"note.md": "v1", name: "v2"}


@NEEDS_PYDANTIC_V2
@pytest.mark.parametrize("name", ["note.md", "new.md"])
def test_later_change_is_uploaded_over_a_write_that_was_saved_without_a_response(notes: Path, name: str) -> None:
    lost_response = (1, "fail", "a", "memory_write", "reset", 1, True)
    calls = requiring_action(writing(notes / name, "v2"), at=2)
    steps = [attached(notes), lost_response, *calls, (4, "write_memory_file", name, "later"), (5, "terminate")]

    trace = run(steps, until=10, tools=None, client_options=NO_CLIENT_RETRIES)

    assert errors_sent(trace) == [True]
    assert trace.api.memory.files == {"note.md": "v1", name: "later"}


@NEEDS_PYDANTIC_V2
@pytest.mark.parametrize("name", ["note.md", "new.md"])
@pytest.mark.parametrize(
    "failures",
    [
        param([(1, "fail", "a", "memory_write", "503")], id="unavailable"),
        param([(1, "fail", "a", "memory_write", "400")], id="refused"),
        param([(1, "fail", "a", "memory_read", fault) for fault in (None, "503")], id="conflict"),
        param([(1, "fail", "a", "memory_read", fault) for fault in (None, None, "503")], id="conflict_and_no_sync"),
        param(
            [(1, "fail", "a", "memory_read", fault) for fault in (None, None, None, "503")], id="conflict_and_no_pull"
        ),
    ],
)
def test_later_change_is_uploaded_after_a_write_without_a_response_and_one_that_failed(
    notes: Path, name: str, failures: list[Step]
) -> None:
    lost_response = (1, "fail", "a", "memory_write", "reset", 1, True)
    calls = requiring_action(writing(notes / name, "v2"), writing(notes / name, "v3", id="b"), at=2)
    change = (4, "write_memory_file", name, "later")
    steps = [attached(notes), lost_response, *failures, *calls, change, (5, "terminate")]

    trace = run(steps, until=10, tools=None, client_options=NO_CLIENT_RETRIES)

    assert errors_sent(trace) == [True, True]
    assert trace.api.memory.files == {"note.md": "v1", name: "later"}


@NEEDS_PYDANTIC_V2
def test_later_change_is_uploaded_after_two_writes_that_were_saved_without_a_response(notes: Path) -> None:
    lost_responses = (1, "fail", "a", "memory_write", "reset", 2, True)
    # The first one has the text that the memory already had, so the second one is saved too.
    calls = requiring_action(writing(notes / "note.md", "v1"), writing(notes / "note.md", "v2", id="b"), at=2)
    steps = [attached(notes), lost_responses, *calls, (4, "write_memory_file", "note.md", "later"), (5, "terminate")]

    trace = run(steps, until=10, tools=None, client_options=NO_CLIENT_RETRIES)

    assert errors_sent(trace) == [True, True]
    assert trace.api.memory.files == {"note.md": "later"}


@NEEDS_PYDANTIC_V2
@pytest.mark.parametrize("name", ["note.md", "new.md"])
def test_write_succeeds_when_the_client_retries_an_upload_that_was_saved(notes: Path, name: str) -> None:
    lost_response = (1, "fail", "a", "memory_write", "reset", 1, True)
    steps = [attached(notes), lost_response, *requiring_action(writing(notes / name, "v2"), at=2)]

    trace = run(steps, until=60, tools=None)

    assert errors_sent(trace) == [False]
    assert trace.api.memory.files[name] == "v2"


@NEEDS_PYDANTIC_V2
def test_write_fails_when_a_sync_does_not_end(notes: Path) -> None:
    calls = requiring_action(reading(notes / "note.md"), writing(notes / "note.md", "v2"), at=20)

    trace = run([attached(notes), (5, "fail", "a", "memory_read", "hang"), *calls], until=55, tools=None)

    assert texts_sent(trace)[1] == [f"write: {notes / 'note.md'}: {NO_ANSWER}"]


@NEEDS_PYDANTIC_V2
def test_write_succeeds_after_a_request_of_a_sync_timed_out(notes: Path) -> None:
    note = notes / "note.md"
    calls = requiring_action(reading(note), writing(note, "v2"), writing(note, "v3", id="b"), at=20)

    trace = run([attached(notes), (5, "fail", "a", "memory_read", "hang"), *calls], until=90, tools=None)

    assert errors_sent(trace) == [False, True, False]


@NEEDS_PYDANTIC_V2
@pytest.mark.parametrize("name, content", [("note.md", "mine"), ("note.md", "v1"), ("new.md", "mine")])
def test_write_to_a_memory_that_another_session_changed_fails_and_gets_that_version(
    notes: Path, name: str, content: str
) -> None:
    def changed(api: FakeApi) -> list[Step]:
        api.memory.write(name, "theirs")
        return []

    note = notes / name
    calls = requiring_action(writing(note, content), reading(note), writing(note, "merged", id="b"), at=2)

    trace = run([attached(notes), (1, changed), *calls], until=5, tools=None)

    assert errors_sent(trace) == [True, False, False]
    assert texts_sent(trace)[0][0].endswith("Read the file again before you retry.")
    assert texts_sent(trace)[1] == ["theirs"]
    assert trace.api.memory.files[name] == "merged"


@NEEDS_PYDANTIC_V2
@pytest.mark.parametrize("content", ["mine", "v1"])
def test_write_to_a_memory_that_another_session_deleted_creates_it_again(notes: Path, content: str) -> None:
    def removed(api: FakeApi) -> list[Step]:
        api.memory.delete("note.md")
        return []

    calls = requiring_action(writing(notes / "note.md", content), at=2)

    trace = run([attached(notes), (1, removed), *calls], until=5, tools=None)

    assert errors_sent(trace) == [False]
    assert trace.api.memory.files == {"note.md": content}


@NEEDS_PYDANTIC_V2
@pytest.mark.parametrize("retried_by_the_client", [False, True])
@pytest.mark.parametrize("later", [None, "later"])
def test_write_that_fails_on_disk_says_that_the_store_saved_it(
    notes: Path, monkeypatch: pytest.MonkeyPatch, retried_by_the_client: bool, later: str | None
) -> None:
    def full(*_: object, **__: object) -> None:
        raise SecureFSError("io", "note.md", errno="ENOSPC")

    def full_disk(_api: FakeApi) -> list[Step]:
        monkeypatch.setattr(Root, "write", full)
        return []

    calls = requiring_action(writing(notes / "note.md", "v2"), at=2)

    lost_response = [(1, "fail", "a", "memory_write", "reset", 1, True)] * retried_by_the_client

    change = [edit(4, later)] if later else []
    steps = [attached(notes), (1, full_disk), *lost_response, *calls, *change, (6, "terminate")]

    trace = run(steps, until=9, tools=None)

    assert "the memory store saved this" in texts_sent(trace)[0][0]
    assert trace.api.memory.files == {"note.md": later or "v2"}


@NEEDS_PYDANTIC_V2
def test_edit_fails_when_a_sync_replaces_the_file_while_it_waits(notes: Path) -> None:
    def changed(api: FakeApi) -> list[Step]:
        api.memory.write("note.md", "theirs")
        return []

    note = notes / "note.md"
    change = Call("a", "edit", extra={"input": {"file_path": str(note), "old_string": "v1", "new_string": "mine"}})
    calls = requiring_action(reading(note), change, at=20)

    trace = run([attached(notes), (10, changed), *calls], until=40, tools=None, latency=1)

    assert errors_sent(trace) == [False, True]
    assert trace.api.memory.files == {"note.md": "theirs"}


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("lenient_disk")
@pytest.mark.parametrize("name", [MARKER_PATH, MARKER_PATH.upper()])
def test_write_to_a_path_that_cannot_sync_fails(notes: Path, name: str) -> None:
    trace = run([attached(notes), *requiring_action(writing(notes / name, "v2"))], until=5, tools=None)

    assert errors_sent(trace) == [True]
    assert trace.times("memory_write") == []


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("lenient_disk")
@pytest.mark.parametrize(
    "name, files",
    [
        ("NOTE.md", {"note.md": "v2", "dir/a.md": "v1"}),
        ("DIR/A.md", {"note.md": "v1", "dir/a.md": "v2"}),
        ("DIR/b.md", {"note.md": "v1", "dir/a.md": "v1", "dir/b.md": "v2"}),
    ],
)
def test_write_uses_the_name_that_the_folder_lists(notes: Path, name: str, files: dict[str, str]) -> None:
    store: Step = (0, "attach_memory", {"note.md": "v1", "dir/a.md": "v1"}, notes)

    trace = run([store, *requiring_action(writing(notes / name, "v2"), at=2)], until=5, tools=None)

    assert errors_sent(trace) == [False]
    assert trace.api.memory.files == files


@NEEDS_PYDANTIC_V2
@pytest.mark.usefixtures("lenient_disk")
@pytest.mark.parametrize("access", ["read_write", "read_only"])
@pytest.mark.parametrize("removed", [False, True])
def test_write_to_another_spelling_of_a_memory_folder_fails(
    notes: Path, tmp_path: Path, access: str, removed: bool
) -> None:
    def remove(_api: FakeApi) -> list[Step]:
        shutil.rmtree(notes)
        return []

    removal: list[Step] = [(1, remove)] * removed
    calls = requiring_action(writing(tmp_path / "NOTES" / "note.md", "v2"), at=2)

    trace = run([attached(notes, access), *removal, *calls], until=5, tools=None, workdir=tmp_path)

    assert errors_sent(trace) == [True]
    assert trace.times("memory_write") == []


@NEEDS_PYDANTIC_V2
def test_write_fails_when_the_folder_lost_its_marker(notes: Path) -> None:
    steps = [(1, "remove_memory_file", MARKER_PATH), *requiring_action(writing(notes / "note.md", "v2"), at=2)]

    trace = run([attached(notes), *steps], until=5, tools=None)

    assert errors_sent(trace) == [True]
    assert trace.times("memory_write") == []


@pytest.mark.parametrize(
    "steps",
    [
        param([(0, "start_turn"), (10, "end_turn")], id="turn_ended"),
        param(requiring_action(Call("a", name="of_the_app", custom=True), at=10), id="waiting_on_the_app"),
        param(requiring_action(Call("a", permission="ask"), at=10), id="waiting_on_a_confirmation"),
        param([(0, "start_turn"), (9, "disconnect", "a", 2), (10, "end_turn")], id="missed"),
    ],
)
def test_writes_are_uploaded_and_deletions_are_not_sent_when_the_session_goes_idle(
    notes: Path, steps: list[Step]
) -> None:
    trace = run([attached(notes), *REPLACED, *steps], until=20)

    assert 10 <= trace.times("memory_write")[0] < 14
    assert trace.api.memory.received == [created("new.md", "new")]


@pytest.mark.parametrize("reconnect", [False, True])
def test_idle_flush_is_skipped_while_a_call_is_running(notes: Path, reconnect: bool) -> None:
    steps = [edit(5), *requiring_action(Call("a", seconds=15), at=10), *[(12, "close_stream")] * reconnect]

    trace = run([attached(notes), *steps], until=40)

    assert trace.times("memory_write") == about([25])


def test_reconnect_to_a_running_session_uploads_nothing(notes: Path) -> None:
    trace = run([attached(notes), (0, "start_turn"), edit(5), (10, "close_stream")], until=20)

    assert trace.times("memory_write") == about([20])


def test_conflict_at_an_idle_does_not_bring_the_next_sync_forward(notes: Path) -> None:
    call: list[Step] = [(6, "start_turn"), (6, "emit_calls", Call("a"))]
    steps = [(1, written_by_another_session("note.md")), edit(2), *short_turn(3), *call]

    trace = run([attached(notes), *steps], until=10)

    assert [time for time in trace.times("memory_read") if 1 < time < 10] == about([3])


def test_upload_after_an_idle_does_not_delay_a_result(notes: Path) -> None:
    calls = requiring_action(Call("a"), Call("b"), at=10)
    steps = [edit(5), (5, "fail", "a", "memory_write", "hang"), *short_turn(8), *calls]

    trace = run([attached(notes), *steps], until=20)

    assert trace.times("send") == about([10, 10])


def test_upload_after_an_idle_is_cut_off_and_later_idles_wait_for_it_as_one(notes: Path) -> None:
    idles = [step for at in (10, 11, 12) for step in short_turn(at)]
    steps = [edit(5), (5, "fail", "a", "memory_read", "hang", 9), *idles]

    trace = run([attached(notes), *steps], max_idle=None, until=99)

    assert [time for time in trace.times("memory_read") if 5 < time < 99] == about([10, 40])


def test_periodic_sync_waits_for_the_upload_after_an_idle(notes: Path) -> None:
    call = requiring_action(Call("a", seconds=1), at=25)
    steps = [edit(5), (5, "fail", "a", "memory_read", "hang"), *short_turn(20), *call]

    trace = run([attached(notes), *steps], until=60)

    assert trace.times("memory_write") == about([50])


@pytest.mark.parametrize(
    "steps, stopped_at",
    [
        param([*requiring_action(Call("a"), at=20), (25, "cancel", "a")], 25, id="cancelled"),
        param([*requiring_action(Call("a"), at=20), (25, "stop_from_outside")], 30, id="stopping"),
        param([*requiring_action(Call("a"), at=20), (25, "terminate")], 25, id="session_ended"),
        param([edit(5), *short_turn(10), (15, "terminate")], 15, id="upload_after_an_idle"),
    ],
)
def test_sync_is_interrupted_when_serving_ends(notes: Path, steps: list[Step], stopped_at: float) -> None:
    trace = run([attached(notes), (5, "fail", "a", "memory_read", "hang"), *steps])

    assert trace.statuses("memory_read")[1] == "hang"
    assert trace.times("stop") == about([stopped_at])


@pytest.mark.parametrize("ending", [("cancel", "a"), ("terminate",)], ids=["cancel", "terminate"])
def test_edit_of_a_file_that_a_sync_uploaded_before_it_was_interrupted_is_saved(notes: Path, ending: Step) -> None:
    steps: list[Step] = [
        *[(5, "write_memory_file", name, "first") for name in ("a.md", "b.md", "c.md")],
        *[(5, "fail", "a", "memory_write", fault) for fault in (None, "hang")],
        (0, "start_turn"),
        (20, "emit_calls", Call("a")),
        (22, "write_memory_file", "a.md", "second"),
        (25, *ending),
    ]

    trace = run([attached(notes), *steps], until=30)

    assert trace.api.memory.files["a.md"] == "second"


@pytest.mark.parametrize("ending", [("cancel", "a"), ("terminate",)], ids=["cancel", "terminate"])
@pytest.mark.parametrize("name", ["note.md", "new.md"])
def test_memory_write_in_flight_finishes_when_the_session_ends(notes: Path, name: str, ending: Step) -> None:
    steps: list[Step] = [(30, "write_memory_file", name, "edit"), *short_turn(30), (32.5, *ending)]

    trace = run([attached(notes), *steps], latency=2, until=99)

    assert trace.times("memory_write") == about([32])
    assert trace.statuses("memory_write") == [200]


def test_no_sync_follows_a_call_that_is_cancelled_when_the_lease_ends(notes: Path) -> None:
    steps = [*requiring_action(Call("a", seconds=40)), (5, "stop_from_outside")]

    trace = run([attached(notes), *steps])

    assert trace.times("send") == about([30])
    assert max(trace.times("memory_read")) < 1


@pytest.mark.parametrize(
    "steps, options, received",
    [
        param([edit(5, "last")], {}, updated("note.md", "last", was="v1"), id="edit"),
        param([REMOVED_LAST], {}, deleted("note.md", was="v1"), id="deletion"),
        param(
            [REMOVED_LAST, (45, "fail", "a", "memory_read", 503)],
            {"until": 50.7},
            deleted("note.md", was="v1"),
            id="cancelled_during_the_sync",
        ),
        param(REPLACED, {"memory_sync_deletions": "disabled"}, created("new.md", "new"), id="deletions_disabled"),
    ],
)
def test_last_change_is_sent_once_when_an_idle_session_is_done(
    notes: Path, steps: list[Step], options: dict[str, Any], received: object
) -> None:
    trace = run([attached(notes), *ENDED_TURN, *steps], max_idle=50, **options)

    assert trace.api.memory.received == [received]


@pytest.mark.parametrize(
    "ending",
    [
        param([(20, "cancel", "a")], id="cancelled"),
        param([(20, "stop_from_outside")], id="stopping"),
        param(requeued_and_claimed(20), id="lease_lost"),
        param([(20, "close_stream", "bug")], id="runner_raises"),
        param([(20, "fail", "a", "get", 403), (20, "close_stream")], id="runner_refused"),
    ],
)
def test_writes_are_uploaded_and_deletions_are_not_sent_after_an_unclean_end(notes: Path, ending: list[Step]) -> None:
    trace = run([attached(notes), *REPLACED, *ending], until=60)

    assert trace.api.memory.received == [created("new.md", "new")]
    assert not notes.exists()


@pytest.mark.parametrize(
    "steps",
    [
        param([(6, "terminate")], id="session_ended"),
        param([(6, "interrupt")], id="interrupted"),
        param([(6, "interrupt"), *requiring_action(Call("b"), at=7), (8, "terminate")], id="then_a_call_finished"),
        param(
            [(6, "interrupt"), *requiring_action(Call("b", thread=CHILD), at=7), (8, "terminate")],
            id="then_a_call_of_another_thread_finished",
        ),
        param([(400, "terminate")], id="timed_out"),
    ],
)
def test_file_that_is_missing_after_a_stopped_call_is_not_deleted(notes: Path, steps: list[Step]) -> None:
    trace = run([attached(notes), *requiring_action(Call("a", seconds=999)), *REPLACED, *steps], max_idle=5, until=500)

    assert trace.api.memory.files == {"new.md": "new", "note.md": "v1"}


def test_file_that_is_missing_after_a_call_stopped_during_a_sync_is_not_deleted(notes: Path) -> None:
    calls = requiring_action(Call("a", seconds=20), Call("b", seconds=999))
    retried_listing = (5, "fail", "a", "memory_read", 503)
    stop = [(20.1, "remove_memory_file", "note.md"), (20.2, "interrupt"), (25, "terminate")]

    trace = run([attached(notes), *calls, retried_listing, *stop], until=60)

    assert trace.api.memory.files == {"note.md": "v1"}


def test_file_whose_upload_got_no_response_is_not_deleted_after_a_stopped_call(notes: Path) -> None:
    upload = [(1, "write_memory_file", "new.md", "new"), (1, "fail", "a", "memory_write", "reset", 1, True)]
    call = [*requiring_action(Call("a", seconds=999), at=3), (5, "remove_memory_file", "new.md"), (6, "terminate")]

    trace = run([attached(notes), *upload, *short_turn(2), *call], until=60, client_options=NO_CLIENT_RETRIES)

    assert trace.api.memory.files == {"new.md": "new", "note.md": "v1"}


@pytest.mark.parametrize(
    "steps, files",
    [
        param([(4, "interrupt"), *REPLACED], {"new.md": "new"}, id="removed"),
        param([*REPLACED, (6, "interrupt"), edit(7)], {"new.md": "new", "note.md": "edit"}, id="put_back"),
        param(
            [*REPLACED, (6, "interrupt"), *requiring_action(Call("b"), at=20), REMOVED_LAST, (46, "terminate")],
            {"new.md": "new"},
            id="removed_after_it_was_downloaded_again",
        ),
        param(
            [*REPLACED, (6, "interrupt"), edit(7), *short_turn(8), (10, "remove_memory_file", "note.md")],
            {"new.md": "new"},
            id="removed_after_it_was_put_back_and_uploaded",
        ),
    ],
)
def test_change_after_a_stopped_call_is_sent(notes: Path, steps: list[Step], files: dict[str, str]) -> None:
    trace = run([attached(notes), *requiring_action(Call("a", seconds=999)), *steps], max_idle=20, until=60)

    assert trace.api.memory.files == files


@pytest.mark.parametrize("fault, uploaded_at, cut_off", [(403, 50.5, False), ("hang", 80.5, True)])
def test_last_edit_is_uploaded_after_a_final_sync_that_failed_or_was_cut_off(
    notes: Path, fault: Fault, uploaded_at: float, cut_off: bool, caplog: pytest.LogCaptureFixture
) -> None:
    trace = run([attached(notes), *ENDED_TURN, edit(5), (5, "fail", "a", "memory_read", fault)], max_idle=50)

    assert trace.times("memory_write") == about([uploaded_at])
    assert ("final memory sync cut off after 30s" in caplog.text) == cut_off
    assert "memory flush cut off" not in caplog.text


def test_flush_is_cut_off_and_logs_what_it_did_not_upload(notes: Path, caplog: pytest.LogCaptureFixture) -> None:
    edits: list[Step] = [(5, "write_memory_file", name, "only copy") for name in ("one.md", "two.md")]

    trace = run([attached(notes), *edits, (5, "fail", "a", "memory_write", "hang")], until=20)

    assert trace.times("stop") == about([50])
    assert len(trace.api.memory.received) == 1
    assert "1 of 2 changed files had not finished uploading memory_store_id=memstore_notes" in caplog.text
    assert "memory flush cut off after 30s" in caplog.text
    assert not notes.exists()


def test_lease_is_kept_until_the_memory_is_saved(notes: Path) -> None:
    steps: list[Step] = [edit(5, "last"), (5, "fail", "a", "memory_write", "hang", 2)]

    trace = run([attached(notes), *ENDED_TURN, *steps], max_idle=50)

    assert trace.times("heartbeat") == about([0, 30, 60, 90])
    assert trace.times("stop") == about([110.5])


def test_memory_is_saved_after_the_tool_context_is_closed(notes: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    async def write_on_close(_env: AgentToolContext) -> None:
        await anyio.Path(notes / "note.md").write_text("from a process that was still running")

    monkeypatch.setattr(AgentToolContext, "close", write_on_close)

    trace = run([attached(notes), *ENDED_TURN], max_idle=50)

    assert trace.api.memory.files == {"note.md": "from a process that was still running"}


def test_memory_is_saved_and_removed_when_closing_the_tool_context_fails(
    notes: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fail(_env: AgentToolContext) -> None:
        raise OSError("could not close")

    monkeypatch.setattr(AgentToolContext, "close", fail)

    trace = run([attached(notes), *ENDED_TURN, edit(5, "last")], max_idle=50)

    assert trace.api.memory.files == {"note.md": "last"}
    assert not notes.exists()


@pytest.mark.parametrize("ending", [(20, "cancel", "a"), (20, "stop_from_outside")], ids=["cancelled", "stopping"])
def test_interrupted_download_removes_the_folder_and_is_not_a_failure(notes: Path, ending: Step) -> None:
    steps: list[Step] = [attached(notes), (0, "fail", "a", "memory_read", "hang"), ending]

    trace = run([DISPATCHED, *steps], handle_item=WITH_TOKEN)

    assert not notes.exists()
    assert trace.errors == {}


def test_item_fails_when_it_has_memory_and_no_token(notes: Path) -> None:
    trace = run([attached(notes), *requiring_action(Call("a")), DISPATCHED], handle_item=IDS)

    assert "carried no sessions token" in str(trace.errors["a"])
    assert trace.kinds() == ["heartbeat", "get", "stop"]


def test_item_fails_before_skills_are_downloaded_when_its_memory_cannot_be(notes: Path) -> None:
    steps: list[Step] = [DISPATCHED, (0, "attach_skills", "one"), (0, "fail", "a", "memory_read", 403)]

    trace = run([attached(notes), *steps], handle_item=WITH_TOKEN)

    assert trace.kinds() == ["heartbeat", "get", "memory_read", "stop"]
    assert not notes.exists()


def test_item_fails_and_does_not_change_the_folder_when_one_is_already_there(
    notes: Path, caplog: pytest.LogCaptureFixture
) -> None:
    notes.mkdir()
    (notes / "left-behind.md").write_text("from a dead run")

    trace = run([attached(notes), *requiring_action(Call("a"))], until=20)

    assert "already exists" in caplog.text
    assert (trace.started, trace.api.memory.received) == ([], [])
    assert [path.name for path in notes.iterdir()] == ["left-behind.md"]


@pytest.mark.parametrize("secret", [secret_of("token_0"), None], ids=["with_token", "without_token"])
def test_item_is_served_without_memory_when_sync_is_disabled(notes: Path, secret: str | None) -> None:
    steps: list[Step] = [attached(notes), (0, "set_secret", secret), *requiring_action(Call("a"))]

    trace = run(steps, until=20, memory_sync_interval=None)

    assert trace.started == [("a", "a")]
    assert trace.of("memory_read", "memory_write") == []


@pytest.mark.parametrize("interval", [4.9, 0, float("nan")])
def test_interval_below_the_minimum_is_rejected(interval: float) -> None:
    with pytest.raises(ValueError, match="at least"):
        EnvironmentWorker(AsyncAnthropic(api_key="key"), memory_sync_interval=interval)
