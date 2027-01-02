from __future__ import annotations

from contextlib import suppress

import httpx2
import pytest
from opentelemetry import trace

from anthropic import (
    APIStatusError,
    AuthenticationError,
    BetaAutoResumeMiddleware,
    beta_tool,
    beta_async_tool,
)
from anthropic._compat import PYDANTIC_V1, model_copy
from anthropic.lib.tools import BetaStreamingToolRunner, BetaAsyncStreamingToolRunner

from .helpers import (
    JSON,
    USER,
    SEARCH,
    CONTAINER,
    A,
    B,
    Reply,
    Caller,
    Server,
    Thread,
    done,
    dump,
    text,
    error,
    to_sse,
    timeout,
    token_of,
    assistant,
)
from ...test_open_telemetry import Spans, attributes

with_and_without_thread = pytest.mark.parametrize("threading", [{}, {"thread": False}], ids=["thread", "no-thread"])


@with_and_without_thread
async def test_tool_runner_given_a_token_runs_the_calls_of_the_paused_turn(caller: Caller, threading: JSON) -> None:
    server = Server(Reply("tool_use", B), done())
    resumption = {"type": "enabled", "token": "T"}
    ran = await caller.run_tools(server, messages=[USER, *assistant(A)], resumption=resumption, **threading)
    assert ran == ["one", "two-two"]
    assert [body["resumption"].get("token") for body in server.bodies] == ["T", None]


async def test_eager_tool_runner_runs_the_calls_of_the_paused_turn_first(streamer: Caller) -> None:
    server = Server(Reply("tool_use", B), done())
    resumption = {"type": "enabled", "token": "T"}
    messages = [USER, *assistant(A)]
    ran = await streamer.run_tools(server, messages=messages, resumption=resumption, run_tools_eagerly=True)
    assert ran == ["one", "two-two"]


NOT_RUN: JSON = {"content": "The tool call was not run.", "is_error": True}


@pytest.mark.skipif(PYDANTIC_V1, reason="tool functions need Pydantic v2")
@pytest.mark.parametrize(
    "ending, result, expected",
    [
        ("break", NOT_RUN, []),
        ("failed stream", NOT_RUN, []),
        ("end of the loop body", {"content": "ok"}, ["one", "two-two"]),
    ],
)
async def test_new_runner_answers_the_held_calls(
    streamer: Caller, ending: str, result: JSON, expected: list[str]
) -> None:
    ran: list[str] = []

    def read(path: str) -> str:
        ran.append(path)
        return "ok"

    async def async_read(path: str) -> str:
        return read(path)

    tool = beta_async_tool(async_read, name="read") if streamer.is_async else beta_tool(read)
    failure = httpx2.Response(200, text=to_sse([{"type": "error", "error": {"type": "overloaded_error"}}]))
    resumed = failure if ending == "failed stream" else timeout("T2", B)
    server = Server(timeout("T1", A), resumed, Reply("tool_use"), done())
    thread = Thread(streamer, server, resumption={"type": "enabled"}, tools=[tool])
    await thread.send(USER)

    if streamer.is_async:
        async_runner = BetaAsyncStreamingToolRunner[None](thread=thread.helper, options={}, run_tools_eagerly=True)
        with suppress(APIStatusError):
            async for async_stream in async_runner:
                async_runner.defer_tool_call(B["id"])
                await async_stream.until_done()
                if ending == "break":
                    break
        await async_runner.close()
        await thread.helper.tool_runner().until_done()
    else:
        runner = BetaStreamingToolRunner[None](thread=thread.helper, options={}, run_tools_eagerly=True)
        with suppress(APIStatusError):
            for stream in runner:
                runner.defer_tool_call(B["id"])
                stream.until_done()
                if ending == "break":
                    break
        runner.close()
        thread.helper.tool_runner().until_done()

    calls = [A] if ending == "failed stream" else [A, B]
    results = [{"type": "tool_result", "tool_use_id": call["id"], **result} for call in calls]
    assert server.bodies[3]["messages"][0]["content"] == results
    assert ran == expected


async def test_thread_cap_then_empty_send(caller: Caller) -> None:
    server = Server(timeout("T1"), timeout("T2", text("b")), timeout("T3", text("c")), done())
    thread = Thread(caller, server, BetaAutoResumeMiddleware(max_resumes=1))
    first = await thread.send(USER, speed="fast")
    assert token_of(first) == "T2" and first.id == "m2" and thread.roles == ["user", "assistant"]
    assert first.usage.output_tokens == 10
    second = await thread.send()
    assert dump(second.content) == [text("c"), text("end")] and second.id == "m4"
    assert [body["speed"] for body in server.bodies] == ["fast"] * 4
    assert [body["thread"].get("previous_message_id") for body in server.bodies] == [None, "m1", "m2", "m3"]


