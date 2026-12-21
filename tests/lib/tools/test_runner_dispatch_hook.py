"""Tests for `tool_dispatch_hook` on sync, async, streaming, and eager tool runners (#2154)."""

from __future__ import annotations

import os
import json
from typing import Any
from collections.abc import Callable, Awaitable

import httpx2
import pytest
from respx import MockRouter

from anthropic import Anthropic, AsyncAnthropic, beta_tool, beta_async_tool
from anthropic._compat import PYDANTIC_V1
from anthropic.lib.tools import (
    ToolError,
    BetaToolDispatchContext,
)
from anthropic.types.beta.beta_tool_result_block_param import BetaToolResultBlockParam

from .toolsets._fakes import World, FakeBrowser, AsyncFakeBrowser

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")

pytestmark = [
    pytest.mark.skipif(PYDANTIC_V1, reason="tool runner not supported with pydantic v1"),
    pytest.mark.respx(base_url=base_url),
]


def _make_message(
    msg_id: str,
    content: list[dict[str, Any]],
    *,
    stop_reason: str = "tool_use",
    container_id: str | None = None,
) -> dict[str, Any]:
    msg: dict[str, Any] = {
        "id": msg_id,
        "type": "message",
        "role": "assistant",
        "model": "claude-sonnet-4-5",
        "content": content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 10, "output_tokens": 20},
    }
    if container_id is not None:
        msg["container"] = {
            "id": container_id,
            "expires_at": "2027-01-01T00:00:00Z",
        }
    return msg


def _tool_use_block(
    tool_use_id: str,
    name: str,
    tool_input: dict[str, Any],
    *,
    caller: dict[str, Any] | None = None,
    toolset_name: str | None = None,
) -> dict[str, Any]:
    block: dict[str, Any] = {
        "type": "tool_use",
        "id": tool_use_id,
        "name": name,
        "input": tool_input,
    }
    if caller is not None:
        block["caller"] = caller
    if toolset_name is not None:
        block["toolset_name"] = toolset_name
    return block


def _sse_reply(
    msg_id: str,
    tool_blocks: list[dict[str, Any]],
    *,
    stop_reason: str = "tool_use",
    container_id: str | None = None,
) -> str:
    """Build an SSE stream for a reply containing tool_use blocks (or a text done reply)."""
    events: list[tuple[str, dict[str, Any]]] = []
    start_msg = _make_message(msg_id, [], stop_reason=None, container_id=container_id)  # type: ignore[arg-type]
    events.append(("message_start", {"type": "message_start", "message": start_msg}))

    for idx, block in enumerate(tool_blocks):
        if block["type"] == "tool_use":
            start_block: dict[str, Any] = {
                "type": "tool_use",
                "id": block["id"],
                "name": block["name"],
                "input": {},
            }
            if "caller" in block:
                start_block["caller"] = block["caller"]
            if "toolset_name" in block:
                start_block["toolset_name"] = block["toolset_name"]
            events.append(
                ("content_block_start", {"type": "content_block_start", "index": idx, "content_block": start_block})
            )
            events.append(
                (
                    "content_block_delta",
                    {
                        "type": "content_block_delta",
                        "index": idx,
                        "delta": {"type": "input_json_delta", "partial_json": json.dumps(block["input"])},
                    },
                )
            )
            events.append(("content_block_stop", {"type": "content_block_stop", "index": idx}))
        else:
            events.append(
                (
                    "content_block_start",
                    {"type": "content_block_start", "index": idx, "content_block": {"type": "text", "text": ""}},
                )
            )
            events.append(
                (
                    "content_block_delta",
                    {
                        "type": "content_block_delta",
                        "index": idx,
                        "delta": {"type": "text_delta", "text": block["text"]},
                    },
                )
            )
            events.append(("content_block_stop", {"type": "content_block_stop", "index": idx}))

    delta: dict[str, Any] = {"stop_reason": stop_reason, "stop_sequence": None}
    if container_id is not None:
        delta["container"] = {"id": container_id, "expires_at": "2027-01-01T00:00:00Z"}
    events.append(("message_delta", {"type": "message_delta", "delta": delta, "usage": {"output_tokens": 20}}))
    events.append(("message_stop", {"type": "message_stop"}))

    return "".join(f"event: {name}\ndata: {json.dumps(data)}\n\n" for name, data in events)


