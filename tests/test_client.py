from __future__ import annotations

import gc
import os
import sys
import copy
import json
import time
import zlib
import errno
import select
import signal
import socket
import asyncio
import inspect
import threading
import traceback
import dataclasses
import tracemalloc
from typing import Any, Type, Union, TypeVar, Callable, Iterable, Iterator, Optional, Coroutine, cast
from pathlib import Path
from datetime import date, datetime, timezone
from typing_extensions import Literal, AsyncIterator, override

import httpx2
import pytest
from respx import MockRouter
from pydantic import ValidationError

from anthropic import Anthropic, AsyncAnthropic, DefaultAioHttpClient
from anthropic._types import Omit, Headers, Timeout, NotGiven, not_given
from anthropic._utils import asyncify
from anthropic._models import BaseModel, FinalRequestOptions
from anthropic._request import APIRequest
from anthropic._response import APIResponse, AsyncAPIResponse
from anthropic._streaming import Stream, AsyncStream
from anthropic._exceptions import (
    APIStatusError,
    RetryableError,
    APITimeoutError,
    APIConnectionError,
    APIResponseValidationError,
)
from anthropic._middleware import CallNext, AsyncCallNext
from anthropic._base_client import (
    DEFAULT_TIMEOUT,
    HTTPX_DEFAULT_TIMEOUT,
    BaseClient,
    OtherPlatform,
    RequestOptions,
    DefaultHttpxClient,
    DefaultAsyncHttpxClient,
    get_platform,
    get_architecture,
    errors_not_to_retry,
    make_request_options,
)

from .utils import update_env

T = TypeVar("T")
base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")
api_key = "my-anthropic-api-key"


def _get_params(client: BaseClient[Any, Any]) -> dict[str, str]:
    request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
    url = httpx2.URL(request.url)
    return dict(url.params)


def _low_retry_timeout(*_args: Any, **_kwargs: Any) -> float:
    return 0.001


def mirror_request_content(request: httpx2.Request) -> httpx2.Response:
    return httpx2.Response(200, content=request.content)


def transport_that_raises(error: Exception) -> httpx2.MockTransport:
    def handler(_request: httpx2.Request) -> httpx2.Response:
        raise error

    return httpx2.MockTransport(handler)


# note: we can't use the httpx2.MockTransport class as it consumes the request
#       body itself, which means we can't test that the body is read lazily
class MockTransport(httpx2.BaseTransport, httpx2.AsyncBaseTransport):
    def __init__(
        self,
        handler: Callable[[httpx2.Request], httpx2.Response]
        | Callable[[httpx2.Request], Coroutine[Any, Any, httpx2.Response]],
    ) -> None:
        self.handler = handler

    @override
    def handle_request(
        self,
        request: httpx2.Request,
    ) -> httpx2.Response:
        assert not inspect.iscoroutinefunction(self.handler), "handler must not be a coroutine function"
        assert inspect.isfunction(self.handler), "handler must be a function"
        return self.handler(request)

    @override
    async def handle_async_request(
        self,
        request: httpx2.Request,
    ) -> httpx2.Response:
        assert inspect.iscoroutinefunction(self.handler), "handler must be a coroutine function"
        return await self.handler(request)


@dataclasses.dataclass
class Counter:
    value: int = 0


class DroppedBody(httpx2.SyncByteStream, httpx2.AsyncByteStream):
    """A response body whose read fails part-way through."""

    def __init__(self, error: Exception) -> None:
        self.error = error

    @override
    def __iter__(self) -> Iterator[bytes]:
        yield b"{"
        raise self.error

    @override
    async def __aiter__(self) -> AsyncIterator[bytes]:
        yield b"{"
        raise self.error


def _make_sync_iterator(iterable: Iterable[T], counter: Optional[Counter] = None) -> Iterator[T]:
    for item in iterable:
        if counter:
            counter.value += 1
        yield item


async def _make_async_iterator(iterable: Iterable[T], counter: Optional[Counter] = None) -> AsyncIterator[T]:
    for item in iterable:
        if counter:
            counter.value += 1
        yield item


def _get_open_connections(client: Anthropic | AsyncAnthropic) -> int:
    transport = client._client._transport
    assert isinstance(transport, httpx2.HTTPTransport) or isinstance(transport, httpx2.AsyncHTTPTransport)

    pool = transport._pool
    return len(pool._requests)


@pytest.mark.parametrize("status_code", [400, 401, 403, 404, 409, 413, 422, 429, 500, 503, 529])
def test_make_status_error_sync_async_parity(status_code: int) -> None:
    # Anthropic._make_status_error and AsyncAnthropic._make_status_error are
    # separate manually-maintained copies; this guards against them drifting.
    sync_client = Anthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True)
    async_client = AsyncAnthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True)
    response = httpx2.Response(status_code, request=httpx2.Request("GET", "/"))

    sync_err = sync_client._make_status_error("msg", body=None, response=response)
    async_err = async_client._make_status_error("msg", body=None, response=response)

    assert type(sync_err) is type(async_err), (
        f"sync returned {type(sync_err).__name__}, async returned {type(async_err).__name__}"
    )


