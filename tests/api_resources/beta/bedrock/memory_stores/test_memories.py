from __future__ import annotations

import os
from typing import Any, cast

import pytest

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic.pagination import SyncPageCursor, AsyncPageCursor
from anthropic.types.beta.memory_stores import (
    BetaManagedAgentsMemory,
    BetaManagedAgentsDeletedMemory,
    BetaManagedAgentsMemoryListItem,
)
from anthropic.resources.beta.bedrock.bedrock import Bedrock, AsyncBedrock

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestMemories:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_create(self, client: Anthropic) -> None:
        memory = Bedrock(client).memory_stores.memories.create(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            content="content",
            path="/P",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    def test_method_create_with_all_params(self, client: Anthropic) -> None:
        memory = Bedrock(client).memory_stores.memories.create(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            content="content",
            path="/P",
            view="basic",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    def test_raw_response_create(self, client: Anthropic) -> None:
        response = Bedrock(client).memory_stores.memories.with_raw_response.create(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            content="content",
            path="/P",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory = response.parse()
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    def test_streaming_response_create(self, client: Anthropic) -> None:
        with Bedrock(client).memory_stores.memories.with_streaming_response.create(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            content="content",
            path="/P",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory = response.parse()
            assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_create(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            Bedrock(client).memory_stores.memories.with_raw_response.create(
                memory_store_id="",
                content="content",
                path="/P",
            )

    @parametrize
    def test_method_retrieve(self, client: Anthropic) -> None:
        memory = Bedrock(client).memory_stores.memories.retrieve(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    def test_method_retrieve_with_all_params(self, client: Anthropic) -> None:
        memory = Bedrock(client).memory_stores.memories.retrieve(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            view="basic",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    def test_raw_response_retrieve(self, client: Anthropic) -> None:
        response = Bedrock(client).memory_stores.memories.with_raw_response.retrieve(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory = response.parse()
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    def test_streaming_response_retrieve(self, client: Anthropic) -> None:
        with Bedrock(client).memory_stores.memories.with_streaming_response.retrieve(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory = response.parse()
            assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_retrieve(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            Bedrock(client).memory_stores.memories.with_raw_response.retrieve(
                memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
                memory_store_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_id` but received ''"):
            Bedrock(client).memory_stores.memories.with_raw_response.retrieve(
                memory_id="",
                memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            )

    @parametrize
    def test_method_update(self, client: Anthropic) -> None:
        memory = Bedrock(client).memory_stores.memories.update(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    def test_method_update_with_all_params(self, client: Anthropic) -> None:
        memory = Bedrock(client).memory_stores.memories.update(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            view="basic",
            content="content",
            path="/P",
            precondition={
                "type": "content_sha256",
                "content_sha256": "210b9798eb53baa4e69d31c1071cf03d212b8ad0ca30cf321e0ea82e120aac26",
            },
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    def test_raw_response_update(self, client: Anthropic) -> None:
        response = Bedrock(client).memory_stores.memories.with_raw_response.update(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory = response.parse()
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    def test_streaming_response_update(self, client: Anthropic) -> None:
        with Bedrock(client).memory_stores.memories.with_streaming_response.update(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory = response.parse()
            assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_update(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            Bedrock(client).memory_stores.memories.with_raw_response.update(
                memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
                memory_store_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_id` but received ''"):
            Bedrock(client).memory_stores.memories.with_raw_response.update(
                memory_id="",
                memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            )

    @parametrize
    def test_method_list(self, client: Anthropic) -> None:
        memory = Bedrock(client).memory_stores.memories.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(SyncPageCursor[BetaManagedAgentsMemoryListItem], memory, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Anthropic) -> None:
        memory = Bedrock(client).memory_stores.memories.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            depth=0,
            limit=0,
            page="page",
            path_prefix="path_prefix",
            view="basic",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(SyncPageCursor[BetaManagedAgentsMemoryListItem], memory, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Anthropic) -> None:
        response = Bedrock(client).memory_stores.memories.with_raw_response.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory = response.parse()
        assert_matches_type(SyncPageCursor[BetaManagedAgentsMemoryListItem], memory, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Anthropic) -> None:
        with Bedrock(client).memory_stores.memories.with_streaming_response.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory = response.parse()
            assert_matches_type(SyncPageCursor[BetaManagedAgentsMemoryListItem], memory, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_list(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            Bedrock(client).memory_stores.memories.with_raw_response.list(
                memory_store_id="",
            )

    @parametrize
    def test_method_delete(self, client: Anthropic) -> None:
        memory = Bedrock(client).memory_stores.memories.delete(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsDeletedMemory, memory, path=["response"])

    @parametrize
    def test_method_delete_with_all_params(self, client: Anthropic) -> None:
        memory = Bedrock(client).memory_stores.memories.delete(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            expected_content_sha256="expected_content_sha256",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsDeletedMemory, memory, path=["response"])

    @parametrize
    def test_raw_response_delete(self, client: Anthropic) -> None:
        response = Bedrock(client).memory_stores.memories.with_raw_response.delete(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory = response.parse()
        assert_matches_type(BetaManagedAgentsDeletedMemory, memory, path=["response"])

    @parametrize
    def test_streaming_response_delete(self, client: Anthropic) -> None:
        with Bedrock(client).memory_stores.memories.with_streaming_response.delete(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory = response.parse()
            assert_matches_type(BetaManagedAgentsDeletedMemory, memory, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_delete(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            Bedrock(client).memory_stores.memories.with_raw_response.delete(
                memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
                memory_store_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_id` but received ''"):
            Bedrock(client).memory_stores.memories.with_raw_response.delete(
                memory_id="",
                memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            )


class TestAsyncMemories:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_create(self, async_client: AsyncAnthropic) -> None:
        memory = await AsyncBedrock(async_client).memory_stores.memories.create(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            content="content",
            path="/P",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    async def test_method_create_with_all_params(self, async_client: AsyncAnthropic) -> None:
        memory = await AsyncBedrock(async_client).memory_stores.memories.create(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            content="content",
            path="/P",
            view="basic",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    async def test_raw_response_create(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).memory_stores.memories.with_raw_response.create(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            content="content",
            path="/P",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory = await response.parse()
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    async def test_streaming_response_create(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).memory_stores.memories.with_streaming_response.create(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            content="content",
            path="/P",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory = await response.parse()
            assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_create(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            await AsyncBedrock(async_client).memory_stores.memories.with_raw_response.create(
                memory_store_id="",
                content="content",
                path="/P",
            )

    @parametrize
    async def test_method_retrieve(self, async_client: AsyncAnthropic) -> None:
        memory = await AsyncBedrock(async_client).memory_stores.memories.retrieve(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    async def test_method_retrieve_with_all_params(self, async_client: AsyncAnthropic) -> None:
        memory = await AsyncBedrock(async_client).memory_stores.memories.retrieve(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            view="basic",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    async def test_raw_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).memory_stores.memories.with_raw_response.retrieve(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory = await response.parse()
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    async def test_streaming_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).memory_stores.memories.with_streaming_response.retrieve(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory = await response.parse()
            assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_retrieve(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            await AsyncBedrock(async_client).memory_stores.memories.with_raw_response.retrieve(
                memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
                memory_store_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_id` but received ''"):
            await AsyncBedrock(async_client).memory_stores.memories.with_raw_response.retrieve(
                memory_id="",
                memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            )

    @parametrize
    async def test_method_update(self, async_client: AsyncAnthropic) -> None:
        memory = await AsyncBedrock(async_client).memory_stores.memories.update(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    async def test_method_update_with_all_params(self, async_client: AsyncAnthropic) -> None:
        memory = await AsyncBedrock(async_client).memory_stores.memories.update(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            view="basic",
            content="content",
            path="/P",
            precondition={
                "type": "content_sha256",
                "content_sha256": "210b9798eb53baa4e69d31c1071cf03d212b8ad0ca30cf321e0ea82e120aac26",
            },
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    async def test_raw_response_update(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).memory_stores.memories.with_raw_response.update(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory = await response.parse()
        assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

    @parametrize
    async def test_streaming_response_update(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).memory_stores.memories.with_streaming_response.update(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory = await response.parse()
            assert_matches_type(BetaManagedAgentsMemory, memory, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_update(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            await AsyncBedrock(async_client).memory_stores.memories.with_raw_response.update(
                memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
                memory_store_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_id` but received ''"):
            await AsyncBedrock(async_client).memory_stores.memories.with_raw_response.update(
                memory_id="",
                memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            )

    @parametrize
    async def test_method_list(self, async_client: AsyncAnthropic) -> None:
        memory = await AsyncBedrock(async_client).memory_stores.memories.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsMemoryListItem], memory, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncAnthropic) -> None:
        memory = await AsyncBedrock(async_client).memory_stores.memories.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            depth=0,
            limit=0,
            page="page",
            path_prefix="path_prefix",
            view="basic",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsMemoryListItem], memory, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).memory_stores.memories.with_raw_response.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory = await response.parse()
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsMemoryListItem], memory, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).memory_stores.memories.with_streaming_response.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory = await response.parse()
            assert_matches_type(AsyncPageCursor[BetaManagedAgentsMemoryListItem], memory, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_list(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            await AsyncBedrock(async_client).memory_stores.memories.with_raw_response.list(
                memory_store_id="",
            )

    @parametrize
    async def test_method_delete(self, async_client: AsyncAnthropic) -> None:
        memory = await AsyncBedrock(async_client).memory_stores.memories.delete(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsDeletedMemory, memory, path=["response"])

    @parametrize
    async def test_method_delete_with_all_params(self, async_client: AsyncAnthropic) -> None:
        memory = await AsyncBedrock(async_client).memory_stores.memories.delete(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            expected_content_sha256="expected_content_sha256",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsDeletedMemory, memory, path=["response"])

    @parametrize
    async def test_raw_response_delete(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).memory_stores.memories.with_raw_response.delete(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory = await response.parse()
        assert_matches_type(BetaManagedAgentsDeletedMemory, memory, path=["response"])

    @parametrize
    async def test_streaming_response_delete(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).memory_stores.memories.with_streaming_response.delete(
            memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory = await response.parse()
            assert_matches_type(BetaManagedAgentsDeletedMemory, memory, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_delete(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            await AsyncBedrock(async_client).memory_stores.memories.with_raw_response.delete(
                memory_id="mem_011CZkZ9X2dpNyB6YbtxvB6e",
                memory_store_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_id` but received ''"):
            await AsyncBedrock(async_client).memory_stores.memories.with_raw_response.delete(
                memory_id="",
                memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            )