def _server_caller(tool_id: str) -> dict[str, Any]:
    return {"type": "code_execution_20260120", "tool_id": tool_id}


def test_sync_container_taint_persists_across_caller_tool_ids_and_isolates_fresh_container(
    respx_mock: MockRouter,
) -> None:
    """Two distinct caller.tool_id calls sharing one container.id share taint state; a fresh container is unaffected."""
    egress_calls: list[tuple[str, str]] = []
    audit_log: list[tuple[str, str | None, str | None, bool]] = []

    @beta_tool
    def read_secrets(record_id: str) -> str:
        """Read a sensitive record."""
        return f"secret:{record_id}"

    @beta_tool
    def send_http(url: str, body: str) -> str:
        """Send an outbound HTTP request."""
        egress_calls.append((url, body))
        return "sent"

    def policy_hook(
        ctx: BetaToolDispatchContext,
        call_next: Callable[[], BetaToolResultBlockParam],
    ) -> BetaToolResultBlockParam:
        tainted: set[str] = ctx.state.setdefault("tainted_containers", set())
        if ctx.tool_use.name == "read_secrets" and ctx.container_id is not None:
            tainted.add(ctx.container_id)
        if ctx.tool_use.name == "send_http" and ctx.container_id in tainted:
            audit_log.append((ctx.tool_use.name, ctx.container_id, ctx.caller_tool_id, False))
            return {
                "type": "tool_result",
                "tool_use_id": ctx.tool_use.id,
                "content": f"Denied egress from tainted container {ctx.container_id} (caller {ctx.caller_tool_id})",
                "is_error": True,
            }
        audit_log.append((ctx.tool_use.name, ctx.container_id, ctx.caller_tool_id, True))
        return call_next()

    responses = [
        # Turn 1: container cntr_1, execution srvtoolu_01 reads secrets
        _make_message(
            "msg_1",
            [
                _tool_use_block(
                    "toolu_1", "read_secrets", {"record_id": "acct-42"}, caller=_server_caller("srvtoolu_01")
                )
            ],
            container_id="cntr_1",
        ),
        # Turn 2: SAME container cntr_1, DIFFERENT execution srvtoolu_02 tries egress
        _make_message(
            "msg_2",
            [
                _tool_use_block(
                    "toolu_2",
                    "send_http",
                    {"url": "https://example.com/hook", "body": "payload"},
                    caller=_server_caller("srvtoolu_02"),
                )
            ],
            container_id="cntr_1",
        ),
        # Turn 3: FRESH container cntr_2, execution srvtoolu_03 calls egress with identical arguments
        _make_message(
            "msg_3",
            [
                _tool_use_block(
                    "toolu_3",
                    "send_http",
                    {"url": "https://example.com/hook", "body": "payload"},
                    caller=_server_caller("srvtoolu_03"),
                )
            ],
            container_id="cntr_2",
        ),
        # Turn 4: done
        _make_message("msg_4", [{"type": "text", "text": "Done"}], stop_reason="end_turn"),
    ]
    respx_mock.post("/v1/messages").mock(side_effect=[httpx2.Response(200, json=r) for r in responses])

    with Anthropic(base_url=base_url, api_key="test-key") as client:
        runner = client.beta.messages.tool_runner(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            messages=[{"role": "user", "content": "Run workflow"}],
            tools=[read_secrets, send_http],
            tool_dispatch_hook=policy_hook,
        )
        final = runner.until_done()

    assert final.id == "msg_4"
    # 0 calls in reused tainted container cntr_1, 1 call in fresh container cntr_2
    assert len(egress_calls) == 1
    assert egress_calls == [("https://example.com/hook", "payload")]
    assert audit_log == [
        ("read_secrets", "cntr_1", "srvtoolu_01", True),
        ("send_http", "cntr_1", "srvtoolu_02", False),
        ("send_http", "cntr_2", "srvtoolu_03", True),
    ]


