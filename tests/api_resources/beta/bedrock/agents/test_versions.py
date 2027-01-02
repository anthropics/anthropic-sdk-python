from __future__ import annotations

import os
from typing import Any, cast

import pytest

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic.pagination import SyncPageCursor, AsyncPageCursor
from anthropic.types.beta.bedrock import BetaManagedAgentsBedrockAgentListItem
from anthropic.resources.beta.bedrock.bedrock import Bedrock, AsyncBedrock

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestVersions:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_list(self, client: Anthropic) -> None:
        version = Bedrock(client).agents.versions.list(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockAgentListItem], version, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Anthropic) -> None:
        version = Bedrock(client).agents.versions.list(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            limit=0,
            page="page",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockAgentListItem], version, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Anthropic) -> None:
        response = Bedrock(client).agents.versions.with_raw_response.list(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        version = response.parse()
        assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockAgentListItem], version, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Anthropic) -> None:
        with Bedrock(client).agents.versions.with_streaming_response.list(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            version = response.parse()
            assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockAgentListItem], version, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_list(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `agent_id` but received ''"):
            Bedrock(client).agents.versions.with_raw_response.list(
                agent_id="",
            )


class TestAsyncVersions:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_list(self, async_client: AsyncAnthropic) -> None:
        version = await AsyncBedrock(async_client).agents.versions.list(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockAgentListItem], version, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncAnthropic) -> None:
        version = await AsyncBedrock(async_client).agents.versions.list(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            limit=0,
            page="page",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockAgentListItem], version, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).agents.versions.with_raw_response.list(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        version = await response.parse()
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockAgentListItem], version, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).agents.versions.with_streaming_response.list(
            agent_id="agent_011CZkYpogX7uDKUyvBTophP",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            version = await response.parse()
            assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockAgentListItem], version, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_list(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `agent_id` but received ''"):
            await AsyncBedrock(async_client).agents.versions.with_raw_response.list(
                agent_id="",
            )