async def test_thread_pause_with_no_token_keeps_the_betas_of_its_request(caller: Caller) -> None:
    server = Server(Reply("pause_turn", SEARCH), done())
    thread = Thread(caller, server)
    await thread.send(USER, betas=["resumption-2026-10-08"], resumption={"type": "enabled"})
    await thread.send()
    assert server.bodies[1]["resumption"] == {"type": "disabled"}
    assert "resumption-2026-10-08" in server.headers[1]["anthropic-beta"]


async def test_thread_accepts_resumption_on_a_complete_turn(caller: Caller) -> None:
    reply = done()
    reply.stop["stop_details"]["resumption"] = {"type": "unavailable"}
    server = Server(reply, done())
    thread = Thread(caller, server)
    await thread.send(USER)
    await thread.send()
    assert "resumption" not in server.bodies[1]


async def test_thread_starts_the_turn_over_after_a_failed_resume(caller: Caller) -> None:
    server = Server(timeout("T1", A, B, cut=5, container=CONTAINER), error(401), done())
    thread = Thread(caller, server, BetaAutoResumeMiddleware(max_resumes=3))
    with pytest.raises(AuthenticationError):
        await thread.send(USER, system="A")
    assert thread.roles == (["user", "assistant"] if caller.streams else [])
    await (thread.send() if caller.streams else thread.send(USER))
    assert server.bodies[2] == {**server.bodies[0], "container": "c1"}


@pytest.mark.parametrize(
    ("first", "second", "token"),
    [([], [], "T0"), ([], [USER], None), ([USER], [USER], None)],
)
async def test_token_of_the_thread_is_sent_after_a_failed_resume_unless_a_message_is_added(
    caller: Caller, first: list[JSON], second: list[JSON], token: str | None
) -> None:
    server = Server(timeout("T1"), error(401), done())
    resumption = {"type": "enabled", "token": "T0"}
    thread = Thread(caller, server, BetaAutoResumeMiddleware(max_resumes=3), messages=[USER], resumption=resumption)
    with pytest.raises(AuthenticationError):
        await thread.send(*first)
    await thread.send(*second)
    assert [body["resumption"].get("token") for body in server.bodies] == ["T0", "T1", token]


async def test_resumption_updated_during_a_failed_call_is_kept(caller: Caller) -> None:
    def should_resume(_: object) -> bool:
        thread.helper.update(resumption={"type": "enabled"})
        return True

    server = Server(timeout("T1"), error(401), done())
    middleware = BetaAutoResumeMiddleware(should_resume=should_resume)
    thread = Thread(caller, server, middleware, messages=[USER], resumption={"type": "enabled", "token": "T0"})
    with pytest.raises(AuthenticationError):
        await thread.send()
    await thread.send()
    assert server.bodies[2]["resumption"] == {"type": "enabled"}


@pytest.mark.parametrize(
    ("auto_resumes", "params", "roles"),
    [
        (True, {}, ["user", "system"]),
        (False, {"resumption": {"type": "enabled"}}, ["user", "system"]),
        (True, {"resumption": {"type": "disabled"}}, ["user", "assistant", "system"]),
        (False, {}, ["user", "assistant", "system"]),
    ],
)
async def test_tool_change_replaces_a_partial_reply_only_with_resumption(
    streamer: Caller, auto_resumes: bool, params: JSON, roles: list[str]
) -> None:
    server = Server(done(text("b")), done())
    thread = Thread(streamer, server, *([BetaAutoResumeMiddleware(max_resumes=3)] if auto_resumes else []), **params)
    await thread.leave_at("b", USER)
    runner = thread.helper.tool_runner()
    runner.add_tools({"type": "web_search_20250305", "name": "web_search"})
    finished = runner.until_done()
    if streamer.is_async:
        await finished
    assert [message["role"] for message in server.bodies[1]["messages"]] == roles


async def test_runner_edit_after_a_failed_resume_does_not_restore_the_partial_reply(streamer: Caller) -> None:
    server = Server(timeout("T1"), error(401), done())
    thread = Thread(streamer, server, BetaAutoResumeMiddleware(max_resumes=3))
    with pytest.raises(AuthenticationError):
        await thread.send(USER)
    runner = thread.helper.tool_runner()
    if streamer.is_async:
        async for _ in runner:
            runner.set_messages_params(dict)
    else:
        for _ in runner:
            runner.set_messages_params(dict)
    assert thread.roles == ["user", "assistant"] and thread.helper.previous_message_id == "m3"


