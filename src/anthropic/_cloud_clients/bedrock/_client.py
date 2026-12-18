from __future__ import annotations

import os
import base64
import urllib.parse
from typing import Any, Union, Mapping, TypeVar, Sequence, cast
from typing_extensions import Self, override

import httpx2

from .._env import with_environment_headers
from ._beta import Beta, AsyncBeta
from ...types import MessageTokensCount
from ..._types import Omit, Headers, Timeout, NotGiven, ResponseT, OpenTelemetryClientOption, omit, not_given
from ..._utils import is_dict, is_list, asyncify, is_given, get_async_library
from ..._compat import model_copy
from ..._version import __version__
from ..aws._auth import get_auth_headers
from ..._constants import ANTHROPIC_API_VERSION
from ..._streaming import Stream, SSEDecoder, AsyncStream
from ...types.beta import BetaMessageTokensCount
from ..._exceptions import AnthropicError
from ..._middleware import MiddlewareInput
from ..._base_client import (
    DEFAULT_MAX_RETRIES,
    BaseClient,
    SyncAPIClient,
    AsyncAPIClient,
    FinalRequestOptions,
    build_headers,
    merge_headers,
)
from ..._utils._json import openapi_dumps
from ._stream_decoder import AWSEventStreamDecoder, to_sse_response
from .._platform_client import copy_platform_client
from ...resources.messages import Messages, AsyncMessages

BETA_HEADER = "anthropic-beta"
USER_PROFILE_ID_HEADER = "anthropic-user-profile-id"

_HttpxClientT = TypeVar("_HttpxClientT", bound=Union[httpx2.Client, httpx2.AsyncClient])
_DefaultStreamT = TypeVar("_DefaultStreamT", bound=Union[Stream[Any], AsyncStream[Any]])


def _prepare_betas(options: FinalRequestOptions, custom_headers: Mapping[str, str]) -> None:
    """Moves the betas from the `anthropic-beta` header to the body's `anthropic_beta`, where Bedrock reads them."""
    if not is_dict(options.json_data):
        return

    headers: Headers = options.headers if is_given(options.headers) else {}
    beta_header = build_headers(custom_headers, headers)[0].get(BETA_HEADER)
    body_betas = options.json_data.get("anthropic_beta", [])
    if beta_header is None or not is_list(body_betas):
        return

    betas = list(body_betas)
    for beta in beta_header.split(","):
        beta = beta.strip()
        if beta and beta not in betas:
            betas.append(beta)

    if betas:
        options.json_data["anthropic_beta"] = betas
    options.headers = merge_headers(headers, {BETA_HEADER: omit})


def _count_tokens_body(invoke_model_body: dict[object, object]) -> dict[str, object]:
    # Bedrock refuses a body that has no `max_tokens`, or whose `max_tokens` is not above the thinking budget.
    max_tokens = 1024
    thinking = invoke_model_body.get("thinking")
    if is_dict(thinking) and (budget_tokens := cast("int | None", thinking.get("budget_tokens"))):
        max_tokens = max(max_tokens, budget_tokens + 1)

    body = {"max_tokens": max_tokens, **invoke_model_body}
    return {"input": {"invokeModel": {"body": base64.b64encode(openapi_dumps(body)).decode()}}}


def _prepare_options(input_options: FinalRequestOptions, custom_headers: Mapping[str, str]) -> FinalRequestOptions:
    options = model_copy(input_options, deep=True)

    if is_dict(options.json_data):
        options.json_data.setdefault("anthropic_version", ANTHROPIC_API_VERSION)

    _prepare_betas(options, custom_headers)

    count_tokens = options.url in {"/v1/messages/count_tokens", "/v1/messages/count_tokens?beta=true"}
    if (count_tokens or options.url in {"/v1/messages", "/v1/messages?beta=true"}) and options.method == "post":
        if not is_dict(options.json_data):
            raise RuntimeError("Expected dictionary json_data for post /v1/messages endpoint")

        headers: Headers = options.headers if is_given(options.headers) else {}
        user_profile_id = build_headers(custom_headers, headers)[0].get(USER_PROFILE_ID_HEADER)
        if user_profile_id is not None:
            options.headers = merge_headers(headers, {USER_PROFILE_ID_HEADER: omit})
            if not count_tokens:
                options.json_data.setdefault("user_profile_id", user_profile_id)

        model = options.json_data.pop("model", None)
        # A server that drops ";params" from a segment before routing sees only what precedes the first ";".
        before_params = str(model or "").partition(";")[0]
        if not before_params:
            raise ValueError(f"Expected a non-empty value for `model` but received {model!r}")

        model = urllib.parse.quote(str(model), safe=":;")
        stream = options.json_data.pop("stream", False)
        if count_tokens:
            options.url = f"/model/{model}/count-tokens"
        elif stream:
            options.url = f"/model/{model}/invoke-with-response-stream"
        else:
            options.url = f"/model/{model}/invoke"

        if before_params in (".", ".."):
            raise ValueError(f"Constructed path {options.url!r} contains dot-segment {model!r} which is not allowed")

        if count_tokens:
            options.json_data = _count_tokens_body(options.json_data)

    if options.url.startswith("/v1/messages/batches"):
        raise AnthropicError("The Batch API is not supported in Bedrock yet")

    return options