@pytest.mark.parametrize("client_cls", [DefaultHttpxClient, DefaultAsyncHttpxClient])
@pytest.mark.parametrize(
    ("kwargs", "env", "expected_proxy_host"),
    [
        ({}, {"HTTPS_PROXY": "http://env.proxy"}, b"env.proxy"),
        ({}, {"HTTPS_PROXY": "http://env.proxy", "NO_PROXY": "api.anthropic.com"}, None),
        ({"trust_env": True}, {"HTTPS_PROXY": "http://env.proxy"}, b"env.proxy"),
        ({"trust_env": False}, {"HTTPS_PROXY": "http://env.proxy"}, None),
        ({"proxy": "http://arg.proxy"}, {}, b"arg.proxy"),
        ({"proxy": "http://arg.proxy"}, {"HTTPS_PROXY": "http://env.proxy"}, b"arg.proxy"),
        ({"proxy": "http://arg.proxy"}, {"ALL_PROXY": "http://env.proxy"}, b"arg.proxy"),
        ({"proxy": "http://arg.proxy"}, {"NO_PROXY": "api.anthropic.com"}, b"arg.proxy"),
        ({"proxy": "http://arg.proxy", "mounts": {"all://": None}}, {}, None),
    ],
    ids=str,
)
def test_default_client_proxy_arguments_beat_environment(
    client_cls: type[httpx2.Client] | type[httpx2.AsyncClient],
    kwargs: dict[str, Any],
    env: dict[str, str],
    expected_proxy_host: bytes | None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY"):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.lower(), raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)

    transport = client_cls(**kwargs)._transport_for_url(httpx2.URL("https://api.anthropic.com"))
    assert isinstance(transport, (httpx2.HTTPTransport, httpx2.AsyncHTTPTransport))

    proxy_url = getattr(transport._pool, "_proxy_url", None)
    assert (None if proxy_url is None else proxy_url.host) == expected_proxy_host
    assert (socket.SOL_SOCKET, socket.SO_KEEPALIVE, True) in (transport._pool._socket_options or ())


@pytest.mark.parametrize("async_mode", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize(
    ("custom_base_url", "relative_url", "params", "expected_url"),
    [
        (
            "https://proxy.example/prefix?tenant=acme",
            "/v1/messages",
            None,
            "https://proxy.example/prefix/v1/messages?tenant=acme",
        ),
        (
            "https://proxy.example/prefix/?tenant=acme",
            "/v1/messages",
            None,
            "https://proxy.example/prefix/v1/messages?tenant=acme",
        ),
        (
            "https://proxy.example/prefix?target=route/",
            "/v1/messages",
            None,
            "https://proxy.example/prefix/v1/messages?target=route/",
        ),
        (
            "https://proxy.example/prefix%2Fid?tenant=a%2Fb",
            "/v1/messages",
            None,
            "https://proxy.example/prefix%2Fid/v1/messages?tenant=a%2Fb",
        ),
        (
            "https://proxy.example/prefix?tenant=acme",
            "/v1/messages?after=m1",
            None,
            "https://proxy.example/prefix/v1/messages?tenant=acme&after=m1",
        ),
        (
            "https://proxy.example/prefix?tag=a&tag=b",
            "/v1/messages?tag=c",
            None,
            "https://proxy.example/prefix/v1/messages?tag=a&tag=b&tag=c",
        ),
        (
            "https://proxy.example/prefix?tenant=acme",
            "/v1/messages?after=m1",
            {"limit": "5"},
            "https://proxy.example/prefix/v1/messages?tenant=acme&after=m1&limit=5",
        ),
        (
            "https://proxy.example/prefix?tenant=acme",
            "/v1/messages",
            {"tenant": "call"},
            "https://proxy.example/prefix/v1/messages?tenant=call",
        ),
        (
            "https://proxy.example/prefix",
            "/v1/messages?after=m1",
            None,
            "https://proxy.example/prefix/v1/messages?after=m1",
        ),
        (
            "https://proxy.example/prefix?tenant=acme",
            "https://other.example/v1/messages?own=value",
            None,
            "https://other.example/v1/messages?own=value",
        ),
    ],
)
async def test_base_url_query_paths(
    async_mode: bool,
    custom_base_url: str,
    relative_url: str,
    params: dict[str, str] | None,
    expected_url: str,
) -> None:
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json={"ok": True})

    transport = httpx2.MockTransport(handler)
    if async_mode:
        async with AsyncAnthropic(
            api_key=api_key,
            base_url=custom_base_url,
            http_client=httpx2.AsyncClient(transport=transport),
        ) as async_sdk:
            await async_sdk.get(
                relative_url, cast_to=httpx2.Response, options={"params": params} if params is not None else {}
            )
    else:
        with Anthropic(
            api_key=api_key,
            base_url=custom_base_url,
            http_client=httpx2.Client(transport=transport),
        ) as sync_sdk:
            sync_sdk.get(
                relative_url, cast_to=httpx2.Response, options={"params": params} if params is not None else {}
            )

    assert len(requests) == 1
    assert str(requests[0].url) == expected_url


class TestAnthropic:
    @pytest.mark.respx(base_url=base_url)
    def test_user_profile_id_header(self, respx_mock: MockRouter, client: Anthropic) -> None:
        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200, json={}))

        client.messages.with_raw_response.create(
            max_tokens=16,
            messages=[{"role": "user", "content": "Hello"}],
            model="claude",
            user_profile_id="uprof_test",
        )

        request = respx_mock.calls.last.request
        assert request.headers["anthropic-user-profile-id"] == "uprof_test"
        assert "user_profile_id" not in json.loads(request.content)

    @pytest.mark.respx(base_url=base_url)
    def test_raw_response(self, respx_mock: MockRouter, client: Anthropic) -> None:
        respx_mock.post("/foo").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

        response = client.post("/foo", cast_to=httpx2.Response)
        assert response.status_code == 200
        assert isinstance(response, httpx2.Response)
        assert response.json() == {"foo": "bar"}

    @pytest.mark.respx(base_url=base_url)
    def test_raw_response_for_binary(self, respx_mock: MockRouter, client: Anthropic) -> None:
        respx_mock.post("/foo").mock(
            return_value=httpx2.Response(200, headers={"Content-Type": "application/binary"}, content='{"foo": "bar"}')
        )

        response = client.post("/foo", cast_to=httpx2.Response)
        assert response.status_code == 200
        assert isinstance(response, httpx2.Response)
        assert response.json() == {"foo": "bar"}

    def test_copy(self, client: Anthropic) -> None:
        copied = client.copy()
        assert id(copied) != id(client)

        copied = client.copy(api_key="another my-anthropic-api-key")
        assert copied.api_key == "another my-anthropic-api-key"
        assert client.api_key == "my-anthropic-api-key"

    def test_copy_default_options(self, client: Anthropic) -> None:
        # options that have a default are overridden correctly
        copied = client.copy(max_retries=7)
        assert copied.max_retries == 7
        assert client.max_retries == 2

        copied2 = copied.copy(max_retries=6)
        assert copied2.max_retries == 6
        assert copied.max_retries == 7

        # timeout
        assert isinstance(client.timeout, httpx2.Timeout)
        copied = client.copy(timeout=None)
        assert copied.timeout is None
        assert isinstance(client.timeout, httpx2.Timeout)

    def test_copy_default_headers(self) -> None:
        client = Anthropic(
            base_url=base_url, api_key=api_key, _strict_response_validation=True, default_headers={"X-Foo": "bar"}
        )
        assert client.default_headers["X-Foo"] == "bar"

        # does not override the already given value when not specified
        copied = client.copy()
        assert copied.default_headers["X-Foo"] == "bar"

        # merges already given headers
        copied = client.copy(default_headers={"X-Bar": "stainless"})
        assert copied.default_headers["X-Foo"] == "bar"
        assert copied.default_headers["X-Bar"] == "stainless"

        # uses new values for any already given headers
        copied = client.copy(default_headers={"X-Foo": "stainless"})
        assert copied.default_headers["X-Foo"] == "stainless"

        # set_default_headers

        # completely overrides already set values
        copied = client.copy(set_default_headers={})
        assert copied.default_headers.get("X-Foo") is None

        copied = client.copy(set_default_headers={"X-Bar": "Robert"})
        assert copied.default_headers["X-Bar"] == "Robert"

        with pytest.raises(
            ValueError,
            match="`default_headers` and `set_default_headers` arguments are mutually exclusive",
        ):
            client.copy(set_default_headers={}, default_headers={"X-Foo": "Bar"})
        client.close()

    def test_copy_default_query(self) -> None:
        client = Anthropic(
            base_url=base_url, api_key=api_key, _strict_response_validation=True, default_query={"foo": "bar"}
        )
        assert _get_params(client)["foo"] == "bar"

        # does not override the already given value when not specified
        copied = client.copy()
        assert _get_params(copied)["foo"] == "bar"

        # merges already given params
        copied = client.copy(default_query={"bar": "stainless"})
        params = _get_params(copied)
        assert params["foo"] == "bar"
        assert params["bar"] == "stainless"

        # uses new values for any already given headers
        copied = client.copy(default_query={"foo": "stainless"})
        assert _get_params(copied)["foo"] == "stainless"

        # set_default_query

        # completely overrides already set values
        copied = client.copy(set_default_query={})
        assert _get_params(copied) == {}

        copied = client.copy(set_default_query={"bar": "Robert"})
        assert _get_params(copied)["bar"] == "Robert"

        with pytest.raises(
            ValueError,
            match="`default_query` and `set_default_query` arguments are mutually exclusive",
        ):
            client.copy(set_default_query={}, default_query={"foo": "Bar"})

        client.close()

    def test_copy_signature(self, client: Anthropic) -> None:
        # ensure the same parameters that can be passed to the client are defined in the `.copy()` method
        init_signature = inspect.signature(
            # mypy doesn't like that we access the `__init__` property.
            client.__init__,  # type: ignore[misc]
        )
        copy_signature = inspect.signature(client.copy)
        exclude_params = {"transport", "proxies", "_strict_response_validation", "_token_cache"}

        for name in init_signature.parameters.keys():
            if name in exclude_params:
                continue

            copy_param = copy_signature.parameters.get(name)
            assert copy_param is not None, f"copy() signature is missing the {name} param"

    @pytest.mark.skipif(sys.version_info >= (3, 10), reason="fails because of a memory leak that started from 3.12")
    def test_copy_build_request(self, client: Anthropic) -> None:
        options = FinalRequestOptions(method="get", url="/foo")

        def build_request(options: FinalRequestOptions) -> None:
            client_copy = client.copy()
            client_copy._build_request(options)

        # ensure that the machinery is warmed up before tracing starts.
        build_request(options)
        gc.collect()

        tracemalloc.start(1000)

        snapshot_before = tracemalloc.take_snapshot()

        ITERATIONS = 10
        for _ in range(ITERATIONS):
            build_request(options)

        gc.collect()
        snapshot_after = tracemalloc.take_snapshot()

        tracemalloc.stop()

        def add_leak(leaks: list[tracemalloc.StatisticDiff], diff: tracemalloc.StatisticDiff) -> None:
            if diff.count == 0:
                # Avoid false positives by considering only leaks (i.e. allocations that persist).
                return

            if diff.count % ITERATIONS != 0:
                # Avoid false positives by considering only leaks that appear per iteration.
                return

            for frame in diff.traceback:
                if any(
                    frame.filename.endswith(fragment)
                    for fragment in [
                        # to_raw_response_wrapper leaks through the @functools.wraps() decorator.
                        #
                        # removing the decorator fixes the leak for reasons we don't understand.
                        "anthropic/_response.py",
                        # pydantic.BaseModel.model_dump || pydantic.BaseModel.dict leak memory for some reason.
                        "anthropic/_compat.py",
                        # Standard library leaks we don't care about.
                        "/logging/__init__.py",
                    ]
                ):
                    return

            leaks.append(diff)

        leaks: list[tracemalloc.StatisticDiff] = []
        for diff in snapshot_after.compare_to(snapshot_before, "traceback"):
            add_leak(leaks, diff)
        if leaks:
            for leak in leaks:
                print("MEMORY LEAK:", leak)
                for frame in leak.traceback:
                    print(frame)
            raise AssertionError()

    def test_request_timeout(self, client: Anthropic) -> None:
        request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
        timeout = httpx2.Timeout(**request.extensions["timeout"])  # type: ignore
        assert timeout == DEFAULT_TIMEOUT

        request = client._build_request(FinalRequestOptions(method="get", url="/foo", timeout=httpx2.Timeout(100.0)))
        timeout = httpx2.Timeout(**request.extensions["timeout"])  # type: ignore
        assert timeout == httpx2.Timeout(100.0)

    def test_client_timeout_option(self) -> None:
        client = Anthropic(
            base_url=base_url, api_key=api_key, _strict_response_validation=True, timeout=httpx2.Timeout(0)
        )

        request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
        timeout = httpx2.Timeout(**request.extensions["timeout"])  # type: ignore
        assert timeout == httpx2.Timeout(0)

        client.close()

    def test_http_client_timeout_option(self) -> None:
        # custom timeout given to the httpx client should be used
        with httpx2.Client(timeout=None) as http_client:
            client = Anthropic(
                base_url=base_url, api_key=api_key, _strict_response_validation=True, http_client=http_client
            )

            request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
            timeout = httpx2.Timeout(**request.extensions["timeout"])  # type: ignore
            assert timeout == httpx2.Timeout(None)

            client.close()

        # no timeout given to the httpx client should not use the httpx default
        with httpx2.Client() as http_client:
            client = Anthropic(
                base_url=base_url, api_key=api_key, _strict_response_validation=True, http_client=http_client
            )

            request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
            timeout = httpx2.Timeout(**request.extensions["timeout"])  # type: ignore
            assert timeout == DEFAULT_TIMEOUT

            client.close()

        # explicitly passing the default timeout currently results in it being ignored
        with httpx2.Client(timeout=HTTPX_DEFAULT_TIMEOUT) as http_client:
            client = Anthropic(
                base_url=base_url, api_key=api_key, _strict_response_validation=True, http_client=http_client
            )

            request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
            timeout = httpx2.Timeout(**request.extensions["timeout"])  # type: ignore
            assert timeout == DEFAULT_TIMEOUT  # our default

            client.close()

    @pytest.mark.respx(base_url=base_url)
    @pytest.mark.parametrize(
        ("timeout", "assigned", "copy_options", "expected"),
        [
            pytest.param(not_given, not_given, None, 600, id="unset"),
            pytest.param(DEFAULT_TIMEOUT, not_given, None, DEFAULT_TIMEOUT.read, id="set to the default"),
            pytest.param(30, not_given, None, 30, id="set"),
            pytest.param(None, not_given, None, None, id="set to none"),
            pytest.param(not_given, not_given, {"max_retries": 1}, 600, id="copy of unset"),
            pytest.param(DEFAULT_TIMEOUT, not_given, {"max_retries": 1}, DEFAULT_TIMEOUT.read, id="copy of set"),
            pytest.param(not_given, not_given, {"timeout": DEFAULT_TIMEOUT}, DEFAULT_TIMEOUT.read, id="copy that sets"),
            pytest.param(not_given, DEFAULT_TIMEOUT, None, DEFAULT_TIMEOUT.read, id="assigned the default"),
            pytest.param(not_given, 30, None, 30, id="assigned"),
            pytest.param(not_given, DEFAULT_TIMEOUT, {"max_retries": 1}, DEFAULT_TIMEOUT.read, id="copy of assigned"),
        ],
    )
    def test_method_default_timeout(
        self,
        respx_mock: MockRouter,
        timeout: float | Timeout | None | NotGiven,
        assigned: float | Timeout | None | NotGiven,
        copy_options: dict[str, Any] | None,
        expected: float | None,
    ) -> None:
        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200))
        client = Anthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True, timeout=timeout)
        if not isinstance(assigned, NotGiven):
            client.timeout = assigned
        if copy_options is not None:
            client = client.with_options(**copy_options)

        response = client.messages.with_raw_response.create(
            max_tokens=1024,
            messages=[
                {
                    "content": "Hello, world",
                    "role": "user",
                }
            ],
            model="claude-opus-5-5",
        )

        assert response.http_request.extensions["timeout"]["read"] == expected

        client.close()

    @pytest.mark.respx(base_url=base_url)
    @pytest.mark.parametrize("timeout", [not_given, 30], ids=["unset", "set"])
    def test_method_default_timeout_request_option(self, respx_mock: MockRouter, timeout: float | NotGiven) -> None:
        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200))
        client = Anthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True, timeout=timeout)

        response = client.messages.with_raw_response.create(
            max_tokens=1024,
            messages=[
                {
                    "content": "Hello, world",
                    "role": "user",
                }
            ],
            model="claude-opus-5-5",
            timeout=7,
        )

        assert response.http_request.extensions["timeout"]["read"] == 7

        client.close()

    @pytest.mark.respx(base_url=base_url)
    def test_method_default_timeout_http_client_option(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200))
        with httpx2.Client(timeout=30) as http_client:
            client = Anthropic(
                base_url=base_url, api_key=api_key, _strict_response_validation=True, http_client=http_client
            )

            response = client.messages.with_raw_response.create(
                max_tokens=1024,
                messages=[
                    {
                        "content": "Hello, world",
                        "role": "user",
                    }
                ],
                model="claude-opus-5-5",
            )

        assert response.http_request.extensions["timeout"]["read"] == 30

    @pytest.mark.respx(base_url=base_url)
    @pytest.mark.parametrize(
        ("timeout", "options", "expected"),
        [
            pytest.param(not_given, {}, 300, id="unset"),
            pytest.param(30, {}, 30, id="set on the client"),
            pytest.param(DEFAULT_TIMEOUT, {}, DEFAULT_TIMEOUT.read, id="set to the default"),
            pytest.param(not_given, {"timeout": 30}, 30, id="set on the request"),
        ],
    )
    def test_default_stream_idle_timeout(
        self, respx_mock: MockRouter, timeout: float | Timeout | NotGiven, options: RequestOptions, expected: float
    ) -> None:
        respx_mock.get("/foo").mock(return_value=httpx2.Response(200))
        client = Anthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True, timeout=timeout)

        stream = client.get("/foo", cast_to=object, stream=True, stream_cls=Stream[object], options=options)

        assert stream.response.request.extensions["timeout"]["read"] == expected

        stream.close()
        client.close()

    def test_silent_stream_times_out(self, client: Anthropic, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr("anthropic._base_client.DEFAULT_STREAM_IDLE_TIMEOUT", 0.1)

        def serve() -> None:
            connection, _ = server.accept()
            with connection:
                connection.recv(65536)
                time.sleep(0.3)
                connection.sendall(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n")
                select.select([connection], [], [], 5)

        with socket.create_server(("127.0.0.1", 0)) as server:
            port = server.getsockname()[1]
            thread = threading.Thread(target=serve, daemon=True)
            thread.start()

            stream = client.with_options(base_url=f"http://127.0.0.1:{port}", max_retries=0).get(
                "/foo", cast_to=object, stream=True, stream_cls=Stream[object]
            )

            with pytest.raises(APITimeoutError):
                for _ in stream:
                    pass

            thread.join()

    async def test_invalid_http_client(self) -> None:
        with pytest.raises(TypeError, match="Invalid `http_client` arg"):
            async with httpx2.AsyncClient() as http_client:
                Anthropic(
                    base_url=base_url,
                    api_key=api_key,
                    _strict_response_validation=True,
                    http_client=cast(Any, http_client),
                )

    def test_httpx_objects_rejected(self, client: Anthropic) -> None:
        # `import httpx` resolves to `httpx2` in this test suite, so fake the `httpx` classes
        class Timeout:
            __module__ = "httpx"

        class HTTPTransport:
            __module__ = "httpx._transports.default"

        class Client:
            __module__ = "httpx"

        class MyClient(Client):
            pass

        timeout: Any = Timeout()
        transport: Any = HTTPTransport()
        http_client: Any = MyClient()

        with pytest.raises(TypeError, match="Use `httpx2.Client` instead"):
            Anthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True, http_client=http_client)

        with pytest.raises(TypeError, match="Use `httpx2.Timeout` instead"):
            Anthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True, timeout=timeout)

        with pytest.raises(TypeError, match="Use `httpx2.Timeout` instead"):
            client.post("/foo", cast_to=httpx2.Response, options={"timeout": timeout})

        with pytest.raises(TypeError, match="Use `httpx2.HTTPTransport` instead"):
            DefaultHttpxClient(transport=transport)

    def test_default_headers_option(self) -> None:
        test_client = Anthropic(
            base_url=base_url, api_key=api_key, _strict_response_validation=True, default_headers={"X-Foo": "bar"}
        )
        request = test_client._build_request(FinalRequestOptions(method="get", url="/foo"))
        assert request.headers.get("x-foo") == "bar"
        assert request.headers.get("x-stainless-lang") == "python"

        test_client2 = Anthropic(
            base_url=base_url,
            api_key=api_key,
            _strict_response_validation=True,
            default_headers={
                "X-Foo": "stainless",
                "X-Stainless-Lang": "my-overriding-header",
            },
        )
        request = test_client2._build_request(FinalRequestOptions(method="get", url="/foo"))
        assert request.headers.get("x-foo") == "stainless"
        assert request.headers.get("x-stainless-lang") == "my-overriding-header"

        test_client.close()
        test_client2.close()

    def test_validate_headers(self) -> None:
        client = Anthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True)
        request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
        assert request.headers.get("Authorization") == f"Bearer {api_key}"

        def no_default_credentials(**_kwargs: object) -> None:
            return None

        with pytest.MonkeyPatch.context() as monkeypatch:
            monkeypatch.setattr("anthropic._client.default_credentials", no_default_credentials)
            with update_env(**{"ANTHROPIC_API_KEY": Omit()}):
                client2 = Anthropic(base_url=base_url, api_key=None, _strict_response_validation=True)

        with pytest.raises(
            TypeError,
            match="Could not resolve authentication method. Expected one of api_key, auth_token, or credentials to be set. Or for the `Authorization` header to be explicitly omitted",
        ):
            client2._build_request(FinalRequestOptions(method="get", url="/foo"))

        request2 = client2._build_request(
            FinalRequestOptions(method="get", url="/foo", headers={"Authorization": Omit()})
        )
        assert request2.headers.get("Authorization") is None
        request3 = client2._build_request(
            FinalRequestOptions(method="get", url="/foo", headers={"authorization": Omit()})
        )
        assert request3.headers.get("Authorization") is None
        request4 = client2._build_request(
            FinalRequestOptions(method="get", url="/foo", headers={"authorization": "from-header"})
        )
        assert request4.headers.get_list("Authorization") == ["from-header"]

    def test_default_headers_case_insensitive(self) -> None:
        # replaces the SDK's own `User-Agent` rather than being sent next to it
        test_client = Anthropic(
            base_url=base_url,
            api_key=api_key,
            _strict_response_validation=True,
            default_headers={"user-agent": "my-app/1.0"},
        )
        request = test_client._build_request(FinalRequestOptions(method="get", url="/foo"))
        assert request.headers.get_list("user-agent") == ["my-app/1.0"]

        test_client.close()

    def test_extra_headers_case_insensitive(self, client: Anthropic) -> None:
        request = client.with_options(default_headers={"X-Foo": "client"})._build_request(
            FinalRequestOptions(method="post", url="/foo", **make_request_options(extra_headers={"x-foo": "request"}))
        )
        assert request.headers.get_list("x-foo") == ["request"]

    def test_omit_headers_case_insensitive(self, client: Anthropic) -> None:
        request = client.with_options(default_headers={"X-Foo": "bar"})._build_request(
            FinalRequestOptions(method="post", url="/foo", **make_request_options(extra_headers={"x-foo": Omit()}))
        )
        assert "x-foo" not in request.headers

        request = client.with_options(default_headers=cast("dict[str, str]", {"X-FOO": Omit()}))._build_request(
            FinalRequestOptions(method="post", url="/foo")
        )
        assert "x-foo" not in request.headers

        request = client._build_request(
            FinalRequestOptions(
                method="post", url="/foo", **make_request_options(extra_headers={"X-STAINLESS-LANG": Omit()})
            )
        )
        assert "x-stainless-lang" not in request.headers

        # request-time SDK headers sit in the lowest layer too, so a client-level `Omit()` also removes them
        request = client.with_options(
            default_headers=cast("dict[str, str]", {"X-Stainless-Retry-Count": Omit()})
        )._build_request(FinalRequestOptions(method="post", url="/foo"))
        assert "x-stainless-retry-count" not in request.headers

    def test_with_options_headers_case_insensitive(self, client: Anthropic) -> None:
        copied = client.with_options(default_headers={"X-Foo": "one"}).with_options(default_headers={"x-foo": "two"})
        request = copied._build_request(FinalRequestOptions(method="get", url="/foo"))
        assert request.headers.get_list("x-foo") == ["two"]
        assert copied.default_headers["x-foo"] == "two"
        assert "X-Foo" not in copied.default_headers

    def test_multipart_content_type_case_insensitive(self, client: Anthropic) -> None:
        request = client._build_request(
            FinalRequestOptions.construct(
                method="post",
                url="/foo",
                headers={"content-type": "Multipart/Form-Data"},
                json_data={"foo": "bar"},
                files=[("file", ("foo.txt", b"hello world"))],
            )
        )
        content_types = request.headers.get_list("content-type")
        assert len(content_types) == 1, content_types
        assert content_types[0].startswith("multipart/form-data; boundary=")
        assert b'name="foo"' in request.read()

    def test_default_query_option(self) -> None:
        client = Anthropic(
            base_url=base_url, api_key=api_key, _strict_response_validation=True, default_query={"query_param": "bar"}
        )
        request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
        url = httpx2.URL(request.url)
        assert dict(url.params) == {"query_param": "bar"}

        request = client._build_request(
            FinalRequestOptions(
                method="get",
                url="/foo",
                params={"foo": "baz", "query_param": "overridden"},
            )
        )
        url = httpx2.URL(request.url)
        assert dict(url.params) == {"foo": "baz", "query_param": "overridden"}

        client.close()

    def test_hardcoded_query_params_in_url(self, client: Anthropic) -> None:
        request = client._build_request(FinalRequestOptions(method="get", url="/foo?beta=true"))
        url = httpx2.URL(request.url)
        assert dict(url.params) == {"beta": "true"}

        request = client._build_request(
            FinalRequestOptions(
                method="get",
                url="/foo?beta=true",
                params={"limit": "10", "page": "abc"},
            )
        )
        url = httpx2.URL(request.url)
        assert dict(url.params) == {"beta": "true", "limit": "10", "page": "abc"}

        request = client._build_request(
            FinalRequestOptions(
                method="get",
                url="/files/a%2Fb?beta=true",
                params={"limit": "10"},
            )
        )
        assert request.url.raw_path == b"/files/a%2Fb?beta=true&limit=10"

    def test_request_extra_json(self, client: Anthropic) -> None:
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                json_data={"foo": "bar"},
                extra_json={"baz": False},
            ),
        )
        data = json.loads(request.content.decode("utf-8"))
        assert data == {"foo": "bar", "baz": False}

        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                extra_json={"baz": False},
            ),
        )
        data = json.loads(request.content.decode("utf-8"))
        assert data == {"baz": False}

        # `extra_json` takes priority over `json_data` when keys clash
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                json_data={"foo": "bar", "baz": True},
                extra_json={"baz": None},
            ),
        )
        data = json.loads(request.content.decode("utf-8"))
        assert data == {"foo": "bar", "baz": None}

    @pytest.mark.respx(base_url=base_url)
    def test_request_extra_json_merged_before_prepare_options(self, respx_mock: MockRouter) -> None:
        # client hooks (e.g. a `_prepare_options` that derives the URL from the body) see the body with `extra_body` applied
        seen: list[FinalRequestOptions] = []

        class Client(Anthropic):
            @override
            def _prepare_options(self, options: FinalRequestOptions) -> FinalRequestOptions:
                seen.append(copy.deepcopy(options))
                return super()._prepare_options(options)

        respx_mock.post("/foo").mock(return_value=httpx2.Response(200, json={}))
        client = Client(base_url=base_url, api_key=api_key, _strict_response_validation=True)

        response = client.post(
            "/foo",
            cast_to=httpx2.Response,
            body={"foo": "bar", "baz": True},
            options=make_request_options(extra_body={"baz": None}),
        )

        assert len(seen) == 1
        assert seen[0].json_data == {"foo": "bar", "baz": None}
        assert seen[0].extra_json is None
        assert json.loads(response.request.content) == {"foo": "bar", "baz": None}

    @pytest.mark.respx(base_url=base_url)
    def test_request_data_prepared_before_prepare_options(
        self, respx_mock: MockRouter, client: Anthropic, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # client hooks see the data as it is sent: files read, omitted keys dropped, iterables materialised, dates formatted
        seen: list[FinalRequestOptions] = []
        prepare_options = client._prepare_options

        def record(options: FinalRequestOptions) -> FinalRequestOptions:
            seen.append(copy.deepcopy(options))
            return prepare_options(options)

        monkeypatch.setattr(client, "_prepare_options", record)
        respx_mock.post("/foo").mock(return_value=httpx2.Response(200, json={}))
        monkeypatch.setattr("anthropic._utils._prepare.FILE_INPUT_MARKERS", (("type", "base64", "data"),))
        path = tmp_path / "file.bin"
        path.write_bytes(b"Hello")

        client.post(
            "/foo",
            cast_to=httpx2.Response,
            body={
                "source": {"type": "base64", "data": path},
                "dropped": Omit(),
                "at": datetime(2024, 1, 2, 3, 4, 5, tzinfo=timezone.utc),
            },
            options=make_request_options(
                query={"since": datetime(2024, 1, 2, 3, 4, 5)},
                extra_body={"baz": (1, 2), "on": date(2024, 1, 2)},
                extra_query={"filter": {"q": Omit(), "r": 1}},
            ),
        )

        assert len(seen) == 1
        assert seen[0].json_data == {
            "source": {"type": "base64", "data": "SGVsbG8="},
            "at": "2024-01-02T03:04:05+00:00",
            "baz": [1, 2],
            "on": "2024-01-02",
        }
        assert seen[0].params == {"since": "2024-01-02T03:04:05", "filter": {"r": 1}}

    @pytest.mark.respx(base_url=base_url)
    def test_request_does_not_modify_the_options_it_is_given(self, respx_mock: MockRouter, client: Anthropic) -> None:
        respx_mock.post("/foo").mock(return_value=httpx2.Response(200, json={}))
        options = FinalRequestOptions.construct(
            method="post",
            url="/foo",
            json_data={"foo": "bar", "at": datetime(2024, 1, 2, 3, 4, 5, tzinfo=timezone.utc)},
            extra_json={"baz": (1, 2)},
            params={"since": date(2024, 1, 2)},
        )
        json_data, extra_json, params = options.json_data, options.extra_json, options.params

        response = client.request(httpx2.Response, options)

        # what is sent is merged and prepared
        assert json.loads(response.request.content) == {"foo": "bar", "at": "2024-01-02T03:04:05+00:00", "baz": [1, 2]}
        assert response.request.url.params["since"] == "2024-01-02"
        # on a copy: the caller's options still hold the objects they were given, unchanged
        assert options.json_data is json_data
        assert options.extra_json is extra_json
        assert options.params is params
        assert json_data == {"foo": "bar", "at": datetime(2024, 1, 2, 3, 4, 5, tzinfo=timezone.utc)}
        assert extra_json == {"baz": (1, 2)}
        assert params == {"since": date(2024, 1, 2)}

    def test_request_extra_headers(self, client: Anthropic) -> None:
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(extra_headers={"X-Foo": "Foo"}),
            ),
        )
        assert request.headers.get("X-Foo") == "Foo"

        # `extra_headers` takes priority over `default_headers` when keys clash
        request = client.with_options(default_headers={"X-Bar": "true"})._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(
                    extra_headers={"X-Bar": "false"},
                ),
            ),
        )
        assert request.headers.get("X-Bar") == "false"

    def test_request_extra_headers_httpx_headers(self, client: Anthropic) -> None:
        # `httpx2.Headers` is accepted anywhere a header mapping is, in addition to a plain dict
        request = client.with_options(default_headers=httpx2.Headers({"X-Bar": "true"}))._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(extra_headers=httpx2.Headers({"X-Foo": "Foo", "X-Bar": "false"})),
            ),
        )
        assert request.headers.get("X-Foo") == "Foo"
        # `extra_headers` still takes priority over `default_headers` when keys clash
        assert request.headers.get("X-Bar") == "false"

    def test_request_x_stainless_helper_header_appends(self, client: Anthropic) -> None:
        # `x-stainless-helper` accumulates across mappings instead of being clobbered,
        # so a helper set on the client and one passed per-request both survive.
        request = client.with_options(default_headers={"x-stainless-helper": "session_runner"})._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(extra_headers={"x-stainless-helper": "message_batches"}),
            ),
        )
        assert request.headers.get("x-stainless-helper") == "session_runner, message_batches"

    def test_request_x_stainless_helper_header_dedupes(self, client: Anthropic) -> None:
        # the same helper set in both places is recorded once
        request = client.with_options(default_headers={"x-stainless-helper": "session_runner"})._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(extra_headers={"x-stainless-helper": "session_runner"}),
            ),
        )
        assert request.headers.get("x-stainless-helper") == "session_runner"

    def test_request_x_stainless_helper_header_collapses_case_variants(self, client: Anthropic) -> None:
        # differently-cased duplicates of the helper header fold into a single
        # deduplicated value instead of being sent as conflicting entries
        copied = client.with_options(
            default_headers={"X-Stainless-Helper": "parent", "x-stainless-helper": "scoped"},
        )
        request = copied._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(extra_headers={"x-stainless-helper": "message_batches"}),
            ),
        )
        assert request.headers.get("x-stainless-helper") == "parent, scoped, message_batches"

    def test_request_x_stainless_helper_header_dedupes_multi_value(self, client: Anthropic) -> None:
        # comma-separated values (e.g. several tagged tools) are deduplicated per token
        copied = client.with_options(default_headers={"x-stainless-helper": "session_runner, memory_tool"})
        request = copied._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(extra_headers={"x-stainless-helper": "memory_tool, message_batches"}),
            ),
        )
        assert request.headers.get("x-stainless-helper") == "session_runner, memory_tool, message_batches"

    def test_copy_x_stainless_helper_header_appends(self, client: Anthropic) -> None:
        # stacking `default_headers` via copy()/with_options accumulates the
        # helper instead of clobbering, so e.g. a scoped sub-client's tag adds to
        # one already carried by the parent.
        copied = client.with_options(default_headers={"x-stainless-helper": "parent"}).with_options(
            default_headers={"x-stainless-helper": "child"}
        )
        request = copied._build_request(FinalRequestOptions(method="post", url="/foo"))
        assert request.headers.get("x-stainless-helper") == "parent, child"

    def test_copy_preserves_header_removal(self, client: Anthropic) -> None:
        # an Omit removal set on the client still survives a subsequent copy()
        copied = client.with_options(
            default_headers=cast("dict[str, str]", {"X-Foo": Omit()}),
        ).with_options(default_headers={"X-Bar": "true"})
        request = copied._build_request(FinalRequestOptions(method="post", url="/foo"))
        assert request.headers.get("X-Foo") is None
        assert request.headers.get("X-Bar") == "true"

    def test_request_extra_query(self, client: Anthropic) -> None:
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(
                    extra_query={"my_query_param": "Foo"},
                ),
            ),
        )
        params = dict(request.url.params)
        assert params == {"my_query_param": "Foo"}

        # if both `query` and `extra_query` are given, they are merged
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(
                    query={"bar": "1"},
                    extra_query={"foo": "2"},
                ),
            ),
        )
        params = dict(request.url.params)
        assert params == {"bar": "1", "foo": "2"}

        # `extra_query` takes priority over `query` when keys clash
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(
                    query={"foo": "1"},
                    extra_query={"foo": "2"},
                ),
            ),
        )
        params = dict(request.url.params)
        assert params == {"foo": "2"}

    def test_request_query_spaces(self, client: Anthropic) -> None:
        request = client._build_request(
            FinalRequestOptions(
                method="get",
                url="/foo",
                **make_request_options(
                    query={"foo": "a b+c"},
                    extra_query={"bar": "d e"},
                ),
            ),
        )
        assert request.url.query == b"foo=a%20b%2Bc&bar=d%20e"

        # a query in a URL that the caller wrote is sent as it is
        request = client._build_request(FinalRequestOptions(method="get", url="/foo?bar=a+b"))
        assert request.url.query == b"bar=a+b"

    def test_multipart_repeating_array(self, client: Anthropic) -> None:
        request = client._build_request(
            FinalRequestOptions.construct(
                method="post",
                url="/foo",
                headers={"Content-Type": "multipart/form-data; boundary=6b7ba517decee4a450543ea6ae821c82"},
                json_data={"array": ["foo", "bar"]},
                files=[("foo.txt", b"hello world")],
            )
        )

        assert request.read().split(b"\r\n") == [
            b"--6b7ba517decee4a450543ea6ae821c82",
            b'Content-Disposition: form-data; name="array[]"',
            b"",
            b"foo",
            b"--6b7ba517decee4a450543ea6ae821c82",
            b'Content-Disposition: form-data; name="array[]"',
            b"",
            b"bar",
            b"--6b7ba517decee4a450543ea6ae821c82",
            b'Content-Disposition: form-data; name="foo.txt"; filename="upload"',
            b"Content-Type: application/octet-stream",
            b"",
            b"hello world",
            b"--6b7ba517decee4a450543ea6ae821c82--",
            b"",
        ]

    @pytest.mark.respx(base_url=base_url)
    def test_binary_content_upload(self, respx_mock: MockRouter, client: Anthropic) -> None:
        respx_mock.post("/upload").mock(side_effect=mirror_request_content)

        file_content = b"Hello, this is a test file."

        response = client.post(
            "/upload",
            content=file_content,
            cast_to=httpx2.Response,
            options={"headers": {"Content-Type": "application/octet-stream"}},
        )

        assert response.status_code == 200
        assert response.request.headers["Content-Type"] == "application/octet-stream"
        assert response.content == file_content

    def test_binary_content_upload_with_iterator(self) -> None:
        file_content = b"Hello, this is a test file."
        counter = Counter()
        iterator = _make_sync_iterator([file_content], counter=counter)

        def mock_handler(request: httpx2.Request) -> httpx2.Response:
            assert counter.value == 0, "the request body should not have been read"
            return httpx2.Response(200, content=request.read())

        with Anthropic(
            base_url=base_url,
            api_key=api_key,
            _strict_response_validation=True,
            http_client=httpx2.Client(transport=MockTransport(handler=mock_handler)),
        ) as client:
            response = client.post(
                "/upload",
                content=iterator,
                cast_to=httpx2.Response,
                options={"headers": {"Content-Type": "application/octet-stream"}},
            )

            assert response.status_code == 200
            assert response.request.headers["Content-Type"] == "application/octet-stream"
            assert response.content == file_content
            assert counter.value == 1

    def test_binary_content_upload_with_body_is_rejected(self, client: Anthropic) -> None:
        with pytest.raises(
            TypeError, match="Passing raw bytes as `body` is not supported, pass them as `content` instead"
        ):
            client.post(
                "/upload",
                body=b"Hello, this is a test file.",
                cast_to=httpx2.Response,
                options={"headers": {"Content-Type": "application/octet-stream"}},
            )

    @pytest.mark.respx(base_url=base_url)
    def test_basic_union_response(self, respx_mock: MockRouter, client: Anthropic) -> None:
        class Model1(BaseModel):
            name: str

        class Model2(BaseModel):
            foo: str

        respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

        response = client.get("/foo", cast_to=cast(Any, Union[Model1, Model2]))
        assert isinstance(response, Model2)
        assert response.foo == "bar"

    @pytest.mark.respx(base_url=base_url)
    def test_union_response_different_types(self, respx_mock: MockRouter, client: Anthropic) -> None:
        """Union of objects with the same field name using a different type"""

        class Model1(BaseModel):
            foo: int

        class Model2(BaseModel):
            foo: str

        respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

        response = client.get("/foo", cast_to=cast(Any, Union[Model1, Model2]))
        assert isinstance(response, Model2)
        assert response.foo == "bar"

        respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={"foo": 1}))

        response = client.get("/foo", cast_to=cast(Any, Union[Model1, Model2]))
        assert isinstance(response, Model1)
        assert response.foo == 1

    @pytest.mark.respx(base_url=base_url)
    def test_non_application_json_content_type_for_json_data(self, respx_mock: MockRouter, client: Anthropic) -> None:
        """
        Response that sets Content-Type to something other than application/json but returns json data
        """

        class Model(BaseModel):
            foo: int

        respx_mock.get("/foo").mock(
            return_value=httpx2.Response(
                200,
                content=json.dumps({"foo": 2}),
                headers={"Content-Type": "application/text"},
            )
        )

        response = client.get("/foo", cast_to=Model)
        assert isinstance(response, Model)
        assert response.foo == 2

    def test_base_url_setter(self) -> None:
        client = Anthropic(base_url="https://example.com/from_init", api_key=api_key, _strict_response_validation=True)
        assert client.base_url == "https://example.com/from_init/"

        client.base_url = "https://example.com/from_setter"  # type: ignore[assignment]

        assert client.base_url == "https://example.com/from_setter/"

        client.close()

    def test_base_url_env(self) -> None:
        with update_env(ANTHROPIC_BASE_URL="http://localhost:5000/from/env"):
            client = Anthropic(api_key=api_key, _strict_response_validation=True)
            assert client.base_url == "http://localhost:5000/from/env/"

    @pytest.mark.parametrize(
        "client",
        [
            Anthropic(base_url="http://localhost:5000/custom/path/", api_key=api_key, _strict_response_validation=True),
            Anthropic(
                base_url="http://localhost:5000/custom/path/",
                api_key=api_key,
                _strict_response_validation=True,
                http_client=httpx2.Client(),
            ),
        ],
        ids=["standard", "custom http client"],
    )
    def test_base_url_trailing_slash(self, client: Anthropic) -> None:
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                json_data={"foo": "bar"},
            ),
        )
        assert request.url == "http://localhost:5000/custom/path/foo"
        client.close()

    @pytest.mark.parametrize(
        "client",
        [
            Anthropic(base_url="http://localhost:5000/custom/path/", api_key=api_key, _strict_response_validation=True),
            Anthropic(
                base_url="http://localhost:5000/custom/path/",
                api_key=api_key,
                _strict_response_validation=True,
                http_client=httpx2.Client(),
            ),
        ],
        ids=["standard", "custom http client"],
    )
    def test_base_url_no_trailing_slash(self, client: Anthropic) -> None:
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                json_data={"foo": "bar"},
            ),
        )
        assert request.url == "http://localhost:5000/custom/path/foo"
        client.close()

    @pytest.mark.parametrize(
        "client",
        [
            Anthropic(base_url="http://localhost:5000/custom/path/", api_key=api_key, _strict_response_validation=True),
            Anthropic(
                base_url="http://localhost:5000/custom/path/",
                api_key=api_key,
                _strict_response_validation=True,
                http_client=httpx2.Client(),
            ),
        ],
        ids=["standard", "custom http client"],
    )
    def test_absolute_request_url(self, client: Anthropic) -> None:
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="https://myapi.com/foo",
                json_data={"foo": "bar"},
            ),
        )
        assert request.url == "https://myapi.com/foo"
        client.close()

    def test_copied_client_does_not_close_http(self) -> None:
        test_client = Anthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True)
        assert not test_client.is_closed()

        copied = test_client.copy()
        assert copied is not test_client

        del copied

        assert not test_client.is_closed()

    def test_client_context_manager(self) -> None:
        test_client = Anthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True)
        with test_client as c2:
            assert c2 is test_client
            assert not c2.is_closed()
            assert not test_client.is_closed()
        assert test_client.is_closed()

    @pytest.mark.respx(base_url=base_url)
    def test_client_response_validation_error(self, respx_mock: MockRouter, client: Anthropic) -> None:
        class Model(BaseModel):
            foo: str

        respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={"foo": {"invalid": True}}))

        with pytest.raises(APIResponseValidationError) as exc:
            client.get("/foo", cast_to=Model)

        assert isinstance(exc.value.__cause__, ValidationError)

    def test_client_max_retries_validation(self) -> None:
        with pytest.raises(TypeError, match=r"max_retries cannot be None"):
            Anthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True, max_retries=cast(Any, None))

    def test_none_path_param_is_rejected(self, client: Anthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `message_batch_id` but received None"):
            client.messages.batches.with_raw_response.retrieve(message_batch_id=cast(Any, None))

    @pytest.mark.respx(base_url=base_url)
    def test_default_stream_cls(self, respx_mock: MockRouter, client: Anthropic) -> None:
        class Model(BaseModel):
            name: str

        respx_mock.post("/foo").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

        stream = client.post("/foo", cast_to=Model, stream=True, stream_cls=Stream[Model])
        assert isinstance(stream, Stream)
        stream.response.close()

    @pytest.mark.respx(base_url=base_url)
    def test_received_text_for_expected_json(self, respx_mock: MockRouter) -> None:
        class Model(BaseModel):
            name: str

        respx_mock.get("/foo").mock(return_value=httpx2.Response(200, text="my-custom-format"))

        strict_client = Anthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True)

        with pytest.raises(APIResponseValidationError):
            strict_client.get("/foo", cast_to=Model)

        non_strict_client = Anthropic(base_url=base_url, api_key=api_key, _strict_response_validation=False)

        response = non_strict_client.get("/foo", cast_to=Model)
        assert isinstance(response, str)  # type: ignore[unreachable]

        strict_client.close()
        non_strict_client.close()

    @pytest.mark.parametrize(
        "remaining_retries,retry_after,timeout",
        [
            [3, "20", 20],
            [3, "0", 0.5],
            [3, "-10", 0.5],
            [3, "60", 60],
            [3, "61", 61],
            [3, "Fri, 29 Sep 2023 16:26:57 GMT", 20],
            [3, "Fri, 29 Sep 2023 16:26:37 GMT", 0.5],
            [3, "Fri, 29 Sep 2023 16:26:27 GMT", 0.5],
            [3, "Fri, 29 Sep 2023 16:27:37 GMT", 60],
            [3, "Fri, 29 Sep 2023 16:27:38 GMT", 61],
            [3, "99999999999999999999999999999999999", 4294967],
            [3, "inf", 4294967],
            [3, "nan", 0.5],
            [3, "Zun, 29 Sep 2023 16:26:27 GMT", 0.5],
            [3, "", 0.5],
            [2, "", 0.5 * 2.0],
            [1, "", 0.5 * 4.0],
            [-1100, "", 8],  # test large number potentially overflowing
        ],
    )
    def test_parse_retry_after_header(
        self,
        remaining_retries: int,
        retry_after: str,
        timeout: float,
        client: Anthropic,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr("time.time", lambda: 1696004797)

        headers = httpx2.Headers({"retry-after": retry_after})
        options = FinalRequestOptions(method="get", url="/foo", max_retries=3)
        calculated = client._calculate_retry_timeout(remaining_retries, options, headers)
        assert calculated == pytest.approx(timeout, 0.5 * 0.875)  # pyright: ignore[reportUnknownMemberType]

    @pytest.mark.respx(base_url=base_url)
    def test_retrying_timeout_errors_doesnt_leak(
        self, respx_mock: MockRouter, client: Anthropic, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        respx_mock.post("/v1/messages").mock(side_effect=httpx2.TimeoutException("Test timeout error"))

        with pytest.raises(APITimeoutError):
            client.messages.with_streaming_response.create(
                max_tokens=1024,
                messages=[
                    {
                        "content": "Hello, world",
                        "role": "user",
                    }
                ],
                model="claude-opus-5-5",
            ).__enter__()

        assert _get_open_connections(client) == 0

    @pytest.mark.respx(base_url=base_url)
    def test_retrying_status_errors_doesnt_leak(
        self, respx_mock: MockRouter, client: Anthropic, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(500))

        with pytest.raises(APIStatusError):
            client.messages.with_streaming_response.create(
                max_tokens=1024,
                messages=[
                    {
                        "content": "Hello, world",
                        "role": "user",
                    }
                ],
                model="claude-opus-5-5",
            ).__enter__()
        assert _get_open_connections(client) == 0

    @pytest.mark.parametrize("failures_before_success", [0, 2, 4])
    @pytest.mark.respx(base_url=base_url)
    @pytest.mark.parametrize("failure_mode", ["status", "exception"])
    def test_retries_taken(
        self,
        client: Anthropic,
        failures_before_success: int,
        failure_mode: Literal["status", "exception"],
        respx_mock: MockRouter,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        client = client.with_options(max_retries=4)

        nb_retries = 0

        def retry_handler(_request: httpx2.Request) -> httpx2.Response:
            nonlocal nb_retries
            if nb_retries < failures_before_success:
                nb_retries += 1
                if failure_mode == "exception":
                    raise RuntimeError("oops")
                return httpx2.Response(500)
            return httpx2.Response(200)

        respx_mock.post("/v1/messages").mock(side_effect=retry_handler)

        response = client.messages.with_raw_response.create(
            max_tokens=1024,
            messages=[
                {
                    "content": "Hello, world",
                    "role": "user",
                }
            ],
            model="claude-opus-5-5",
        )

        assert response.retries_taken == failures_before_success
        assert int(response.http_request.headers.get("x-stainless-retry-count")) == failures_before_success

    @pytest.mark.parametrize("should_retry, attempts", [(None, 3), ("true", 3), ("false", 1)])
    @pytest.mark.parametrize(
        "failure, raised",
        [
            (httpx2.ReadError, APIConnectionError),
            (httpx2.ReadTimeout, APITimeoutError),
        ],
    )
    @pytest.mark.respx(base_url=base_url)
    def test_dropped_response_body(
        self,
        client: Anthropic,
        failure: Type[httpx2.TransportError],
        raised: Type[APIConnectionError],
        should_retry: Optional[str],
        attempts: int,
        respx_mock: MockRouter,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        client = client.with_options(max_retries=2)
        headers = {} if should_retry is None else {"x-should-retry": should_retry}

        def dropped(_request: httpx2.Request) -> httpx2.Response:
            return httpx2.Response(200, headers=headers, stream=DroppedBody(failure("failed")))

        route = respx_mock.post("/v1/messages").mock(side_effect=dropped)

        with pytest.raises(raised) as exc_info:
            client.messages.create(
                max_tokens=1024,
                messages=[
                    {
                        "content": "Hello, world",
                        "role": "user",
                    }
                ],
                model="claude-opus-5-5",
            )

        assert type(exc_info.value) is raised
        assert type(exc_info.value.__cause__) is failure
        assert route.call_count == attempts

    @pytest.mark.parametrize("failures_before_success", [0, 2, 4])
    @pytest.mark.respx(base_url=base_url)
    def test_omit_retry_count_header(
        self,
        client: Anthropic,
        failures_before_success: int,
        respx_mock: MockRouter,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        client = client.with_options(max_retries=4)

        nb_retries = 0

        def retry_handler(_request: httpx2.Request) -> httpx2.Response:
            nonlocal nb_retries
            if nb_retries < failures_before_success:
                nb_retries += 1
                return httpx2.Response(500)
            return httpx2.Response(200)

        respx_mock.post("/v1/messages").mock(side_effect=retry_handler)

        response = client.messages.with_raw_response.create(
            max_tokens=1024,
            messages=[
                {
                    "content": "Hello, world",
                    "role": "user",
                }
            ],
            model="claude-opus-5-5",
            extra_headers={"x-stainless-retry-count": Omit()},
        )

        assert len(response.http_request.headers.get_list("x-stainless-retry-count")) == 0

    @pytest.mark.parametrize("failures_before_success", [0, 2, 4])
    @pytest.mark.respx(base_url=base_url)
    def test_overwrite_retry_count_header(
        self,
        client: Anthropic,
        failures_before_success: int,
        respx_mock: MockRouter,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        client = client.with_options(max_retries=4)

        nb_retries = 0

        def retry_handler(_request: httpx2.Request) -> httpx2.Response:
            nonlocal nb_retries
            if nb_retries < failures_before_success:
                nb_retries += 1
                return httpx2.Response(500)
            return httpx2.Response(200)

        respx_mock.post("/v1/messages").mock(side_effect=retry_handler)

        response = client.messages.with_raw_response.create(
            max_tokens=1024,
            messages=[
                {
                    "content": "Hello, world",
                    "role": "user",
                }
            ],
            model="claude-opus-5-5",
            extra_headers={"x-stainless-retry-count": "42"},
        )

        assert response.http_request.headers.get("x-stainless-retry-count") == "42"
        assert response.http_request.extensions["retries_taken"] == failures_before_success

    @pytest.mark.respx(base_url=base_url)
    def test_every_attempt_has_the_qualifiers(
        self,
        client: Anthropic,
        respx_mock: MockRouter,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        seen: list[object] = []

        def prepare_options(options: FinalRequestOptions) -> FinalRequestOptions:
            seen.append(options.qualifiers)
            return options

        client = client.with_options(max_retries=1)
        monkeypatch.setattr(client, "_prepare_options", prepare_options)
        respx_mock.get("/foo").mock(side_effect=[httpx2.Response(500), httpx2.Response(200)])

        client.get("/foo", cast_to=httpx2.Response, options=make_request_options(qualifiers={"variant": "b"}))

        assert seen == [{"variant": "b"}, {"variant": "b"}]

    @pytest.mark.respx(base_url=base_url)
    def test_middleware_runs_in_order_for_every_attempt(
        self, respx_mock: MockRouter, client: Anthropic, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        events: list[str] = []
        sent: list[str] = []

        def outer(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
            assert "x-trail" not in request.headers
            events.append(f"outer {request.retries_taken}")
            response = call_next(request.copy(headers={**request.headers, "x-trail": "outer"}))
            events.append(f"outer got {response.status_code}")
            return response

        def inner(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
            events.append(f"inner {request.retries_taken}")
            return call_next(
                request.copy(headers={**request.headers, "x-trail": f"{request.headers['x-trail']}, inner"})
            )

        def handler(request: httpx2.Request) -> httpx2.Response:
            sent.append(request.headers["x-trail"])
            return httpx2.Response(500 if len(sent) == 1 else 200, json={"foo": "bar"})

        respx_mock.get("/foo").mock(side_effect=handler)

        client.with_options(middleware=[outer, inner], max_retries=1).get("/foo", cast_to=object)

        assert events == ["outer 0", "inner 0", "outer got 500", "outer 1", "inner 1", "outer got 200"]
        assert sent == ["outer, inner", "outer, inner"]

    @pytest.mark.respx(base_url=base_url)
    def test_middleware_error_response_raises_for_the_caller(self, respx_mock: MockRouter, client: Anthropic) -> None:
        statuses: list[int] = []

        def middleware(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
            response = call_next(request)
            statuses.append(response.status_code)
            return response

        respx_mock.get("/foo").mock(return_value=httpx2.Response(404, json={}))

        with pytest.raises(APIStatusError) as exc_info:
            client.with_options(middleware=[middleware]).get("/foo", cast_to=object)

        assert exc_info.value.status_code == 404
        assert statuses == [404]

    @pytest.mark.respx(base_url=base_url)
    def test_middleware_keeps_the_status_handling_of_a_raw_httpx_response(
        self, respx_mock: MockRouter, client: Anthropic, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        def middleware(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
            return call_next(request)

        route = respx_mock.get("/foo").mock(side_effect=[httpx2.Response(500), httpx2.Response(404)])

        with pytest.raises(APIStatusError) as exc_info:
            client.with_options(middleware=[middleware], max_retries=1).get("/foo", cast_to=httpx2.Response)

        assert exc_info.value.status_code == 404
        assert route.call_count == 2

    @pytest.mark.respx(base_url=base_url)
    def test_middleware_can_answer_without_a_request(self, respx_mock: MockRouter, client: Anthropic) -> None:
        answers: list[APIResponse[Any]] = []

        def cached(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
            if not answers:
                answers.append(call_next(request))
            return answers[0]

        route = respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = client.with_options(middleware=[cached])

        assert client.get("/foo", cast_to=object) == {"foo": "bar"}
        assert client.get("/foo", cast_to=object) == {"foo": "bar"}
        assert route.call_count == 1

    @pytest.mark.parametrize(("error", "expected"), [(RetryableError("again"), [0, 1]), (ValueError("oops"), [0])])
    @pytest.mark.respx(base_url=base_url)
    def test_only_a_retryable_middleware_error_is_retried(
        self,
        respx_mock: MockRouter,
        client: Anthropic,
        error: Exception,
        expected: list[int],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        attempts: list[int] = []

        def failing(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
            attempts.append(request.retries_taken)
            call_next(request)
            raise error

        respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={}))

        with pytest.raises(type(error)) as exc_info:
            client.with_options(middleware=[failing], max_retries=1).get("/foo", cast_to=object)

        assert exc_info.value is error
        assert attempts == expected

    @pytest.mark.respx(base_url=base_url)
    def test_middleware_error_marked_not_to_retry_is_not_retried(
        self, respx_mock: MockRouter, client: Anthropic
    ) -> None:
        error = RetryableError("again")
        errors_not_to_retry[id(error)] = error

        def failing(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
            call_next(request)
            raise error

        route = respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={}))

        with pytest.raises(RetryableError):
            client.with_options(middleware=[failing], max_retries=1).get("/foo", cast_to=object)

        assert route.call_count == 1

    @pytest.mark.respx(base_url=base_url)
    def test_middleware_sees_and_changes_client_headers(self, respx_mock: MockRouter, client: Anthropic) -> None:
        seen: list[Headers] = []
        sent: list[httpx2.Headers] = []

        def middleware(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
            seen.append(request.headers)
            return call_next(request.copy(headers={"x-removed": Omit(), "x-changed": "middleware"}))

        def handler(request: httpx2.Request) -> httpx2.Response:
            sent.append(request.headers)
            return httpx2.Response(200, json={})

        respx_mock.get("/foo").mock(side_effect=handler)
        client = client.with_options(
            middleware=[middleware],
            default_headers={"X-Kept": "client", "X-Removed": "client", "X-Changed": "client", "X-Call": "client"},
        )

        client.get("/foo", cast_to=object, options={"headers": {"x-call": "call"}})

        assert seen[0]["x-kept"] == "client"
        assert seen[0]["x-call"] == "call"
        assert sent[0]["x-kept"] == "client"
        assert "x-removed" not in sent[0]
        assert sent[0].get_list("x-changed") == ["middleware"]

    @pytest.mark.parametrize("url", ["/foo", "/foo?bar=baz", f"{base_url}/foo?bar=baz"])
    @pytest.mark.respx(base_url=base_url)
    def test_middleware_sees_the_path_without_the_query(
        self, respx_mock: MockRouter, client: Anthropic, url: str
    ) -> None:
        paths: list[str] = []

        def middleware(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
            paths.append(request.path)
            return call_next(request)

        respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={}))

        client.with_options(middleware=[middleware]).get(url, cast_to=object)

        assert paths == ["/foo"]

    @pytest.mark.respx(base_url=base_url)
    def test_middleware_header_set_to_none_is_not_ignored(self, respx_mock: MockRouter, client: Anthropic) -> None:
        def middleware(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
            return call_next(request.copy(headers={"x-new": cast(Any, None)}))

        with pytest.raises((AttributeError, TypeError)):
            client.with_options(middleware=[middleware]).get("/foo", cast_to=object)

        assert not respx_mock.calls

    @pytest.mark.respx(base_url=base_url)
    def test_middleware_with_a_streaming_response(self, respx_mock: MockRouter, client: Anthropic) -> None:
        def middleware(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
            assert request.stream
            return call_next(request)

        respx_mock.post("/foo").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

        stream = client.with_options(middleware=[middleware]).post(
            "/foo", cast_to=object, stream=True, stream_cls=Stream[object]
        )

        assert isinstance(stream, Stream)
        stream.response.close()

    def test_copies_keep_replace_or_extend_the_middleware(self, client: Anthropic) -> None:
        def first(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
            return call_next(request)

        def second(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
            return call_next(request)

        client = client.with_options(middleware=[first])

        assert client.middleware == (first,)
        assert client.copy().middleware == (first,)
        assert client.copy(middleware=[second]).middleware == (second,)
        assert client.copy(middleware=None).middleware == ()
        assert client.with_middleware(second).middleware == (first, second)
        assert client.middleware == (first,)

    def test_rejects_middleware_for_the_other_client(self, client: Anthropic) -> None:
        async def middleware(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
            return await call_next(request)

        with pytest.raises(TypeError):
            client.with_options(middleware=[middleware])

    def test_proxy_environment_variables(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Test that the proxy environment variables are set correctly
        monkeypatch.setenv("HTTPS_PROXY", "https://example.org")
        # Delete in case our environment has any proxy env vars set
        monkeypatch.delenv("HTTP_PROXY", raising=False)
        monkeypatch.delenv("ALL_PROXY", raising=False)
        monkeypatch.delenv("NO_PROXY", raising=False)
        monkeypatch.delenv("http_proxy", raising=False)
        monkeypatch.delenv("https_proxy", raising=False)
        monkeypatch.delenv("all_proxy", raising=False)
        monkeypatch.delenv("no_proxy", raising=False)

        client = DefaultHttpxClient()

        mounts = tuple(client._mounts.items())
        assert len(mounts) == 1
        assert mounts[0][0].pattern == "https://"

    def test_default_client_creation(self) -> None:
        # Ensure that the client can be initialized without any exceptions
        DefaultHttpxClient(
            verify=True,
            cert=None,
            trust_env=True,
            http1=True,
            http2=False,
            limits=httpx2.Limits(max_connections=100, max_keepalive_connections=20),
        )

    @pytest.mark.parametrize(
        ("url", "connection"),
        [
            ("https://example.com", "Connection to example.com"),
            ("https://example.com:8443/path?query=value", "Connection to example.com:8443"),
            ("https://user:password@example.com", "Connection to example.com"),
            ("http://[::1]:8080", "Connection to [::1]:8080"),
            ("example.com", "Connection"),
        ],
        ids=["host", "port, path and query", "user info", "ipv6", "no host"],
    )
    def test_connection_error_message_names_only_the_host_and_port(
        self, client: Anthropic, url: str, connection: str
    ) -> None:
        with pytest.raises(APIConnectionError) as exc_info:
            client.with_options(
                base_url=url,
                http_client=httpx2.Client(transport=transport_that_raises(httpx2.ConnectError("refused"))),
                max_retries=0,
            ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == f"{connection} failed: refused"

    @pytest.mark.parametrize(
        ("error", "message"),
        [
            (httpx2.ConnectError("refused"), "Connection to other.example.com failed: refused"),
            (httpx2.ConnectTimeout("timed out"), "Request to other.example.com timed out after 1s"),
        ],
    )
    def test_error_message_names_the_host_that_a_redirect_led_to(
        self, client: Anthropic, error: Exception, message: str
    ) -> None:
        def handler(request: httpx2.Request) -> httpx2.Response:
            if request.url.host == "example.com":
                return httpx2.Response(307, headers={"Location": "https://other.example.com/foo"})
            raise error

        with pytest.raises(APIConnectionError) as exc_info:
            client.with_options(
                base_url="https://example.com",
                timeout=1,
                http_client=httpx2.Client(transport=httpx2.MockTransport(handler), follow_redirects=True),
                max_retries=0,
            ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == message

    def test_connection_error_message_for_an_error_that_has_no_request(self, client: Anthropic) -> None:
        def raise_error(_request: httpx2.Request) -> None:
            raise httpx2.ConnectError("refused")

        with pytest.raises(APIConnectionError) as exc_info:
            client.with_options(
                base_url="https://example.com",
                http_client=httpx2.Client(event_hooks={"request": [raise_error]}),
                max_retries=0,
            ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == "Connection to example.com failed: refused"

    @pytest.mark.parametrize(
        ("errors", "reason"),
        [
            ([httpx2.ConnectError("text")], "text"),
            ([httpx2.ProxyError("text")], "text"),
            ([httpx2.RemoteProtocolError("text")], "text"),
            ([httpx2.LocalProtocolError("text")], "LocalProtocolError"),
            ([httpx2.TooManyRedirects("outer"), httpx2.ConnectError("inner")], "TooManyRedirects"),
            ([httpx2.DecodingError("outer"), zlib.error("inner")], "DecodingError"),
            ([httpx2.ReadError("")], "ReadError"),
            ([httpx2.ConnectError("outer"), OSError()], "outer"),
            ([httpx2.ConnectError("outer"), ValueError("inner")], "outer"),
            ([httpx2.ConnectError("outer"), OSError("middle"), OSError("inner")], "inner"),
            ([httpx2.ConnectError("outer"), Exception(OSError("inner"))], "inner"),
        ],
    )
    def test_connection_error_message_describes_the_cause(
        self, client: Anthropic, errors: list[Exception], reason: str
    ) -> None:
        for error, cause in zip(errors, errors[1:], strict=False):
            error.__cause__ = cause

        with pytest.raises(APIConnectionError) as exc_info:
            client.with_options(
                base_url="https://example.com",
                http_client=httpx2.Client(transport=transport_that_raises(errors[0])),
                max_retries=0,
            ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == f"Connection to example.com failed: {reason}"
        assert exc_info.value.__cause__ is errors[0]

    def test_connection_error_message_for_a_request_body_that_cannot_be_read(self, client: Anthropic) -> None:
        error = OSError("unreadable")

        def body() -> Iterator[bytes]:
            yield b"first"
            raise error

        with socket.create_server(("127.0.0.1", 0)) as server:
            port = server.getsockname()[1]

            with pytest.raises(APIConnectionError) as exc_info:
                client.with_options(base_url=f"http://127.0.0.1:{port}", max_retries=0).post(
                    "/foo", content=body(), cast_to=httpx2.Response
                )

        assert str(exc_info.value) == "Connection error."
        assert exc_info.value.__cause__ is error

    def test_connection_error_message_ignores_the_error_the_caller_is_handling(self, client: Anthropic) -> None:
        try:
            raise OSError("unrelated")
        except OSError:
            with pytest.raises(APIConnectionError) as exc_info:
                client.with_options(
                    base_url="https://example.com",
                    http_client=httpx2.Client(transport=transport_that_raises(httpx2.ConnectError("refused"))),
                    max_retries=0,
                ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == "Connection to example.com failed: refused"

    @pytest.mark.skipif(not hasattr(signal, "alarm"), reason="needs signal.alarm")
    def test_connection_error_message_for_errors_that_cause_each_other(
        self, respx_mock: MockRouter, client: Anthropic
    ) -> None:
        def raise_error(_request: httpx2.Request) -> httpx2.Response:
            raise httpx2.ConnectError("refused")

        # respx wraps what a side effect function raises, then raises it again from the wrapper
        respx_mock.get("https://example.com/foo").mock(side_effect=raise_error)

        # without this, a walk of the causes that never ends would hang the whole run
        signal.alarm(10)
        try:
            with pytest.raises(APIConnectionError) as exc_info:
                client.with_options(base_url="https://example.com", max_retries=0).get("/foo", cast_to=httpx2.Response)
        finally:
            signal.alarm(0)

        assert str(exc_info.value) == "Connection to example.com failed: refused"

    @pytest.mark.parametrize("addresses", [1, 2])
    def test_connection_error_message_for_a_refused_connection(
        self, client: Anthropic, monkeypatch: pytest.MonkeyPatch, addresses: int
    ) -> None:
        with socket.socket() as socket_that_never_listens:
            socket_that_never_listens.bind(("127.0.0.1", 0))
            address = socket_that_never_listens.getsockname()

            def getaddrinfo(*_args: object, **_kwargs: object) -> list[object]:
                return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", address)] * addresses

            monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)

            with pytest.raises(APIConnectionError) as exc_info:
                client.with_options(
                    base_url=f"http://example.com:{address[1]}",
                    http_client=DefaultHttpxClient(trust_env=False),
                    max_retries=0,
                ).get("/foo", cast_to=httpx2.Response)

        message = str(exc_info.value)
        assert message.startswith(f"Connection to example.com:{address[1]} failed: ")
        assert f"{errno.ECONNREFUSED}]" in message

    def test_connection_error_message_for_a_rejected_header_value(self, client: Anthropic) -> None:
        with socket.create_server(("127.0.0.1", 0)) as server:
            port = server.getsockname()[1]

            with pytest.raises(APIConnectionError) as exc_info:
                client.with_options(
                    base_url=f"http://127.0.0.1:{port}", default_headers={"X-Secret": "made-up-secret\n"}, max_retries=0
                ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == f"Connection to 127.0.0.1:{port} failed: LocalProtocolError"
        assert "made-up-secret" not in repr(exc_info.value)

    @pytest.mark.parametrize(
        ("value", "sent"),
        [
            ("made-up-secret\n", "made-up-secret"),
            ("made-up-secret\r", "made-up-secret"),
            ("made-up-secret\r\n", "made-up-secret"),
            ("Bearer \r\n    made-up-secret\r\n  ", "Bearer made-up-secret"),
            ("Bearer  made-up  secret", "Bearer  made-up  secret"),
            (" \t", " \t"),
        ],
    )
    @pytest.mark.respx(base_url=base_url)
    def test_credential_header_is_trimmed(
        self, respx_mock: MockRouter, client: Anthropic, value: str, sent: str
    ) -> None:
        respx_mock.get("/foo").mock(return_value=httpx2.Response(200))

        response = client.with_options(default_headers={"X-Api-Key": value}).get("/foo", cast_to=httpx2.Response)

        assert response.request.headers["X-Api-Key"] == sent

    @pytest.mark.parametrize("value", ["\n", " \r\n "])
    def test_credential_header_of_only_a_line_break_is_rejected(self, client: Anthropic, value: str) -> None:
        with pytest.raises(APIConnectionError, match="`x-api-key` header"):
            client.with_options(default_headers={"X-Api-Key": value}, max_retries=0).get(
                "/foo", cast_to=httpx2.Response
            )

    @pytest.mark.parametrize("character", ["\n", "\r", "\0", "\f", "\v"])
    def test_invalid_credential_header_is_left_out_of_the_traceback(self, client: Anthropic, character: str) -> None:
        headers = {"X-Api-Key": f"made-up-secret{character}more"}

        with socket.create_server(("127.0.0.1", 0)) as server:
            with pytest.raises(APIConnectionError) as exc_info:
                client.with_options(
                    base_url=f"http://127.0.0.1:{server.getsockname()[1]}", default_headers=headers, max_retries=0
                ).get("/foo", cast_to=httpx2.Response)

        assert "made-up-secret" not in "".join(traceback.format_exception(exc_info.value))
        assert "`x-api-key` header" in str(exc_info.value)

    @pytest.mark.parametrize(
        ("error_class", "after"),
        [
            (httpx2.ConnectTimeout, " after 1s"),
            (httpx2.ReadTimeout, " after 0.5s"),
            (httpx2.WriteTimeout, " after 600s"),
            (httpx2.PoolTimeout, ""),
            (httpx2.TimeoutException, " after 0.5s"),
        ],
    )
    def test_timeout_error_message_gives_the_timeout_that_ran_out(
        self, client: Anthropic, error_class: type[httpx2.TimeoutException], after: str
    ) -> None:
        with pytest.raises(APITimeoutError) as exc_info:
            client.with_options(
                base_url="https://user:password@example.com:8443/path",
                timeout=httpx2.Timeout(connect=1.0, read=0.5, write=600, pool=None),
                http_client=httpx2.Client(transport=transport_that_raises(error_class("timed out"))),
                max_retries=0,
            ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == f"Request to example.com:8443 timed out{after}"

    @pytest.mark.parametrize(
        ("os_error", "after"),
        [
            (OSError(errno.ETIMEDOUT, "Connection timed out"), ""),
            (TimeoutError("timed out"), " after 600s"),
        ],
        ids=["the operating system gave up", "the client's timeout ran out"],
    )
    def test_timeout_error_message_leaves_out_a_timeout_that_did_not_run_out(
        self, client: Anthropic, os_error: OSError, after: str
    ) -> None:
        error = httpx2.ReadTimeout(str(os_error))
        error.__cause__ = Exception(os_error)

        with pytest.raises(APITimeoutError) as exc_info:
            client.with_options(
                base_url="https://example.com",
                timeout=600,
                http_client=httpx2.Client(transport=transport_that_raises(error)),
                max_retries=0,
            ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == f"Request to example.com timed out{after}"

    def test_timeout_error_message_when_a_request_hook_replaces_the_extensions(self, client: Anthropic) -> None:
        def replace_extensions(request: httpx2.Request) -> None:
            request.extensions = {}

        with pytest.raises(APITimeoutError) as exc_info:
            client.with_options(
                base_url="https://example.com",
                http_client=httpx2.Client(
                    transport=transport_that_raises(httpx2.ReadTimeout("timed out")),
                    event_hooks={"request": [replace_extensions]},
                ),
                max_retries=0,
            ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == "Request to example.com timed out"

    def test_timeout_error_message_for_a_server_that_never_answers(self, client: Anthropic) -> None:
        with socket.create_server(("127.0.0.1", 0)) as server:
            port = server.getsockname()[1]

            with pytest.raises(APITimeoutError) as exc_info:
                client.with_options(base_url=f"http://127.0.0.1:{port}", timeout=0.1, max_retries=0).get(
                    "/foo", cast_to=httpx2.Response
                )

        assert str(exc_info.value) == f"Request to 127.0.0.1:{port} timed out after 0.1s"

    @pytest.mark.respx(base_url=base_url)
    def test_follow_redirects(self, respx_mock: MockRouter, client: Anthropic) -> None:
        # Test that the default follow_redirects=True allows following redirects
        respx_mock.post("/redirect").mock(
            return_value=httpx2.Response(302, headers={"Location": f"{base_url}/redirected"})
        )
        respx_mock.get("/redirected").mock(return_value=httpx2.Response(200, json={"status": "ok"}))

        response = client.post("/redirect", body={"key": "value"}, cast_to=httpx2.Response)
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    @pytest.mark.respx(base_url=base_url)
    def test_follow_redirects_disabled(self, respx_mock: MockRouter, client: Anthropic) -> None:
        # Test that follow_redirects=False prevents following redirects
        respx_mock.post("/redirect").mock(
            return_value=httpx2.Response(302, headers={"Location": f"{base_url}/redirected"})
        )

        with pytest.raises(APIStatusError) as exc_info:
            client.post(
                "/redirect", body={"key": "value"}, options={"follow_redirects": False}, cast_to=httpx2.Response
            )

        assert exc_info.value.response.status_code == 302
        assert exc_info.value.response.headers["Location"] == f"{base_url}/redirected"

    @pytest.mark.respx(base_url=base_url)
    def test_status_error_type_field(self, respx_mock: MockRouter, client: Anthropic) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(
                400,
                json={"type": "error", "error": {"type": "invalid_request_error", "message": "Bad request"}},
            )
        )
        with pytest.raises(APIStatusError) as exc_info:
            client.messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Hello"}],
                model="claude-opus-4-6",
            )
        assert exc_info.value.type == "invalid_request_error"
        assert exc_info.value.status_code == 400


class TestAsyncAnthropic:
    @pytest.mark.respx(base_url=base_url)
    async def test_user_profile_id_header(self, respx_mock: MockRouter, async_client: AsyncAnthropic) -> None:
        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200, json={}))

        await async_client.messages.with_raw_response.create(
            max_tokens=16,
            messages=[{"role": "user", "content": "Hello"}],
            model="claude",
            user_profile_id="uprof_test",
        )

        request = respx_mock.calls.last.request
        assert request.headers["anthropic-user-profile-id"] == "uprof_test"
        assert "user_profile_id" not in json.loads(request.content)

    @pytest.mark.respx(base_url=base_url)
    async def test_raw_response(self, respx_mock: MockRouter, async_client: AsyncAnthropic) -> None:
        respx_mock.post("/foo").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

        response = await async_client.post("/foo", cast_to=httpx2.Response)
        assert response.status_code == 200
        assert isinstance(response, httpx2.Response)
        assert response.json() == {"foo": "bar"}

    @pytest.mark.respx(base_url=base_url)
    async def test_raw_response_for_binary(self, respx_mock: MockRouter, async_client: AsyncAnthropic) -> None:
        respx_mock.post("/foo").mock(
            return_value=httpx2.Response(200, headers={"Content-Type": "application/binary"}, content='{"foo": "bar"}')
        )

        response = await async_client.post("/foo", cast_to=httpx2.Response)
        assert response.status_code == 200
        assert isinstance(response, httpx2.Response)
        assert response.json() == {"foo": "bar"}

    def test_copy(self, async_client: AsyncAnthropic) -> None:
        copied = async_client.copy()
        assert id(copied) != id(async_client)

        copied = async_client.copy(api_key="another my-anthropic-api-key")
        assert copied.api_key == "another my-anthropic-api-key"
        assert async_client.api_key == "my-anthropic-api-key"

    def test_copy_default_options(self, async_client: AsyncAnthropic) -> None:
        # options that have a default are overridden correctly
        copied = async_client.copy(max_retries=7)
        assert copied.max_retries == 7
        assert async_client.max_retries == 2

        copied2 = copied.copy(max_retries=6)
        assert copied2.max_retries == 6
        assert copied.max_retries == 7

        # timeout
        assert isinstance(async_client.timeout, httpx2.Timeout)
        copied = async_client.copy(timeout=None)
        assert copied.timeout is None
        assert isinstance(async_client.timeout, httpx2.Timeout)

    async def test_copy_default_headers(self) -> None:
        client = AsyncAnthropic(
            base_url=base_url, api_key=api_key, _strict_response_validation=True, default_headers={"X-Foo": "bar"}
        )
        assert client.default_headers["X-Foo"] == "bar"

        # does not override the already given value when not specified
        copied = client.copy()
        assert copied.default_headers["X-Foo"] == "bar"

        # merges already given headers
        copied = client.copy(default_headers={"X-Bar": "stainless"})
        assert copied.default_headers["X-Foo"] == "bar"
        assert copied.default_headers["X-Bar"] == "stainless"

        # uses new values for any already given headers
        copied = client.copy(default_headers={"X-Foo": "stainless"})
        assert copied.default_headers["X-Foo"] == "stainless"

        # set_default_headers

        # completely overrides already set values
        copied = client.copy(set_default_headers={})
        assert copied.default_headers.get("X-Foo") is None

        copied = client.copy(set_default_headers={"X-Bar": "Robert"})
        assert copied.default_headers["X-Bar"] == "Robert"

        with pytest.raises(
            ValueError,
            match="`default_headers` and `set_default_headers` arguments are mutually exclusive",
        ):
            client.copy(set_default_headers={}, default_headers={"X-Foo": "Bar"})
        await client.close()

    async def test_copy_default_query(self) -> None:
        client = AsyncAnthropic(
            base_url=base_url, api_key=api_key, _strict_response_validation=True, default_query={"foo": "bar"}
        )
        assert _get_params(client)["foo"] == "bar"

        # does not override the already given value when not specified
        copied = client.copy()
        assert _get_params(copied)["foo"] == "bar"

        # merges already given params
        copied = client.copy(default_query={"bar": "stainless"})
        params = _get_params(copied)
        assert params["foo"] == "bar"
        assert params["bar"] == "stainless"

        # uses new values for any already given headers
        copied = client.copy(default_query={"foo": "stainless"})
        assert _get_params(copied)["foo"] == "stainless"

        # set_default_query

        # completely overrides already set values
        copied = client.copy(set_default_query={})
        assert _get_params(copied) == {}

        copied = client.copy(set_default_query={"bar": "Robert"})
        assert _get_params(copied)["bar"] == "Robert"

        with pytest.raises(
            ValueError,
            match="`default_query` and `set_default_query` arguments are mutually exclusive",
        ):
            client.copy(set_default_query={}, default_query={"foo": "Bar"})

        await client.close()

    def test_copy_signature(self, async_client: AsyncAnthropic) -> None:
        # ensure the same parameters that can be passed to the client are defined in the `.copy()` method
        init_signature = inspect.signature(
            # mypy doesn't like that we access the `__init__` property.
            async_client.__init__,  # type: ignore[misc]
        )
        copy_signature = inspect.signature(async_client.copy)
        exclude_params = {"transport", "proxies", "_strict_response_validation", "_token_cache"}

        for name in init_signature.parameters.keys():
            if name in exclude_params:
                continue

            copy_param = copy_signature.parameters.get(name)
            assert copy_param is not None, f"copy() signature is missing the {name} param"

    @pytest.mark.skipif(sys.version_info >= (3, 10), reason="fails because of a memory leak that started from 3.12")
    def test_copy_build_request(self, async_client: AsyncAnthropic) -> None:
        options = FinalRequestOptions(method="get", url="/foo")

        def build_request(options: FinalRequestOptions) -> None:
            client_copy = async_client.copy()
            client_copy._build_request(options)

        # ensure that the machinery is warmed up before tracing starts.
        build_request(options)
        gc.collect()

        tracemalloc.start(1000)

        snapshot_before = tracemalloc.take_snapshot()

        ITERATIONS = 10
        for _ in range(ITERATIONS):
            build_request(options)

        gc.collect()
        snapshot_after = tracemalloc.take_snapshot()

        tracemalloc.stop()

        def add_leak(leaks: list[tracemalloc.StatisticDiff], diff: tracemalloc.StatisticDiff) -> None:
            if diff.count == 0:
                # Avoid false positives by considering only leaks (i.e. allocations that persist).
                return

            if diff.count % ITERATIONS != 0:
                # Avoid false positives by considering only leaks that appear per iteration.
                return

            for frame in diff.traceback:
                if any(
                    frame.filename.endswith(fragment)
                    for fragment in [
                        # to_raw_response_wrapper leaks through the @functools.wraps() decorator.
                        #
                        # removing the decorator fixes the leak for reasons we don't understand.
                        "anthropic/_response.py",
                        # pydantic.BaseModel.model_dump || pydantic.BaseModel.dict leak memory for some reason.
                        "anthropic/_compat.py",
                        # Standard library leaks we don't care about.
                        "/logging/__init__.py",
                    ]
                ):
                    return

            leaks.append(diff)

        leaks: list[tracemalloc.StatisticDiff] = []
        for diff in snapshot_after.compare_to(snapshot_before, "traceback"):
            add_leak(leaks, diff)
        if leaks:
            for leak in leaks:
                print("MEMORY LEAK:", leak)
                for frame in leak.traceback:
                    print(frame)
            raise AssertionError()

    async def test_request_timeout(self, async_client: AsyncAnthropic) -> None:
        request = async_client._build_request(FinalRequestOptions(method="get", url="/foo"))
        timeout = httpx2.Timeout(**request.extensions["timeout"])  # type: ignore
        assert timeout == DEFAULT_TIMEOUT

        request = async_client._build_request(
            FinalRequestOptions(method="get", url="/foo", timeout=httpx2.Timeout(100.0))
        )
        timeout = httpx2.Timeout(**request.extensions["timeout"])  # type: ignore
        assert timeout == httpx2.Timeout(100.0)

    async def test_client_timeout_option(self) -> None:
        client = AsyncAnthropic(
            base_url=base_url, api_key=api_key, _strict_response_validation=True, timeout=httpx2.Timeout(0)
        )

        request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
        timeout = httpx2.Timeout(**request.extensions["timeout"])  # type: ignore
        assert timeout == httpx2.Timeout(0)

        await client.close()

    async def test_http_client_timeout_option(self) -> None:
        # custom timeout given to the httpx client should be used
        async with httpx2.AsyncClient(timeout=None) as http_client:
            client = AsyncAnthropic(
                base_url=base_url, api_key=api_key, _strict_response_validation=True, http_client=http_client
            )

            request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
            timeout = httpx2.Timeout(**request.extensions["timeout"])  # type: ignore
            assert timeout == httpx2.Timeout(None)

            await client.close()

        # no timeout given to the httpx client should not use the httpx default
        async with httpx2.AsyncClient() as http_client:
            client = AsyncAnthropic(
                base_url=base_url, api_key=api_key, _strict_response_validation=True, http_client=http_client
            )

            request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
            timeout = httpx2.Timeout(**request.extensions["timeout"])  # type: ignore
            assert timeout == DEFAULT_TIMEOUT

            await client.close()

        # explicitly passing the default timeout currently results in it being ignored
        async with httpx2.AsyncClient(timeout=HTTPX_DEFAULT_TIMEOUT) as http_client:
            client = AsyncAnthropic(
                base_url=base_url, api_key=api_key, _strict_response_validation=True, http_client=http_client
            )

            request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
            timeout = httpx2.Timeout(**request.extensions["timeout"])  # type: ignore
            assert timeout == DEFAULT_TIMEOUT  # our default

            await client.close()

    @pytest.mark.respx(base_url=base_url)
    @pytest.mark.parametrize(
        ("timeout", "assigned", "copy_options", "expected"),
        [
            pytest.param(not_given, not_given, None, 600, id="unset"),
            pytest.param(DEFAULT_TIMEOUT, not_given, None, DEFAULT_TIMEOUT.read, id="set to the default"),
            pytest.param(30, not_given, None, 30, id="set"),
            pytest.param(None, not_given, None, None, id="set to none"),
            pytest.param(not_given, not_given, {"max_retries": 1}, 600, id="copy of unset"),
            pytest.param(DEFAULT_TIMEOUT, not_given, {"max_retries": 1}, DEFAULT_TIMEOUT.read, id="copy of set"),
            pytest.param(not_given, not_given, {"timeout": DEFAULT_TIMEOUT}, DEFAULT_TIMEOUT.read, id="copy that sets"),
            pytest.param(not_given, DEFAULT_TIMEOUT, None, DEFAULT_TIMEOUT.read, id="assigned the default"),
            pytest.param(not_given, 30, None, 30, id="assigned"),
            pytest.param(not_given, DEFAULT_TIMEOUT, {"max_retries": 1}, DEFAULT_TIMEOUT.read, id="copy of assigned"),
        ],
    )
    async def test_method_default_timeout(
        self,
        respx_mock: MockRouter,
        timeout: float | Timeout | None | NotGiven,
        assigned: float | Timeout | None | NotGiven,
        copy_options: dict[str, Any] | None,
        expected: float | None,
    ) -> None:
        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200))
        client = AsyncAnthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True, timeout=timeout)
        if not isinstance(assigned, NotGiven):
            client.timeout = assigned
        if copy_options is not None:
            client = client.with_options(**copy_options)

        response = await client.messages.with_raw_response.create(
            max_tokens=1024,
            messages=[
                {
                    "content": "Hello, world",
                    "role": "user",
                }
            ],
            model="claude-opus-5-5",
        )

        assert response.http_request.extensions["timeout"]["read"] == expected

        await client.close()

    @pytest.mark.respx(base_url=base_url)
    @pytest.mark.parametrize("timeout", [not_given, 30], ids=["unset", "set"])
    async def test_method_default_timeout_request_option(
        self, respx_mock: MockRouter, timeout: float | NotGiven
    ) -> None:
        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200))
        client = AsyncAnthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True, timeout=timeout)

        response = await client.messages.with_raw_response.create(
            max_tokens=1024,
            messages=[
                {
                    "content": "Hello, world",
                    "role": "user",
                }
            ],
            model="claude-opus-5-5",
            timeout=7,
        )

        assert response.http_request.extensions["timeout"]["read"] == 7

        await client.close()

    @pytest.mark.respx(base_url=base_url)
    async def test_method_default_timeout_http_client_option(self, respx_mock: MockRouter) -> None:
        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(200))
        async with httpx2.AsyncClient(timeout=30) as http_client:
            client = AsyncAnthropic(
                base_url=base_url, api_key=api_key, _strict_response_validation=True, http_client=http_client
            )

            response = await client.messages.with_raw_response.create(
                max_tokens=1024,
                messages=[
                    {
                        "content": "Hello, world",
                        "role": "user",
                    }
                ],
                model="claude-opus-5-5",
            )

        assert response.http_request.extensions["timeout"]["read"] == 30

    @pytest.mark.respx(base_url=base_url)
    @pytest.mark.parametrize(
        ("timeout", "options", "expected"),
        [
            pytest.param(not_given, {}, 300, id="unset"),
            pytest.param(30, {}, 30, id="set on the client"),
            pytest.param(DEFAULT_TIMEOUT, {}, DEFAULT_TIMEOUT.read, id="set to the default"),
            pytest.param(not_given, {"timeout": 30}, 30, id="set on the request"),
        ],
    )
    async def test_default_stream_idle_timeout(
        self, respx_mock: MockRouter, timeout: float | Timeout | NotGiven, options: RequestOptions, expected: float
    ) -> None:
        respx_mock.get("/foo").mock(return_value=httpx2.Response(200))
        client = AsyncAnthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True, timeout=timeout)

        stream = await client.get("/foo", cast_to=object, stream=True, stream_cls=AsyncStream[object], options=options)

        assert stream.response.request.extensions["timeout"]["read"] == expected

        await stream.close()
        await client.close()

    async def test_silent_stream_times_out(self, async_client: AsyncAnthropic, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr("anthropic._base_client.DEFAULT_STREAM_IDLE_TIMEOUT", 0.1)

        def serve() -> None:
            connection, _ = server.accept()
            with connection:
                connection.recv(65536)
                time.sleep(0.3)
                connection.sendall(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n")
                select.select([connection], [], [], 5)

        with socket.create_server(("127.0.0.1", 0)) as server:
            port = server.getsockname()[1]
            thread = threading.Thread(target=serve, daemon=True)
            thread.start()

            stream = await async_client.with_options(base_url=f"http://127.0.0.1:{port}", max_retries=0).get(
                "/foo", cast_to=object, stream=True, stream_cls=AsyncStream[object]
            )

            with pytest.raises(APITimeoutError):
                async for _ in stream:
                    pass

            thread.join()

    async def test_aiohttp_stream_keeps_the_default_timeout(self, async_client: AsyncAnthropic) -> None:
        transport = httpx2.MockTransport(mirror_request_content)
        async with DefaultAioHttpClient(transport=transport) as http_client:
            stream = await async_client.with_options(http_client=http_client).get(
                "/foo", cast_to=object, stream=True, stream_cls=AsyncStream[object]
            )

            assert stream.response.request.extensions["timeout"]["read"] == DEFAULT_TIMEOUT.read

            await stream.close()

    def test_invalid_http_client(self) -> None:
        with pytest.raises(TypeError, match="Invalid `http_client` arg"):
            with httpx2.Client() as http_client:
                AsyncAnthropic(
                    base_url=base_url,
                    api_key=api_key,
                    _strict_response_validation=True,
                    http_client=cast(Any, http_client),
                )

    async def test_httpx_objects_rejected(self, async_client: AsyncAnthropic) -> None:
        # `import httpx` resolves to `httpx2` in this test suite, so fake the `httpx` classes
        class Timeout:
            __module__ = "httpx"

        class HTTPTransport:
            __module__ = "httpx._transports.default"

        class Client:
            __module__ = "httpx"

        class MyClient(Client):
            pass

        timeout: Any = Timeout()
        transport: Any = HTTPTransport()
        http_client: Any = MyClient()

        with pytest.raises(TypeError, match="Use `httpx2.Client` instead"):
            AsyncAnthropic(
                base_url=base_url, api_key=api_key, _strict_response_validation=True, http_client=http_client
            )

        with pytest.raises(TypeError, match="Use `httpx2.Timeout` instead"):
            AsyncAnthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True, timeout=timeout)

        with pytest.raises(TypeError, match="Use `httpx2.Timeout` instead"):
            await async_client.post("/foo", cast_to=httpx2.Response, options={"timeout": timeout})

        with pytest.raises(TypeError, match="Use `httpx2.HTTPTransport` instead"):
            DefaultAsyncHttpxClient(transport=transport)

    async def test_default_headers_option(self) -> None:
        test_client = AsyncAnthropic(
            base_url=base_url, api_key=api_key, _strict_response_validation=True, default_headers={"X-Foo": "bar"}
        )
        request = test_client._build_request(FinalRequestOptions(method="get", url="/foo"))
        assert request.headers.get("x-foo") == "bar"
        assert request.headers.get("x-stainless-lang") == "python"

        test_client2 = AsyncAnthropic(
            base_url=base_url,
            api_key=api_key,
            _strict_response_validation=True,
            default_headers={
                "X-Foo": "stainless",
                "X-Stainless-Lang": "my-overriding-header",
            },
        )
        request = test_client2._build_request(FinalRequestOptions(method="get", url="/foo"))
        assert request.headers.get("x-foo") == "stainless"
        assert request.headers.get("x-stainless-lang") == "my-overriding-header"

        await test_client.close()
        await test_client2.close()

    def test_validate_headers(self) -> None:
        client = AsyncAnthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True)
        request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
        assert request.headers.get("Authorization") == f"Bearer {api_key}"

        def no_default_credentials(**_kwargs: object) -> None:
            return None

        with pytest.MonkeyPatch.context() as monkeypatch:
            monkeypatch.setattr("anthropic._client.default_credentials", no_default_credentials)
            with update_env(**{"ANTHROPIC_API_KEY": Omit()}):
                client2 = AsyncAnthropic(base_url=base_url, api_key=None, _strict_response_validation=True)

        with pytest.raises(
            TypeError,
            match="Could not resolve authentication method. Expected one of api_key, auth_token, or credentials to be set. Or for the `Authorization` header to be explicitly omitted",
        ):
            client2._build_request(FinalRequestOptions(method="get", url="/foo"))

        request2 = client2._build_request(
            FinalRequestOptions(method="get", url="/foo", headers={"Authorization": Omit()})
        )
        assert request2.headers.get("Authorization") is None
        request3 = client2._build_request(
            FinalRequestOptions(method="get", url="/foo", headers={"authorization": Omit()})
        )
        assert request3.headers.get("Authorization") is None
        request4 = client2._build_request(
            FinalRequestOptions(method="get", url="/foo", headers={"authorization": "from-header"})
        )
        assert request4.headers.get_list("Authorization") == ["from-header"]

    async def test_default_headers_case_insensitive(self) -> None:
        # replaces the SDK's own `User-Agent` rather than being sent next to it
        test_client = AsyncAnthropic(
            base_url=base_url,
            api_key=api_key,
            _strict_response_validation=True,
            default_headers={"user-agent": "my-app/1.0"},
        )
        request = test_client._build_request(FinalRequestOptions(method="get", url="/foo"))
        assert request.headers.get_list("user-agent") == ["my-app/1.0"]

        await test_client.close()

    def test_extra_headers_case_insensitive(self, async_client: AsyncAnthropic) -> None:
        request = async_client.with_options(default_headers={"X-Foo": "client"})._build_request(
            FinalRequestOptions(method="post", url="/foo", **make_request_options(extra_headers={"x-foo": "request"}))
        )
        assert request.headers.get_list("x-foo") == ["request"]

    def test_omit_headers_case_insensitive(self, async_client: AsyncAnthropic) -> None:
        request = async_client.with_options(default_headers={"X-Foo": "bar"})._build_request(
            FinalRequestOptions(method="post", url="/foo", **make_request_options(extra_headers={"x-foo": Omit()}))
        )
        assert "x-foo" not in request.headers

        request = async_client.with_options(default_headers=cast("dict[str, str]", {"X-FOO": Omit()}))._build_request(
            FinalRequestOptions(method="post", url="/foo")
        )
        assert "x-foo" not in request.headers

        request = async_client._build_request(
            FinalRequestOptions(
                method="post", url="/foo", **make_request_options(extra_headers={"X-STAINLESS-LANG": Omit()})
            )
        )
        assert "x-stainless-lang" not in request.headers

        # request-time SDK headers sit in the lowest layer too, so a client-level `Omit()` also removes them
        request = async_client.with_options(
            default_headers=cast("dict[str, str]", {"X-Stainless-Retry-Count": Omit()})
        )._build_request(FinalRequestOptions(method="post", url="/foo"))
        assert "x-stainless-retry-count" not in request.headers

    def test_with_options_headers_case_insensitive(self, async_client: AsyncAnthropic) -> None:
        copied = async_client.with_options(default_headers={"X-Foo": "one"}).with_options(
            default_headers={"x-foo": "two"}
        )
        request = copied._build_request(FinalRequestOptions(method="get", url="/foo"))
        assert request.headers.get_list("x-foo") == ["two"]
        assert copied.default_headers["x-foo"] == "two"
        assert "X-Foo" not in copied.default_headers

    def test_multipart_content_type_case_insensitive(self, async_client: AsyncAnthropic) -> None:
        request = async_client._build_request(
            FinalRequestOptions.construct(
                method="post",
                url="/foo",
                headers={"content-type": "Multipart/Form-Data"},
                json_data={"foo": "bar"},
                files=[("file", ("foo.txt", b"hello world"))],
            )
        )
        content_types = request.headers.get_list("content-type")
        assert len(content_types) == 1, content_types
        assert content_types[0].startswith("multipart/form-data; boundary=")
        assert b'name="foo"' in request.read()

    async def test_default_query_option(self) -> None:
        client = AsyncAnthropic(
            base_url=base_url, api_key=api_key, _strict_response_validation=True, default_query={"query_param": "bar"}
        )
        request = client._build_request(FinalRequestOptions(method="get", url="/foo"))
        url = httpx2.URL(request.url)
        assert dict(url.params) == {"query_param": "bar"}

        request = client._build_request(
            FinalRequestOptions(
                method="get",
                url="/foo",
                params={"foo": "baz", "query_param": "overridden"},
            )
        )
        url = httpx2.URL(request.url)
        assert dict(url.params) == {"foo": "baz", "query_param": "overridden"}

        await client.close()

    async def test_hardcoded_query_params_in_url(self, async_client: AsyncAnthropic) -> None:
        request = async_client._build_request(FinalRequestOptions(method="get", url="/foo?beta=true"))
        url = httpx2.URL(request.url)
        assert dict(url.params) == {"beta": "true"}

        request = async_client._build_request(
            FinalRequestOptions(
                method="get",
                url="/foo?beta=true",
                params={"limit": "10", "page": "abc"},
            )
        )
        url = httpx2.URL(request.url)
        assert dict(url.params) == {"beta": "true", "limit": "10", "page": "abc"}

        request = async_client._build_request(
            FinalRequestOptions(
                method="get",
                url="/files/a%2Fb?beta=true",
                params={"limit": "10"},
            )
        )
        assert request.url.raw_path == b"/files/a%2Fb?beta=true&limit=10"

    def test_request_extra_json(self, client: Anthropic) -> None:
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                json_data={"foo": "bar"},
                extra_json={"baz": False},
            ),
        )
        data = json.loads(request.content.decode("utf-8"))
        assert data == {"foo": "bar", "baz": False}

        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                extra_json={"baz": False},
            ),
        )
        data = json.loads(request.content.decode("utf-8"))
        assert data == {"baz": False}

        # `extra_json` takes priority over `json_data` when keys clash
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                json_data={"foo": "bar", "baz": True},
                extra_json={"baz": None},
            ),
        )
        data = json.loads(request.content.decode("utf-8"))
        assert data == {"foo": "bar", "baz": None}

    @pytest.mark.respx(base_url=base_url)
    async def test_request_extra_json_merged_before_prepare_options(self, respx_mock: MockRouter) -> None:
        # client hooks (e.g. a `_prepare_options` that derives the URL from the body) see the body with `extra_body` applied
        seen: list[FinalRequestOptions] = []

        class Client(AsyncAnthropic):
            @override
            async def _prepare_options(self, options: FinalRequestOptions) -> FinalRequestOptions:
                seen.append(copy.deepcopy(options))
                return await super()._prepare_options(options)

        respx_mock.post("/foo").mock(return_value=httpx2.Response(200, json={}))
        client = Client(base_url=base_url, api_key=api_key, _strict_response_validation=True)

        response = await client.post(
            "/foo",
            cast_to=httpx2.Response,
            body={"foo": "bar", "baz": True},
            options=make_request_options(extra_body={"baz": None}),
        )

        assert len(seen) == 1
        assert seen[0].json_data == {"foo": "bar", "baz": None}
        assert seen[0].extra_json is None
        assert json.loads(response.request.content) == {"foo": "bar", "baz": None}

    @pytest.mark.respx(base_url=base_url)
    async def test_request_data_prepared_before_prepare_options(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # client hooks see the data as it is sent: files read, omitted keys dropped, iterables materialised, dates formatted
        seen: list[FinalRequestOptions] = []
        prepare_options = async_client._prepare_options

        async def record(options: FinalRequestOptions) -> FinalRequestOptions:
            seen.append(copy.deepcopy(options))
            return await prepare_options(options)

        monkeypatch.setattr(async_client, "_prepare_options", record)
        respx_mock.post("/foo").mock(return_value=httpx2.Response(200, json={}))
        monkeypatch.setattr("anthropic._utils._prepare.FILE_INPUT_MARKERS", (("type", "base64", "data"),))
        path = tmp_path / "file.bin"
        path.write_bytes(b"Hello")

        await async_client.post(
            "/foo",
            cast_to=httpx2.Response,
            body={
                "source": {"type": "base64", "data": path},
                "dropped": Omit(),
                "at": datetime(2024, 1, 2, 3, 4, 5, tzinfo=timezone.utc),
            },
            options=make_request_options(
                query={"since": datetime(2024, 1, 2, 3, 4, 5)},
                extra_body={"baz": (1, 2), "on": date(2024, 1, 2)},
                extra_query={"filter": {"q": Omit(), "r": 1}},
            ),
        )

        assert len(seen) == 1
        assert seen[0].json_data == {
            "source": {"type": "base64", "data": "SGVsbG8="},
            "at": "2024-01-02T03:04:05+00:00",
            "baz": [1, 2],
            "on": "2024-01-02",
        }
        assert seen[0].params == {"since": "2024-01-02T03:04:05", "filter": {"r": 1}}

    @pytest.mark.respx(base_url=base_url)
    async def test_request_does_not_modify_the_options_it_is_given(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic
    ) -> None:
        respx_mock.post("/foo").mock(return_value=httpx2.Response(200, json={}))
        options = FinalRequestOptions.construct(
            method="post",
            url="/foo",
            json_data={"foo": "bar", "at": datetime(2024, 1, 2, 3, 4, 5, tzinfo=timezone.utc)},
            extra_json={"baz": (1, 2)},
            params={"since": date(2024, 1, 2)},
        )
        json_data, extra_json, params = options.json_data, options.extra_json, options.params

        response = await async_client.request(httpx2.Response, options)

        # what is sent is merged and prepared
        assert json.loads(response.request.content) == {"foo": "bar", "at": "2024-01-02T03:04:05+00:00", "baz": [1, 2]}
        assert response.request.url.params["since"] == "2024-01-02"
        # on a copy: the caller's options still hold the objects they were given, unchanged
        assert options.json_data is json_data
        assert options.extra_json is extra_json
        assert options.params is params
        assert json_data == {"foo": "bar", "at": datetime(2024, 1, 2, 3, 4, 5, tzinfo=timezone.utc)}
        assert extra_json == {"baz": (1, 2)}
        assert params == {"since": date(2024, 1, 2)}

    def test_request_extra_headers(self, client: Anthropic) -> None:
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(extra_headers={"X-Foo": "Foo"}),
            ),
        )
        assert request.headers.get("X-Foo") == "Foo"

        # `extra_headers` takes priority over `default_headers` when keys clash
        request = client.with_options(default_headers={"X-Bar": "true"})._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(
                    extra_headers={"X-Bar": "false"},
                ),
            ),
        )
        assert request.headers.get("X-Bar") == "false"

    def test_request_extra_headers_httpx_headers(self, async_client: AsyncAnthropic) -> None:
        # `httpx2.Headers` is accepted anywhere a header mapping is, in addition to a plain dict
        request = async_client.with_options(default_headers=httpx2.Headers({"X-Bar": "true"}))._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(extra_headers=httpx2.Headers({"X-Foo": "Foo", "X-Bar": "false"})),
            ),
        )
        assert request.headers.get("X-Foo") == "Foo"
        # `extra_headers` still takes priority over `default_headers` when keys clash
        assert request.headers.get("X-Bar") == "false"

    def test_request_x_stainless_helper_header_appends(self, async_client: AsyncAnthropic) -> None:
        # `x-stainless-helper` accumulates across mappings instead of being clobbered,
        # so a helper set on the client and one passed per-request both survive.
        request = async_client.with_options(default_headers={"x-stainless-helper": "session_runner"})._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(extra_headers={"x-stainless-helper": "message_batches"}),
            ),
        )
        assert request.headers.get("x-stainless-helper") == "session_runner, message_batches"

    def test_request_x_stainless_helper_header_dedupes(self, async_client: AsyncAnthropic) -> None:
        # the same helper set in both places is recorded once
        request = async_client.with_options(default_headers={"x-stainless-helper": "session_runner"})._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(extra_headers={"x-stainless-helper": "session_runner"}),
            ),
        )
        assert request.headers.get("x-stainless-helper") == "session_runner"

    def test_request_x_stainless_helper_header_collapses_case_variants(self, async_client: AsyncAnthropic) -> None:
        # differently-cased duplicates of the helper header fold into a single
        # deduplicated value instead of being sent as conflicting entries
        copied = async_client.with_options(
            default_headers={"X-Stainless-Helper": "parent", "x-stainless-helper": "scoped"},
        )
        request = copied._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(extra_headers={"x-stainless-helper": "message_batches"}),
            ),
        )
        assert request.headers.get("x-stainless-helper") == "parent, scoped, message_batches"

    def test_request_x_stainless_helper_header_dedupes_multi_value(self, async_client: AsyncAnthropic) -> None:
        # comma-separated values (e.g. several tagged tools) are deduplicated per token
        copied = async_client.with_options(default_headers={"x-stainless-helper": "session_runner, memory_tool"})
        request = copied._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(extra_headers={"x-stainless-helper": "memory_tool, message_batches"}),
            ),
        )
        assert request.headers.get("x-stainless-helper") == "session_runner, memory_tool, message_batches"

    def test_copy_x_stainless_helper_header_appends(self, async_client: AsyncAnthropic) -> None:
        # stacking `default_headers` via copy()/with_options accumulates the
        # helper instead of clobbering, so e.g. a scoped sub-client's tag adds to
        # one already carried by the parent.
        copied = async_client.with_options(default_headers={"x-stainless-helper": "parent"}).with_options(
            default_headers={"x-stainless-helper": "child"}
        )
        request = copied._build_request(FinalRequestOptions(method="post", url="/foo"))
        assert request.headers.get("x-stainless-helper") == "parent, child"

    def test_copy_preserves_header_removal(self, async_client: AsyncAnthropic) -> None:
        # an Omit removal set on the client still survives a subsequent copy()
        copied = async_client.with_options(
            default_headers=cast("dict[str, str]", {"X-Foo": Omit()}),
        ).with_options(default_headers={"X-Bar": "true"})
        request = copied._build_request(FinalRequestOptions(method="post", url="/foo"))
        assert request.headers.get("X-Foo") is None
        assert request.headers.get("X-Bar") == "true"

    def test_request_extra_query(self, client: Anthropic) -> None:
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(
                    extra_query={"my_query_param": "Foo"},
                ),
            ),
        )
        params = dict(request.url.params)
        assert params == {"my_query_param": "Foo"}

        # if both `query` and `extra_query` are given, they are merged
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(
                    query={"bar": "1"},
                    extra_query={"foo": "2"},
                ),
            ),
        )
        params = dict(request.url.params)
        assert params == {"bar": "1", "foo": "2"}

        # `extra_query` takes priority over `query` when keys clash
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                **make_request_options(
                    query={"foo": "1"},
                    extra_query={"foo": "2"},
                ),
            ),
        )
        params = dict(request.url.params)
        assert params == {"foo": "2"}

    def test_request_query_spaces(self, client: Anthropic) -> None:
        request = client._build_request(
            FinalRequestOptions(
                method="get",
                url="/foo",
                **make_request_options(
                    query={"foo": "a b+c"},
                    extra_query={"bar": "d e"},
                ),
            ),
        )
        assert request.url.query == b"foo=a%20b%2Bc&bar=d%20e"

        # a query in a URL that the caller wrote is sent as it is
        request = client._build_request(FinalRequestOptions(method="get", url="/foo?bar=a+b"))
        assert request.url.query == b"bar=a+b"

    def test_multipart_repeating_array(self, async_client: AsyncAnthropic) -> None:
        request = async_client._build_request(
            FinalRequestOptions.construct(
                method="post",
                url="/foo",
                headers={"Content-Type": "multipart/form-data; boundary=6b7ba517decee4a450543ea6ae821c82"},
                json_data={"array": ["foo", "bar"]},
                files=[("foo.txt", b"hello world")],
            )
        )

        assert request.read().split(b"\r\n") == [
            b"--6b7ba517decee4a450543ea6ae821c82",
            b'Content-Disposition: form-data; name="array[]"',
            b"",
            b"foo",
            b"--6b7ba517decee4a450543ea6ae821c82",
            b'Content-Disposition: form-data; name="array[]"',
            b"",
            b"bar",
            b"--6b7ba517decee4a450543ea6ae821c82",
            b'Content-Disposition: form-data; name="foo.txt"; filename="upload"',
            b"Content-Type: application/octet-stream",
            b"",
            b"hello world",
            b"--6b7ba517decee4a450543ea6ae821c82--",
            b"",
        ]

    @pytest.mark.respx(base_url=base_url)
    async def test_binary_content_upload(self, respx_mock: MockRouter, async_client: AsyncAnthropic) -> None:
        respx_mock.post("/upload").mock(side_effect=mirror_request_content)

        file_content = b"Hello, this is a test file."

        response = await async_client.post(
            "/upload",
            content=file_content,
            cast_to=httpx2.Response,
            options={"headers": {"Content-Type": "application/octet-stream"}},
        )

        assert response.status_code == 200
        assert response.request.headers["Content-Type"] == "application/octet-stream"
        assert response.content == file_content

    async def test_binary_content_upload_with_asynciterator(self) -> None:
        file_content = b"Hello, this is a test file."
        counter = Counter()
        iterator = _make_async_iterator([file_content], counter=counter)

        async def mock_handler(request: httpx2.Request) -> httpx2.Response:
            assert counter.value == 0, "the request body should not have been read"
            return httpx2.Response(200, content=await request.aread())

        async with AsyncAnthropic(
            base_url=base_url,
            api_key=api_key,
            _strict_response_validation=True,
            http_client=httpx2.AsyncClient(transport=MockTransport(handler=mock_handler)),
        ) as client:
            response = await client.post(
                "/upload",
                content=iterator,
                cast_to=httpx2.Response,
                options={"headers": {"Content-Type": "application/octet-stream"}},
            )

            assert response.status_code == 200
            assert response.request.headers["Content-Type"] == "application/octet-stream"
            assert response.content == file_content
            assert counter.value == 1

    async def test_binary_content_upload_with_body_is_rejected(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(
            TypeError, match="Passing raw bytes as `body` is not supported, pass them as `content` instead"
        ):
            await async_client.post(
                "/upload",
                body=b"Hello, this is a test file.",
                cast_to=httpx2.Response,
                options={"headers": {"Content-Type": "application/octet-stream"}},
            )

    @pytest.mark.respx(base_url=base_url)
    async def test_basic_union_response(self, respx_mock: MockRouter, async_client: AsyncAnthropic) -> None:
        class Model1(BaseModel):
            name: str

        class Model2(BaseModel):
            foo: str

        respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

        response = await async_client.get("/foo", cast_to=cast(Any, Union[Model1, Model2]))
        assert isinstance(response, Model2)
        assert response.foo == "bar"

    @pytest.mark.respx(base_url=base_url)
    async def test_union_response_different_types(self, respx_mock: MockRouter, async_client: AsyncAnthropic) -> None:
        """Union of objects with the same field name using a different type"""

        class Model1(BaseModel):
            foo: int

        class Model2(BaseModel):
            foo: str

        respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

        response = await async_client.get("/foo", cast_to=cast(Any, Union[Model1, Model2]))
        assert isinstance(response, Model2)
        assert response.foo == "bar"

        respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={"foo": 1}))

        response = await async_client.get("/foo", cast_to=cast(Any, Union[Model1, Model2]))
        assert isinstance(response, Model1)
        assert response.foo == 1

    @pytest.mark.respx(base_url=base_url)
    async def test_non_application_json_content_type_for_json_data(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic
    ) -> None:
        """
        Response that sets Content-Type to something other than application/json but returns json data
        """

        class Model(BaseModel):
            foo: int

        respx_mock.get("/foo").mock(
            return_value=httpx2.Response(
                200,
                content=json.dumps({"foo": 2}),
                headers={"Content-Type": "application/text"},
            )
        )

        response = await async_client.get("/foo", cast_to=Model)
        assert isinstance(response, Model)
        assert response.foo == 2

    async def test_base_url_setter(self) -> None:
        client = AsyncAnthropic(
            base_url="https://example.com/from_init", api_key=api_key, _strict_response_validation=True
        )
        assert client.base_url == "https://example.com/from_init/"

        client.base_url = "https://example.com/from_setter"  # type: ignore[assignment]

        assert client.base_url == "https://example.com/from_setter/"

        await client.close()

    async def test_base_url_env(self) -> None:
        with update_env(ANTHROPIC_BASE_URL="http://localhost:5000/from/env"):
            client = AsyncAnthropic(api_key=api_key, _strict_response_validation=True)
            assert client.base_url == "http://localhost:5000/from/env/"

    @pytest.mark.parametrize(
        "client",
        [
            AsyncAnthropic(
                base_url="http://localhost:5000/custom/path/", api_key=api_key, _strict_response_validation=True
            ),
            AsyncAnthropic(
                base_url="http://localhost:5000/custom/path/",
                api_key=api_key,
                _strict_response_validation=True,
                http_client=httpx2.AsyncClient(),
            ),
        ],
        ids=["standard", "custom http client"],
    )
    async def test_base_url_trailing_slash(self, client: AsyncAnthropic) -> None:
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                json_data={"foo": "bar"},
            ),
        )
        assert request.url == "http://localhost:5000/custom/path/foo"
        await client.close()

    @pytest.mark.parametrize(
        "client",
        [
            AsyncAnthropic(
                base_url="http://localhost:5000/custom/path/", api_key=api_key, _strict_response_validation=True
            ),
            AsyncAnthropic(
                base_url="http://localhost:5000/custom/path/",
                api_key=api_key,
                _strict_response_validation=True,
                http_client=httpx2.AsyncClient(),
            ),
        ],
        ids=["standard", "custom http client"],
    )
    async def test_base_url_no_trailing_slash(self, client: AsyncAnthropic) -> None:
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="/foo",
                json_data={"foo": "bar"},
            ),
        )
        assert request.url == "http://localhost:5000/custom/path/foo"
        await client.close()

    @pytest.mark.parametrize(
        "client",
        [
            AsyncAnthropic(
                base_url="http://localhost:5000/custom/path/", api_key=api_key, _strict_response_validation=True
            ),
            AsyncAnthropic(
                base_url="http://localhost:5000/custom/path/",
                api_key=api_key,
                _strict_response_validation=True,
                http_client=httpx2.AsyncClient(),
            ),
        ],
        ids=["standard", "custom http client"],
    )
    async def test_absolute_request_url(self, client: AsyncAnthropic) -> None:
        request = client._build_request(
            FinalRequestOptions(
                method="post",
                url="https://myapi.com/foo",
                json_data={"foo": "bar"},
            ),
        )
        assert request.url == "https://myapi.com/foo"
        await client.close()

    async def test_copied_client_does_not_close_http(self) -> None:
        test_client = AsyncAnthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True)
        assert not test_client.is_closed()

        copied = test_client.copy()
        assert copied is not test_client

        del copied

        await asyncio.sleep(0.2)
        assert not test_client.is_closed()

    async def test_client_context_manager(self) -> None:
        test_client = AsyncAnthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True)
        async with test_client as c2:
            assert c2 is test_client
            assert not c2.is_closed()
            assert not test_client.is_closed()
        assert test_client.is_closed()

    @pytest.mark.respx(base_url=base_url)
    async def test_client_response_validation_error(self, respx_mock: MockRouter, async_client: AsyncAnthropic) -> None:
        class Model(BaseModel):
            foo: str

        respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={"foo": {"invalid": True}}))

        with pytest.raises(APIResponseValidationError) as exc:
            await async_client.get("/foo", cast_to=Model)

        assert isinstance(exc.value.__cause__, ValidationError)

    async def test_client_max_retries_validation(self) -> None:
        with pytest.raises(TypeError, match=r"max_retries cannot be None"):
            AsyncAnthropic(
                base_url=base_url, api_key=api_key, _strict_response_validation=True, max_retries=cast(Any, None)
            )

    async def test_none_path_param_is_rejected(self, async_client: AsyncAnthropic) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `message_batch_id` but received None"):
            await async_client.messages.batches.with_raw_response.retrieve(message_batch_id=cast(Any, None))

    @pytest.mark.respx(base_url=base_url)
    async def test_default_stream_cls(self, respx_mock: MockRouter, async_client: AsyncAnthropic) -> None:
        class Model(BaseModel):
            name: str

        respx_mock.post("/foo").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

        stream = await async_client.post("/foo", cast_to=Model, stream=True, stream_cls=AsyncStream[Model])
        assert isinstance(stream, AsyncStream)
        await stream.response.aclose()

    @pytest.mark.respx(base_url=base_url)
    async def test_received_text_for_expected_json(self, respx_mock: MockRouter) -> None:
        class Model(BaseModel):
            name: str

        respx_mock.get("/foo").mock(return_value=httpx2.Response(200, text="my-custom-format"))

        strict_client = AsyncAnthropic(base_url=base_url, api_key=api_key, _strict_response_validation=True)

        with pytest.raises(APIResponseValidationError):
            await strict_client.get("/foo", cast_to=Model)

        non_strict_client = AsyncAnthropic(base_url=base_url, api_key=api_key, _strict_response_validation=False)

        response = await non_strict_client.get("/foo", cast_to=Model)
        assert isinstance(response, str)  # type: ignore[unreachable]

        await strict_client.close()
        await non_strict_client.close()

    @pytest.mark.parametrize(
        "remaining_retries,retry_after,timeout",
        [
            [3, "20", 20],
            [3, "0", 0.5],
            [3, "-10", 0.5],
            [3, "60", 60],
            [3, "61", 61],
            [3, "Fri, 29 Sep 2023 16:26:57 GMT", 20],
            [3, "Fri, 29 Sep 2023 16:26:37 GMT", 0.5],
            [3, "Fri, 29 Sep 2023 16:26:27 GMT", 0.5],
            [3, "Fri, 29 Sep 2023 16:27:37 GMT", 60],
            [3, "Fri, 29 Sep 2023 16:27:38 GMT", 61],
            [3, "99999999999999999999999999999999999", 4294967],
            [3, "inf", 4294967],
            [3, "nan", 0.5],
            [3, "Zun, 29 Sep 2023 16:26:27 GMT", 0.5],
            [3, "", 0.5],
            [2, "", 0.5 * 2.0],
            [1, "", 0.5 * 4.0],
            [-1100, "", 8],  # test large number potentially overflowing
        ],
    )
    async def test_parse_retry_after_header(
        self,
        remaining_retries: int,
        retry_after: str,
        timeout: float,
        async_client: AsyncAnthropic,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr("time.time", lambda: 1696004797)

        headers = httpx2.Headers({"retry-after": retry_after})
        options = FinalRequestOptions(method="get", url="/foo", max_retries=3)
        calculated = async_client._calculate_retry_timeout(remaining_retries, options, headers)
        assert calculated == pytest.approx(timeout, 0.5 * 0.875)  # pyright: ignore[reportUnknownMemberType]

    @pytest.mark.respx(base_url=base_url)
    async def test_retrying_timeout_errors_doesnt_leak(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        respx_mock.post("/v1/messages").mock(side_effect=httpx2.TimeoutException("Test timeout error"))

        with pytest.raises(APITimeoutError):
            await async_client.messages.with_streaming_response.create(
                max_tokens=1024,
                messages=[
                    {
                        "content": "Hello, world",
                        "role": "user",
                    }
                ],
                model="claude-opus-5-5",
            ).__aenter__()

        assert _get_open_connections(async_client) == 0

    @pytest.mark.respx(base_url=base_url)
    async def test_retrying_status_errors_doesnt_leak(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        respx_mock.post("/v1/messages").mock(return_value=httpx2.Response(500))

        with pytest.raises(APIStatusError):
            await async_client.messages.with_streaming_response.create(
                max_tokens=1024,
                messages=[
                    {
                        "content": "Hello, world",
                        "role": "user",
                    }
                ],
                model="claude-opus-5-5",
            ).__aenter__()
        assert _get_open_connections(async_client) == 0

    @pytest.mark.parametrize("failures_before_success", [0, 2, 4])
    @pytest.mark.respx(base_url=base_url)
    @pytest.mark.parametrize("failure_mode", ["status", "exception"])
    async def test_retries_taken(
        self,
        async_client: AsyncAnthropic,
        failures_before_success: int,
        failure_mode: Literal["status", "exception"],
        respx_mock: MockRouter,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        client = async_client.with_options(max_retries=4)

        nb_retries = 0

        def retry_handler(_request: httpx2.Request) -> httpx2.Response:
            nonlocal nb_retries
            if nb_retries < failures_before_success:
                nb_retries += 1
                if failure_mode == "exception":
                    raise RuntimeError("oops")
                return httpx2.Response(500)
            return httpx2.Response(200)

        respx_mock.post("/v1/messages").mock(side_effect=retry_handler)

        response = await client.messages.with_raw_response.create(
            max_tokens=1024,
            messages=[
                {
                    "content": "Hello, world",
                    "role": "user",
                }
            ],
            model="claude-opus-5-5",
        )

        assert response.retries_taken == failures_before_success
        assert int(response.http_request.headers.get("x-stainless-retry-count")) == failures_before_success

    @pytest.mark.parametrize("should_retry, attempts", [(None, 3), ("true", 3), ("false", 1)])
    @pytest.mark.parametrize(
        "failure, raised",
        [
            (httpx2.ReadError, APIConnectionError),
            (httpx2.ReadTimeout, APITimeoutError),
        ],
    )
    @pytest.mark.respx(base_url=base_url)
    async def test_dropped_response_body(
        self,
        async_client: AsyncAnthropic,
        failure: Type[httpx2.TransportError],
        raised: Type[APIConnectionError],
        should_retry: Optional[str],
        attempts: int,
        respx_mock: MockRouter,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        client = async_client.with_options(max_retries=2)
        headers = {} if should_retry is None else {"x-should-retry": should_retry}

        def dropped(_request: httpx2.Request) -> httpx2.Response:
            return httpx2.Response(200, headers=headers, stream=DroppedBody(failure("failed")))

        route = respx_mock.post("/v1/messages").mock(side_effect=dropped)

        with pytest.raises(raised) as exc_info:
            await client.messages.create(
                max_tokens=1024,
                messages=[
                    {
                        "content": "Hello, world",
                        "role": "user",
                    }
                ],
                model="claude-opus-5-5",
            )

        assert type(exc_info.value) is raised
        assert type(exc_info.value.__cause__) is failure
        assert route.call_count == attempts

    @pytest.mark.parametrize("failures_before_success", [0, 2, 4])
    @pytest.mark.respx(base_url=base_url)
    async def test_omit_retry_count_header(
        self,
        async_client: AsyncAnthropic,
        failures_before_success: int,
        respx_mock: MockRouter,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        client = async_client.with_options(max_retries=4)

        nb_retries = 0

        def retry_handler(_request: httpx2.Request) -> httpx2.Response:
            nonlocal nb_retries
            if nb_retries < failures_before_success:
                nb_retries += 1
                return httpx2.Response(500)
            return httpx2.Response(200)

        respx_mock.post("/v1/messages").mock(side_effect=retry_handler)

        response = await client.messages.with_raw_response.create(
            max_tokens=1024,
            messages=[
                {
                    "content": "Hello, world",
                    "role": "user",
                }
            ],
            model="claude-opus-5-5",
            extra_headers={"x-stainless-retry-count": Omit()},
        )

        assert len(response.http_request.headers.get_list("x-stainless-retry-count")) == 0

    @pytest.mark.parametrize("failures_before_success", [0, 2, 4])
    @pytest.mark.respx(base_url=base_url)
    async def test_overwrite_retry_count_header(
        self,
        async_client: AsyncAnthropic,
        failures_before_success: int,
        respx_mock: MockRouter,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        client = async_client.with_options(max_retries=4)

        nb_retries = 0

        def retry_handler(_request: httpx2.Request) -> httpx2.Response:
            nonlocal nb_retries
            if nb_retries < failures_before_success:
                nb_retries += 1
                return httpx2.Response(500)
            return httpx2.Response(200)

        respx_mock.post("/v1/messages").mock(side_effect=retry_handler)

        response = await client.messages.with_raw_response.create(
            max_tokens=1024,
            messages=[
                {
                    "content": "Hello, world",
                    "role": "user",
                }
            ],
            model="claude-opus-5-5",
            extra_headers={"x-stainless-retry-count": "42"},
        )

        assert response.http_request.headers.get("x-stainless-retry-count") == "42"
        assert response.http_request.extensions["retries_taken"] == failures_before_success

    @pytest.mark.respx(base_url=base_url)
    async def test_every_attempt_has_the_qualifiers(
        self,
        async_client: AsyncAnthropic,
        respx_mock: MockRouter,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        seen: list[object] = []

        async def prepare_options(options: FinalRequestOptions) -> FinalRequestOptions:
            seen.append(options.qualifiers)
            return options

        client = async_client.with_options(max_retries=1)
        monkeypatch.setattr(client, "_prepare_options", prepare_options)
        respx_mock.get("/foo").mock(side_effect=[httpx2.Response(500), httpx2.Response(200)])

        await client.get("/foo", cast_to=httpx2.Response, options=make_request_options(qualifiers={"variant": "b"}))

        assert seen == [{"variant": "b"}, {"variant": "b"}]

    @pytest.mark.respx(base_url=base_url)
    async def test_middleware_runs_in_order_for_every_attempt(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        events: list[str] = []
        sent: list[str] = []

        async def outer(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
            assert "x-trail" not in request.headers
            events.append(f"outer {request.retries_taken}")
            response = await call_next(request.copy(headers={**request.headers, "x-trail": "outer"}))
            events.append(f"outer got {response.status_code}")
            return response

        async def inner(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
            events.append(f"inner {request.retries_taken}")
            return await call_next(
                request.copy(headers={**request.headers, "x-trail": f"{request.headers['x-trail']}, inner"})
            )

        def handler(request: httpx2.Request) -> httpx2.Response:
            sent.append(request.headers["x-trail"])
            return httpx2.Response(500 if len(sent) == 1 else 200, json={"foo": "bar"})

        respx_mock.get("/foo").mock(side_effect=handler)

        await async_client.with_options(middleware=[outer, inner], max_retries=1).get("/foo", cast_to=object)

        assert events == ["outer 0", "inner 0", "outer got 500", "outer 1", "inner 1", "outer got 200"]
        assert sent == ["outer, inner", "outer, inner"]

    @pytest.mark.respx(base_url=base_url)
    async def test_middleware_error_response_raises_for_the_caller(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic
    ) -> None:
        statuses: list[int] = []

        async def middleware(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
            response = await call_next(request)
            statuses.append(response.status_code)
            return response

        respx_mock.get("/foo").mock(return_value=httpx2.Response(404, json={}))

        with pytest.raises(APIStatusError) as exc_info:
            await async_client.with_options(middleware=[middleware]).get("/foo", cast_to=object)

        assert exc_info.value.status_code == 404
        assert statuses == [404]

    @pytest.mark.respx(base_url=base_url)
    async def test_middleware_keeps_the_status_handling_of_a_raw_httpx_response(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        async def middleware(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
            return await call_next(request)

        route = respx_mock.get("/foo").mock(side_effect=[httpx2.Response(500), httpx2.Response(404)])

        with pytest.raises(APIStatusError) as exc_info:
            await async_client.with_options(middleware=[middleware], max_retries=1).get("/foo", cast_to=httpx2.Response)

        assert exc_info.value.status_code == 404
        assert route.call_count == 2

    @pytest.mark.respx(base_url=base_url)
    async def test_middleware_can_answer_without_a_request(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic
    ) -> None:
        answers: list[AsyncAPIResponse[Any]] = []

        async def cached(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
            if not answers:
                answers.append(await call_next(request))
            return answers[0]

        route = respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))
        client = async_client.with_options(middleware=[cached])

        assert await client.get("/foo", cast_to=object) == {"foo": "bar"}
        assert await client.get("/foo", cast_to=object) == {"foo": "bar"}
        assert route.call_count == 1

    @pytest.mark.parametrize(("error", "expected"), [(RetryableError("again"), [0, 1]), (ValueError("oops"), [0])])
    @pytest.mark.respx(base_url=base_url)
    async def test_only_a_retryable_middleware_error_is_retried(
        self,
        respx_mock: MockRouter,
        async_client: AsyncAnthropic,
        error: Exception,
        expected: list[int],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(BaseClient, "_calculate_retry_timeout", _low_retry_timeout)

        attempts: list[int] = []

        async def failing(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
            attempts.append(request.retries_taken)
            await call_next(request)
            raise error

        respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={}))

        with pytest.raises(type(error)) as exc_info:
            await async_client.with_options(middleware=[failing], max_retries=1).get("/foo", cast_to=object)

        assert exc_info.value is error
        assert attempts == expected

    @pytest.mark.respx(base_url=base_url)
    async def test_middleware_error_marked_not_to_retry_is_not_retried(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic
    ) -> None:
        error = RetryableError("again")
        errors_not_to_retry[id(error)] = error

        async def failing(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
            await call_next(request)
            raise error

        route = respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={}))

        with pytest.raises(RetryableError):
            await async_client.with_options(middleware=[failing], max_retries=1).get("/foo", cast_to=object)

        assert route.call_count == 1

    @pytest.mark.respx(base_url=base_url)
    async def test_middleware_sees_and_changes_client_headers(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic
    ) -> None:
        seen: list[Headers] = []
        sent: list[httpx2.Headers] = []

        async def middleware(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
            seen.append(request.headers)
            return await call_next(request.copy(headers={"x-removed": Omit(), "x-changed": "middleware"}))

        def handler(request: httpx2.Request) -> httpx2.Response:
            sent.append(request.headers)
            return httpx2.Response(200, json={})

        respx_mock.get("/foo").mock(side_effect=handler)
        client = async_client.with_options(
            middleware=[middleware],
            default_headers={"X-Kept": "client", "X-Removed": "client", "X-Changed": "client", "X-Call": "client"},
        )

        await client.get("/foo", cast_to=object, options={"headers": {"x-call": "call"}})

        assert seen[0]["x-kept"] == "client"
        assert seen[0]["x-call"] == "call"
        assert sent[0]["x-kept"] == "client"
        assert "x-removed" not in sent[0]
        assert sent[0].get_list("x-changed") == ["middleware"]

    @pytest.mark.parametrize("url", ["/foo", "/foo?bar=baz", f"{base_url}/foo?bar=baz"])
    @pytest.mark.respx(base_url=base_url)
    async def test_middleware_sees_the_path_without_the_query(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic, url: str
    ) -> None:
        paths: list[str] = []

        async def middleware(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
            paths.append(request.path)
            return await call_next(request)

        respx_mock.get("/foo").mock(return_value=httpx2.Response(200, json={}))

        await async_client.with_options(middleware=[middleware]).get(url, cast_to=object)

        assert paths == ["/foo"]

    @pytest.mark.respx(base_url=base_url)
    async def test_middleware_header_set_to_none_is_not_ignored(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic
    ) -> None:
        async def middleware(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
            return await call_next(request.copy(headers={"x-new": cast(Any, None)}))

        with pytest.raises((AttributeError, TypeError)):
            await async_client.with_options(middleware=[middleware]).get("/foo", cast_to=object)

        assert not respx_mock.calls

    @pytest.mark.respx(base_url=base_url)
    async def test_middleware_with_a_streaming_response(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic
    ) -> None:
        async def middleware(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
            assert request.stream
            return await call_next(request)

        respx_mock.post("/foo").mock(return_value=httpx2.Response(200, json={"foo": "bar"}))

        stream = await async_client.with_options(middleware=[middleware]).post(
            "/foo", cast_to=object, stream=True, stream_cls=AsyncStream[object]
        )

        assert isinstance(stream, AsyncStream)
        await stream.response.aclose()

    def test_copies_keep_replace_or_extend_the_middleware(self, async_client: AsyncAnthropic) -> None:
        async def first(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
            return await call_next(request)

        async def second(request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
            return await call_next(request)

        client = async_client.with_options(middleware=[first])

        assert client.middleware == (first,)
        assert client.copy().middleware == (first,)
        assert client.copy(middleware=[second]).middleware == (second,)
        assert client.copy(middleware=None).middleware == ()
        assert client.with_middleware(second).middleware == (first, second)
        assert client.middleware == (first,)

    def test_rejects_middleware_for_the_other_client(self, async_client: AsyncAnthropic) -> None:
        def middleware(request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
            return call_next(request)

        with pytest.raises(TypeError):
            async_client.with_options(middleware=[middleware])

    async def test_get_platform(self) -> None:
        platform = await asyncify(get_platform)()
        assert isinstance(platform, (str, OtherPlatform))

    def test_platform_headers_do_not_spawn_subprocesses(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # a cold process resolves `platform.uname().processor` lazily by running `uname -p`
        monkeypatch.setattr("platform._uname_cache", None, raising=False)

        spawned: list[object] = []

        def fake_popen(*args: object, **kwargs: object) -> None:
            spawned.append(args[0] if args else kwargs.get("args"))
            raise OSError("unexpected subprocess")

        monkeypatch.setattr("subprocess.Popen", fake_popen)

        get_platform()
        get_architecture()

        assert spawned == []

    async def test_proxy_environment_variables(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Test that the proxy environment variables are set correctly
        monkeypatch.setenv("HTTPS_PROXY", "https://example.org")
        # Delete in case our environment has any proxy env vars set
        monkeypatch.delenv("HTTP_PROXY", raising=False)
        monkeypatch.delenv("ALL_PROXY", raising=False)
        monkeypatch.delenv("NO_PROXY", raising=False)
        monkeypatch.delenv("http_proxy", raising=False)
        monkeypatch.delenv("https_proxy", raising=False)
        monkeypatch.delenv("all_proxy", raising=False)
        monkeypatch.delenv("no_proxy", raising=False)

        client = DefaultAsyncHttpxClient()

        mounts = tuple(client._mounts.items())
        assert len(mounts) == 1
        assert mounts[0][0].pattern == "https://"

    async def test_default_client_creation(self) -> None:
        # Ensure that the client can be initialized without any exceptions
        DefaultAsyncHttpxClient(
            verify=True,
            cert=None,
            trust_env=True,
            http1=True,
            http2=False,
            limits=httpx2.Limits(max_connections=100, max_keepalive_connections=20),
        )

    async def test_aiohttp_refused_connection_is_not_a_timeout(self, async_client: AsyncAnthropic) -> None:
        with socket.socket() as socket_that_never_listens:
            socket_that_never_listens.bind(("127.0.0.1", 0))
            port = socket_that_never_listens.getsockname()[1]

            async with DefaultAioHttpClient() as http_client:
                client = async_client.with_options(
                    base_url=f"http://127.0.0.1:{port}", http_client=http_client, max_retries=0
                )

                with pytest.raises(APIConnectionError) as exc_info:
                    await client.get("/foo", cast_to=httpx2.Response)

        assert not isinstance(exc_info.value, APITimeoutError)

    @pytest.mark.parametrize(
        ("url", "connection"),
        [
            ("https://example.com", "Connection to example.com"),
            ("https://example.com:8443/path?query=value", "Connection to example.com:8443"),
            ("https://user:password@example.com", "Connection to example.com"),
            ("http://[::1]:8080", "Connection to [::1]:8080"),
            ("example.com", "Connection"),
        ],
        ids=["host", "port, path and query", "user info", "ipv6", "no host"],
    )
    async def test_connection_error_message_names_only_the_host_and_port(
        self, async_client: AsyncAnthropic, url: str, connection: str
    ) -> None:
        with pytest.raises(APIConnectionError) as exc_info:
            await async_client.with_options(
                base_url=url,
                http_client=httpx2.AsyncClient(transport=transport_that_raises(httpx2.ConnectError("refused"))),
                max_retries=0,
            ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == f"{connection} failed: refused"

    @pytest.mark.parametrize(
        ("error", "message"),
        [
            (httpx2.ConnectError("refused"), "Connection to other.example.com failed: refused"),
            (httpx2.ConnectTimeout("timed out"), "Request to other.example.com timed out after 1s"),
        ],
    )
    async def test_error_message_names_the_host_that_a_redirect_led_to(
        self, async_client: AsyncAnthropic, error: Exception, message: str
    ) -> None:
        def handler(request: httpx2.Request) -> httpx2.Response:
            if request.url.host == "example.com":
                return httpx2.Response(307, headers={"Location": "https://other.example.com/foo"})
            raise error

        with pytest.raises(APIConnectionError) as exc_info:
            await async_client.with_options(
                base_url="https://example.com",
                timeout=1,
                http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler), follow_redirects=True),
                max_retries=0,
            ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == message

    async def test_connection_error_message_for_an_error_that_has_no_request(
        self, async_client: AsyncAnthropic
    ) -> None:
        async def raise_error(_request: httpx2.Request) -> None:
            raise httpx2.ConnectError("refused")

        with pytest.raises(APIConnectionError) as exc_info:
            await async_client.with_options(
                base_url="https://example.com",
                http_client=httpx2.AsyncClient(event_hooks={"request": [raise_error]}),
                max_retries=0,
            ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == "Connection to example.com failed: refused"

    @pytest.mark.parametrize(
        ("errors", "reason"),
        [
            ([httpx2.ConnectError("text")], "text"),
            ([httpx2.ProxyError("text")], "text"),
            ([httpx2.RemoteProtocolError("text")], "text"),
            ([httpx2.LocalProtocolError("text")], "LocalProtocolError"),
            ([httpx2.TooManyRedirects("outer"), httpx2.ConnectError("inner")], "TooManyRedirects"),
            ([httpx2.DecodingError("outer"), zlib.error("inner")], "DecodingError"),
            ([httpx2.ReadError("")], "ReadError"),
            ([httpx2.ConnectError("outer"), OSError()], "outer"),
            ([httpx2.ConnectError("outer"), ValueError("inner")], "outer"),
            ([httpx2.ConnectError("outer"), OSError("middle"), OSError("inner")], "inner"),
            ([httpx2.ConnectError("outer"), Exception(OSError("inner"))], "inner"),
        ],
    )
    async def test_connection_error_message_describes_the_cause(
        self, async_client: AsyncAnthropic, errors: list[Exception], reason: str
    ) -> None:
        for error, cause in zip(errors, errors[1:], strict=False):
            error.__cause__ = cause

        with pytest.raises(APIConnectionError) as exc_info:
            await async_client.with_options(
                base_url="https://example.com",
                http_client=httpx2.AsyncClient(transport=transport_that_raises(errors[0])),
                max_retries=0,
            ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == f"Connection to example.com failed: {reason}"
        assert exc_info.value.__cause__ is errors[0]

    async def test_connection_error_message_for_a_request_body_that_cannot_be_read(
        self, async_client: AsyncAnthropic
    ) -> None:
        error = OSError("unreadable")

        async def body() -> AsyncIterator[bytes]:
            yield b"first"
            raise error

        with socket.create_server(("127.0.0.1", 0)) as server:
            port = server.getsockname()[1]

            with pytest.raises(APIConnectionError) as exc_info:
                await async_client.with_options(base_url=f"http://127.0.0.1:{port}", max_retries=0).post(
                    "/foo", content=body(), cast_to=httpx2.Response
                )

        assert str(exc_info.value) == "Connection error."
        assert exc_info.value.__cause__ is error

    async def test_connection_error_message_ignores_the_error_the_caller_is_handling(
        self, async_client: AsyncAnthropic
    ) -> None:
        try:
            raise OSError("unrelated")
        except OSError:
            with pytest.raises(APIConnectionError) as exc_info:
                await async_client.with_options(
                    base_url="https://example.com",
                    http_client=httpx2.AsyncClient(transport=transport_that_raises(httpx2.ConnectError("refused"))),
                    max_retries=0,
                ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == "Connection to example.com failed: refused"

    @pytest.mark.skipif(not hasattr(signal, "alarm"), reason="needs signal.alarm")
    async def test_connection_error_message_for_errors_that_cause_each_other(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic
    ) -> None:
        def raise_error(_request: httpx2.Request) -> httpx2.Response:
            raise httpx2.ConnectError("refused")

        # respx wraps what a side effect function raises, then raises it again from the wrapper
        respx_mock.get("https://example.com/foo").mock(side_effect=raise_error)

        # without this, a walk of the causes that never ends would hang the whole run
        signal.alarm(10)
        try:
            with pytest.raises(APIConnectionError) as exc_info:
                await async_client.with_options(base_url="https://example.com", max_retries=0).get(
                    "/foo", cast_to=httpx2.Response
                )
        finally:
            signal.alarm(0)

        assert str(exc_info.value) == "Connection to example.com failed: refused"

    @pytest.mark.parametrize("addresses", [1, 2])
    async def test_connection_error_message_for_a_refused_connection(
        self, async_client: AsyncAnthropic, monkeypatch: pytest.MonkeyPatch, addresses: int
    ) -> None:
        with socket.socket() as socket_that_never_listens:
            socket_that_never_listens.bind(("127.0.0.1", 0))
            address = socket_that_never_listens.getsockname()

            def getaddrinfo(*_args: object, **_kwargs: object) -> list[object]:
                return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", address)] * addresses

            monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)

            with pytest.raises(APIConnectionError) as exc_info:
                await async_client.with_options(
                    base_url=f"http://example.com:{address[1]}",
                    http_client=DefaultAsyncHttpxClient(trust_env=False),
                    max_retries=0,
                ).get("/foo", cast_to=httpx2.Response)

        message = str(exc_info.value)
        assert message.startswith(f"Connection to example.com:{address[1]} failed: ")
        assert f"{errno.ECONNREFUSED}]" in message

    async def test_connection_error_message_for_a_rejected_header_value(self, async_client: AsyncAnthropic) -> None:
        with socket.create_server(("127.0.0.1", 0)) as server:
            port = server.getsockname()[1]

            with pytest.raises(APIConnectionError) as exc_info:
                await async_client.with_options(
                    base_url=f"http://127.0.0.1:{port}", default_headers={"X-Secret": "made-up-secret\n"}, max_retries=0
                ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == f"Connection to 127.0.0.1:{port} failed: LocalProtocolError"
        assert "made-up-secret" not in repr(exc_info.value)

    @pytest.mark.parametrize(
        ("value", "sent"),
        [
            ("made-up-secret\n", "made-up-secret"),
            ("made-up-secret\r", "made-up-secret"),
            ("made-up-secret\r\n", "made-up-secret"),
            ("Bearer \r\n    made-up-secret\r\n  ", "Bearer made-up-secret"),
            ("Bearer  made-up  secret", "Bearer  made-up  secret"),
            (" \t", " \t"),
        ],
    )
    @pytest.mark.respx(base_url=base_url)
    async def test_credential_header_is_trimmed(
        self, respx_mock: MockRouter, async_client: AsyncAnthropic, value: str, sent: str
    ) -> None:
        respx_mock.get("/foo").mock(return_value=httpx2.Response(200))

        response = await async_client.with_options(default_headers={"X-Api-Key": value}).get(
            "/foo", cast_to=httpx2.Response
        )

        assert response.request.headers["X-Api-Key"] == sent

    @pytest.mark.parametrize("value", ["\n", " \r\n "])
    async def test_credential_header_of_only_a_line_break_is_rejected(
        self, async_client: AsyncAnthropic, value: str
    ) -> None:
        with pytest.raises(APIConnectionError, match="`x-api-key` header"):
            await async_client.with_options(default_headers={"X-Api-Key": value}, max_retries=0).get(
                "/foo", cast_to=httpx2.Response
            )

    @pytest.mark.parametrize("character", ["\n", "\r", "\0", "\f", "\v"])
    async def test_invalid_credential_header_is_left_out_of_the_traceback(
        self, async_client: AsyncAnthropic, character: str
    ) -> None:
        headers = {"X-Api-Key": f"made-up-secret{character}more"}

        with socket.create_server(("127.0.0.1", 0)) as server:
            with pytest.raises(APIConnectionError) as exc_info:
                await async_client.with_options(
                    base_url=f"http://127.0.0.1:{server.getsockname()[1]}", default_headers=headers, max_retries=0
                ).get("/foo", cast_to=httpx2.Response)

        assert "made-up-secret" not in "".join(traceback.format_exception(exc_info.value))
        assert "`x-api-key` header" in str(exc_info.value)

    @pytest.mark.parametrize(
        ("error_class", "after"),
        [
            (httpx2.ConnectTimeout, " after 1s"),
            (httpx2.ReadTimeout, " after 0.5s"),
            (httpx2.WriteTimeout, " after 600s"),
            (httpx2.PoolTimeout, ""),
            (httpx2.TimeoutException, " after 0.5s"),
        ],
    )
    async def test_timeout_error_message_gives_the_timeout_that_ran_out(
        self, async_client: AsyncAnthropic, error_class: type[httpx2.TimeoutException], after: str
    ) -> None:
        with pytest.raises(APITimeoutError) as exc_info:
            await async_client.with_options(
                base_url="https://user:password@example.com:8443/path",
                timeout=httpx2.Timeout(connect=1.0, read=0.5, write=600, pool=None),
                http_client=httpx2.AsyncClient(transport=transport_that_raises(error_class("timed out"))),
                max_retries=0,
            ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == f"Request to example.com:8443 timed out{after}"

    @pytest.mark.parametrize(
        ("os_error", "after"),
        [
            (OSError(errno.ETIMEDOUT, "Connection timed out"), ""),
            (TimeoutError("timed out"), " after 600s"),
        ],
        ids=["the operating system gave up", "the client's timeout ran out"],
    )
    async def test_timeout_error_message_leaves_out_a_timeout_that_did_not_run_out(
        self, async_client: AsyncAnthropic, os_error: OSError, after: str
    ) -> None:
        error = httpx2.ReadTimeout(str(os_error))
        error.__cause__ = Exception(os_error)

        with pytest.raises(APITimeoutError) as exc_info:
            await async_client.with_options(
                base_url="https://example.com",
                timeout=600,
                http_client=httpx2.AsyncClient(transport=transport_that_raises(error)),
                max_retries=0,
            ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == f"Request to example.com timed out{after}"

    async def test_timeout_error_message_when_a_request_hook_replaces_the_extensions(
        self, async_client: AsyncAnthropic
    ) -> None:
        async def replace_extensions(request: httpx2.Request) -> None:
            request.extensions = {}

        with pytest.raises(APITimeoutError) as exc_info:
            await async_client.with_options(
                base_url="https://example.com",
                http_client=httpx2.AsyncClient(
                    transport=transport_that_raises(httpx2.ReadTimeout("timed out")),
                    event_hooks={"request": [replace_extensions]},
                ),
                max_retries=0,
            ).get("/foo", cast_to=httpx2.Response)

        assert str(exc_info.value) == "Request to example.com timed out"

    async def test_timeout_error_message_for_a_server_that_never_answers(self, async_client: AsyncAnthropic) -> None:
        with socket.create_server(("127.0.0.1", 0)) as server:
            port = server.getsockname()[1]

            with pytest.raises(APITimeoutError) as exc_info:
                await async_client.with_options(base_url=f"http://127.0.0.1:{port}", timeout=0.1, max_retries=0).get(
                    "/foo", cast_to=httpx2.Response
                )

        assert str(exc_info.value) == f"Request to 127.0.0.1:{port} timed out after 0.1s"

    @pytest.mark.respx(base_url=base_url)
    async def test_follow_redirects(self, respx_mock: MockRouter, async_client: AsyncAnthropic) -> None:
        # Test that the default follow_redirects=True allows following redirects
        respx_mock.post("/redirect").mock(
            return_value=httpx2.Response(302, headers={"Location": f"{base_url}/redirected"})
        )
        respx_mock.get("/redirected").mock(return_value=httpx2.Response(200, json={"status": "ok"}))

        response = await async_client.post("/redirect", body={"key": "value"}, cast_to=httpx2.Response)
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    @pytest.mark.respx(base_url=base_url)
    async def test_follow_redirects_disabled(self, respx_mock: MockRouter, async_client: AsyncAnthropic) -> None:
        # Test that follow_redirects=False prevents following redirects
        respx_mock.post("/redirect").mock(
            return_value=httpx2.Response(302, headers={"Location": f"{base_url}/redirected"})
        )

        with pytest.raises(APIStatusError) as exc_info:
            await async_client.post(
                "/redirect", body={"key": "value"}, options={"follow_redirects": False}, cast_to=httpx2.Response
            )

        assert exc_info.value.response.status_code == 302
        assert exc_info.value.response.headers["Location"] == f"{base_url}/redirected"

    @pytest.mark.respx(base_url=base_url)
    async def test_status_error_type_field(self, respx_mock: MockRouter, async_client: AsyncAnthropic) -> None:
        respx_mock.post("/v1/messages").mock(
            return_value=httpx2.Response(
                400,
                json={"type": "error", "error": {"type": "invalid_request_error", "message": "Bad request"}},
            )
        )
        with pytest.raises(APIStatusError) as exc_info:
            await async_client.messages.create(
                max_tokens=1024,
                messages=[{"role": "user", "content": "Hello"}],
                model="claude-opus-4-6",
            )
        assert exc_info.value.type == "invalid_request_error"
        assert exc_info.value.status_code == 400