async def test_reply_accumulated_from_a_resumed_stream_is_not_sent_again(streamer: Caller) -> None:
    server = Server(timeout("T1"), done(), done())
    thread = Thread(streamer, server, BetaAutoResumeMiddleware(max_resumes=3))
    accumulated = model_copy(await thread.send(USER))
    accumulated.id = "m1"
    thread.helper.append(accumulated)
    await thread.send(USER)
    assert server.bodies[2]["messages"] == [USER]


async def test_other_reply_with_the_same_content_is_sent(caller: Caller) -> None:
    server = Server(done(), done())
    thread = Thread(caller, server)
    other = model_copy(await thread.send(USER))
    other.id = "other"
    thread.helper.append(other)
    await thread.send(USER)
    assert [message["role"] for message in server.bodies[1]["messages"]] == ["assistant", "user"]


async def test_message_after_a_stream_left_early_goes_without_the_token(streamer: Caller) -> None:
    server = Server(done(text("a")), done(text("a")), done())
    thread = Thread(streamer, server, resumption={"type": "enabled", "token": "T"})
    await thread.leave_at("a", USER)
    await thread.leave_at("a")
    await thread.send(USER)
    assert [body["resumption"].get("token") for body in server.bodies] == ["T", "T", None]


async def test_retry_and_new_token_after_a_stream_left_early(streamer: Caller) -> None:
    server = Server(done(text("a")), error(401), done(text("a")), done())
    thread = Thread(streamer, server, resumption={"type": "enabled", "token": "T"})
    await thread.leave_at("a", USER)
    with pytest.raises(AuthenticationError):
        await thread.send(USER)
    await thread.leave_at("a")
    thread.helper.update(resumption={"type": "enabled", "token": "U"})
    await thread.send(USER)
    assert [body["resumption"].get("token") for body in server.bodies] == ["T", None, "T", "U"]


async def test_old_token_is_not_sent_after_a_compaction(streamer: Caller) -> None:
    server = Server(done(text("a")), Reply("compaction", {"type": "compaction", "content": "summary"}), done())
    thread = Thread(streamer, server, resumption={"type": "enabled", "token": "T"})
    await thread.leave_at("a", USER)
    thread.helper.append(USER)
    runner = thread.helper.tool_runner()
    runner.compact_before_next_turn()
    finished = runner.until_done()
    if streamer.is_async:
        await finished
    assert [body["resumption"].get("token") for body in server.bodies] == ["T", None, None]


async def test_thread_stream_left_in_a_resume_keeps_the_text_so_far(streamer: Caller) -> None:
    server = Server(timeout("T1"), done(text("b"), text("c")), done())
    thread = Thread(streamer, server, BetaAutoResumeMiddleware(max_resumes=3))
    await thread.leave_at("b", USER)
    await thread.send(USER)
    assert server.bodies[2]["thread"] == {"type": "create"} and server.bodies[2]["resumption"] == {"type": "enabled"}
    assert server.bodies[2]["messages"] == [USER, *assistant(text("a"), text("b")), USER]


@with_and_without_thread
async def test_tool_runner_runs_the_calls_of_the_whole_turn(caller: Caller, threading: JSON) -> None:
    server = Server(timeout("T1", A, B, cut=5), Reply("tool_use", B, replayed=5), done())
    ran = await caller.run_tools(server, BetaAutoResumeMiddleware(max_resumes=3), **threading)
    assert ran == ["one", "two-two"]


async def test_thread_update_during_a_turn_does_not_change_its_resume(caller: Caller) -> None:
    def should_resume(_: object) -> bool:
        thread.helper.update(model="other")
        return True

    server = Server(timeout("T1"), done(), done())
    thread = Thread(caller, server, BetaAutoResumeMiddleware(should_resume=should_resume))
    await thread.send(USER)
    await thread.send(USER)
    assert [body["model"] for body in server.bodies] == ["m", "m", "other"]


def mcp_servers(token: str) -> list[JSON]:
    return [{"type": "url", "name": "docs", "url": "https://example.com/mcp", "authorization_token": token}]