def _infer_region(aws_profile: str | None) -> str:
    """
    Infer the AWS region from the environment variables or
    from the boto3 session if available.
    """
    aws_region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION")
    if not aws_region:
        try:
            import boto3

            session = boto3.Session(profile_name=aws_profile)
            if session.region_name:
                aws_region = session.region_name
        except ImportError:
            pass

    if not aws_region:
        raise ValueError(
            "No AWS region was provided. Set the `aws_region` argument, the `AWS_REGION` / `AWS_DEFAULT_REGION` "
            "environment variable, or configure a region for your AWS profile."
        )

    return aws_region


def uses_control_plane(options: FinalRequestOptions) -> bool:
    return "bedrock" in (options.qualifiers or {})


class BaseBedrockClient(BaseClient[_HttpxClientT, _DefaultStreamT]):
    aws_region: str
    _base_url_overridden: bool
    _gen_ai_provider_name = "aws.bedrock"
    _otel_platform = "bedrock"

    @property
    @override
    def base_url(self) -> httpx2.URL:
        return self._base_url

    @base_url.setter
    def base_url(self, url: httpx2.URL | str) -> None:
        self._base_url_overridden = True
        self._base_url = self._enforce_trailing_slash(url if isinstance(url, httpx2.URL) else httpx2.URL(url))

    def _prepare_bedrock_options(self, options: FinalRequestOptions) -> FinalRequestOptions:
        if not uses_control_plane(options):
            return _prepare_options(options, self._custom_headers)

        if not self._base_url_overridden:
            options.url = f"https://bedrock.{self.aws_region}.amazonaws.com/anthropic{options.url}"
        options.headers = merge_headers(
            {"anthropic-version": ANTHROPIC_API_VERSION}, self._custom_headers, options.headers or {}
        )
        # The spec names a list in the query `name[]`. Overriding `qs` would change the other requests too.
        options.params = {f"{name}[]" if is_list(value) else name: value for name, value in options.params.items()}
        return options

    @override
    def _prepare_stream_response(self, response: httpx2.Response, options: FinalRequestOptions) -> httpx2.Response:
        # Only with middleware, as other callers may read AWS's frames from the raw response.
        if self._middleware and not uses_control_plane(options):
            return to_sse_response(response)
        return response

    @override
    def _make_sse_decoder(self, options: FinalRequestOptions | None = None) -> SSEDecoder | AWSEventStreamDecoder:
        if self._middleware or (options is not None and uses_control_plane(options)):
            return SSEDecoder()
        return AWSEventStreamDecoder()

    @override
    def _process_response_data(self, *, data: object, cast_to: type[ResponseT], response: httpx2.Response) -> ResponseT:
        if cast_to in (MessageTokensCount, BetaMessageTokensCount):
            count = cast("dict[str, object]", data)
            count["input_tokens"] = count.pop("inputTokens", None)

        return super()._process_response_data(data=data, cast_to=cast_to, response=response)


