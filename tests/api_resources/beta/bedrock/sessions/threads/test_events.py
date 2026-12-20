from __future__ import annotations

import os
from typing import Any, cast

import pytest

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic.pagination import SyncPageCursor, AsyncPageCursor
from anthropic.types.beta.bedrock.sessions import BetaManagedAgentsBedrockSessionEvent
from anthropic.resources.beta.bedrock.bedrock import Bedrock, AsyncBedrock

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestEvents:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_list(self, client: Anthropic) -> None:
        event = Bedrock(client).sessions.threads.events.list(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockSessionEvent], event, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Anthropic) -> None:
        event = Bedrock(client).sessions.threads.events.list(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            limit=0,
            page="page",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockSessionEvent], event, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Anthropic) -> None:
        response = Bedrock(client).sessions.threads.events.with_raw_response.list(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        event = response.parse()
        assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockSessionEvent], event, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Anthropic) -> None:
        with Bedrock(client).sessions.threads.events.with_streaming_response.list(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            event = response.parse()
            assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockSessionEvent], event, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_list(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `session_id` but received ''"):
            Bedrock(client).sessions.threads.events.with_raw_response.list(
                thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
                session_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `thread_id` but received ''"):
            Bedrock(client).sessions.threads.events.with_raw_response.list(
                thread_id="",
                session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            )

    @parametrize
    def test_method_stream(self, client: Anthropic) -> None:
        event_stream = Bedrock(client).sessions.threads.events.stream(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        event_stream.response.close()

    @parametrize
    def test_method_stream_with_all_params(self, client: Anthropic) -> None:
        event_stream = Bedrock(client).sessions.threads.events.stream(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            event_deltas=["agent.message"],
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        event_stream.response.close()

    @parametrize
    def test_raw_response_stream(self, client: Anthropic) -> None:
        response = Bedrock(client).sessions.threads.events.with_raw_response.stream(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        stream = response.parse()
        stream.close()

    @parametrize
    def test_streaming_response_stream(self, client: Anthropic) -> None:
        with Bedrock(client).sessions.threads.events.with_streaming_response.stream(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            stream = response.parse()
            stream.close()

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_stream(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `session_id` but received ''"):
            Bedrock(client).sessions.threads.events.with_raw_response.stream(
                thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
                session_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `thread_id` but received ''"):
            Bedrock(client).sessions.threads.events.with_raw_response.stream(
                thread_id="",
                session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            )


class TestAsyncEvents:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_list(self, async_client: AsyncAnthropic) -> None:
        event = await AsyncBedrock(async_client).sessions.threads.events.list(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockSessionEvent], event, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncAnthropic) -> None:
        event = await AsyncBedrock(async_client).sessions.threads.events.list(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            limit=0,
            page="page",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockSessionEvent], event, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).sessions.threads.events.with_raw_response.list(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        event = await response.parse()
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockSessionEvent], event, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).sessions.threads.events.with_streaming_response.list(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            event = await response.parse()
            assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockSessionEvent], event, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_list(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `session_id` but received ''"):
            await AsyncBedrock(async_client).sessions.threads.events.with_raw_response.list(
                thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
                session_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `thread_id` but received ''"):
            await AsyncBedrock(async_client).sessions.threads.events.with_raw_response.list(
                thread_id="",
                session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            )

    @parametrize
    async def test_method_stream(self, async_client: AsyncAnthropic) -> None:
        event_stream = await AsyncBedrock(async_client).sessions.threads.events.stream(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        await event_stream.response.aclose()

    @parametrize
    async def test_method_stream_with_all_params(self, async_client: AsyncAnthropic) -> None:
        event_stream = await AsyncBedrock(async_client).sessions.threads.events.stream(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            event_deltas=["agent.message"],
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        await event_stream.response.aclose()

    @parametrize
    async def test_raw_response_stream(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).sessions.threads.events.with_raw_response.stream(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        stream = await response.parse()
        await stream.close()

    @parametrize
    async def test_streaming_response_stream(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).sessions.threads.events.with_streaming_response.stream(
            thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
            session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            stream = await response.parse()
            await stream.close()

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_stream(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `session_id` but received ''"):
            await AsyncBedrock(async_client).sessions.threads.events.with_raw_response.stream(
                thread_id="sthr_011CZkZVWa6oJjw1rgXZpnBt",
                session_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `thread_id` but received ''"):
            await AsyncBedrock(async_client).sessions.threads.events.with_raw_response.stream(
                thread_id="",
                session_id="sesn_011CZkZAtmR3yMPDzynEDxu7",
            )