@pytest.mark.parametrize("messages, expected", [([], mcp_servers("call")), ([USER], None)], ids=["resume", "message"])
async def test_only_a_resume_carries_the_credentials_of_the_stopped_call(
    caller: Caller, messages: list[JSON], expected: list[JSON] | None
) -> None:
    server = Server(timeout("T"), done())
    thread = Thread(caller, server)
    await thread.send(USER, mcp_servers=mcp_servers("call"))
    await thread.send(*messages)
    assert server.bodies[1].get("mcp_servers") == expected


@pytest.mark.parametrize("source", ["call", "update", "runner", "thread"])
async def test_tool_runner_resumes_with_the_latest_headers(caller: Caller, source: str) -> None:
    server = Server(timeout("T"), done())
    thread = Thread(caller, server, extra_headers={"authorization": "thread"})
    await thread.send(USER, extra_headers={"authorization": "call"})
    if source == "update":
        thread.helper.update(extra_headers={"authorization": "update"})
    if source == "thread":
        thread.helper.append(USER)
    headers = {"authorization": "runner"} if source == "runner" else None
    finished = thread.helper.tool_runner(stream=caller.streams, extra_headers=headers).until_done()
    if caller.is_async:
        await finished
    assert server.headers[1]["authorization"] == source


async def test_tool_runner_resumes_with_thread_headers_edited_in_place(caller: Caller) -> None:
    server = Server(timeout("T"), done())
    headers: dict[str, str] = {}
    thread = Thread(caller, server, messages=[USER], extra_headers=headers)
    for token in ("old", "refreshed"):
        headers["authorization"] = token
        finished = thread.helper.tool_runner(stream=caller.streams).until_done()
        if caller.is_async:
            await finished
        assert server.headers[-1]["authorization"] == token
    assert server.bodies[1]["resumption"]["token"] == "T"


async def test_tool_runner_keeps_its_headers_for_the_whole_turn(caller: Caller) -> None:
    def should_resume(_: object) -> bool:
        headers["authorization"] = "bob"
        return True

    server = Server(timeout("T"), done())
    headers = {"authorization": "alice"}
    middleware = BetaAutoResumeMiddleware(should_resume=should_resume)
    thread = Thread(caller, server, middleware, messages=[USER], extra_headers=headers)

    finished = thread.helper.tool_runner(stream=caller.streams).until_done()
    if caller.is_async:
        await finished

    assert server.headers[1]["authorization"] == "alice"


async def test_fallback_credit_token_is_not_sent_again_after_a_pause(caller: Caller) -> None:
    server = Server(Reply("pause_turn", SEARCH), done())
    thread = Thread(caller, server, resumption={"type": "enabled"})
    await thread.send(USER, resumption={"type": "disabled"}, fallback_credit_token="credit")
    await thread.send()
    assert [body.get("fallback_credit_token") for body in server.bodies] == ["credit", None]


async def test_update_after_a_stop_replaces_the_fields_it_names(caller: Caller) -> None:
    server = Server(done(), timeout("T"), done(), done())
    thread = Thread(caller, server)
    await thread.send(USER)
    thread.helper.update(model="earlier")
    await thread.send(USER, model="other", max_tokens=9000)
    fork = thread.helper.fork()
    thread.helper.update(max_tokens=8000)
    await thread.send()
    thread.helper = fork
    await thread.send()
    assert [body["max_tokens"] for body in server.bodies[1:]] == [9000, 8000, 9000]
    assert server.bodies[2]["model"] == "other" and server.bodies[2]["resumption"]["token"] == "T"


async def test_update_after_a_stop_replaces_credentials_and_request_options(caller: Caller) -> None:
    server = Server(Reply("max_tokens", text("a"), token="T"), done())
    thread = Thread(caller, server)
    await thread.send(USER, mcp_servers=mcp_servers("old"), extra_headers={"x-token": "old"})
    thread.helper.update(mcp_servers=mcp_servers("refreshed"), extra_headers={"x-token": "refreshed"})
    await thread.send()
    assert [body["mcp_servers"][0]["authorization_token"] for body in server.bodies] == ["old", "refreshed"]
    assert [headers["x-token"] for headers in server.headers] == ["old", "refreshed"]
    assert server.bodies[1]["resumption"]["token"] == "T"


async def test_update_during_a_turn_replaces_its_fields_from_the_next_call(caller: Caller) -> None:
    def should_resume(_: object) -> bool:
        thread.helper.update(max_tokens=10000)
        return True

    server = Server(timeout("T1"), timeout("T2"), done())
    thread = Thread(caller, server, BetaAutoResumeMiddleware(max_resumes=1, should_resume=should_resume))
    await thread.send(USER, max_tokens=9000)
    await thread.send()
    assert [body["max_tokens"] for body in server.bodies] == [9000, 9000, 10000]


