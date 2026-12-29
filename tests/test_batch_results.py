from __future__ import annotations

from typing import Any

import httpx2
import pytest

from anthropic import Anthropic, AsyncAnthropic

BATCH_PATH = "/v1/messages/batches/msgbatch_fixture"
RESULTS_PATH = BATCH_PATH + "/results"


@pytest.fixture
def batch_transport() -> tuple[httpx2.MockTransport, list[tuple[str, float | None]]]:
    requests: list[tuple[str, float | None]] = []

    def handle(request: httpx2.Request) -> httpx2.Response:
        requests.append((request.url.path, request.extensions["timeout"]["read"]))
        if request.url.path == BATCH_PATH:
            return httpx2.Response(200, json={"results_url": RESULTS_PATH})
        assert request.url.path == RESULTS_PATH
        return httpx2.Response(200, content=b'{"custom_id":"fixture","result":{"type":"canceled"}}\n')

    return httpx2.MockTransport(handle), requests


@pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
@pytest.mark.parametrize("options,expected", [({}, 1.5), ({"timeout": 0.06}, 0.06), ({"timeout": None}, None)])
def test_batch_results_timeout(
    beta: bool,
    options: dict[str, Any],
    expected: float | None,
    batch_transport: tuple[httpx2.MockTransport, list[tuple[str, float | None]]],
) -> None:
    transport, requests = batch_transport
    with Anthropic(
        api_key="fixture", base_url="http://example.test", timeout=1.5, http_client=httpx2.Client(transport=transport)
    ) as client:
        batches = client.beta.messages.batches if beta else client.messages.batches
        assert [row.custom_id for row in batches.results("msgbatch_fixture", **options)] == ["fixture"]

    assert requests == [(BATCH_PATH, expected), (RESULTS_PATH, expected)]


@pytest.mark.parametrize("beta", [False, True], ids=["stable", "beta"])
@pytest.mark.parametrize("options,expected", [({}, 1.5), ({"timeout": 0.06}, 0.06), ({"timeout": None}, None)])
async def test_async_batch_results_timeout(
    beta: bool,
    options: dict[str, Any],
    expected: float | None,
    batch_transport: tuple[httpx2.MockTransport, list[tuple[str, float | None]]],
) -> None:
    transport, requests = batch_transport
    async with AsyncAnthropic(
        api_key="fixture",
        base_url="http://example.test",
        timeout=1.5,
        http_client=httpx2.AsyncClient(transport=transport),
    ) as client:
        batches = client.beta.messages.batches if beta else client.messages.batches
        assert [row.custom_id async for row in await batches.results("msgbatch_fixture", **options)] == ["fixture"]

    assert requests == [(BATCH_PATH, expected), (RESULTS_PATH, expected)]
