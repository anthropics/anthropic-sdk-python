from __future__ import annotations

import os
import logging
from typing import TYPE_CHECKING, Any, Iterator, AsyncIterator

import httpx2
import pytest
import inline_snapshot
from http_snapshot import SnapshotSerializerOptions
from pytest_asyncio import is_async_test
from http_snapshot.httpx import HttpxSyncSnapshotClient, HttpxAsyncSnapshotClient

from anthropic import Anthropic, AsyncAnthropic, DefaultAioHttpClient
from anthropic._utils import is_dict

if TYPE_CHECKING:
    from _pytest.fixtures import FixtureRequest  # pyright: ignore[reportPrivateImportUsage]

pytest.register_assert_rewrite("tests.utils")

logging.getLogger("anthropic").setLevel(logging.DEBUG)

SNAPSHOT_RESPONSE_HEADERS_EXCLUDE = [
    "date",
    "request-id",
    "anthropic-organization-id",
    "x-envoy-upstream-service-time",
    "cf-ray",
]

SNAPSHOT_REQUEST_HEADERS_EXCLUDE = [
    "authorization",
    "x-api-key",
]


# automatically add `pytest.mark.asyncio()` to all of our async tests
# so we don't have to add that boilerplate everywhere
def pytest_collection_modifyitems(items: list[pytest.Function]) -> None:
    pytest_asyncio_tests = (item for item in items if is_async_test(item))
    session_scope_marker = pytest.mark.asyncio(loop_scope="session")
    for async_test in pytest_asyncio_tests:
        async_test.add_marker(session_scope_marker, append=False)

    # We skip tests that use both the aiohttp client and respx_mock as respx_mock
    # doesn't support custom transports.
    for item in items:
        if "async_client" not in item.fixturenames or "respx_mock" not in item.fixturenames:
            continue

        if not hasattr(item, "callspec"):
            continue

        async_client_param = item.callspec.params.get("async_client")
        if is_dict(async_client_param) and async_client_param.get("http_client") == "aiohttp":
            item.add_marker(pytest.mark.skip(reason="aiohttp client is not compatible with respx_mock"))


base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")

api_key = "my-anthropic-api-key"


@pytest.fixture(scope="session", autouse=True)
def without_ambient_environment(request: FixtureRequest) -> Iterator[None]:
    """Removes the variables and hides the AWS config files that the clients read, so that the settings of this
    machine cannot change a result."""
    with pytest.MonkeyPatch.context() as monkeypatch:
        # A live or a recording run sends real requests, which need the real settings.
        if os.environ.get("ANTHROPIC_LIVE") != "1" and not request.config.getoption("--http-record"):
            for name in list(os.environ):
                if name.startswith(("ANTHROPIC_", "AWS_")):
                    monkeypatch.delenv(name)

            monkeypatch.setenv("AWS_CONFIG_FILE", os.devnull)
            monkeypatch.setenv("AWS_SHARED_CREDENTIALS_FILE", os.devnull)

        yield


@pytest.fixture(scope="session")
def client(request: FixtureRequest) -> Iterator[Anthropic]:
    strict = getattr(request, "param", True)
    if not isinstance(strict, bool):
        raise TypeError(f"Unexpected fixture parameter type {type(strict)}, expected {bool}")

    with Anthropic(base_url=base_url, api_key=api_key, _strict_response_validation=strict) as client:
        yield client


@pytest.fixture
def http_snapshot_serializer_options() -> SnapshotSerializerOptions:
    return SnapshotSerializerOptions(
        exclude_response_headers=SNAPSHOT_RESPONSE_HEADERS_EXCLUDE,
        exclude_request_headers=SNAPSHOT_REQUEST_HEADERS_EXCLUDE,
        include_request=True,
    )


@pytest.fixture(scope="function")
def snapshot_client(
    is_recording: bool,
    http_snapshot_serializer_options: SnapshotSerializerOptions,
    http_snapshot: inline_snapshot.Snapshot[Any],
) -> Iterator[Anthropic]:
    with HttpxSyncSnapshotClient(
        http_snapshot, is_recording, serializer_options=http_snapshot_serializer_options
    ) as snapshot_client:
        with Anthropic(http_client=snapshot_client, api_key=None if is_recording else api_key) as client:
            yield client


@pytest.fixture(scope="function")
async def async_snapshot_client(
    is_recording: bool,
    http_snapshot_serializer_options: SnapshotSerializerOptions,
    http_snapshot: inline_snapshot.Snapshot[Any],
) -> AsyncIterator[AsyncAnthropic]:
    async with HttpxAsyncSnapshotClient(
        http_snapshot, is_recording, serializer_options=http_snapshot_serializer_options
    ) as snapshot_client:
        client = AsyncAnthropic(http_client=snapshot_client, api_key=None if is_recording else api_key)
        yield client


@pytest.fixture(scope="session")
async def async_client(request: FixtureRequest) -> AsyncIterator[AsyncAnthropic]:
    param = getattr(request, "param", True)

    # defaults
    strict = True
    http_client: None | httpx2.AsyncClient = None

    if isinstance(param, bool):
        strict = param
    elif is_dict(param):
        strict = param.get("strict", True)
        assert isinstance(strict, bool)

        http_client_type = param.get("http_client", "httpx")
        if http_client_type == "aiohttp":
            http_client = DefaultAioHttpClient()
    else:
        raise TypeError(f"Unexpected fixture parameter type {type(param)}, expected bool or dict")

    async with AsyncAnthropic(
        base_url=base_url, api_key=api_key, _strict_response_validation=strict, http_client=http_client
    ) as client:
        yield client
