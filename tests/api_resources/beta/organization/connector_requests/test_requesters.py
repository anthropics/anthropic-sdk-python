from __future__ import annotations

import os
from typing import Any, cast

import pytest

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic.pagination import SyncPageCursor, AsyncPageCursor
from anthropic.types.beta.organization.connector_requests import BetaConnectorRequestRequester

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestRequesters:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_list(self, client: Anthropic) -> None:
        requester = client.beta.organization.connector_requests.requesters.list(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(SyncPageCursor[BetaConnectorRequestRequester], requester, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Anthropic) -> None:
        requester = client.beta.organization.connector_requests.requesters.list(
            directory_connector_id="directory_connector_id",
            actor_ids=["string"],
            limit=1,
            organization_id="organization_id",
            page="page",
            resolution_ids=["string"],
            status=["approved"],
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(SyncPageCursor[BetaConnectorRequestRequester], requester, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Anthropic) -> None:
        response = client.beta.organization.connector_requests.requesters.with_raw_response.list(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        requester = response.parse()
        assert_matches_type(SyncPageCursor[BetaConnectorRequestRequester], requester, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Anthropic) -> None:
        with client.beta.organization.connector_requests.requesters.with_streaming_response.list(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            requester = response.parse()
            assert_matches_type(SyncPageCursor[BetaConnectorRequestRequester], requester, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_list(self, client: Anthropic) -> None:
        with pytest.raises(
            ValueError, match=r"Expected a non-empty value for `directory_connector_id` but received ''"
        ):
            client.beta.organization.connector_requests.requesters.with_raw_response.list(
                directory_connector_id="",
            )


class TestAsyncRequesters:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_list(self, async_client: AsyncAnthropic) -> None:
        requester = await async_client.beta.organization.connector_requests.requesters.list(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(AsyncPageCursor[BetaConnectorRequestRequester], requester, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncAnthropic) -> None:
        requester = await async_client.beta.organization.connector_requests.requesters.list(
            directory_connector_id="directory_connector_id",
            actor_ids=["string"],
            limit=1,
            organization_id="organization_id",
            page="page",
            resolution_ids=["string"],
            status=["approved"],
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(AsyncPageCursor[BetaConnectorRequestRequester], requester, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.connector_requests.requesters.with_raw_response.list(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        requester = await response.parse()
        assert_matches_type(AsyncPageCursor[BetaConnectorRequestRequester], requester, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.connector_requests.requesters.with_streaming_response.list(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            requester = await response.parse()
            assert_matches_type(AsyncPageCursor[BetaConnectorRequestRequester], requester, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_list(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(
            ValueError, match=r"Expected a non-empty value for `directory_connector_id` but received ''"
        ):
            await async_client.beta.organization.connector_requests.requesters.with_raw_response.list(
                directory_connector_id="",
            )
