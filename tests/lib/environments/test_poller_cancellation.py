from __future__ import annotations

import asyncio
from typing import cast
from contextlib import aclosing
from collections.abc import AsyncGenerator

import httpx2
import pytest
from opentelemetry.trace import StatusCode

from anthropic import AsyncAnthropic
from anthropic.types.beta.environments import BetaSelfHostedWork

from ._schedules import BASE_URL
from ._fake_work_api import SESSION, ENVIRONMENT, ENVIRONMENT_KEY, FakeApi, Variant, kind_of
from ..tools.test_open_telemetry import Spans, attributes


async def test_work_poller_ends_the_span_when_stop_is_cancelled() -> None:
    spans = Spans()
    api = FakeApi(variant=Variant(), latency=0, items=[SESSION])
    interruption = asyncio.CancelledError()

    async def handle(request: httpx2.Request) -> httpx2.Response:
        if kind_of(request) == "stop":
            raise interruption
        return await api.handle("a", request)

    transport = httpx2.MockTransport(handle)
    async with AsyncAnthropic(
        base_url=BASE_URL,
        api_key="key",
        http_client=httpx2.AsyncClient(transport=transport),
        open_telemetry=spans.option(),
    ) as client:
        items = cast(
            AsyncGenerator[BetaSelfHostedWork, None],
            client.beta.environments.work.poller(environment_id=ENVIRONMENT, environment_key=ENVIRONMENT_KEY),
        )
        with pytest.raises(asyncio.CancelledError) as raised:
            async with aclosing(items):
                assert (await anext(items)).id == SESSION

    assert raised.value is interruption
    work_span = spans.one("anthropic.environment.work")
    assert work_span.status.status_code == StatusCode.UNSET
    assert "error.type" not in attributes(work_span)
