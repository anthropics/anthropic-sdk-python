from __future__ import annotations

import os
from typing import Any, cast

import pytest

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic._utils import parse_datetime
from anthropic.pagination import SyncPageCursor, AsyncPageCursor
from anthropic.resources.beta.bedrock.bedrock import Bedrock, AsyncBedrock
from anthropic.types.beta.bedrock.memory_stores import (
    BetaManagedAgentsBedrockMemoryVersion,
)

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestMemoryVersions:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_retrieve(self, client: Anthropic) -> None:
        memory_version = Bedrock(client).memory_stores.memory_versions.retrieve(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

    @parametrize
    def test_method_retrieve_with_all_params(self, client: Anthropic) -> None:
        memory_version = Bedrock(client).memory_stores.memory_versions.retrieve(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            view="basic",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

    @parametrize
    def test_raw_response_retrieve(self, client: Anthropic) -> None:
        response = Bedrock(client).memory_stores.memory_versions.with_raw_response.retrieve(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory_version = response.parse()
        assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

    @parametrize
    def test_streaming_response_retrieve(self, client: Anthropic) -> None:
        with Bedrock(client).memory_stores.memory_versions.with_streaming_response.retrieve(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory_version = response.parse()
            assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_retrieve(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            Bedrock(client).memory_stores.memory_versions.with_raw_response.retrieve(
                memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
                memory_store_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_version_id` but received ''"):
            Bedrock(client).memory_stores.memory_versions.with_raw_response.retrieve(
                memory_version_id="",
                memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            )

    @parametrize
    def test_method_list(self, client: Anthropic) -> None:
        memory_version = Bedrock(client).memory_stores.memory_versions.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockMemoryVersion], memory_version, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Anthropic) -> None:
        memory_version = Bedrock(client).memory_stores.memory_versions.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            created_at_gte=parse_datetime("2019-12-27T18:11:19.117Z"),
            created_at_lte=parse_datetime("2019-12-27T18:11:19.117Z"),
            created_by_me=True,
            limit=0,
            memory_id="memory_id",
            operation="created",
            page="page",
            session_id="session_id",
            session_thread_id="session_thread_id",
            tool_use_id="tool_use_id",
            view="basic",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockMemoryVersion], memory_version, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Anthropic) -> None:
        response = Bedrock(client).memory_stores.memory_versions.with_raw_response.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory_version = response.parse()
        assert_matches_type(SyncPageCursor[BetaManagedAgentsBedrockMemoryVersion], memory_version, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Anthropic) -> None:
        with Bedrock(client).memory_stores.memory_versions.with_streaming_response.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory_version = response.parse()
            assert_matches_type(
                SyncPageCursor[BetaManagedAgentsBedrockMemoryVersion], memory_version, path=["response"]
            )

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_list(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            Bedrock(client).memory_stores.memory_versions.with_raw_response.list(
                memory_store_id="",
            )

    @parametrize
    def test_method_redact(self, client: Anthropic) -> None:
        memory_version = Bedrock(client).memory_stores.memory_versions.redact(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

    @parametrize
    def test_method_redact_with_all_params(self, client: Anthropic) -> None:
        memory_version = Bedrock(client).memory_stores.memory_versions.redact(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

    @parametrize
    def test_raw_response_redact(self, client: Anthropic) -> None:
        response = Bedrock(client).memory_stores.memory_versions.with_raw_response.redact(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory_version = response.parse()
        assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

    @parametrize
    def test_streaming_response_redact(self, client: Anthropic) -> None:
        with Bedrock(client).memory_stores.memory_versions.with_streaming_response.redact(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory_version = response.parse()
            assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_redact(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            Bedrock(client).memory_stores.memory_versions.with_raw_response.redact(
                memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
                memory_store_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_version_id` but received ''"):
            Bedrock(client).memory_stores.memory_versions.with_raw_response.redact(
                memory_version_id="",
                memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            )


class TestAsyncMemoryVersions:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_retrieve(self, async_client: AsyncAnthropic) -> None:
        memory_version = await AsyncBedrock(async_client).memory_stores.memory_versions.retrieve(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

    @parametrize
    async def test_method_retrieve_with_all_params(self, async_client: AsyncAnthropic) -> None:
        memory_version = await AsyncBedrock(async_client).memory_stores.memory_versions.retrieve(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            view="basic",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

    @parametrize
    async def test_raw_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).memory_stores.memory_versions.with_raw_response.retrieve(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory_version = await response.parse()
        assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

    @parametrize
    async def test_streaming_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).memory_stores.memory_versions.with_streaming_response.retrieve(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory_version = await response.parse()
            assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_retrieve(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            await AsyncBedrock(async_client).memory_stores.memory_versions.with_raw_response.retrieve(
                memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
                memory_store_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_version_id` but received ''"):
            await AsyncBedrock(async_client).memory_stores.memory_versions.with_raw_response.retrieve(
                memory_version_id="",
                memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            )

    @parametrize
    async def test_method_list(self, async_client: AsyncAnthropic) -> None:
        memory_version = await AsyncBedrock(async_client).memory_stores.memory_versions.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockMemoryVersion], memory_version, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncAnthropic) -> None:
        memory_version = await AsyncBedrock(async_client).memory_stores.memory_versions.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            created_at_gte=parse_datetime("2019-12-27T18:11:19.117Z"),
            created_at_lte=parse_datetime("2019-12-27T18:11:19.117Z"),
            created_by_me=True,
            limit=0,
            memory_id="memory_id",
            operation="created",
            page="page",
            session_id="session_id",
            session_thread_id="session_thread_id",
            tool_use_id="tool_use_id",
            view="basic",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockMemoryVersion], memory_version, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).memory_stores.memory_versions.with_raw_response.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory_version = await response.parse()
        assert_matches_type(AsyncPageCursor[BetaManagedAgentsBedrockMemoryVersion], memory_version, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).memory_stores.memory_versions.with_streaming_response.list(
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory_version = await response.parse()
            assert_matches_type(
                AsyncPageCursor[BetaManagedAgentsBedrockMemoryVersion], memory_version, path=["response"]
            )

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_list(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            await AsyncBedrock(async_client).memory_stores.memory_versions.with_raw_response.list(
                memory_store_id="",
            )

    @parametrize
    async def test_method_redact(self, async_client: AsyncAnthropic) -> None:
        memory_version = await AsyncBedrock(async_client).memory_stores.memory_versions.redact(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

    @parametrize
    async def test_method_redact_with_all_params(self, async_client: AsyncAnthropic) -> None:
        memory_version = await AsyncBedrock(async_client).memory_stores.memory_versions.redact(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            betas=["computer-use-2024-10-22"],
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )
        assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

    @parametrize
    async def test_raw_response_redact(self, async_client: AsyncAnthropic) -> None:
        response = await AsyncBedrock(async_client).memory_stores.memory_versions.with_raw_response.redact(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        memory_version = await response.parse()
        assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

    @parametrize
    async def test_streaming_response_redact(self, async_client: AsyncAnthropic) -> None:
        async with AsyncBedrock(async_client).memory_stores.memory_versions.with_streaming_response.redact(
            memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
            memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            extra_query={
                "beta": "true",
                "bedrock": "true",
            },
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            memory_version = await response.parse()
            assert_matches_type(BetaManagedAgentsBedrockMemoryVersion, memory_version, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_redact(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_store_id` but received ''"):
            await AsyncBedrock(async_client).memory_stores.memory_versions.with_raw_response.redact(
                memory_version_id="memver_011CZkZBJq5dWxk9fVLNcPht",
                memory_store_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `memory_version_id` but received ''"):
            await AsyncBedrock(async_client).memory_stores.memory_versions.with_raw_response.redact(
                memory_version_id="",
                memory_store_id="memstore_01Wf3kQ8tZxB2mVr7HcJ4aNd",
            )
