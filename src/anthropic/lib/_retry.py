"""Shared backoff / jitter / retry-classification helpers for the runner helpers.

Extracted so the work poller, the session tool runner, and the worker
heartbeat all compute backoff and classify retryable failures the same way.
Consumed by the runner helpers only.
"""

from __future__ import annotations

import copy
import json
import random
from typing import Any, TypeVar
from typing_extensions import override

import httpx2

from .._request import APIRequest
from .._resource import SyncAPIResource, AsyncAPIResource
from .._response import APIResponse, BaseAPIResponse, AsyncAPIResponse
from .._exceptions import APIError, APIStatusError, APIConnectionError
from .._middleware import CallNext, Middleware, AsyncCallNext

__all__ = ["backoff", "jitter", "is_fatal_status_error", "rejecting_non_json", "TRANSIENT_ERRORS"]

_ResourceT = TypeVar("_ResourceT", bound=SyncAPIResource | AsyncAPIResource)

# The only exceptions a runner-helper retry loop should swallow and retry:
# transport-level httpx failures (connect/read timeouts, connection resets),
# any SDK API error (covers APIConnectionError / APITimeoutError / APIStatusError
# — the 4xx-vs-transient split is then made by `is_fatal_status_error`) and a
# stream event that is not JSON, such as one that a proxy cut off.
# Anything else (AttributeError, KeyError, …) is a real bug and must propagate
# instead of being silently retried forever.
TRANSIENT_ERRORS: tuple[type[Exception], ...] = (httpx2.HTTPError, APIError, json.JSONDecodeError, UnicodeDecodeError)

# 4xx codes that are still worth retrying: request timeout, conflict, and rate
# limit. This matches the core client's retry policy — notably 409 is retryable
# there, so the runner helpers must not treat it as fatal either.
_RETRYABLE_4XX = frozenset({408, 409, 429})


def backoff(attempt: int, *, cap: float, base: float = 2.0) -> float:
    """Exponential backoff for `attempt` (1-indexed), capped at `cap`."""
    try:
        return min(cap, base**attempt)
    except OverflowError:
        return cap


def jitter(low: float, high: float) -> float:
    """Uniform random delay in `[low, high)` — spreads out retry storms."""
    return random.uniform(low, high)


def is_fatal_status_error(err: Exception) -> bool:
    """True for a 4xx that retrying will not fix (bad key, missing resource).

    Aligns with the core client's `_should_retry` policy: 408 / 409 / 429 are
    transient and worth retrying; every other 4xx is fatal.
    """
    return isinstance(err, APIStatusError) and 400 <= err.status_code < 500 and err.status_code not in _RETRYABLE_4XX


def rejecting_non_json(resource: _ResourceT, *, max_retries: int | None = None) -> _ResourceT:
    """`resource` on a copy of its client that handles a 200 whose body is not JSON like a connection error.

    A proxy can cut a body off or answer with a page of its own, which the client would return as text.
    """
    # `with_options()` would read the environment again, and could bring back a credential that the client dropped.
    client = copy.copy(resource._client)
    client.max_retries = client.max_retries if max_retries is None else max_retries
    client._middleware = (*client._middleware, RejectNonJSON())
    client._middleware_chain = client._build_middleware_chain()  # pyright: ignore[reportAttributeAccessIssue]
    return type(resource)(client)  # pyright: ignore[reportArgumentType]


class RejectNonJSON(Middleware):
    @override
    def handle(self, request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
        response = call_next(request)
        self._check(request, response)
        return response

    @override
    async def handle_async(self, request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
        response = await call_next(request)
        self._check(request, response)
        return response

    def _check(self, request: APIRequest, response: BaseAPIResponse[Any]) -> None:
        if response.status_code == 200 and not request.stream:
            try:
                response.http_response.json()
            except ValueError as e:
                raise APIConnectionError(message="The response is not JSON.", request=response.http_request) from e