class AnthropicBedrock(BaseBedrockClient[httpx2.Client, Stream[Any]], SyncAPIClient):
    messages: Messages
    beta: Beta

    def __init__(
        self,
        aws_secret_key: str | None = None,
        aws_access_key: str | None = None,
        aws_region: str | None = None,
        aws_profile: str | None = None,
        aws_session_token: str | None = None,
        api_key: str | None = None,
        # Defaults to `ANTHROPIC_BEDROCK_BASE_URL`, otherwise `https://bedrock-runtime.{aws_region}.amazonaws.com`,
        # or `https://bedrock.{aws_region}.amazonaws.com/anthropic` for the managed agents APIs.
        base_url: str | httpx2.URL | None = None,
        timeout: float | Timeout | None | NotGiven = not_given,
        max_retries: int = DEFAULT_MAX_RETRIES,
        default_headers: Mapping[str, str] | None = None,
        default_query: Mapping[str, object] | None = None,
        # OpenTelemetry tracing of this client's API calls. `False` disables the spans, and
        # `traces.content_mode` set to `"content"` adds the content of requests and responses to them.
        open_telemetry: OpenTelemetryClientOption = None,
        # Configure a custom httpx2 client.
        # We provide a `DefaultHttpxClient` class that you can pass to retain the default values we use for `limits`, `timeout` & `follow_redirects`.
        # See the [httpx2 documentation](https://httpx2.pydantic.dev/api/#client) for more details.
        http_client: httpx2.Client | None = None,
        middleware: Sequence[MiddlewareInput] | None = None,
        # Enable or disable schema validation for data returned by the API.
        # When enabled an error APIResponseValidationError is raised
        # if the API responds with invalid data for the expected schema.
        #
        # This parameter may be removed or changed in the future.
        # If you rely on this feature, please open a GitHub issue
        # outlining your use-case to help us decide if it should be
        # part of our public interface in the future.
        _strict_response_validation: bool = False,
    ) -> None:
        if api_key is None:
            api_key = os.environ.get("AWS_BEARER_TOKEN_BEDROCK")

        has_aws_credentials = (
            aws_access_key is not None
            or aws_secret_key is not None
            or aws_session_token is not None
            or aws_profile is not None
        )
        if api_key is not None and has_aws_credentials:
            raise ValueError(
                "Cannot specify both `api_key` and AWS credentials (`aws_access_key`, `aws_secret_key`, `aws_session_token`, `aws_profile`)"
            )

        self.api_key: str | None = api_key

        self.aws_secret_key = aws_secret_key

        self.aws_access_key = aws_access_key

        self.aws_region = _infer_region(aws_profile) if aws_region is None else aws_region
        self.aws_profile = aws_profile

        self.aws_session_token = aws_session_token

        if base_url is None:
            base_url = os.environ.get("ANTHROPIC_BEDROCK_BASE_URL")
        self._base_url_overridden = base_url is not None
        if base_url is None:
            base_url = f"https://bedrock-runtime.{self.aws_region}.amazonaws.com"

        super().__init__(
            version=__version__,
            base_url=base_url,
            max_retries=max_retries,
            timeout=timeout,
            open_telemetry=open_telemetry,
            http_client=http_client,
            custom_headers=with_environment_headers(default_headers),
            custom_query=default_query,
            middleware=middleware,
            _strict_response_validation=_strict_response_validation,
        )

        self._default_stream_cls = Stream

        self.beta = Beta(self)
        self.messages = Messages(self)

    @property
    @override
    def default_headers(self) -> dict[str, str | Omit]:
        return {
            **super().default_headers,
            "X-Stainless-Async": "false",
            **self._custom_headers,
        }

    @override
    def _prepare_options(self, options: FinalRequestOptions) -> FinalRequestOptions:
        return self._prepare_bedrock_options(options)

    @override
    def _prepare_request(self, request: httpx2.Request) -> None:
        if self.api_key is not None:
            request.headers["Authorization"] = f"Bearer {self.api_key}"
            return

        data = request.read()

        headers = get_auth_headers(
            method=request.method,
            url=str(request.url),
            headers=request.headers,
            aws_access_key=self.aws_access_key,
            aws_secret_key=self.aws_secret_key,
            aws_session_token=self.aws_session_token,
            region=self.aws_region,
            profile=self.aws_profile,
            data=data,
            service_name="bedrock",
        )
        request.headers.update(headers)

    def copy(
        self,
        *,
        aws_secret_key: str | None = None,
        aws_access_key: str | None = None,
        aws_region: str | None = None,
        aws_profile: str | None = None,
        aws_session_token: str | None = None,
        api_key: str | None = None,
        base_url: str | httpx2.URL | None = None,
        timeout: float | Timeout | None | NotGiven = not_given,
        http_client: httpx2.Client | None = None,
        max_retries: int | NotGiven = not_given,
        open_telemetry: OpenTelemetryClientOption = None,
        default_headers: Mapping[str, str] | None = None,
        set_default_headers: Mapping[str, str] | None = None,
        default_query: Mapping[str, object] | None = None,
        set_default_query: Mapping[str, object] | None = None,
        middleware: Sequence[MiddlewareInput] | None | NotGiven = not_given,
        _extra_kwargs: Mapping[str, Any] = {},
    ) -> Self:
        """
        Create a new client instance re-using the same options given to the current client with optional overriding.
        """
        return copy_platform_client(
            self,
            aws_secret_key=aws_secret_key or self.aws_secret_key,
            aws_access_key=aws_access_key or self.aws_access_key,
            aws_region=aws_region or self.aws_region,
            aws_profile=aws_profile or self.aws_profile,
            aws_session_token=aws_session_token or self.aws_session_token,
            api_key=api_key or self.api_key,
            base_url=base_url or (self.base_url if self._base_url_overridden else None),
            timeout=timeout,
            http_client=http_client,
            max_retries=max_retries,
            open_telemetry=open_telemetry,
            default_headers=default_headers,
            set_default_headers=set_default_headers,
            default_query=default_query,
            set_default_query=set_default_query,
            middleware=middleware,
            **_extra_kwargs,
        )

    # Alias for `copy` for nicer inline usage, e.g.
    # client.with_options(timeout=10).foo.create(...)
    with_options = copy

    def with_middleware(self, *middleware: MiddlewareInput) -> Self:
        """A new client with the given middleware appended after this client's middleware.

        Convenience for applying extra middleware to a single request:

        ```py
        client.with_middleware(my_middleware).messages.create(...)
        ```
        """
        return self.copy(middleware=[*self._middleware, *middleware])


