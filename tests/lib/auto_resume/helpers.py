from __future__ import annotations

import json
from typing import Any, cast

import httpx2
import pytest

from anthropic import (
    Anthropic,
    AsyncAnthropic,
    BetaAutoResumeMiddleware,
    beta_tool,
    beta_async_tool,
)
from anthropic._compat import PYDANTIC_V1
from anthropic.types.beta import BetaMessage

JSON = dict[str, Any]
USER: JSON = {"role": "user", "content": "hi"}
CONTAINER: JSON = {"id": "c1", "expires_at": "2026-01-01T00:00:00Z", "skills": None}


def text(value: str) -> JSON:
    return {"type": "text", "text": value}


def call(id: str, path: str) -> JSON:
    return {"type": "tool_use", "id": id, "name": "read", "input": {"path": path}}


THINKING: JSON = {"type": "thinking", "thinking": "plan", "signature": "S"}
SEARCH: JSON = {"type": "server_tool_use", "id": "srvtoolu_1", "name": "web_search", "input": {"query": "q"}}
A, B, LONG = call("a", "one"), call("b", "two-two"), text("Take three steps.")


TOKEN_STOP_REASONS = ("max_tokens", "server_timeout", "pause_turn")


class Reply:
    """One scripted response. `cut` is how many characters of the last block arrive before it is cut off, and `replayed`
    is how many characters of the first block are marked as replayed."""

    def __init__(
        self,
        stop: str,
        *blocks: JSON,
        token: str | None = None,
        cut: int | None = None,
        replayed: int = 0,
        container: JSON | None = None,
    ) -> None:
        self.blocks, self.cut, self.replayed, self.container = blocks, cut, replayed, container
        self.stop: JSON = {
            "stop_reason": stop,
            "stop_sequence": None,
            "stop_details": {"type": stop},
        }
        if stop in TOKEN_STOP_REASONS:
            resumption = {"type": "available", "token": token} if token else {"type": "unavailable"}
            self.stop["stop_details"]["resumption"] = resumption

    def message(self, n: int, model: str) -> JSON:
        content, incomplete = list(self.blocks), cast("list[JSON]", [])
        if self.cut is not None:
            block = content.pop()
            item = {k: v for k, v in block.items() if k not in ("input", "signature")}
            item.update({"type": f"incomplete_{block['type']}", delta_field(block): streamed(block)[: self.cut]})
            if "input" in block:
                item["tool_use_id"] = item.pop("id")
            incomplete = [item]
        return {
            **envelope(n, model),
            **self.stop,
            "content": content,
            "incomplete_content": incomplete,
            "container": self.container,
            "usage": {"input_tokens": 10, "output_tokens": 5},
        }

    def events(self, n: int, model: str) -> list[JSON]:
        events: list[JSON] = [{"type": "message_start", "message": envelope(n, model)}]
        for index, block in enumerate(self.blocks):
            is_cut = self.cut is not None and index == len(self.blocks) - 1
            value = streamed(block)[: self.cut if is_cut else None]
            split = self.replayed if index == 0 else 0
            events += block_events(index, block, [(value[:split], True), (value[split:], False)], incomplete=is_cut)
        delta = {**self.stop, "container": self.container}
        usage = {"output_tokens": 5}
        return [*events, {"type": "message_delta", "delta": delta, "usage": usage}, {"type": "message_stop"}]


def envelope(n: int, model: str) -> JSON:
    return {
        "id": f"m{n}",
        "type": "message",
        "role": "assistant",
        "model": model,
        "content": [],
        "incomplete_content": [],
        "stop_reason": None,
        "stop_sequence": None,
        "stop_details": None,
        "usage": {"input_tokens": 10, "output_tokens": 1},
    }


def delta_field(block: JSON) -> str:
    return "partial_json" if "input" in block else block["type"]


def streamed(block: JSON) -> str:
    return json.dumps(block["input"]) if "input" in block else block.get(block["type"], "")


def block_events(index: int, block: JSON, parts: list[tuple[str, bool]], *, incomplete: bool = False) -> list[JSON]:
    field = delta_field(block)
    start: JSON = {**block, **cast(JSON, {"input": {}} if "input" in block else {field: ""} if field in block else {})}
    if "signature" in block:
        start["signature"] = ""
    events: list[JSON] = [{"type": "content_block_start", "index": index, "content_block": start}]
    delta_type = "input_json_delta" if "input" in block else f"{field}_delta"
    for part, replayed in parts:
        for i in range(0, len(part), 4):
            delta = {"type": delta_type, field: part[i : i + 4]}
            events.append({"type": "content_block_delta", "index": index, "replayed": replayed, "delta": delta})
    if "signature" in block and not incomplete:
        delta = {"type": "signature_delta", "signature": block["signature"]}
        events.append({"type": "content_block_delta", "index": index, "replayed": False, "delta": delta})
    return [*events, {"type": "content_block_stop", "index": index, "incomplete": incomplete}]


def error(status: int, details: JSON | None = None) -> httpx2.Response:
    body = {"type": "error", "error": {"type": "api_error", "message": "x", "details": details}}
    return httpx2.Response(status, json=body, headers={"retry-after-ms": "1"})


def to_sse(events: list[JSON]) -> str:
    return "".join(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events)


Step = Reply | list[JSON] | httpx2.Response | Exception


