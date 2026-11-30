from __future__ import annotations

from typing import Any
from pathlib import Path

import anyio
import pytest
from pytest import param

from anthropic import AsyncAnthropic
from anthropic.lib.environments import EnvironmentWorker
from anthropic.lib.tools.agent_toolset import AgentToolContext

from ._fake_anthropic import created, deleted, updated
from .._fake_sessions_api import CHILD, Call, Step, requiring_action
from ..test_session_runner import ENDED_TURN, about
from ...environments._schedules import run
from ...environments.test_poller import NO_CLIENT_RETRIES
from ...environments.test_worker import IDS, DISPATCHED, capturing, requeued_and_claimed
from ...environments._fake_work_api import Fault, FakeApi, secret_of

REPLACED: list[Step] = [(5, "remove_memory_file", "note.md"), (5, "write_memory_file", "new.md", "new")]
REMOVED_LAST: Step = (45, "remove_memory_file", "note.md")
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


@pytest.mark.parametrize("access, read_only", [("read_write", False), ("read_only", True)])
def test_file_tools_are_given_the_memory_folders(notes: Path, access: str, read_only: bool) -> None:
    contexts: list[AgentToolContext] = []

    run([attached(notes, access)], until=5, tools=capturing(contexts))

    (env,) = contexts
    assert env.allowed_roots == [notes.resolve()]
    assert (notes.resolve() in env.read_only_roots) == read_only


def test_store_without_a_mount_path_is_downloaded_to_the_workdir(tmp_path: Path) -> None:
    contexts: list[AgentToolContext] = []

    def unmounted(api: FakeApi) -> list[Step]:
        api.session.resources = [{"type": "memory_store", "memory_store_id": "memstore_notes"}]
        return []

    run([(0, unmounted)], until=5, tools=capturing(contexts), workdir=tmp_path)

    assert contexts[0].allowed_roots == [(tmp_path / "memory" / "memstore_notes").resolve()]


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
