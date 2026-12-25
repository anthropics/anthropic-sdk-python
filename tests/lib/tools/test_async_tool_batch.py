from __future__ import annotations

import json
from typing import Any, TypedDict, cast

import anyio
import httpx2
import pytest

from anthropic import AsyncAnthropic, beta_async_tool
from anthropic._compat import PYDANTIC_V1
from anthropic.lib.tools import ToolError
from anthropic.types.beta import BetaToolResultBlockParam


class _BatchOptions(TypedDict, total=False):
    max_concurrent_calls: int


@pytest.mark.skipif(PYDANTIC_V1, reason="tool runner not supported with pydantic v1")
@pytest.mark.parametrize("limit, expected_peak", [(None, 1), (2, 2), (3, 3)])
async def test_async_function_tool_batch_order_and_failures(limit: int | None, expected_peak: int) -> None:
    active = 0
    peak = 0
    started: list[int] = []
    finished: list[int] = []
    requests: list[dict[str, Any]] = []

    @beta_async_tool
    async def measure(index: int) -> str:
        """Return the measurement at an index."""
        nonlocal active, peak
        started.append(index)
        active += 1
        peak = max(peak, active)
        try:
            if index == 0:
                await anyio.sleep(0.03)
            else:
                await anyio.sleep(0)
            if index == 1:
                raise ToolError("measurement failed")
            return str(index)
        finally:
            active -= 1
            finished.append(index)

    def respond(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == "/v1/messages"
        requests.append(json.loads(request.content))
        first = len(requests) == 1
        return httpx2.Response(
            200,
            json={
                "id": f"msg_{len(requests)}",
                "type": "message",
                "role": "assistant",
                "model": "claude-haiku-4-5",
                "content": [
                    {"type": "tool_use", "id": f"toolu_{i}", "name": "measure", "input": {"index": i}} for i in range(4)
                ]
                if first
                else [{"type": "text", "text": "Done."}],
                "stop_reason": "tool_use" if first else "end_turn",
                "stop_sequence": None,
                "usage": {"input_tokens": 1, "output_tokens": 1},
            },
        )

    async with AsyncAnthropic(
        api_key="test-key",
        base_url="https://example.invalid",
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(respond)),
        max_retries=0,
    ) as client:
        options: _BatchOptions = {}
        if limit is not None:
            options["max_concurrent_calls"] = limit
        runner = client.beta.messages.tool_runner(
            max_tokens=32,
            model="claude-haiku-4-5",
            messages=[{"role": "user", "content": "Measure four values."}],
            tools=[measure],
            **options,
        )
        assert (await runner.until_done()).stop_reason == "end_turn"
    assert len(requests) == 2
    results = cast(list[BetaToolResultBlockParam], requests[1]["messages"][-1]["content"])

    assert peak == expected_peak
    assert sorted(started) == [0, 1, 2, 3]
    if limit is not None:
        assert finished.index(1) < finished.index(0)
    assert [result["tool_use_id"] for result in results] == [f"toolu_{i}" for i in range(4)]
    assert results[1].get("is_error") is True
    assert results[2].get("content") == "2"