@pytest.mark.parametrize("changed_by", ["update", "set_messages_params"])
@pytest.mark.parametrize("change", [{"max_tokens": 10000}, {"tools": [{"type": "bash_20250124", "name": "bash"}]}])
async def test_change_after_a_stop_replaces_only_that_field(caller: Caller, change: JSON, changed_by: str) -> None:
    def with_change(params: JSON) -> JSON:
        return {**params, **change}

    server = Server(error(400, {"error_code": "thread_unsupported_request"}), timeout("T"), done())
    tools = [{"type": "web_search_20250305", "name": "web_search"}]
    thread = Thread(caller, server, tools=tools, unsupported_request_behavior="continue_unthreaded")
    sent: JSON = {"model": "other", "max_tokens": 9000, "tools": []}
    await thread.send(USER, **sent)
    runner = thread.helper.tool_runner(stream=caller.streams)
    if changed_by == "update":
        thread.helper.update(**change)
    else:
        runner.set_messages_params(with_change)
    finished = runner.until_done()
    if caller.is_async:
        await finished
    assert {field: server.bodies[2][field] for field in sent} == with_change(sent)
    assert server.bodies[2]["resumption"]["token"] == "T"


@pytest.mark.parametrize(
    "updated, passed, expected",
    [
        ({"container": "mine"}, {}, "mine"),
        ({}, {"container": {"id": "mine"}}, {"id": "mine"}),
        ({}, {"container": {"skills": []}}, {"skills": [], "id": "c1"}),
        ({}, {}, "c1"),
    ],
)
async def test_resume_keeps_a_container_id_named_after_the_stop(
    caller: Caller, updated: JSON, passed: JSON, expected: str | JSON
) -> None:
    server = Server(timeout("T", container=CONTAINER), done())
    thread = Thread(caller, server, container="earlier")
    await thread.send(USER)
    thread.helper.update(**updated)
    await thread.send(**passed)
    assert server.bodies[1]["container"] == expected


SKILLS: JSON = {"skills": [{"type": "anthropic", "skill_id": "pdf"}]}


@pytest.mark.parametrize(
    "change, expected",
    [
        ({}, {**SKILLS, "id": "c1"}),
        ({"container": {**SKILLS, "id": "earlier"}}, {**SKILLS, "id": "c1"}),
        ({"container": "mine"}, "mine"),
    ],
    ids=["left out", "same id", "new id"],
)
async def test_runner_params_replace_the_container_of_a_resume_only_with_a_new_id(
    caller: Caller, change: JSON, expected: str | JSON
) -> None:
    server = Server(timeout("T", container=CONTAINER), done())
    thread = Thread(caller, server, container="earlier")
    await thread.send(USER, container=SKILLS)
    runner = thread.helper.tool_runner(stream=caller.streams)
    runner.set_messages_params({"model": "m", "max_tokens": 8000, "messages": thread.helper.messages, **change})
    finished = runner.until_done()
    if caller.is_async:
        await finished
    assert server.bodies[1]["container"] == expected


@pytest.mark.parametrize(
    "container, expected", [("c1", SKILLS), ({"id": "c1"}, SKILLS), ({"id": "c1", "skills": []}, {"skills": []})]
)
async def test_update_to_the_container_of_the_stop_keeps_its_skills_unless_it_sets_them(
    caller: Caller, container: str | JSON, expected: JSON
) -> None:
    server = Server(timeout("T", container=CONTAINER), done())
    thread = Thread(caller, server, container="earlier")
    await thread.send(USER, container=SKILLS)
    thread.helper.update(container=container)
    await thread.send()
    assert server.bodies[1]["container"] == {**expected, "id": "c1"}


