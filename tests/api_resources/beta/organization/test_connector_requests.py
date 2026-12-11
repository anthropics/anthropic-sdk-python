from __future__ import annotations

import os
from typing import Any, cast

import pytest

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic.pagination import SyncPageCursor, AsyncPageCursor
from anthropic.types.beta.organization import (
    BetaConnectorRequest,
)

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestConnectorRequests:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_retrieve(self, client: Anthropic) -> None:
        connector_request = client.beta.organization.connector_requests.retrieve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    def test_method_retrieve_with_all_params(self, client: Anthropic) -> None:
        connector_request = client.beta.organization.connector_requests.retrieve(
            directory_connector_id="directory_connector_id",
            organization_id="organization_id",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    def test_raw_response_retrieve(self, client: Anthropic) -> None:
        response = client.beta.organization.connector_requests.with_raw_response.retrieve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request = response.parse()
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    def test_streaming_response_retrieve(self, client: Anthropic) -> None:
        with client.beta.organization.connector_requests.with_streaming_response.retrieve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request = response.parse()
            assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_retrieve(self, client: Anthropic) -> None:
        with pytest.raises(
            ValueError, match=r"Expected a non-empty value for `directory_connector_id` but received ''"
        ):
            client.beta.organization.connector_requests.with_raw_response.retrieve(
                directory_connector_id="",
            )

    @parametrize
    def test_method_list(self, client: Anthropic) -> None:
        connector_request = client.beta.organization.connector_requests.list(
            extra_query={"beta": "true"},
        )
        assert_matches_type(SyncPageCursor[BetaConnectorRequest], connector_request, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Anthropic) -> None:
        connector_request = client.beta.organization.connector_requests.list(
            actor_ids=["string"],
            directory_connector_ids=["string"],
            limit=1,
            organization_id="organization_id",
            page="page",
            status=["approved"],
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(SyncPageCursor[BetaConnectorRequest], connector_request, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Anthropic) -> None:
        response = client.beta.organization.connector_requests.with_raw_response.list(
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request = response.parse()
        assert_matches_type(SyncPageCursor[BetaConnectorRequest], connector_request, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Anthropic) -> None:
        with client.beta.organization.connector_requests.with_streaming_response.list(
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request = response.parse()
            assert_matches_type(SyncPageCursor[BetaConnectorRequest], connector_request, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_method_approve(self, client: Anthropic) -> None:
        connector_request = client.beta.organization.connector_requests.approve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    def test_method_approve_with_all_params(self, client: Anthropic) -> None:
        connector_request = client.beta.organization.connector_requests.approve(
            directory_connector_id="directory_connector_id",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    def test_raw_response_approve(self, client: Anthropic) -> None:
        response = client.beta.organization.connector_requests.with_raw_response.approve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request = response.parse()
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    def test_streaming_response_approve(self, client: Anthropic) -> None:
        with client.beta.organization.connector_requests.with_streaming_response.approve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request = response.parse()
            assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_approve(self, client: Anthropic) -> None:
        with pytest.raises(
            ValueError, match=r"Expected a non-empty value for `directory_connector_id` but received ''"
        ):
            client.beta.organization.connector_requests.with_raw_response.approve(
                directory_connector_id="",
            )

    @parametrize
    def test_method_deny(self, client: Anthropic) -> None:
        connector_request = client.beta.organization.connector_requests.deny(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    def test_method_deny_with_all_params(self, client: Anthropic) -> None:
        connector_request = client.beta.organization.connector_requests.deny(
            directory_connector_id="directory_connector_id",
            block=True,
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    def test_raw_response_deny(self, client: Anthropic) -> None:
        response = client.beta.organization.connector_requests.with_raw_response.deny(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request = response.parse()
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    def test_streaming_response_deny(self, client: Anthropic) -> None:
        with client.beta.organization.connector_requests.with_streaming_response.deny(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request = response.parse()
            assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_deny(self, client: Anthropic) -> None:
        with pytest.raises(
            ValueError, match=r"Expected a non-empty value for `directory_connector_id` but received ''"
        ):
            client.beta.organization.connector_requests.with_raw_response.deny(
                directory_connector_id="",
            )


class TestAsyncConnectorRequests:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_retrieve(self, async_client: AsyncAnthropic) -> None:
        connector_request = await async_client.beta.organization.connector_requests.retrieve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    async def test_method_retrieve_with_all_params(self, async_client: AsyncAnthropic) -> None:
        connector_request = await async_client.beta.organization.connector_requests.retrieve(
            directory_connector_id="directory_connector_id",
            organization_id="organization_id",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    async def test_raw_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.connector_requests.with_raw_response.retrieve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request = await response.parse()
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    async def test_streaming_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.connector_requests.with_streaming_response.retrieve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request = await response.parse()
            assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_retrieve(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(
            ValueError, match=r"Expected a non-empty value for `directory_connector_id` but received ''"
        ):
            await async_client.beta.organization.connector_requests.with_raw_response.retrieve(
                directory_connector_id="",
            )

    @parametrize
    async def test_method_list(self, async_client: AsyncAnthropic) -> None:
        connector_request = await async_client.beta.organization.connector_requests.list(
            extra_query={"beta": "true"},
        )
        assert_matches_type(AsyncPageCursor[BetaConnectorRequest], connector_request, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncAnthropic) -> None:
        connector_request = await async_client.beta.organization.connector_requests.list(
            actor_ids=["string"],
            directory_connector_ids=["string"],
            limit=1,
            organization_id="organization_id",
            page="page",
            status=["approved"],
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(AsyncPageCursor[BetaConnectorRequest], connector_request, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.connector_requests.with_raw_response.list(
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request = await response.parse()
        assert_matches_type(AsyncPageCursor[BetaConnectorRequest], connector_request, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.connector_requests.with_streaming_response.list(
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request = await response.parse()
            assert_matches_type(AsyncPageCursor[BetaConnectorRequest], connector_request, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_method_approve(self, async_client: AsyncAnthropic) -> None:
        connector_request = await async_client.beta.organization.connector_requests.approve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    async def test_method_approve_with_all_params(self, async_client: AsyncAnthropic) -> None:
        connector_request = await async_client.beta.organization.connector_requests.approve(
            directory_connector_id="directory_connector_id",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    async def test_raw_response_approve(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.connector_requests.with_raw_response.approve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request = await response.parse()
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    async def test_streaming_response_approve(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.connector_requests.with_streaming_response.approve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request = await response.parse()
            assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_approve(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(
            ValueError, match=r"Expected a non-empty value for `directory_connector_id` but received ''"
        ):
            await async_client.beta.organization.connector_requests.with_raw_response.approve(
                directory_connector_id="",
            )

    @parametrize
    async def test_method_deny(self, async_client: AsyncAnthropic) -> None:
        connector_request = await async_client.beta.organization.connector_requests.deny(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    async def test_method_deny_with_all_params(self, async_client: AsyncAnthropic) -> None:
        connector_request = await async_client.beta.organization.connector_requests.deny(
            directory_connector_id="directory_connector_id",
            block=True,
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    async def test_raw_response_deny(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.connector_requests.with_raw_response.deny(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request = await response.parse()
        assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

    @parametrize
    async def test_streaming_response_deny(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.connector_requests.with_streaming_response.deny(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request = await response.parse()
            assert_matches_type(BetaConnectorRequest, connector_request, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_deny(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(
            ValueError, match=r"Expected a non-empty value for `directory_connector_id` but received ''"
        ):
            await async_client.beta.organization.connector_requests.with_raw_response.deny(
                directory_connector_id="",
            )
