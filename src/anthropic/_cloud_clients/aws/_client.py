from __future__ import annotations

from typing import Any, Mapping, Sequence
from typing_extensions import Self, override

import httpx2

from ..._types import Omit, Timeout, NotGiven, OpenTelemetryClientOption, not_given
from ..._utils import asyncify
from ..._client import Anthropic, AsyncAnthropic
from ._credentials import (
    resolve_region,
    resolve_api_key,
    resolve_base_url,
    resolve_auth_mode,
    resolve_workspace_id,
    validate_credentials,
)
from ..._exceptions import AnthropicError
from ..._middleware import MiddlewareInput
from ..._base_client import DEFAULT_MAX_RETRIES, FinalRequestOptions
from .._unsupported_endpoints import reject_unsupported_endpoint


class AnthropicAWS(Anthropic):
    aws_access_key: str | None
    aws_secret_key: str | None
    aws_region: str | None
    aws_profile: str | None
    aws_session_token: str | None
    workspace_id: str | None
    _use_sigv4: bool
    _skip_auth: bool
    _otel_platform = "aws"

    def __init__(
        self,
        *,
        api_key: str | None = None,
        aws_access_key: str | None = None,
        aws_secret_key: str | None = None,
        aws_region: str | None = None,
        aws_profile: str | None = None,
        aws_session_token: str | None = None,
        workspace_id: str | None = None,
        skip_auth: bool = False,
        base_url: str | httpx2.URL | None = None,
        # Not used for AWS auth
        auth_token: str | None = None,
        webhook_key: str | None = None,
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
        self._skip_auth = skip_auth

        validate_credentials(aws_access_key=aws_access_key, aws_secret_key=aws_secret_key)

        if skip_auth:
            self._use_sigv4 = False
            resolved_api_key = None
        else:
            self._use_sigv4 = resolve_auth_mode(
                api_key=api_key,
                aws_access_key=aws_access_key,
                aws_secret_key=aws_secret_key,
                aws_profile=aws_profile,
            )
            resolved_api_key = resolve_api_key(api_key=api_key, use_sigv4=self._use_sigv4)

        given_base_url = str(base_url) if base_url is not None else None
        resolved_region = resolve_region(
            aws_region,
            aws_profile=aws_profile,
            required=self._use_sigv4 or resolve_base_url(given_base_url, region=None) is None,
        )

        if self._use_sigv4 and resolved_region is None:
            raise AnthropicError(
                "No AWS region was provided. Set the `aws_region` argument, the `AWS_REGION`/`AWS_DEFAULT_REGION` "
                "environment variable, or configure a region for your AWS profile."
            )

        self.aws_access_key = aws_access_key
        self.aws_secret_key = aws_secret_key
        self.aws_region = resolved_region
        self.aws_profile = aws_profile
        self.aws_session_token = aws_session_token

        if skip_auth:
            self.workspace_id = workspace_id
        else:
            resolved_workspace_id = resolve_workspace_id(workspace_id)
            if resolved_workspace_id is None:
                raise AnthropicError(
                    "No workspace ID found. Set the `workspace_id` argument or the `ANTHROPIC_AWS_WORKSPACE_ID` environment variable."
                )
            self.workspace_id = resolved_workspace_id

        resolved_base_url = resolve_base_url(given_base_url, region=resolved_region)
        if resolved_base_url is None:
            raise AnthropicError(
                "No AWS region was provided and no base_url was given. "
                "Set the `aws_region` argument, the `AWS_REGION`/`AWS_DEFAULT_REGION` environment variable, "
                "configure a region for your AWS profile, or provide a `base_url` directly."
            )
        base_url = resolved_base_url

        super().__init__(
            api_key=resolved_api_key,
            base_url=base_url,  # type: ignore[arg-type]
            webhook_key=webhook_key,
            timeout=timeout,
            max_retries=max_retries,
            default_headers=default_headers,
            default_query=default_query,
            open_telemetry=open_telemetry,
            http_client=http_client,
            middleware=middleware,
            _strict_response_validation=_strict_response_validation,
        )

        # Undo the base client's ambient ANTHROPIC_API_KEY / ANTHROPIC_AUTH_TOKEN fallback; only explicit ones apply.
        # `auth_token` is set here and not passed up, because the base client rejects it next to an API key.
        self.api_key = resolved_api_key
        self.auth_token = auth_token

    @property
    @override
    def default_headers(self) -> dict[str, str | Omit]:
        headers = {**super().default_headers}
        if self.workspace_id is not None:
            headers["anthropic-workspace-id"] = self.workspace_id
        return headers

    @property
    @override
    def _api_key_auth(self) -> dict[str, str]:
        if self._use_sigv4 or self._skip_auth:
            return {}
        return super()._api_key_auth

    @override
    def _validate_headers(self, headers: httpx2.Headers, omitted: frozenset[str]) -> None:
        if self._use_sigv4 or self._skip_auth:
            return
        super()._validate_headers(headers, omitted)

    @override
    def _prepare_options(self, options: FinalRequestOptions) -> FinalRequestOptions:
        reject_unsupported_request(options)
        return super()._prepare_options(options)

    @override
    def _prepare_request(self, request: httpx2.Request) -> None:
        if not self._use_sigv4:
            return

        from ._auth import get_auth_headers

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
            service_name="aws-external-anthropic",
        )
        request.headers.update(headers)

    @override
    def copy(  # type: ignore[override]  # pyright: ignore[reportIncompatibleMethodOverride] — narrows `credentials` to None-only
        self,
        *,
        api_key: str | None = None,
        aws_access_key: str | None = None,
        aws_secret_key: str | None = None,
        aws_region: str | None = None,
        aws_profile: str | None = None,
        aws_session_token: str | None = None,
        workspace_id: str | None = None,
        skip_auth: bool | None = None,
        auth_token: str | None = None,
        credentials: None = None,
        base_url: str | httpx2.URL | None = None,
        webhook_key: str | None = None,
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
        # The AWS client authenticates with SigV4 (or an API key), not a token
        # provider, so it has no `credentials`. Accept the argument for signature
        # compatibility with the base client, but only as a no-op; reject a real
        # provider rather than silently ignoring it.
        if credentials is not None:
            raise TypeError("AnthropicAWS does not support a `credentials` provider (it authenticates with AWS SigV4).")

        # A region-derived host must follow the region (SigV4 signs for it); a custom base_url is kept.
        if base_url is None and aws_region is not None:
            derived = resolve_base_url(None, region=self.aws_region)
            if derived is not None and self.base_url == self._enforce_trailing_slash(httpx2.URL(derived)):
                base_url = resolve_base_url(None, region=aws_region)

        return super().copy(
            api_key=api_key or self.api_key,
            auth_token=auth_token,
            base_url=base_url,
            webhook_key=webhook_key or self.webhook_key,
            timeout=timeout,
            http_client=http_client,
            max_retries=max_retries,
            open_telemetry=open_telemetry,
            default_headers=default_headers,
            set_default_headers=set_default_headers,
            default_query=default_query,
            set_default_query=set_default_query,
            middleware=middleware,
            _extra_kwargs={
                "aws_access_key": aws_access_key or self.aws_access_key,
                "aws_secret_key": aws_secret_key or self.aws_secret_key,
                "aws_region": aws_region or self.aws_region,
                "aws_profile": aws_profile or self.aws_profile,
                "aws_session_token": aws_session_token or self.aws_session_token,
                "workspace_id": workspace_id or self.workspace_id,
                "skip_auth": skip_auth if skip_auth is not None else self._skip_auth,
                **_extra_kwargs,
            },
        )

    with_options = copy  # type: ignore[assignment]


class AsyncAnthropicAWS(AsyncAnthropic):
    aws_access_key: str | None
    aws_secret_key: str | None
    aws_region: str | None
    aws_profile: str | None
    aws_session_token: str | None
    workspace_id: str | None
    _use_sigv4: bool
    _skip_auth: bool
    _otel_platform = "aws"

    def __init__(
        self,
        *,
        api_key: str | None = None,
        aws_access_key: str | None = None,
        aws_secret_key: str | None = None,
        aws_region: str | None = None,
        aws_profile: str | None = None,
        aws_session_token: str | None = None,
        workspace_id: str | None = None,
        skip_auth: bool = False,
        base_url: str | httpx2.URL | None = None,
        # Accepted for compatibility with AsyncAnthropic.copy() but not used
        auth_token: str | None = None,
        webhook_key: str | None = None,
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
        self._skip_auth = skip_auth

        validate_credentials(aws_access_key=aws_access_key, aws_secret_key=aws_secret_key)

        if skip_auth:
            self._use_sigv4 = False
            resolved_api_key = None
        else:
            self._use_sigv4 = resolve_auth_mode(
                api_key=api_key,
                aws_access_key=aws_access_key,
                aws_secret_key=aws_secret_key,
                aws_profile=aws_profile,
            )
            resolved_api_key = resolve_api_key(api_key=api_key, use_sigv4=self._use_sigv4)

        given_base_url = str(base_url) if base_url is not None else None
        resolved_region = resolve_region(
            aws_region,
            aws_profile=aws_profile,
            required=self._use_sigv4 or resolve_base_url(given_base_url, region=None) is None,
        )

        if self._use_sigv4 and resolved_region is None:
            raise AnthropicError(
                "No AWS region was provided. Set the `aws_region` argument, the `AWS_REGION`/`AWS_DEFAULT_REGION` "
                "environment variable, or configure a region for your AWS profile."
            )

        self.aws_access_key = aws_access_key
        self.aws_secret_key = aws_secret_key
        self.aws_region = resolved_region
        self.aws_profile = aws_profile
        self.aws_session_token = aws_session_token

        if skip_auth:
            self.workspace_id = workspace_id
        else:
            resolved_workspace_id = resolve_workspace_id(workspace_id)
            if resolved_workspace_id is None:
                raise AnthropicError(
                    "No workspace ID found. Set the `workspace_id` argument or the `ANTHROPIC_AWS_WORKSPACE_ID` environment variable."
                )
            self.workspace_id = resolved_workspace_id

        resolved_base_url = resolve_base_url(given_base_url, region=resolved_region)
        if resolved_base_url is None:
            raise AnthropicError(
                "No AWS region was provided and no base_url was given. "
                "Set the `aws_region` argument, the `AWS_REGION`/`AWS_DEFAULT_REGION` environment variable, "
                "configure a region for your AWS profile, or provide a `base_url` directly."
            )
        base_url = resolved_base_url

        super().__init__(
            api_key=resolved_api_key,
            base_url=base_url,  # type: ignore[arg-type]
            webhook_key=webhook_key,
            timeout=timeout,
            max_retries=max_retries,
            default_headers=default_headers,
            default_query=default_query,
            open_telemetry=open_telemetry,
            http_client=http_client,
            middleware=middleware,
            _strict_response_validation=_strict_response_validation,
        )

        # Undo the base client's ambient ANTHROPIC_API_KEY / ANTHROPIC_AUTH_TOKEN fallback; only explicit ones apply.
        # `auth_token` is set here and not passed up, because the base client rejects it next to an API key.
        self.api_key = resolved_api_key
        self.auth_token = auth_token

    @property
    @override
    def default_headers(self) -> dict[str, str | Omit]:
        headers = {**super().default_headers}
        if self.workspace_id is not None:
            headers["anthropic-workspace-id"] = self.workspace_id
        return headers

    @property
    @override
    def _api_key_auth(self) -> dict[str, str]:
        if self._use_sigv4 or self._skip_auth:
            return {}
        return super()._api_key_auth

    @override
    def _validate_headers(self, headers: httpx2.Headers, omitted: frozenset[str]) -> None:
        if self._use_sigv4 or self._skip_auth:
            return
        super()._validate_headers(headers, omitted)

    @override
    async def _prepare_options(self, options: FinalRequestOptions) -> FinalRequestOptions:
        reject_unsupported_request(options)
        return await super()._prepare_options(options)

    @override
    async def _prepare_request(self, request: httpx2.Request) -> None:
        if not self._use_sigv4:
            return

        from ._auth import get_auth_headers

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
            service_name="aws-external-anthropic",
        )
        request.headers.update(headers)

    @override
    def copy(  # type: ignore[override]  # pyright: ignore[reportIncompatibleMethodOverride] — narrows `credentials` to None-only
        self,
        *,
        api_key: str | None = None,
        aws_access_key: str | None = None,
        aws_secret_key: str | None = None,
        aws_region: str | None = None,
        aws_profile: str | None = None,
        aws_session_token: str | None = None,
        workspace_id: str | None = None,
        skip_auth: bool | None = None,
        auth_token: str | None = None,
        credentials: None = None,
        base_url: str | httpx2.URL | None = None,
        webhook_key: str | None = None,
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
        # The AWS client authenticates with SigV4 (or an API key), not a token
        # provider, so it has no `credentials`. Accept the argument for signature
        # compatibility with the base client, but only as a no-op; reject a real
        # provider rather than silently ignoring it.
        if credentials is not None:
            raise TypeError("AnthropicAWS does not support a `credentials` provider (it authenticates with AWS SigV4).")

        # A region-derived host must follow the region (SigV4 signs for it); a custom base_url is kept.
        if base_url is None and aws_region is not None:
            derived = resolve_base_url(None, region=self.aws_region)
            if derived is not None and self.base_url == self._enforce_trailing_slash(httpx2.URL(derived)):
                base_url = resolve_base_url(None, region=aws_region)

        return super().copy(
            api_key=api_key or self.api_key,
            auth_token=auth_token,
            base_url=base_url,
            webhook_key=webhook_key or self.webhook_key,
            timeout=timeout,
            http_client=http_client,
            max_retries=max_retries,
            open_telemetry=open_telemetry,
            default_headers=default_headers,
            set_default_headers=set_default_headers,
            default_query=default_query,
            set_default_query=set_default_query,
            middleware=middleware,
            _extra_kwargs={
                "aws_access_key": aws_access_key or self.aws_access_key,
                "aws_secret_key": aws_secret_key or self.aws_secret_key,
                "aws_region": aws_region or self.aws_region,
                "aws_profile": aws_profile or self.aws_profile,
                "aws_session_token": aws_session_token or self.aws_session_token,
                "workspace_id": workspace_id or self.workspace_id,
                "skip_auth": skip_auth if skip_auth is not None else self._skip_auth,
                **_extra_kwargs,
            },
        )

    with_options = copy  # type: ignore[assignment]


def reject_unsupported_request(options: FinalRequestOptions) -> None:
    """Raise an error for an endpoint that the platform doesn't serve."""
    if options.url in {"/v1/organizations/academy/enrollments", "/v1/organizations/academy/enrollments?beta=true"}:
        raise AnthropicError("This endpoint is not supported in the AWS client.")

    if options.url.startswith("/v1/user_profiles/") and options.url.partition("?")[0].endswith("/action_urls"):
        raise AnthropicError("User profile action URLs are not supported in the AWS client.")

    reject_unsupported_endpoint(options, "AWS")