class Server:
    def __init__(self, *steps: Step, max_retries: int = 2) -> None:
        self.steps = list(steps)
        self.max_retries = max_retries
        self.bodies: list[JSON] = []
        self.headers: list[httpx2.Headers] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        self.bodies.append(body)
        self.headers.append(request.headers)
        step, n = self.steps.pop(0), len(self.bodies)
        if isinstance(step, Exception):
            raise step
        if isinstance(step, httpx2.Response):
            return step
        headers = {"request-id": f"r{n}"}
        if isinstance(step, Reply) and not body.get("stream"):
            content = json.dumps(step.message(n, body["model"])).encode()
            return httpx2.Response(200, stream=httpx2.ByteStream(content), headers=headers)
        events = step.events(n, body["model"]) if isinstance(step, Reply) else step
        return httpx2.Response(200, text=to_sse(events), headers={"content-type": "text/event-stream", **headers})

    @property
    def resumes(self) -> list[tuple[str | None, list[JSON]]]:
        """The token of each resume, and its messages after the first."""
        return [(body["resumption"].get("token"), body["messages"][1:]) for body in self.bodies[1:]]

    def sync_client(self, middleware: list[Any]) -> Anthropic:
        http_client = httpx2.Client(transport=httpx2.MockTransport(self))
        return Anthropic(api_key="k", middleware=middleware, http_client=http_client, max_retries=self.max_retries)

    def async_client(self, middleware: list[Any]) -> AsyncAnthropic:
        http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(self))
        return AsyncAnthropic(api_key="k", middleware=middleware, http_client=http_client, max_retries=self.max_retries)


class Caller:
    """Makes one call, sync or async and streamed or not, and keeps the events of a stream."""

    def __init__(self, mode: str) -> None:
        self.is_async = mode.startswith("async")
        self.streams = mode.endswith("stream")
        self.events: list[Any] = []

    async def __call__(self, server: Server, *middleware: Any, **params: Any) -> BetaMessage:
        params = {"model": "m", "max_tokens": 8000, "messages": [USER], **params}
        chain = list(middleware) or [BetaAutoResumeMiddleware(max_resumes=3)]
        if self.is_async:
            messages: Any = server.async_client(chain).beta.messages
            if not self.streams:
                async with messages.with_streaming_response.create(**params) as async_response:
                    return cast(BetaMessage, await async_response.parse())
            async with messages.stream(**params) as async_stream:
                async for event in async_stream:
                    self.events.append(event)
                return await async_stream.get_final_message()
        sync_messages: Any = server.sync_client(chain).beta.messages
        if not self.streams:
            with sync_messages.with_streaming_response.create(**params) as response:
                return cast(BetaMessage, response.parse())
        with sync_messages.stream(**params) as stream:
            for event in stream:
                self.events.append(event)
            return stream.get_final_message()

    async def run_tools(self, server: Server, *middleware: Any, **params: Any) -> list[str]:
        if PYDANTIC_V1:
            pytest.skip("tool functions need Pydantic v2")
        ran: list[str] = []
        params = {"model": "m", "max_tokens": 8000, "messages": [USER], "stream": self.streams, **params}
        if self.is_async:

            @beta_async_tool(name="read")
            async def async_read(path: str) -> str:
                ran.append(path)
                return "ok"

            await (
                cast(Any, server.async_client(list(middleware)))
                .beta.messages.tool_runner(tools=[async_read], **params)
                .until_done()
            )
        else:

            @beta_tool
            def read(path: str) -> str:
                ran.append(path)
                return "ok"

            cast(Any, server.sync_client(list(middleware))).beta.messages.tool_runner(
                tools=[read], **params
            ).until_done()
        return ran

    def shown_text(self) -> str:
        return "".join(event.text for event in self.events if event.type == "text" and not event.replayed)


class Thread:
    """A thread that is sync or async, and streamed or not, like its `caller`."""

    def __init__(self, caller: Caller, server: Server, *middleware: Any, **params: Any) -> None:
        client: Any = (server.async_client if caller.is_async else server.sync_client)(list(middleware))
        self.caller = caller
        self.helper = client.beta.messages.thread(model="m", max_tokens=8000, **params)

    async def send(self, *messages: JSON, **params: Any) -> BetaMessage:
        if not self.caller.streams:
            reply = self.helper.send(*messages, **params)
            return cast(BetaMessage, await reply if self.caller.is_async else reply)
        if self.caller.is_async:
            async with self.helper.stream(*messages, **params) as async_stream:
                return cast(BetaMessage, await async_stream.get_final_message())
        with self.helper.stream(*messages, **params) as stream:
            return cast(BetaMessage, stream.get_final_message())

    async def leave_at(self, last_text: str, *messages: JSON) -> None:
        """Stream a turn, and stop reading when `last_text` arrives."""
        if self.caller.is_async:
            async with self.helper.stream(*messages) as async_stream:
                async for event in async_stream:
                    if event.type == "text" and event.text == last_text:
                        return
        else:
            with self.helper.stream(*messages) as stream:
                for event in stream:
                    if event.type == "text" and event.text == last_text:
                        return
        raise AssertionError(f"{last_text!r} did not arrive")

    @property
    def roles(self) -> list[str]:
        return [message["role"] for message in self.helper.messages]


def dump(blocks: Any) -> list[JSON]:
    return [{k: v for k, v in block.to_dict().items() if v is not None} for block in blocks]


def token_of(message: BetaMessage) -> object:
    return cast(Any, message.stop_details).resumption.to_dict().get("token")


def timeout(token: str | None, *blocks: JSON, **kwargs: Any) -> Reply:
    return Reply("server_timeout", *(blocks or [text("a")]), token=token, **kwargs)


def done(*blocks: JSON, **kwargs: Any) -> Reply:
    return Reply("end_turn", *(blocks or [text("end")]), **kwargs)


def assistant(*blocks: JSON) -> list[JSON]:
    return [{"role": "assistant", "content": list(blocks)}]