class AsyncAnthropicBedrock(BaseBedrockClient[httpx2.AsyncClient, AsyncStream[Any]], AsyncAPIClient):
    messages: AsyncMessages
    beta: AsyncBeta

    def __init__(
        self,
        aws_secret_key: str | None = None,
        aws_access_key: str | None = None,
        aws_region: str | None = None,
        aws_profile: str | None = None,
        aws_session_token: str | None = None,
        api_key: str | None = None,
        # Defaults to `ANTHROPIC_BEDROCK_BASE_URL`, otherwise `https://bedrock-runtime.{aws_region}.amazonaws.com`,
        # or `https://bedrock.{aws_region}.amazonaws.com/anthropic` for the managed agents APIs.
        base_url: str | httpx2.URL | None = None,
        timeout: float | Timeout | None | NotGiven = not_given,
        max_retries: int = DEFAULT_MAX_RETRIES,
        default_headers: Mapping[str, str] | None = None,
        default_query: Mapping[str, object] | None = None,
        # OpenTelemetry tracing of this client's API calls. `False` disables the spans, and
        # `traces.content_mode` set to `"content"` adds the content of requests and responses to them.
        open_telemetry: OpenTelemetryClientOption = None,
        # Configure a custom httpx2 client.
        # We provide a `DefaultAsyncHttpxClient` class that you can pass to retain the default values we use for `limits`, `timeout` & `follow_redirects`.
        # See the [httpx2 documentation](https://httpx2.pydantic.dev/api/#asyncclient) for more details.
        http_client: httpx2.AsyncClient | None = None,
        middleware: Sequence[MiddlewareInput] | None = None,
        # Enable or disable schema validation for data returned by the API.
        # When enabled an error APIResponseValidationError is raised
        # if the API responds with invalid data for the expected schema.
        #
        # This parameter may be removed or changed in the future.
        # If you rely on this feature, please open a GitHub issue
        # outlining your use-case to help us decide if it should be
        # part of our public interface in the future.
        _strict_response_validation: bool = False,
    ) -> None:
        if api_key is None:
            api_key = os.environ.get("AWS_BEARER_TOKEN_BEDROCK")

        has_aws_credentials = (
            aws_access_key is not None
            or aws_secret_key is not None
            or aws_session_token is not None
            or aws_profile is not None
        )
        if api_key is not None and has_aws_credentials:
            raise ValueError(
                "Cannot specify both `api_key` and AWS credentials (`aws_access_key`, `aws_secret_key`, `aws_session_token`, `aws_profile`)"
            )

        self.api_key: str | None = api_key

        self.aws_secret_key = aws_secret_key

        self.aws_access_key = aws_access_key

        self.aws_region = _infer_region(aws_profile) if aws_region is None else aws_region
        self.aws_profile = aws_profile

        self.aws_session_token = aws_session_token

        if base_url is None:
            base_url = os.environ.get("ANTHROPIC_BEDROCK_BASE_URL")
        self._base_url_overridden = base_url is not None
        if base_url is None:
            base_url = f"https://bedrock-runtime.{self.aws_region}.amazonaws.com"

        super().__init__(
            version=__version__,
            base_url=base_url,
            max_retries=max_retries,
            timeout=timeout,
            open_telemetry=open_telemetry,
            http_client=http_client,
            custom_headers=with_environment_headers(default_headers),
            custom_query=default_query,
            middleware=middleware,
            _strict_response_validation=_strict_response_validation,
        )

        self._default_stream_cls = AsyncStream

        self.messages = AsyncMessages(self)
        self.beta = AsyncBeta(self)

    @property
    @override
    def default_headers(self) -> dict[str, str | Omit]:
        return {
            **super().default_headers,
            "X-Stainless-Async": f"async:{get_async_library()}",
            **self._custom_headers,
        }

    @override
    async def _prepare_options(self, options: FinalRequestOptions) -> FinalRequestOptions:
        return self._prepare_bedrock_options(options)

    @override
    async def _prepare_request(self, request: httpx2.Request) -> None:
        if self.api_key is not None:
            request.headers["Authorization"] = f"Bearer {self.api_key}"
            return

        data = request.read()

        headers = await asyncify(get_auth_headers)(
            method=request.method,
            url=str(request.url),
            headers=request.headers,
            aws_access_key=self.aws_access_key,
            aws_secret_key=self.aws_secret_key,
            aws_session_token=self.aws_session_token,
            region=self.aws_region,
            profile=self.aws_profile,
            data=data,
            service_name="bedrock",
        )
        request.headers.update(headers)

    def copy(
        self,
        *,
        aws_secret_key: str | None = None,
        aws_access_key: str | None = None,
        aws_region: str | None = None,
        aws_profile: str | None = None,
        aws_session_token: str | None = None,
        api_key: str | None = None,
        base_url: str | httpx2.URL | None = None,
        timeout: float | Timeout | None | NotGiven = not_given,
        http_client: httpx2.AsyncClient | None = None,
        max_retries: int | NotGiven = not_given,
        open_telemetry: OpenTelemetryClientOption = None,
        default_headers: Mapping[str, str] | None = None,
        set_default_headers: Mapping[str, str] | None = None,
        default_query: Mapping[str, object] | None = None,
        set_default_query: Mapping[str, object] | None = None,
        middleware: Sequence[MiddlewareInput] | None | NotGiven = not_given,
        _extra_kwargs: Mapping[str, Any] = {},
    ) -> Self:
        """
        Create a new client instance re-using the same options given to the current client with optional overriding.
        """
        return copy_platform_client(
            self,
            aws_secret_key=aws_secret_key or self.aws_secret_key,
            aws_access_key=aws_access_key or self.aws_access_key,
            aws_region=aws_region or self.aws_region,
            aws_profile=aws_profile or self.aws_profile,
            aws_session_token=aws_session_token or self.aws_session_token,
            api_key=api_key or self.api_key,
            base_url=base_url or (self.base_url if self._base_url_overridden else None),
            timeout=timeout,
            http_client=http_client,
            max_retries=max_retries,
            open_telemetry=open_telemetry,
            default_headers=default_headers,
            set_default_headers=set_default_headers,
            default_query=default_query,
            set_default_query=set_default_query,
            middleware=middleware,
            **_extra_kwargs,
        )

    # Alias for `copy` for nicer inline usage, e.g.
    # client.with_options(timeout=10).foo.create(...)
    with_options = copy

    def with_middleware(self, *middleware: MiddlewareInput) -> Self:
        """A new client with the given middleware appended after this client's middleware.

        Convenience for applying extra middleware to a single request:

        ```py
        client.with_middleware(my_middleware).messages.create(...)
        ```
        """
        return self.copy(middleware=[*self._middleware, *middleware])
