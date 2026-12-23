from __future__ import annotations

import copy
import time
import logging
from types import TracebackType
from typing import Any, Dict, Type, Union, NoReturn, Optional
from typing_extensions import override

import httpx2

from ._types import AccessToken, IdentityTokenProvider
from ._secrets import (
    SecretStr,
    _unwrap_secret,
    _strip_traceback,
    _json_dumps_secrets,
    _wrap_secret_fields,
    _NonObjectPayloadError,
)
from ._constants import (
    TOKEN_ENDPOINT,
    DEFAULT_BASE_URL,
    GRANT_TYPE_JWT_BEARER,
    OAUTH_API_BETA_HEADER,
    FEDERATION_BETA_HEADER,
    TOKEN_EXCHANGE_TIMEOUT,
    _user_agent,
    _require_https,
)
from ..._exceptions import AnthropicError, APIConnectionError

_JWT_BEARER_BETA_HEADER = f"{OAUTH_API_BETA_HEADER},{FEDERATION_BETA_HEADER}"

# Max characters of response body kept on WorkloadIdentityError.body and in
# exception messages. Token endpoints sometimes echo back the assertion JWT or
# other sensitive material on error; truncating limits the blast radius if the
# exception ends up in user logs or crash reports.
_MAX_ERROR_BODY_CHARS = 256

# Hard limits on the wire size of the assertion JWT we send and the response
# body we accept from the token endpoint. JWTs from real IdPs are <4 KiB; a
# 16 KiB ceiling catches misconfiguration (e.g. a PEM cert path passed as the
# token) before we POST it. The 1 MiB response cap bounds memory if a misrouted
# endpoint streams back something pathological.
_MAX_ASSERTION_BYTES = 16 * 1024
_MAX_TOKEN_RESPONSE_BYTES = 1 << 20


def _request_id(resp: httpx2.Response) -> Optional[str]:
    rid: Optional[str] = resp.headers.get("Request-Id") or resp.headers.get("request-id")
    return rid


def _truncate_error_text(text: str) -> str:
    if len(text) <= _MAX_ERROR_BODY_CHARS:
        return text
    return text[:_MAX_ERROR_BODY_CHARS] + f"... <{len(text) - _MAX_ERROR_BODY_CHARS} more chars>"


def _redact_body(body: Any) -> Any:
    """Truncate a token-endpoint error body for safe inclusion in an exception."""
    if body is None:
        return None
    if isinstance(body, str):
        return _truncate_error_text(body)
    # For dict payloads, only keep OAuth standard error fields (RFC 6749 §5.2).
    # Their values are strings in that shape, and a server that echoes the
    # assertion or refresh token back in one of them must not put the whole
    # secret into the exception, so each value is truncated like a plain-text
    # body and a non-string value (which could nest anything) is dropped.
    if isinstance(body, dict):
        kept: Dict[str, Any] = {}
        for key in ("error", "error_description", "error_uri"):
            value = body.get(key)
            if isinstance(value, str):
                kept[key] = _truncate_error_text(value)
        return kept
    return None


def _raise_token_endpoint_error(resp: httpx2.Response, *, message_prefix: str, hint: Optional[str] = None) -> NoReturn:
    """Raise a redacted `WorkloadIdentityError` from a non-200 token-endpoint response.

    Shared between the jwt-bearer exchange path in this module and the
    refresh_token grant path in `_providers`.

    The raw response body (which token endpoints can echo credential material
    into) is never bound to a local in this frame — only the redaction is —
    so this frame is safe under crash reporters that capture traceback locals.

    `hint` is an optional caller-supplied diagnostic appended verbatim to the
    error message (after the redacted body). Callers gate it on the response
    status and their own state — this helper does not inspect `resp` for it.
    """
    try:
        redacted = _redact_body(resp.json())
    except ValueError:
        redacted = _redact_body(resp.text)
    message = f"{message_prefix} (HTTP {resp.status_code}): {redacted}"
    if hint:
        message = f"{message} {hint}"
    raise WorkloadIdentityError(
        message,
        status_code=resp.status_code,
        body=redacted,
        request_id=_request_id(resp),
    )


