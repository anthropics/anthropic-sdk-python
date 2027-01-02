from __future__ import annotations

import os
from typing import Any, cast

import pytest

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic.pagination import SyncPageCursor, AsyncPageCursor
from anthropic.types.beta.organization.claude_tag.bundles import (
    BetaClaudeTagBundleCredential,
    BetaClaudeTagDeletedBundleCredential,
)

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestCredentials:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_create(self, client: Anthropic) -> None:
        credential = client.beta.organization.claude_tag.bundles.credentials.create(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            allowed_hosts=["api.example.com"],
            auth={
                "headers": [
                    {
                        "name": "Authorization",
                        "value": "Bearer YOUR_TOKEN",
                    }
                ],
                "type": "bearer",
            },
            display_name="Internal billing API",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    def test_method_create_with_all_params(self, client: Anthropic) -> None:
        credential = client.beta.organization.claude_tag.bundles.credentials.create(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            allowed_hosts=["api.example.com"],
            auth={
                "headers": [
                    {
                        "name": "Authorization",
                        "value": "Bearer YOUR_TOKEN",
                    }
                ],
                "type": "bearer",
            },
            display_name="Internal billing API",
            path_prefixes=["string"],
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    def test_raw_response_create(self, client: Anthropic) -> None:
        response = client.beta.organization.claude_tag.bundles.credentials.with_raw_response.create(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            allowed_hosts=["api.example.com"],
            auth={
                "headers": [
                    {
                        "name": "Authorization",
                        "value": "Bearer YOUR_TOKEN",
                    }
                ],
                "type": "bearer",
            },
            display_name="Internal billing API",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        credential = response.parse()
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    def test_streaming_response_create(self, client: Anthropic) -> None:
        with client.beta.organization.claude_tag.bundles.credentials.with_streaming_response.create(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            allowed_hosts=["api.example.com"],
            auth={
                "headers": [
                    {
                        "name": "Authorization",
                        "value": "Bearer YOUR_TOKEN",
                    }
                ],
                "type": "bearer",
            },
            display_name="Internal billing API",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            credential = response.parse()
            assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_create(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `bundle_id` but received ''"):
            client.beta.organization.claude_tag.bundles.credentials.with_raw_response.create(
                bundle_id="",
                allowed_hosts=["api.example.com"],
                auth={
                    "headers": [
                        {
                            "name": "Authorization",
                            "value": "Bearer YOUR_TOKEN",
                        }
                    ],
                    "type": "bearer",
                },
                display_name="Internal billing API",
            )

    @parametrize
    def test_method_retrieve(self, client: Anthropic) -> None:
        credential = client.beta.organization.claude_tag.bundles.credentials.retrieve(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    def test_method_retrieve_with_all_params(self, client: Anthropic) -> None:
        credential = client.beta.organization.claude_tag.bundles.credentials.retrieve(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    def test_raw_response_retrieve(self, client: Anthropic) -> None:
        response = client.beta.organization.claude_tag.bundles.credentials.with_raw_response.retrieve(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        credential = response.parse()
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    def test_streaming_response_retrieve(self, client: Anthropic) -> None:
        with client.beta.organization.claude_tag.bundles.credentials.with_streaming_response.retrieve(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            credential = response.parse()
            assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_retrieve(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `bundle_id` but received ''"):
            client.beta.organization.claude_tag.bundles.credentials.with_raw_response.retrieve(
                credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
                bundle_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `credential_id` but received ''"):
            client.beta.organization.claude_tag.bundles.credentials.with_raw_response.retrieve(
                credential_id="",
                bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            )

    @parametrize
    def test_method_update(self, client: Anthropic) -> None:
        credential = client.beta.organization.claude_tag.bundles.credentials.update(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    def test_method_update_with_all_params(self, client: Anthropic) -> None:
        credential = client.beta.organization.claude_tag.bundles.credentials.update(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            allowed_hosts=["string"],
            auth={
                "headers": [
                    {
                        "name": "name",
                        "value": "value",
                    }
                ],
                "type": "bearer",
            },
            display_name="Internal billing API",
            path_prefixes=["string"],
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    def test_raw_response_update(self, client: Anthropic) -> None:
        response = client.beta.organization.claude_tag.bundles.credentials.with_raw_response.update(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        credential = response.parse()
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    def test_streaming_response_update(self, client: Anthropic) -> None:
        with client.beta.organization.claude_tag.bundles.credentials.with_streaming_response.update(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            credential = response.parse()
            assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_update(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `bundle_id` but received ''"):
            client.beta.organization.claude_tag.bundles.credentials.with_raw_response.update(
                credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
                bundle_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `credential_id` but received ''"):
            client.beta.organization.claude_tag.bundles.credentials.with_raw_response.update(
                credential_id="",
                bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            )

    @parametrize
    def test_method_list(self, client: Anthropic) -> None:
        credential = client.beta.organization.claude_tag.bundles.credentials.list(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )
        assert_matches_type(SyncPageCursor[BetaClaudeTagBundleCredential], credential, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Anthropic) -> None:
        credential = client.beta.organization.claude_tag.bundles.credentials.list(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            limit=0,
            page="page",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(SyncPageCursor[BetaClaudeTagBundleCredential], credential, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Anthropic) -> None:
        response = client.beta.organization.claude_tag.bundles.credentials.with_raw_response.list(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        credential = response.parse()
        assert_matches_type(SyncPageCursor[BetaClaudeTagBundleCredential], credential, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Anthropic) -> None:
        with client.beta.organization.claude_tag.bundles.credentials.with_streaming_response.list(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            credential = response.parse()
            assert_matches_type(SyncPageCursor[BetaClaudeTagBundleCredential], credential, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_list(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `bundle_id` but received ''"):
            client.beta.organization.claude_tag.bundles.credentials.with_raw_response.list(
                bundle_id="",
            )

    @parametrize
    def test_method_delete(self, client: Anthropic) -> None:
        credential = client.beta.organization.claude_tag.bundles.credentials.delete(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagDeletedBundleCredential, credential, path=["response"])

    @parametrize
    def test_method_delete_with_all_params(self, client: Anthropic) -> None:
        credential = client.beta.organization.claude_tag.bundles.credentials.delete(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagDeletedBundleCredential, credential, path=["response"])

    @parametrize
    def test_raw_response_delete(self, client: Anthropic) -> None:
        response = client.beta.organization.claude_tag.bundles.credentials.with_raw_response.delete(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        credential = response.parse()
        assert_matches_type(BetaClaudeTagDeletedBundleCredential, credential, path=["response"])

    @parametrize
    def test_streaming_response_delete(self, client: Anthropic) -> None:
        with client.beta.organization.claude_tag.bundles.credentials.with_streaming_response.delete(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            credential = response.parse()
            assert_matches_type(BetaClaudeTagDeletedBundleCredential, credential, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_delete(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `bundle_id` but received ''"):
            client.beta.organization.claude_tag.bundles.credentials.with_raw_response.delete(
                credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
                bundle_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `credential_id` but received ''"):
            client.beta.organization.claude_tag.bundles.credentials.with_raw_response.delete(
                credential_id="",
                bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            )


class TestAsyncCredentials:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_create(self, async_client: AsyncAnthropic) -> None:
        credential = await async_client.beta.organization.claude_tag.bundles.credentials.create(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            allowed_hosts=["api.example.com"],
            auth={
                "headers": [
                    {
                        "name": "Authorization",
                        "value": "Bearer YOUR_TOKEN",
                    }
                ],
                "type": "bearer",
            },
            display_name="Internal billing API",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    async def test_method_create_with_all_params(self, async_client: AsyncAnthropic) -> None:
        credential = await async_client.beta.organization.claude_tag.bundles.credentials.create(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            allowed_hosts=["api.example.com"],
            auth={
                "headers": [
                    {
                        "name": "Authorization",
                        "value": "Bearer YOUR_TOKEN",
                    }
                ],
                "type": "bearer",
            },
            display_name="Internal billing API",
            path_prefixes=["string"],
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    async def test_raw_response_create(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.claude_tag.bundles.credentials.with_raw_response.create(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            allowed_hosts=["api.example.com"],
            auth={
                "headers": [
                    {
                        "name": "Authorization",
                        "value": "Bearer YOUR_TOKEN",
                    }
                ],
                "type": "bearer",
            },
            display_name="Internal billing API",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        credential = await response.parse()
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    async def test_streaming_response_create(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.claude_tag.bundles.credentials.with_streaming_response.create(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            allowed_hosts=["api.example.com"],
            auth={
                "headers": [
                    {
                        "name": "Authorization",
                        "value": "Bearer YOUR_TOKEN",
                    }
                ],
                "type": "bearer",
            },
            display_name="Internal billing API",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            credential = await response.parse()
            assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_create(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `bundle_id` but received ''"):
            await async_client.beta.organization.claude_tag.bundles.credentials.with_raw_response.create(
                bundle_id="",
                allowed_hosts=["api.example.com"],
                auth={
                    "headers": [
                        {
                            "name": "Authorization",
                            "value": "Bearer YOUR_TOKEN",
                        }
                    ],
                    "type": "bearer",
                },
                display_name="Internal billing API",
            )

    @parametrize
    async def test_method_retrieve(self, async_client: AsyncAnthropic) -> None:
        credential = await async_client.beta.organization.claude_tag.bundles.credentials.retrieve(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    async def test_method_retrieve_with_all_params(self, async_client: AsyncAnthropic) -> None:
        credential = await async_client.beta.organization.claude_tag.bundles.credentials.retrieve(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    async def test_raw_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.claude_tag.bundles.credentials.with_raw_response.retrieve(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        credential = await response.parse()
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    async def test_streaming_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.claude_tag.bundles.credentials.with_streaming_response.retrieve(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            credential = await response.parse()
            assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_retrieve(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `bundle_id` but received ''"):
            await async_client.beta.organization.claude_tag.bundles.credentials.with_raw_response.retrieve(
                credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
                bundle_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `credential_id` but received ''"):
            await async_client.beta.organization.claude_tag.bundles.credentials.with_raw_response.retrieve(
                credential_id="",
                bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            )

    @parametrize
    async def test_method_update(self, async_client: AsyncAnthropic) -> None:
        credential = await async_client.beta.organization.claude_tag.bundles.credentials.update(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    async def test_method_update_with_all_params(self, async_client: AsyncAnthropic) -> None:
        credential = await async_client.beta.organization.claude_tag.bundles.credentials.update(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            allowed_hosts=["string"],
            auth={
                "headers": [
                    {
                        "name": "name",
                        "value": "value",
                    }
                ],
                "type": "bearer",
            },
            display_name="Internal billing API",
            path_prefixes=["string"],
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    async def test_raw_response_update(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.claude_tag.bundles.credentials.with_raw_response.update(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        credential = await response.parse()
        assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

    @parametrize
    async def test_streaming_response_update(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.claude_tag.bundles.credentials.with_streaming_response.update(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            credential = await response.parse()
            assert_matches_type(BetaClaudeTagBundleCredential, credential, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_update(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `bundle_id` but received ''"):
            await async_client.beta.organization.claude_tag.bundles.credentials.with_raw_response.update(
                credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
                bundle_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `credential_id` but received ''"):
            await async_client.beta.organization.claude_tag.bundles.credentials.with_raw_response.update(
                credential_id="",
                bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            )

    @parametrize
    async def test_method_list(self, async_client: AsyncAnthropic) -> None:
        credential = await async_client.beta.organization.claude_tag.bundles.credentials.list(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )
        assert_matches_type(AsyncPageCursor[BetaClaudeTagBundleCredential], credential, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncAnthropic) -> None:
        credential = await async_client.beta.organization.claude_tag.bundles.credentials.list(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            limit=0,
            page="page",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(AsyncPageCursor[BetaClaudeTagBundleCredential], credential, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.claude_tag.bundles.credentials.with_raw_response.list(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        credential = await response.parse()
        assert_matches_type(AsyncPageCursor[BetaClaudeTagBundleCredential], credential, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.claude_tag.bundles.credentials.with_streaming_response.list(
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            credential = await response.parse()
            assert_matches_type(AsyncPageCursor[BetaClaudeTagBundleCredential], credential, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_list(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `bundle_id` but received ''"):
            await async_client.beta.organization.claude_tag.bundles.credentials.with_raw_response.list(
                bundle_id="",
            )

    @parametrize
    async def test_method_delete(self, async_client: AsyncAnthropic) -> None:
        credential = await async_client.beta.organization.claude_tag.bundles.credentials.delete(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagDeletedBundleCredential, credential, path=["response"])

    @parametrize
    async def test_method_delete_with_all_params(self, async_client: AsyncAnthropic) -> None:
        credential = await async_client.beta.organization.claude_tag.bundles.credentials.delete(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaClaudeTagDeletedBundleCredential, credential, path=["response"])

    @parametrize
    async def test_raw_response_delete(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.claude_tag.bundles.credentials.with_raw_response.delete(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        credential = await response.parse()
        assert_matches_type(BetaClaudeTagDeletedBundleCredential, credential, path=["response"])

    @parametrize
    async def test_streaming_response_delete(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.claude_tag.bundles.credentials.with_streaming_response.delete(
            credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
            bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            credential = await response.parse()
            assert_matches_type(BetaClaudeTagDeletedBundleCredential, credential, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_delete(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `bundle_id` but received ''"):
            await async_client.beta.organization.claude_tag.bundles.credentials.with_raw_response.delete(
                credential_id="apc_01SvpyRQK3nN6eH9uhRA7n1q",
                bundle_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `credential_id` but received ''"):
            await async_client.beta.organization.claude_tag.bundles.credentials.with_raw_response.delete(
                credential_id="",
                bundle_id="capp_011CZkZjLP1cWxj5EtMmdgbq",
            )