async def test_spans_of_a_streamed_turn_have_its_output(streamer: Caller, monkeypatch: pytest.MonkeyPatch) -> None:
    spans = Spans()
    monkeypatch.setattr(trace, "_TRACER_PROVIDER", spans.provider)
    monkeypatch.setenv("ANTHROPIC_OPEN_TELEMETRY_TRACES_CONTENT_MODE", "content")
    bodies = [to_sse(reply.events(1, "m")).encode() for reply in (timeout("T", text("one")), done(text("two")))]
    server = Server(*(httpx2.Response(200, stream=httpx2.ByteStream(body)) for body in bodies))
    await Thread(streamer, server, BetaAutoResumeMiddleware(max_resumes=3)).send(USER)
    first, second = map(attributes, spans.finished)
    assert "one" in first["gen_ai.output.messages"] and "two" in second["gen_ai.output.messages"]
    assert first["gen_ai.usage.output_tokens"] == second["gen_ai.usage.output_tokens"] == 5

    whole = to_sse(
        [{"type": "message_start", "message": Reply("tool_use", B).message(1, "m")}, {"type": "message_stop"}]
    )
    server = Server(httpx2.Response(200, stream=httpx2.ByteStream(whole.encode())))
    await Thread(streamer, server, BetaAutoResumeMiddleware(max_resumes=3)).send(USER)
    assert "two-two" in attributes(spans.finished[-1])["gen_ai.output.messages"]


@pytest.mark.parametrize("stopped, token", [(timeout("T"), "T"), (Reply("pause_turn", SEARCH), None)])
async def test_tool_changes_wait_until_the_turn_is_resumed(caller: Caller, stopped: Reply, token: str | None) -> None:
    server = Server(stopped, done())
    thread = Thread(caller, server, resumption={"type": "enabled"})
    await thread.send(USER)
    runner = thread.helper.tool_runner(stream=caller.streams)
    runner.add_tools({"type": "web_search_20250305", "name": "web_search"})
    finished = runner.until_done()
    if caller.is_async:
        await finished
    assert server.bodies[1]["resumption"].get("token") == token
    assert server.bodies[1]["messages"] == []


@pytest.mark.parametrize("stopped, token", [(timeout("T"), "T"), (Reply("pause_turn", SEARCH), None)])
async def test_tool_runner_resumes_first_after_a_resume_was_left(
    streamer: Caller, stopped: Reply, token: str | None
) -> None:
    server = Server(stopped, done(text("b"), text("c")), done(), done())
    thread = Thread(streamer, server, resumption={"type": "enabled"})
    await thread.send(USER)
    await thread.leave_at("b")
    runner = thread.helper.tool_runner(stream=True)
    runner.add_tools({"type": "web_search_20250305", "name": "web_search"})
    runner.compact_before_next_turn()
    finished = runner.until_done()
    if streamer.is_async:
        await finished
    assert server.bodies[2]["resumption"].get("token") == token
    assert server.bodies[2]["messages"][-1]["role"] == "assistant" and "compaction" not in server.bodies[2]


@pytest.mark.parametrize(
    "last_block, compacts", [({"type": "redacted_thinking", "data": "D"}, False), (SEARCH, False), (text("a"), True)]
)
async def test_compaction_after_a_cut_final_turn(
    caller: Caller, last_block: JSON, compacts: bool, caplog: pytest.LogCaptureFixture
) -> None:
    server = Server(timeout("T", last_block), timeout(None, text("cut"), cut=1), done())
    thread = Thread(caller, server, resumption={"type": "enabled"})
    await thread.send(USER)
    runner = thread.helper.tool_runner(stream=caller.streams)
    runner.compact_before_next_turn()
    finished = runner.until_done()
    if caller.is_async:
        await finished
    assert ("compaction" in server.bodies[-1]) == compacts
    assert ("was cut short" in caplog.text) != compacts


async def test_resume_with_the_whole_history_keeps_the_cache_control_of_its_turn(caller: Caller) -> None:
    server = Server(done(), timeout("T"), error(404, {"error_code": "thread_not_found"}), done())
    thread = Thread(caller, server, BetaAutoResumeMiddleware(max_resumes=3))
    cached: JSON = {"role": "user", "content": [{**text("hi"), "cache_control": {"type": "ephemeral"}}]}
    await thread.send(cached)
    await thread.send(cached)
    assert server.bodies[3]["messages"][::2] == [{"role": "user", "content": [text("hi")]}, cached]


@pytest.mark.parametrize("update", [{}, {"model": "other"}])
async def test_thread_lost_again_on_a_resume_stops_threading(caller: Caller, update: JSON) -> None:
    def should_resume(_: object) -> bool:
        thread.helper.update(**update)
        return True

    lost = {"error_code": "thread_not_found"}
    server = Server(timeout("T1"), error(404, lost), timeout("T2"), error(404, lost), done())
    middleware = BetaAutoResumeMiddleware(should_resume=should_resume)
    thread = Thread(caller, server, middleware, unsupported_request_behavior="continue_unthreaded")
    await thread.send(USER, speed="fast")
    assert "thread" not in server.bodies[4] and server.bodies[4]["resumption"]["token"] == "T2"