__all__ = ["WorkloadIdentityCredentials", "WorkloadIdentityError", "exchange_federation_assertion"]

log: logging.Logger = logging.getLogger(__name__)


class WorkloadIdentityError(AnthropicError):
    """Raised when the OIDC token exchange (`POST /v1/oauth/token`) fails."""

    status_code: Optional[int]
    body: Any
    request_id: Optional[str]

    def __init__(
        self,
        message: str,
        *,
        status_code: Optional[int] = None,
        body: Any = None,
        request_id: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.body = body
        self.request_id = request_id

    @override
    def __str__(self) -> str:
        base = super().__str__()
        if self.request_id:
            return f"{base} [request_id={self.request_id}]"
        return base


class TokenConnectionError(WorkloadIdentityError, APIConnectionError):
    """Raised when the connection to the token endpoint fails."""

    def __init__(self, message: str, *, url: str) -> None:
        # The user info may hold a password.
        request = httpx2.Request("POST", httpx2.URL(url).copy_with(userinfo=b""))
        APIConnectionError.__init__(self, message=message, request=request)
        self.status_code = None
        self.request_id = None


class WorkloadIdentityCredentials:
    """Exchanges an external OIDC JWT for an Anthropic access token via the
    RFC 7523 `jwt-bearer` grant.

    This is an `AccessTokenProvider`: calling it performs a *fresh* token
    exchange. Wrap in a `TokenCache` (done automatically when passed as
    `credentials=` to `anthropic.Anthropic`) to avoid exchanging on every
    request.

    Args:
        organization_id: The organization's raw UUID string (organizations do
            not use tagged IDs).
        workspace_id: Optional `wrkspc_*` tagged ID, or the literal
            `"default"` to scope the token to the organization's default
            workspace. When omitted the server picks the rule's sole enabled
            workspace, else the org default if the rule covers it. Required
            when the rule enables more than one non-default workspace, or to
            target a specific workspace other than the one the server would
            pick. The minted token is workspace-scoped: per-request workspace
            selection (the `anthropic-workspace-id` header) is not supported
            for federation tokens — switching workspaces requires a new token
            exchange with a different `workspace_id`.
    """

    def __init__(
        self,
        *,
        identity_token_provider: IdentityTokenProvider,
        federation_rule_id: str,
        organization_id: str,
        service_account_id: Optional[str] = None,
        workspace_id: Optional[str] = None,
        scope: Optional[str] = None,
        http_client: Optional[httpx2.Client] = None,
    ) -> None:
        self._identity_token_provider = identity_token_provider
        self._federation_rule_id = federation_rule_id
        self._organization_id = organization_id
        self._service_account_id = service_account_id
        self._workspace_id = workspace_id
        # Scope is informational only for federation: the server derives the
        # effective scope from the matching federation rule, so it is
        # intentionally NOT sent on the jwt-bearer request.
        self._scope = scope
        # The client passing this object as `credentials=` calls
        # `for_base_url` to set its own endpoint, so the token exchange
        # and the API calls hit the same deployment. There is intentionally no
        # constructor kwarg for this: a token minted by one deployment is only
        # valid against that deployment, so splitting exchange-base from
        # client-base is always a bug.
        self._bound_base_url: Optional[str] = None
        if http_client is None:
            self._http_client = httpx2.Client(timeout=TOKEN_EXCHANGE_TIMEOUT)
            self._owns_http_client = True
        else:
            self._http_client = http_client
            self._owns_http_client = False

    @property
    def scope(self) -> Optional[str]:
        return self._scope

    @property
    def _base_url(self) -> str:
        return self._bound_base_url or DEFAULT_BASE_URL

    def bind_base_url(self, base_url: str) -> None:
        """Set the API `base_url` the token exchange POSTs to.

        For standalone use (no client) or tests. Clients bind through
        `for_base_url`, which never rebinds an instance another client
        is already exchanging through.
        """
        bound = base_url.rstrip("/")
        _require_https(bound, field="base_url")
        self._bound_base_url = bound

    def for_base_url(self, base_url: str) -> "WorkloadIdentityCredentials":
        """Return the provider a client with `base_url` should exchange through.

        Binds in place, unless another client already bound this instance to a
        different host (e.g. the parent of `copy(base_url=...)`). Rebinding
        would move that client's token exchange too, so a copy bound to
        `base_url` is returned instead; it shares the identity token and
        borrows (never closes) this instance's `httpx2.Client`.
        """
        bound = base_url.rstrip("/")
        provider = self
        if self._bound_base_url is not None and self._bound_base_url != bound:
            provider = copy.copy(self)
            provider._owns_http_client = False
        provider.bind_base_url(bound)
        return provider

    def close(self) -> None:
        """Close the underlying `httpx2.Client` if we created it."""
        if self._owns_http_client:
            self._http_client.close()

    def __enter__(self) -> "WorkloadIdentityCredentials":
        return self

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc: Optional[BaseException],
        tb: Optional[TracebackType],
    ) -> None:
        self.close()

    def __call__(self, *, force_refresh: bool = False) -> AccessToken:
        # Re-invoke the identity token provider every time — the underlying
        # file (e.g. a k8s projected SA token) may have rotated. force_refresh
        # is a no-op: this provider has no cache to bypass.
        del force_refresh
        jwt = SecretStr(self._identity_token_provider())

        assertion_bytes = len(jwt.get_secret_value().encode("utf-8"))
        if assertion_bytes > _MAX_ASSERTION_BYTES:
            raise WorkloadIdentityError(
                f"Identity token assertion is {assertion_bytes} bytes, which exceeds the "
                f"{_MAX_ASSERTION_BYTES}-byte limit. This is almost certainly not a JWT — check "
                f"that the identity-token path points at the projected token, not a key or cert."
            )

        body: Dict[str, Union[str, SecretStr]] = {
            "grant_type": GRANT_TYPE_JWT_BEARER,
            "assertion": jwt,
            "federation_rule_id": self._federation_rule_id,
            "organization_id": self._organization_id,
        }
        if self._service_account_id is not None:
            body["service_account_id"] = self._service_account_id
        if self._workspace_id is not None:
            body["workspace_id"] = self._workspace_id

        url = f"{self._base_url}{TOKEN_ENDPOINT}"
        try:
            resp = self._http_client.post(
                url,
                # Serialized inline so the raw request bytes are never bound
                # to a local here; SecretStr values unwrap at dump time.
                content=_json_dumps_secrets(body),
                headers={
                    "anthropic-beta": _JWT_BEARER_BETA_HEADER,
                    "Content-Type": "application/json",
                    "User-Agent": _user_agent(),
                },
            )
        except httpx2.HTTPError as err:
            shown = "(the URL is left out because it may hold a password)" if "@" in url else url
            message = f"Failed to reach token endpoint {shown}: {err}"
            raise TokenConnectionError(message, url=url) from _strip_traceback(err)

        request_id = _request_id(resp)

        if len(resp.content) > _MAX_TOKEN_RESPONSE_BYTES:
            raise WorkloadIdentityError(
                f"Token endpoint response body exceeds {_MAX_TOKEN_RESPONSE_BYTES} bytes "
                f"(got {len(resp.content)}); refusing to parse.",
                status_code=resp.status_code,
                request_id=request_id,
            )

        if resp.status_code >= 400:
            # A 401 is almost always a federation-rule mismatch. Point at the
            # rule and the Console auth-event log; when the caller hasn't pinned
            # a workspace, also surface the multi-workspace fix rather than
            # making them dig through docs.
            hint: Optional[str] = None
            if resp.status_code == 401:
                hint = "Ensure your federation rule matches your identity token. "
                if self._workspace_id is None:
                    hint += (
                        "If your federation rule is scoped to multiple workspaces, set the "
                        "ANTHROPIC_WORKSPACE_ID environment variable, the 'workspace_id' "
                        "config key, or the workspace_id= argument. "
                    )
                hint += (
                    "View your authentication events in the Workload identity page of Claude Console for more details."
                )
            _raise_token_endpoint_error(resp, message_prefix="Token exchange failed", hint=hint)

        try:
            # Token values are SecretStr-wrapped in place at the parse
            # boundary, so every error path below may hold `data` in its
            # frame without retaining raw credential material.
            data = _wrap_secret_fields(resp.json())
        except ValueError as err:
            redacted = _redact_body(resp.text)
            raise WorkloadIdentityError(
                f"Token endpoint returned non-JSON response (status {resp.status_code}): {redacted}",
                status_code=resp.status_code,
                body=redacted,
                request_id=request_id,
            ) from _strip_traceback(err)
        except _NonObjectPayloadError as err:
            # A non-object payload can be an echo of the request (assertion
            # included), so it is rejected inside the helper — no frame in
            # this traceback holds it — and only its type name is reported.
            raise WorkloadIdentityError(
                f"Token endpoint returned a JSON {err.type_name} (status {resp.status_code}); expected an object.",
                status_code=resp.status_code,
                request_id=request_id,
            ) from None

        token_type = data.get("token_type")
        if token_type is not None and str(token_type).lower() != "bearer":
            raise WorkloadIdentityError(
                f"Token endpoint returned unsupported token_type {token_type!r} (expected 'Bearer').",
                status_code=resp.status_code,
                body=_redact_body(data),
                request_id=request_id,
            )

        try:
            token = data["access_token"]
            # `expires_in` is a JSON number per RFC 6749 §5.1; coerce to int seconds.
            expires_in = int(data["expires_in"])
        except (KeyError, TypeError, ValueError, OverflowError) as err:
            raise WorkloadIdentityError(
                "Token endpoint response missing required fields (access_token / expires_in).",
                status_code=resp.status_code,
                body=_redact_body(data),
                request_id=request_id,
            ) from err

        return AccessToken(token=_unwrap_secret(token), expires_at=int(time.time()) + expires_in)


