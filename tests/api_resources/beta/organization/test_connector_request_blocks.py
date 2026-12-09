from __future__ import annotations

import os
from typing import Any, cast

import pytest

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic.pagination import SyncPageCursor, AsyncPageCursor
from anthropic.types.beta.organization import (
    BetaConnectorRequestBlock,
    BetaDeletedConnectorRequestBlock,
)

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestConnectorRequestBlocks:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_retrieve(self, client: Anthropic) -> None:
        connector_request_block = client.beta.organization.connector_request_blocks.retrieve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    def test_method_retrieve_with_all_params(self, client: Anthropic) -> None:
        connector_request_block = client.beta.organization.connector_request_blocks.retrieve(
            directory_connector_id="directory_connector_id",
            organization_id="organization_id",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    def test_raw_response_retrieve(self, client: Anthropic) -> None:
        response = client.beta.organization.connector_request_blocks.with_raw_response.retrieve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request_block = response.parse()
        assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    def test_streaming_response_retrieve(self, client: Anthropic) -> None:
        with client.beta.organization.connector_request_blocks.with_streaming_response.retrieve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request_block = response.parse()
            assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_retrieve(self, client: Anthropic) -> None:
        with pytest.raises(
            ValueError, match=r"Expected a non-empty value for `directory_connector_id` but received ''"
        ):
            client.beta.organization.connector_request_blocks.with_raw_response.retrieve(
                directory_connector_id="",
            )

    @parametrize
    def test_method_list(self, client: Anthropic) -> None:
        connector_request_block = client.beta.organization.connector_request_blocks.list(
            extra_query={"beta": "true"},
        )
        assert_matches_type(SyncPageCursor[BetaConnectorRequestBlock], connector_request_block, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Anthropic) -> None:
        connector_request_block = client.beta.organization.connector_request_blocks.list(
            limit=1,
            organization_id="organization_id",
            page="page",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(SyncPageCursor[BetaConnectorRequestBlock], connector_request_block, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Anthropic) -> None:
        response = client.beta.organization.connector_request_blocks.with_raw_response.list(
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request_block = response.parse()
        assert_matches_type(SyncPageCursor[BetaConnectorRequestBlock], connector_request_block, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Anthropic) -> None:
        with client.beta.organization.connector_request_blocks.with_streaming_response.list(
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request_block = response.parse()
            assert_matches_type(SyncPageCursor[BetaConnectorRequestBlock], connector_request_block, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_method_delete(self, client: Anthropic) -> None:
        connector_request_block = client.beta.organization.connector_request_blocks.delete(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaDeletedConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    def test_method_delete_with_all_params(self, client: Anthropic) -> None:
        connector_request_block = client.beta.organization.connector_request_blocks.delete(
            directory_connector_id="directory_connector_id",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaDeletedConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    def test_raw_response_delete(self, client: Anthropic) -> None:
        response = client.beta.organization.connector_request_blocks.with_raw_response.delete(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request_block = response.parse()
        assert_matches_type(BetaDeletedConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    def test_streaming_response_delete(self, client: Anthropic) -> None:
        with client.beta.organization.connector_request_blocks.with_streaming_response.delete(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request_block = response.parse()
            assert_matches_type(BetaDeletedConnectorRequestBlock, connector_request_block, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_delete(self, client: Anthropic) -> None:
        with pytest.raises(
            ValueError, match=r"Expected a non-empty value for `directory_connector_id` but received ''"
        ):
            client.beta.organization.connector_request_blocks.with_raw_response.delete(
                directory_connector_id="",
            )

    @parametrize
    def test_method_set(self, client: Anthropic) -> None:
        connector_request_block = client.beta.organization.connector_request_blocks.set(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    def test_method_set_with_all_params(self, client: Anthropic) -> None:
        connector_request_block = client.beta.organization.connector_request_blocks.set(
            directory_connector_id="directory_connector_id",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    def test_raw_response_set(self, client: Anthropic) -> None:
        response = client.beta.organization.connector_request_blocks.with_raw_response.set(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request_block = response.parse()
        assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    def test_streaming_response_set(self, client: Anthropic) -> None:
        with client.beta.organization.connector_request_blocks.with_streaming_response.set(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request_block = response.parse()
            assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_set(self, client: Anthropic) -> None:
        with pytest.raises(
            ValueError, match=r"Expected a non-empty value for `directory_connector_id` but received ''"
        ):
            client.beta.organization.connector_request_blocks.with_raw_response.set(
                directory_connector_id="",
            )


class TestAsyncConnectorRequestBlocks:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_retrieve(self, async_client: AsyncAnthropic) -> None:
        connector_request_block = await async_client.beta.organization.connector_request_blocks.retrieve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    async def test_method_retrieve_with_all_params(self, async_client: AsyncAnthropic) -> None:
        connector_request_block = await async_client.beta.organization.connector_request_blocks.retrieve(
            directory_connector_id="directory_connector_id",
            organization_id="organization_id",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    async def test_raw_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.connector_request_blocks.with_raw_response.retrieve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request_block = await response.parse()
        assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    async def test_streaming_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.connector_request_blocks.with_streaming_response.retrieve(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request_block = await response.parse()
            assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_retrieve(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(
            ValueError, match=r"Expected a non-empty value for `directory_connector_id` but received ''"
        ):
            await async_client.beta.organization.connector_request_blocks.with_raw_response.retrieve(
                directory_connector_id="",
            )

    @parametrize
    async def test_method_list(self, async_client: AsyncAnthropic) -> None:
        connector_request_block = await async_client.beta.organization.connector_request_blocks.list(
            extra_query={"beta": "true"},
        )
        assert_matches_type(AsyncPageCursor[BetaConnectorRequestBlock], connector_request_block, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncAnthropic) -> None:
        connector_request_block = await async_client.beta.organization.connector_request_blocks.list(
            limit=1,
            organization_id="organization_id",
            page="page",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(AsyncPageCursor[BetaConnectorRequestBlock], connector_request_block, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.connector_request_blocks.with_raw_response.list(
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request_block = await response.parse()
        assert_matches_type(AsyncPageCursor[BetaConnectorRequestBlock], connector_request_block, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.connector_request_blocks.with_streaming_response.list(
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request_block = await response.parse()
            assert_matches_type(AsyncPageCursor[BetaConnectorRequestBlock], connector_request_block, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_method_delete(self, async_client: AsyncAnthropic) -> None:
        connector_request_block = await async_client.beta.organization.connector_request_blocks.delete(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaDeletedConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    async def test_method_delete_with_all_params(self, async_client: AsyncAnthropic) -> None:
        connector_request_block = await async_client.beta.organization.connector_request_blocks.delete(
            directory_connector_id="directory_connector_id",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaDeletedConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    async def test_raw_response_delete(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.connector_request_blocks.with_raw_response.delete(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request_block = await response.parse()
        assert_matches_type(BetaDeletedConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    async def test_streaming_response_delete(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.connector_request_blocks.with_streaming_response.delete(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request_block = await response.parse()
            assert_matches_type(BetaDeletedConnectorRequestBlock, connector_request_block, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_delete(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(
            ValueError, match=r"Expected a non-empty value for `directory_connector_id` but received ''"
        ):
            await async_client.beta.organization.connector_request_blocks.with_raw_response.delete(
                directory_connector_id="",
            )

    @parametrize
    async def test_method_set(self, async_client: AsyncAnthropic) -> None:
        connector_request_block = await async_client.beta.organization.connector_request_blocks.set(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    async def test_method_set_with_all_params(self, async_client: AsyncAnthropic) -> None:
        connector_request_block = await async_client.beta.organization.connector_request_blocks.set(
            directory_connector_id="directory_connector_id",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    async def test_raw_response_set(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.connector_request_blocks.with_raw_response.set(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        connector_request_block = await response.parse()
        assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

    @parametrize
    async def test_streaming_response_set(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.connector_request_blocks.with_streaming_response.set(
            directory_connector_id="directory_connector_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            connector_request_block = await response.parse()
            assert_matches_type(BetaConnectorRequestBlock, connector_request_block, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_set(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(
            ValueError, match=r"Expected a non-empty value for `directory_connector_id` but received ''"
        ):
            await async_client.beta.organization.connector_request_blocks.with_raw_response.set(
                directory_connector_id="",
            )
