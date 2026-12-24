from __future__ import annotations

import time
import inspect
from typing import Any, Generic, TypeVar, cast
from collections.abc import Mapping, Callable, Iterator, Awaitable, AsyncIterator

import anyio
import httpx2

from ._wire import as_dict, json_dumps, to_iteration_usage, spliced_http_response
from ..._models import construct_type_unchecked
from ..._request import APIRequest
from ..._response import APIResponse, BaseAPIResponse, AsyncAPIResponse
from ..._streaming import Stream, AsyncStream, ServerSentEvent
from ...types.beta import BetaMessage, BetaStopReason
from .._resumption import to_blocks, with_container_id
from ..._exceptions import AnthropicError, APIStatusError
from ..._middleware import CallNext, AsyncCallNext
from ..._base_client import errors_not_to_retry

_ResponseT = TypeVar("_ResponseT", bound=BaseAPIResponse[Any])


class BetaAutoResumeContext:
    """Describes a turn that stopped early, for `should_resume` to decide whether to resume it."""

    message: BetaMessage
    """The turn so far, with its `stop_reason` and `usage`."""

    request: APIRequest
    """The request that started the turn."""

    request_id: str | None
    """The `request-id` of the last response."""

    resumes_taken: Mapping[BetaStopReason, int]
    """How many times the turn was resumed after each stop reason. The current stop reason always has a key."""

    def __init__(
        self,
        *,
        message: BetaMessage,
        request: APIRequest,
        request_id: str | None,
        resumes_taken: Mapping[BetaStopReason, int],
    ) -> None:
        self.message = message
        self.request = request
        self.request_id = request_id
        self.resumes_taken = resumes_taken


