from __future__ import annotations

import os
from typing import Any, cast

import pytest

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic.pagination import SyncPageCursor, AsyncPageCursor
from anthropic.types.beta.organization.apps.project_tag_keys import (
    BetaProjectTagValue,
)

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestValues:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_create(self, client: Anthropic) -> None:
        value = client.beta.organization.apps.project_tag_keys.values.create(
            project_tag_key_id="project_tag_key_id",
            value="x",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaProjectTagValue, value, path=["response"])

    @parametrize
    def test_method_create_with_all_params(self, client: Anthropic) -> None:
        value = client.beta.organization.apps.project_tag_keys.values.create(
            project_tag_key_id="project_tag_key_id",
            value="x",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaProjectTagValue, value, path=["response"])

    @parametrize
    def test_raw_response_create(self, client: Anthropic) -> None:
        response = client.beta.organization.apps.project_tag_keys.values.with_raw_response.create(
            project_tag_key_id="project_tag_key_id",
            value="x",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        value = response.parse()
        assert_matches_type(BetaProjectTagValue, value, path=["response"])

    @parametrize
    def test_streaming_response_create(self, client: Anthropic) -> None:
        with client.beta.organization.apps.project_tag_keys.values.with_streaming_response.create(
            project_tag_key_id="project_tag_key_id",
            value="x",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            value = response.parse()
            assert_matches_type(BetaProjectTagValue, value, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_create(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `project_tag_key_id` but received ''"):
            client.beta.organization.apps.project_tag_keys.values.with_raw_response.create(
                project_tag_key_id="",
                value="x",
            )

    @parametrize
    def test_method_list(self, client: Anthropic) -> None:
        value = client.beta.organization.apps.project_tag_keys.values.list(
            project_tag_key_id="project_tag_key_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(SyncPageCursor[BetaProjectTagValue], value, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Anthropic) -> None:
        value = client.beta.organization.apps.project_tag_keys.values.list(
            project_tag_key_id="project_tag_key_id",
            include_archived=True,
            limit=1,
            page="page",
            prefix="x",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(SyncPageCursor[BetaProjectTagValue], value, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Anthropic) -> None:
        response = client.beta.organization.apps.project_tag_keys.values.with_raw_response.list(
            project_tag_key_id="project_tag_key_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        value = response.parse()
        assert_matches_type(SyncPageCursor[BetaProjectTagValue], value, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Anthropic) -> None:
        with client.beta.organization.apps.project_tag_keys.values.with_streaming_response.list(
            project_tag_key_id="project_tag_key_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            value = response.parse()
            assert_matches_type(SyncPageCursor[BetaProjectTagValue], value, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_list(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `project_tag_key_id` but received ''"):
            client.beta.organization.apps.project_tag_keys.values.with_raw_response.list(
                project_tag_key_id="",
            )


class TestAsyncValues:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_create(self, async_client: AsyncAnthropic) -> None:
        value = await async_client.beta.organization.apps.project_tag_keys.values.create(
            project_tag_key_id="project_tag_key_id",
            value="x",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaProjectTagValue, value, path=["response"])

    @parametrize
    async def test_method_create_with_all_params(self, async_client: AsyncAnthropic) -> None:
        value = await async_client.beta.organization.apps.project_tag_keys.values.create(
            project_tag_key_id="project_tag_key_id",
            value="x",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaProjectTagValue, value, path=["response"])

    @parametrize
    async def test_raw_response_create(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.apps.project_tag_keys.values.with_raw_response.create(
            project_tag_key_id="project_tag_key_id",
            value="x",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        value = await response.parse()
        assert_matches_type(BetaProjectTagValue, value, path=["response"])

    @parametrize
    async def test_streaming_response_create(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.apps.project_tag_keys.values.with_streaming_response.create(
            project_tag_key_id="project_tag_key_id",
            value="x",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            value = await response.parse()
            assert_matches_type(BetaProjectTagValue, value, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_create(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `project_tag_key_id` but received ''"):
            await async_client.beta.organization.apps.project_tag_keys.values.with_raw_response.create(
                project_tag_key_id="",
                value="x",
            )

    @parametrize
    async def test_method_list(self, async_client: AsyncAnthropic) -> None:
        value = await async_client.beta.organization.apps.project_tag_keys.values.list(
            project_tag_key_id="project_tag_key_id",
            extra_query={"beta": "true"},
        )
        assert_matches_type(AsyncPageCursor[BetaProjectTagValue], value, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncAnthropic) -> None:
        value = await async_client.beta.organization.apps.project_tag_keys.values.list(
            project_tag_key_id="project_tag_key_id",
            include_archived=True,
            limit=1,
            page="page",
            prefix="x",
            betas=["computer-use-2024-10-22"],
            extra_query={"beta": "true"},
        )
        assert_matches_type(AsyncPageCursor[BetaProjectTagValue], value, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.organization.apps.project_tag_keys.values.with_raw_response.list(
            project_tag_key_id="project_tag_key_id",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        value = await response.parse()
        assert_matches_type(AsyncPageCursor[BetaProjectTagValue], value, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.organization.apps.project_tag_keys.values.with_streaming_response.list(
            project_tag_key_id="project_tag_key_id",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            value = await response.parse()
            assert_matches_type(AsyncPageCursor[BetaProjectTagValue], value, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_list(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `project_tag_key_id` but received ''"):
            await async_client.beta.organization.apps.project_tag_keys.values.with_raw_response.list(
                project_tag_key_id="",
            )
