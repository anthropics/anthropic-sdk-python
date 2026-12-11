from __future__ import annotations

import os
from typing import Any, cast

import pytest

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic.types.beta.organization.claude_tag.bundles import (
    BetaClaudeTagBundleRepositories,
)

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestRepositories:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_retrieve(self, client: Anthropic) -> None:
        repository = client.beta.organization.claude_tag.bundles.repositories.retrieve(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

    @parametrize
    def test_method_retrieve_with_all_params(self, client: Anthropic) -> None:
        repository = client.beta.organization.claude_tag.bundles.repositories.retrieve(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

    @parametrize
    def test_raw_response_retrieve(self, client: Anthropic) -> None:
        response = client.beta.organization.claude_tag.bundles.repositories.with_raw_response.retrieve(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        repository = response.parse()
        assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

    @parametrize
    def test_streaming_response_retrieve(self, client: Anthropic) -> None:
        with client.beta.organization.claude_tag.bundles.repositories.with_streaming_response.retrieve(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            repository = response.parse()
            assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_retrieve(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `bundle_id` but received ''"):
            client.beta.organization.claude_tag.bundles.repositories.with_raw_response.retrieve(
                bundle_id="",
            )

    @parametrize
    def test_method_update(self, client: Anthropic) -> None:
        repository = client.beta.organization.claude_tag.bundles.repositories.update(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

    @parametrize
    def test_method_update_with_all_params(self, client: Anthropic) -> None:
        repository = client.beta.organization.claude_tag.bundles.repositories.update(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            read_only_repositories=["acme/docs"],
            repositories=["acme/api", "acme-labs/*"],
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

    @parametrize
    def test_raw_response_update(self, client: Anthropic) -> None:
        response = client.beta.organization.claude_tag.bundles.repositories.with_raw_response.update(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        repository = response.parse()
        assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

    @parametrize
    def test_streaming_response_update(self, client: Anthropic) -> None:
        with client.beta.organization.claude_tag.bundles.repositories.with_streaming_response.update(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            repository = response.parse()
            assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_update(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `bundle_id` but received ''"):
            client.beta.organization.claude_tag.bundles.repositories.with_raw_response.update(
                bundle_id="",
            )


class TestAsyncRepositories:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_retrieve(self, async_client: AsyncAnthropic) -> None:
        repository = await async_client.beta.organization.claude_tag.bundles.repositories.retrieve(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

    @parametrize
    async def test_method_retrieve_with_all_params(self, async_client: AsyncAnthropic) -> None:
        repository = await async_client.beta.organization.claude_tag.bundles.repositories.retrieve(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

    @parametrize
    async def test_raw_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.claude_tag.bundles.repositories.with_raw_response.retrieve(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        repository = await response.parse()
        assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

    @parametrize
    async def test_streaming_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.claude_tag.bundles.repositories.with_streaming_response.retrieve(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            repository = await response.parse()
            assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_retrieve(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `bundle_id` but received ''"):
            await async_client.beta.organization.claude_tag.bundles.repositories.with_raw_response.retrieve(
                bundle_id="",
            )

    @parametrize
    async def test_method_update(self, async_client: AsyncAnthropic) -> None:
        repository = await async_client.beta.organization.claude_tag.bundles.repositories.update(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

    @parametrize
    async def test_method_update_with_all_params(self, async_client: AsyncAnthropic) -> None:
        repository = await async_client.beta.organization.claude_tag.bundles.repositories.update(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            read_only_repositories=["acme/docs"],
            repositories=["acme/api", "acme-labs/*"],
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

    @parametrize
    async def test_raw_response_update(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.claude_tag.bundles.repositories.with_raw_response.update(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        repository = await response.parse()
        assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

    @parametrize
    async def test_streaming_response_update(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.claude_tag.bundles.repositories.with_streaming_response.update(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            repository = await response.parse()
            assert_matches_type(BetaClaudeTagBundleRepositories, repository, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_update(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `bundle_id` but received ''"):
            await async_client.beta.organization.claude_tag.bundles.repositories.with_raw_response.update(
                bundle_id="",
            )