class ResumedTurn(Generic[_ResponseT]):
    response: _ResponseT
    """The response being read."""

    last_stop: BetaMessage
    """The turn so far, up to where it last stopped."""

    joined_headers: httpx2.Headers
    """The headers of the response that the caller gets."""

    def __init__(
        self,
        *,
        request: APIRequest,
        first: _ResponseT,
        max_resumes: int | None,
        should_resume: Callable[[BetaAutoResumeContext], bool | Awaitable[bool]] | None,
    ) -> None:
        self.response = first
        self.content: list[dict[str, Any]] = []
        self.closed = False

        self._client = first._client
        self._attempts = 0
        """How many times the current resume has been sent."""
        self._request = request
        self._max_resumes = max_resumes
        self._should_resume = should_resume
        self._resumes_taken: dict[BetaStopReason, int] = {}
        self._container: dict[str, Any] | None = None
        self._usage_by_model: dict[str, dict[str, Any]] = {}
        self._iterations: list[dict[str, Any]] = []
        self._token: str | None = None

    @property
    def resumed(self) -> bool:
        return any(self._resumes_taken.values())

    def join(self, response: object) -> dict[str, Any]:
        """Add the message in `response` to the turn, and return the turn so far."""
        message = cast("dict[str, Any]", response)
        self.content += message["content"]
        self._container = message.get("container") or self._container

        usage, model = message["usage"], message["model"]
        iterations = usage.get("iterations") or [to_iteration_usage("message", model, usage)]
        self._iterations += with_models(iterations, model)
        total = self._usage_by_model[model] = add_counts(self._usage_by_model.get(model, {}), usage)
        return {
            **message,
            "content": self.content,
            "container": self._container,
            "usage": {**total, "iterations": self._iterations},
        }

    def start_resume(self, joined: dict[str, Any]) -> bool:
        """Return whether to resume `joined`, the turn so far, and count the resume if so."""
        try:
            answer = self._ask(joined)
        except Exception as error:
            mark_not_to_retry(error)
            raise

        if inspect.isawaitable(answer):
            if inspect.iscoroutine(answer):
                answer.close()
            raise AnthropicError("`should_resume` returned an awaitable. It can only be async with an async client.")

        if answer:
            self._count_resume(joined["stop_reason"])
        return answer

    async def async_start_resume(self, joined: dict[str, Any]) -> bool:
        try:
            answer = self._ask(joined)
            if inspect.isawaitable(answer):
                answer = await answer
        except Exception as error:
            mark_not_to_retry(error)
            raise

        if answer:
            self._count_resume(joined["stop_reason"])
        return answer

    def _ask(self, joined: dict[str, Any]) -> bool | Awaitable[bool]:
        stop_details: dict[str, Any] = joined.get("stop_details") or {}
        resumption = stop_details.get("resumption")
        if not resumption or resumption["type"] != "available":
            return False

        stop_reason = joined["stop_reason"]
        if self._max_resumes is not None and sum(self._resumes_taken.values()) >= self._max_resumes:
            return False

        self.last_stop = construct_type_unchecked(type_=BetaMessage, value=joined)
        self._token = resumption["token"]
        self._resumes_taken.setdefault(stop_reason, 0)
        return self._should_resume is None or self._should_resume(
            BetaAutoResumeContext(
                message=self.last_stop,
                request=self._request,
                request_id=self.response.headers.get("request-id"),
                resumes_taken=dict(self._resumes_taken),
            )
        )

    def _count_resume(self, stop_reason: BetaStopReason) -> None:
        self._resumes_taken[stop_reason] += 1
        self._attempts = 0

    def send_resume(self: ResumedTurn[APIResponse[Any]], sent: APIRequest, call_next: CallNext) -> None:
        while not self.closed:
            try:
                self.response = call_next(self._next_request(sent))
                response = self.response.http_response
                if sent.stream and response.is_success:
                    return
                response.read()
                if response.is_success:
                    return
                error = self._client._make_status_error_from_response(response)
            except AnthropicError as err:
                error = err
            if not self.closed:
                time.sleep(self._retry_delay(error))

    async def async_send_resume(
        self: ResumedTurn[AsyncAPIResponse[Any]], sent: APIRequest, call_next: AsyncCallNext
    ) -> None:
        while not self.closed:
            try:
                self.response = await call_next(self._next_request(sent))
                response = self.response.http_response
                if sent.stream and response.is_success:
                    return
                await response.aread()
                if response.is_success:
                    return
                error = self._client._make_status_error_from_response(response)
            except AnthropicError as err:
                error = err
            if not self.closed:
                await anyio.sleep(self._retry_delay(error))

    def _next_request(self, first_request: APIRequest) -> APIRequest:
        request = first_request.copy()
        body = cast("dict[str, Any]", request.json)
        body["resumption"] = {"type": "enabled", "token": self._token}
        if self.content:
            if body["messages"][-1]["role"] != "assistant":
                body["messages"].append({"role": "assistant", "content": []})
            last = body["messages"][-1]
            last["content"] = [*to_blocks(last["content"]), *self.content]
        if self._container is not None:
            body["container"] = with_container_id(body.get("container"), self._container["id"])

        request.retries_taken = self._attempts
        self._attempts += 1
        return request

    def _retry_delay(self, error: AnthropicError) -> float:
        """How long to wait before sending the resume again. Raises `error` if it cannot be retried."""
        max_retries = self._request.options.get_max_retries(self._client.max_retries)
        if self._attempts > max_retries or not self._client._should_retry_exception(error)[0]:
            errors_not_to_retry[id(error)] = error
            raise error

        headers = error.response.headers if isinstance(error, APIStatusError) else None
        return self._client._calculate_retry_timeout(max_retries - self._attempts + 1, self._request.options, headers)

    def read_events(self) -> Iterator[ServerSentEvent]:
        return Stream(
            cast_to=object, response=self.response.http_response, client=cast(Any, self._client)
        )._iter_events()

    def async_read_events(self) -> AsyncIterator[ServerSentEvent]:
        return AsyncStream(
            cast_to=object, response=self.response.http_response, client=cast(Any, self._client)
        )._iter_events()

    def respond_with_message(self, joined: dict[str, Any]) -> _ResponseT:
        if not self.resumed:
            self.response.http_response.extensions[AUTO_RESUME_HANDLED] = True
            return self.response

        response = self.respond(httpx2.ByteStream(json_dumps(joined).encode()), self.response._stream_cls)
        response.http_response.read()
        return response

    def respond(
        self,
        body: httpx2.SyncByteStream | httpx2.AsyncByteStream,
        stream_cls: type[Stream[Any]] | type[AsyncStream[Any]] | None,
    ) -> _ResponseT:
        raw = spliced_http_response(self.response.http_response, body)
        raw.extensions[AUTO_RESUME_HANDLED] = True
        self.joined_headers = raw.headers
        return type(self.response)(
            raw=raw,
            cast_to=self.response._cast_to,
            client=self._client,
            stream=self.response._is_sse_stream,
            stream_cls=stream_cls,
            options=self.response._options,
            retries_taken=self.response.retries_taken,
        )


AUTO_RESUME_HANDLED = "anthropic_auto_resume"


def is_handled(response: httpx2.Response) -> bool:
    """Whether another `BetaAutoResumeMiddleware` already handled this response. `with_middleware()` can put two on a
    client, and only the last one added applies."""
    return AUTO_RESUME_HANDLED in response.extensions


def mark_not_to_retry(error: Exception) -> None:
    seen: set[int] = set()
    cause: BaseException | None = error
    while cause is not None and id(cause) not in seen:
        if isinstance(cause, AnthropicError):
            errors_not_to_retry[id(cause)] = cause
            break
        seen.add(id(cause))
        cause = cause.__cause__


def with_models(iterations: list[dict[str, Any]], model: str) -> list[dict[str, Any]]:
    """A `message` entry that names no model has the model of the next entry that does, or else `model`."""
    named: list[dict[str, Any]] = []
    for entry in reversed(iterations):
        if entry["type"] in ("message", "fallback_message"):
            model = entry.get("model") or model
            entry = {**entry, "model": model}
        named.append(entry)
    return named[::-1]


def add_counts(total: dict[str, Any], usage: dict[str, Any]) -> dict[str, Any]:
    summed = dict(total)
    for key, value in usage.items():
        if (nested := as_dict(value)) is not None:
            summed[key] = add_counts(total.get(key) or {}, nested)
        elif type(value) is int:
            summed[key] = (total.get(key) or 0) + value
        elif value is not None or key not in total:
            summed[key] = value
    return summed