def exchange_federation_assertion(
    *,
    assertion: Union[str, SecretStr],
    federation_rule_id: str,
    organization_id: str,
    service_account_id: Optional[str] = None,
    workspace_id: Optional[str] = None,
    base_url: Optional[str] = None,
    http_client: Optional[httpx2.Client] = None,
) -> AccessToken:
    """Perform a single RFC 7523 `jwt-bearer` exchange and return the resulting
    `AccessToken`.

    This is a one-shot convenience wrapper around `WorkloadIdentityCredentials`
    for callers that already have the assertion JWT in hand and just want the
    Anthropic access token back (no caching, no provider plumbing).

    `assertion` may be a `pydantic.SecretStr` to keep it redacted
    end-to-end; a plain `str` is wrapped on entry.
    """
    if isinstance(assertion, str):
        # Rebind so this frame's local holds the wrapped form — the raw string
        # then lives only in the caller's frame, which no callee can scrub.
        assertion = SecretStr(assertion)
    creds = WorkloadIdentityCredentials(
        identity_token_provider=assertion.get_secret_value,
        federation_rule_id=federation_rule_id,
        organization_id=organization_id,
        service_account_id=service_account_id,
        workspace_id=workspace_id,
        http_client=http_client,
    )
    if base_url is not None:
        creds.bind_base_url(base_url)
    try:
        return creds()
    finally:
        creds.close()
