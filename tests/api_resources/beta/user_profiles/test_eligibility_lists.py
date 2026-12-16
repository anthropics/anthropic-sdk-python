from __future__ import annotations

import os
from typing import Any, cast

import httpx2
import pytest
from respx import MockRouter

from anthropic import Anthropic, AsyncAnthropic
from tests.utils import assert_matches_type
from anthropic._response import (
    BinaryAPIResponse,
    AsyncBinaryAPIResponse,
    StreamedBinaryAPIResponse,
    AsyncStreamedBinaryAPIResponse,
)
from anthropic.pagination import SyncPageCursor, AsyncPageCursor
from anthropic.types.beta.user_profiles import BetaEligibilityList

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestEligibilityLists:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_retrieve(self, client: Anthropic) -> None:
        eligibility_list = client.beta.user_profiles.eligibility_lists.retrieve(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaEligibilityList, eligibility_list, path=["response"])

    @parametrize
    def test_method_retrieve_with_all_params(self, client: Anthropic) -> None:
        eligibility_list = client.beta.user_profiles.eligibility_lists.retrieve(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            betas=["computer-use-2024-10-22"],
            workspace_id="wrkspc_011CZkZaBF1tNoB5wlCeusgy",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaEligibilityList, eligibility_list, path=["response"])

    @parametrize
    def test_raw_response_retrieve(self, client: Anthropic) -> None:
        response = client.beta.user_profiles.eligibility_lists.with_raw_response.retrieve(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        eligibility_list = response.parse()
        assert_matches_type(BetaEligibilityList, eligibility_list, path=["response"])

    @parametrize
    def test_streaming_response_retrieve(self, client: Anthropic) -> None:
        with client.beta.user_profiles.eligibility_lists.with_streaming_response.retrieve(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            eligibility_list = response.parse()
            assert_matches_type(BetaEligibilityList, eligibility_list, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_retrieve(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `eligibility_list_id` but received ''"):
            client.beta.user_profiles.eligibility_lists.with_raw_response.retrieve(
                eligibility_list_id="",
            )

    @parametrize
    def test_method_list(self, client: Anthropic) -> None:
        eligibility_list = client.beta.user_profiles.eligibility_lists.list(
            policy="policy",
            extra_query={"beta": "true"},
        )
        assert_matches_type(SyncPageCursor[BetaEligibilityList], eligibility_list, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Anthropic) -> None:
        eligibility_list = client.beta.user_profiles.eligibility_lists.list(
            policy="policy",
            limit=0,
            page="page",
            betas=["computer-use-2024-10-22"],
            workspace_id="wrkspc_011CZkZaBF1tNoB5wlCeusgy",
            extra_query={"beta": "true"},
        )
        assert_matches_type(SyncPageCursor[BetaEligibilityList], eligibility_list, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Anthropic) -> None:
        response = client.beta.user_profiles.eligibility_lists.with_raw_response.list(
            policy="policy",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        eligibility_list = response.parse()
        assert_matches_type(SyncPageCursor[BetaEligibilityList], eligibility_list, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Anthropic) -> None:
        with client.beta.user_profiles.eligibility_lists.with_streaming_response.list(
            policy="policy",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            eligibility_list = response.parse()
            assert_matches_type(SyncPageCursor[BetaEligibilityList], eligibility_list, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    @pytest.mark.respx(base_url=base_url)
    def test_method_download(self, client: Anthropic, respx_mock: MockRouter) -> None:
        respx_mock.get("/v1/user_profiles/eligibility_lists/elst_011CZkZEw1jJdr7oATSiWoB2/content").mock(
            return_value=httpx2.Response(200, json={"foo": "bar"})
        )
        eligibility_list = client.beta.user_profiles.eligibility_lists.download(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            extra_query={"beta": "true"},
        )
        assert eligibility_list.is_closed
        assert eligibility_list.json() == {"foo": "bar"}
        assert cast(Any, eligibility_list.is_closed) is True
        assert isinstance(eligibility_list, BinaryAPIResponse)

    @parametrize
    @pytest.mark.respx(base_url=base_url)
    def test_method_download_with_all_params(self, client: Anthropic, respx_mock: MockRouter) -> None:
        respx_mock.get("/v1/user_profiles/eligibility_lists/elst_011CZkZEw1jJdr7oATSiWoB2/content").mock(
            return_value=httpx2.Response(200, json={"foo": "bar"})
        )
        eligibility_list = client.beta.user_profiles.eligibility_lists.download(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            betas=["computer-use-2024-10-22"],
            workspace_id="wrkspc_011CZkZaBF1tNoB5wlCeusgy",
            extra_query={"beta": "true"},
        )
        assert eligibility_list.is_closed
        assert eligibility_list.json() == {"foo": "bar"}
        assert cast(Any, eligibility_list.is_closed) is True
        assert isinstance(eligibility_list, BinaryAPIResponse)

    @parametrize
    @pytest.mark.respx(base_url=base_url)
    def test_raw_response_download(self, client: Anthropic, respx_mock: MockRouter) -> None:
        respx_mock.get("/v1/user_profiles/eligibility_lists/elst_011CZkZEw1jJdr7oATSiWoB2/content").mock(
            return_value=httpx2.Response(200, json={"foo": "bar"})
        )

        eligibility_list = client.beta.user_profiles.eligibility_lists.with_raw_response.download(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            extra_query={"beta": "true"},
        )

        assert eligibility_list.is_closed is True
        assert eligibility_list.http_request.headers.get("X-Stainless-Lang") == "python"
        assert eligibility_list.json() == {"foo": "bar"}
        assert isinstance(eligibility_list, BinaryAPIResponse)

    @parametrize
    @pytest.mark.respx(base_url=base_url)
    def test_streaming_response_download(self, client: Anthropic, respx_mock: MockRouter) -> None:
        respx_mock.get("/v1/user_profiles/eligibility_lists/elst_011CZkZEw1jJdr7oATSiWoB2/content").mock(
            return_value=httpx2.Response(200, json={"foo": "bar"})
        )
        with client.beta.user_profiles.eligibility_lists.with_streaming_response.download(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            extra_query={"beta": "true"},
        ) as eligibility_list:
            assert not eligibility_list.is_closed
            assert eligibility_list.http_request.headers.get("X-Stainless-Lang") == "python"

            assert eligibility_list.json() == {"foo": "bar"}
            assert cast(Any, eligibility_list.is_closed) is True
            assert isinstance(eligibility_list, StreamedBinaryAPIResponse)

        assert cast(Any, eligibility_list.is_closed) is True

    @parametrize
    @pytest.mark.respx(base_url=base_url)
    def test_path_params_download(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `eligibility_list_id` but received ''"):
            client.beta.user_profiles.eligibility_lists.with_raw_response.download(
                eligibility_list_id="",
            )


class TestAsyncEligibilityLists:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_retrieve(self, async_client: AsyncAnthropic) -> None:
        eligibility_list = await async_client.beta.user_profiles.eligibility_lists.retrieve(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaEligibilityList, eligibility_list, path=["response"])

    @parametrize
    async def test_method_retrieve_with_all_params(self, async_client: AsyncAnthropic) -> None:
        eligibility_list = await async_client.beta.user_profiles.eligibility_lists.retrieve(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            betas=["computer-use-2024-10-22"],
            workspace_id="wrkspc_011CZkZaBF1tNoB5wlCeusgy",
            extra_query={"beta": "true"},
        )
        assert_matches_type(BetaEligibilityList, eligibility_list, path=["response"])

    @parametrize
    async def test_raw_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.user_profiles.eligibility_lists.with_raw_response.retrieve(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        eligibility_list = await response.parse()
        assert_matches_type(BetaEligibilityList, eligibility_list, path=["response"])

    @parametrize
    async def test_streaming_response_retrieve(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.user_profiles.eligibility_lists.with_streaming_response.retrieve(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            eligibility_list = await response.parse()
            assert_matches_type(BetaEligibilityList, eligibility_list, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_retrieve(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `eligibility_list_id` but received ''"):
            await async_client.beta.user_profiles.eligibility_lists.with_raw_response.retrieve(
                eligibility_list_id="",
            )

    @parametrize
    async def test_method_list(self, async_client: AsyncAnthropic) -> None:
        eligibility_list = await async_client.beta.user_profiles.eligibility_lists.list(
            policy="policy",
            extra_query={"beta": "true"},
        )
        assert_matches_type(AsyncPageCursor[BetaEligibilityList], eligibility_list, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncAnthropic) -> None:
        eligibility_list = await async_client.beta.user_profiles.eligibility_lists.list(
            policy="policy",
            limit=0,
            page="page",
            betas=["computer-use-2024-10-22"],
            workspace_id="wrkspc_011CZkZaBF1tNoB5wlCeusgy",
            extra_query={"beta": "true"},
        )
        assert_matches_type(AsyncPageCursor[BetaEligibilityList], eligibility_list, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncAnthropic) -> None:
        response = await async_client.beta.user_profiles.eligibility_lists.with_raw_response.list(
            policy="policy",
            extra_query={"beta": "true"},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        eligibility_list = await response.parse()
        assert_matches_type(AsyncPageCursor[BetaEligibilityList], eligibility_list, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncAnthropic) -> None:
        async with async_client.beta.user_profiles.eligibility_lists.with_streaming_response.list(
            policy="policy",
            extra_query={"beta": "true"},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            eligibility_list = await response.parse()
            assert_matches_type(AsyncPageCursor[BetaEligibilityList], eligibility_list, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    @pytest.mark.respx(base_url=base_url)
    async def test_method_download(self, async_client: AsyncAnthropic, respx_mock: MockRouter) -> None:
        respx_mock.get("/v1/user_profiles/eligibility_lists/elst_011CZkZEw1jJdr7oATSiWoB2/content").mock(
            return_value=httpx2.Response(200, json={"foo": "bar"})
        )
        eligibility_list = await async_client.beta.user_profiles.eligibility_lists.download(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            extra_query={"beta": "true"},
        )
        assert eligibility_list.is_closed
        assert await eligibility_list.json() == {"foo": "bar"}
        assert cast(Any, eligibility_list.is_closed) is True
        assert isinstance(eligibility_list, AsyncBinaryAPIResponse)

    @parametrize
    @pytest.mark.respx(base_url=base_url)
    async def test_method_download_with_all_params(self, async_client: AsyncAnthropic, respx_mock: MockRouter) -> None:
        respx_mock.get("/v1/user_profiles/eligibility_lists/elst_011CZkZEw1jJdr7oATSiWoB2/content").mock(
            return_value=httpx2.Response(200, json={"foo": "bar"})
        )
        eligibility_list = await async_client.beta.user_profiles.eligibility_lists.download(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            betas=["computer-use-2024-10-22"],
            workspace_id="wrkspc_011CZkZaBF1tNoB5wlCeusgy",
            extra_query={"beta": "true"},
        )
        assert eligibility_list.is_closed
        assert await eligibility_list.json() == {"foo": "bar"}
        assert cast(Any, eligibility_list.is_closed) is True
        assert isinstance(eligibility_list, AsyncBinaryAPIResponse)

    @parametrize
    @pytest.mark.respx(base_url=base_url)
    async def test_raw_response_download(self, async_client: AsyncAnthropic, respx_mock: MockRouter) -> None:
        respx_mock.get("/v1/user_profiles/eligibility_lists/elst_011CZkZEw1jJdr7oATSiWoB2/content").mock(
            return_value=httpx2.Response(200, json={"foo": "bar"})
        )

        eligibility_list = await async_client.beta.user_profiles.eligibility_lists.with_raw_response.download(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            extra_query={"beta": "true"},
        )

        assert eligibility_list.is_closed is True
        assert eligibility_list.http_request.headers.get("X-Stainless-Lang") == "python"
        assert await eligibility_list.json() == {"foo": "bar"}
        assert isinstance(eligibility_list, AsyncBinaryAPIResponse)

    @parametrize
    @pytest.mark.respx(base_url=base_url)
    async def test_streaming_response_download(self, async_client: AsyncAnthropic, respx_mock: MockRouter) -> None:
        respx_mock.get("/v1/user_profiles/eligibility_lists/elst_011CZkZEw1jJdr7oATSiWoB2/content").mock(
            return_value=httpx2.Response(200, json={"foo": "bar"})
        )
        async with async_client.beta.user_profiles.eligibility_lists.with_streaming_response.download(
            eligibility_list_id="elst_011CZkZEw1jJdr7oATSiWoB2",
            extra_query={"beta": "true"},
        ) as eligibility_list:
            assert not eligibility_list.is_closed
            assert eligibility_list.http_request.headers.get("X-Stainless-Lang") == "python"

            assert await eligibility_list.json() == {"foo": "bar"}
            assert cast(Any, eligibility_list.is_closed) is True
            assert isinstance(eligibility_list, AsyncStreamedBinaryAPIResponse)

        assert cast(Any, eligibility_list.is_closed) is True

    @parametrize
    @pytest.mark.respx(base_url=base_url)
    async def test_path_params_download(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `eligibility_list_id` but received ''"):
            await async_client.beta.user_profiles.eligibility_lists.with_raw_response.download(
                eligibility_list_id="",
            )