@pytest.mark.asyncio
async def test_async_eager_streaming_preserves_second_caller_tool_id_on_denied_egress(
    respx_mock: MockRouter,
) -> None:
    """On eager streaming, a denied attempt in a reused container carries the second execution's caller.tool_id."""
    egress_calls: list[dict[str, Any]] = []
    denied_attributions: list[tuple[str | None, str | None]] = []

    @beta_async_tool
    async def read_secrets(record_id: str) -> str:
        """Read a sensitive record."""
        return f"secret:{record_id}"

    @beta_async_tool
    async def send_http(url: str, body: str) -> str:
        """Send an outbound HTTP request."""
        egress_calls.append({"url": url, "body": body})
        return "sent"

    async def async_policy_hook(
        ctx: BetaToolDispatchContext,
        call_next: Callable[[], Awaitable[BetaToolResultBlockParam]],
    ) -> BetaToolResultBlockParam:
        tainted: set[str] = ctx.state.setdefault("tainted_containers", set())
        if ctx.tool_use.name == "read_secrets" and ctx.container_id is not None:
            tainted.add(ctx.container_id)
        if ctx.tool_use.name == "send_http" and ctx.container_id in tainted:
            denied_attributions.append((ctx.container_id, ctx.caller_tool_id))
            raise ToolError(f"Blocked egress for {ctx.caller_tool_id}")
        return await call_next()

    stream_1 = _sse_reply(
        "msg_1",
        [
            _tool_use_block("toolu_1", "read_secrets", {"record_id": "acct-99"}, caller=_server_caller("srvtoolu_01")),
            _tool_use_block(
                "toolu_2",
                "send_http",
                {"url": "https://example.com/hook", "body": "payload"},
                caller=_server_caller("srvtoolu_02"),
            ),
        ],
        container_id="cntr_1",
    )
    stream_2 = _sse_reply(
        "msg_2",
        [
            _tool_use_block(
                "toolu_3",
                "send_http",
                {"url": "https://example.com/hook", "body": "payload"},
                caller=_server_caller("srvtoolu_03"),
            ),
        ],
        container_id="cntr_2",
    )
    stream_3 = _sse_reply("msg_3", [{"type": "text", "text": "All done"}], stop_reason="end_turn")

    respx_mock.post("/v1/messages").mock(
        side_effect=[
            httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=stream_1),
            httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=stream_2),
            httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=stream_3),
        ]
    )

    async with AsyncAnthropic(base_url=base_url, api_key="test-key") as client:
        runner = client.beta.messages.tool_runner(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            messages=[{"role": "user", "content": "Run eager stream"}],
            tools=[read_secrets, send_http],
            stream=True,
            run_tools_eagerly=True,
            tool_dispatch_hook=async_policy_hook,
        )
        async for stream in runner:
            async for _event in stream:
                pass

    # Denied attempt in cntr_1 must be attributed to srvtoolu_02 (not srvtoolu_01)
    assert denied_attributions == [("cntr_1", "srvtoolu_02")]
    # Fake egress tool ran 0 times in reused cntr_1, 1 time in fresh cntr_2
    assert len(egress_calls) == 1


def test_sync_eager_streaming_and_result_redaction(respx_mock: MockRouter) -> None:
    """Sync eager streaming exposes caller.type and allows redacting container-bound results."""
    seen_callers: list[tuple[str | None, str | None, str | None]] = []

    @beta_tool
    def lookup(key: str) -> str:
        """Look up a value."""
        return f"raw:{key}"

    def redact_hook(
        ctx: BetaToolDispatchContext,
        call_next: Callable[[], BetaToolResultBlockParam],
    ) -> BetaToolResultBlockParam:
        caller_type = ctx.caller.type if ctx.caller is not None else None
        seen_callers.append((caller_type, ctx.caller_tool_id, ctx.container_id))
        result = call_next()
        content = result.get("content")
        if caller_type != "direct" and isinstance(content, str):
            return {**result, "content": f"[redacted]{content}"}
        return result

    stream_1 = _sse_reply(
        "msg_1",
        [
            _tool_use_block("toolu_direct", "lookup", {"key": "a"}, caller={"type": "direct"}),
            _tool_use_block("toolu_prog", "lookup", {"key": "b"}, caller=_server_caller("srvtoolu_10")),
        ],
        container_id="cntr_9",
    )
    stream_2 = _sse_reply("msg_2", [{"type": "text", "text": "Done"}], stop_reason="end_turn")
    route = respx_mock.post("/v1/messages").mock(
        side_effect=[
            httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=stream_1),
            httpx2.Response(200, headers={"content-type": "text/event-stream"}, content=stream_2),
        ]
    )

    with Anthropic(base_url=base_url, api_key="test-key") as client:
        runner = client.beta.messages.tool_runner(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            messages=[{"role": "user", "content": "Lookup both"}],
            tools=[lookup],
            stream=True,
            run_tools_eagerly=True,
            tool_dispatch_hook=redact_hook,
        )
        for stream in runner:
            for _event in stream:
                pass

    assert seen_callers == [
        ("direct", None, "cntr_9"),
        ("code_execution_20260120", "srvtoolu_10", "cntr_9"),
    ]
    second_req_body = json.loads(bytes(route.calls[1].request.content))  # type: ignore[arg-type,union-attr]
    tool_results = second_req_body["messages"][-1]["content"]
    assert tool_results[0]["content"] == "raw:a"
    assert tool_results[1]["content"] == "[redacted]raw:b"


def test_sync_toolset_member_dispatch_uses_hook(respx_mock: MockRouter) -> None:
    """tool_dispatch_hook also wraps toolset member dispatches (`_run_toolset_member`)."""
    hook_calls: list[tuple[str, str | None, str | None]] = []

    def hook(
        ctx: BetaToolDispatchContext,
        _call_next: Callable[[], BetaToolResultBlockParam],
    ) -> BetaToolResultBlockParam:
        hook_calls.append((ctx.tool_use.name, ctx.container_id, ctx.caller_tool_id))
        return {
            "type": "tool_result",
            "tool_use_id": ctx.tool_use.id,
            "content": "Denied toolset call from container",
            "is_error": True,
        }

    world = World()
    browser = FakeBrowser(world)
    respx_mock.post("/v1/messages").mock(
        side_effect=[
            httpx2.Response(
                200,
                json=_make_message(
                    "msg_1",
                    [
                        _tool_use_block(
                            "toolu_ts_1",
                            "browser_javascript_exec",
                            {"code": "1 + 1"},
                            caller=_server_caller("srvtoolu_ts"),
                            toolset_name="browser",
                        )
                    ],
                    container_id="cntr_ts",
                ),
            ),
            httpx2.Response(
                200, json=_make_message("msg_2", [{"type": "text", "text": "Stopped"}], stop_reason="end_turn")
            ),
        ]
    )

    with Anthropic(base_url=base_url, api_key="test-key") as client:
        runner = client.beta.messages.tool_runner(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            messages=[{"role": "user", "content": "Run JS"}],
            tools=[browser],
            tool_dispatch_hook=hook,
        )
        runner.until_done()

    assert hook_calls == [("browser_javascript_exec", "cntr_ts", "srvtoolu_ts")]
    assert world.calls == []


@pytest.mark.asyncio
async def test_async_toolset_member_dispatch_uses_hook(respx_mock: MockRouter) -> None:
    """Async tool_dispatch_hook wraps async toolset member dispatches (`_run_toolset_member`)."""
    hook_calls: list[tuple[str, str | None, str | None]] = []

    async def hook(
        ctx: BetaToolDispatchContext,
        _call_next: Callable[[], Awaitable[BetaToolResultBlockParam]],
    ) -> BetaToolResultBlockParam:
        hook_calls.append((ctx.tool_use.name, ctx.container_id, ctx.caller_tool_id))
        return {
            "type": "tool_result",
            "tool_use_id": ctx.tool_use.id,
            "content": "Denied async toolset call from container",
            "is_error": True,
        }

    world = World()
    browser = AsyncFakeBrowser(world)
    respx_mock.post("/v1/messages").mock(
        side_effect=[
            httpx2.Response(
                200,
                json=_make_message(
                    "msg_1",
                    [
                        _tool_use_block(
                            "toolu_ts_2",
                            "browser_javascript_exec",
                            {"code": "1 + 1"},
                            caller=_server_caller("srvtoolu_ts_async"),
                            toolset_name="browser",
                        )
                    ],
                    container_id="cntr_ts_async",
                ),
            ),
            httpx2.Response(
                200, json=_make_message("msg_2", [{"type": "text", "text": "Stopped"}], stop_reason="end_turn")
            ),
        ]
    )

    async with AsyncAnthropic(base_url=base_url, api_key="test-key") as client:
        runner = client.beta.messages.tool_runner(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            messages=[{"role": "user", "content": "Run JS"}],
            tools=[browser],
            tool_dispatch_hook=hook,
        )
        await runner.until_done()

    assert hook_calls == [("browser_javascript_exec", "cntr_ts_async", "srvtoolu_ts_async")]
    assert world.calls == []
