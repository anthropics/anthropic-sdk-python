from __future__ import annotations

from typing import Any, cast, overload
from functools import partial
from collections.abc import Callable, Awaitable
from typing_extensions import override

from ._wire import with_middleware_headers
from ..._request import APIRequest
from ..._response import APIResponse, AsyncAPIResponse
from .._resumption import ResumptionWithFallbackMiddlewareError, enables_resumption
from ..._middleware import CallNext, Middleware, AsyncCallNext, _is_async_callable
from ._resumed_turn import ResumedTurn, BetaAutoResumeContext, _ResponseT, is_handled
from ._resumed_stream import SSEStream, JoinedStream, AsyncSSEStream, AsyncJoinedStream
from .._stainless_helpers import has_helper


class BetaAutoResumeMiddleware(Middleware):
    """Finishes turns that stop early, so that one call returns the whole turn.

    ```py
    client = Anthropic(middleware=[BetaAutoResumeMiddleware(max_resumes=3)])
    ```

    When a response stops at `max_tokens`, the server timeout or `pause_turn`, the middleware resumes the turn: it
    sends another request that continues where the response stopped. You get all the output as one response.

    It applies to `create()`, `stream()` and `parse()` on `client.beta.messages`, unless the request sets `thread`. To
    turn it off for one call, pass `resumption={"type": "disabled"}`.

    Other requests, such as `count_tokens()` and batches, do not get the `resumption-2026-10-08` beta. If they need it,
    pass it in `betas`.

    A thread from `client.beta.messages.thread()` resumes its turns within the same limits. A tool runner stops at a
    turn that reaches them.

    `max_tokens` and `timeout` apply to each request, not to the whole turn. `usage` is the total of the turn. If more
    than one model served the turn, `usage` covers only the last one, and `usage.iterations` covers them all.

    A turn that cannot be resumed is returned as it is, with any block that was cut off in `incomplete_content`. If a
    request that resumes the turn fails, the call raises its error.

    List it first in `middleware` for the others to run on each request. A middleware after it that edits the body has
    to make the same edit each time, or the API rejects the resume.

    This middleware cannot be combined with `BetaRefusalFallbackMiddleware`. To handle refusals, use the `fallbacks`
    request param, where it is available. Fallbacks are not tried once a turn resumes. With auto-resume on, a fallback
    model starts the text again instead of continuing it, so text before a `fallback` block can be repeated after it.
    To avoid showing it twice, clear the reply's displayed text since the last tool result when that block arrives, and
    send the history back unchanged. `text_stream` does not include the block, so read the stream's events instead.
    """

    @overload
    def __init__(
        self,
        *,
        max_resumes: int,
        should_resume: Callable[[BetaAutoResumeContext], bool | Awaitable[bool]] | None = None,
    ) -> None: ...

    @overload
    def __init__(
        self,
        *,
        max_resumes: int | None = None,
        should_resume: Callable[[BetaAutoResumeContext], bool | Awaitable[bool]],
    ) -> None: ...

    def __init__(
        self,
        *,
        max_resumes: int | None = None,
        should_resume: Callable[[BetaAutoResumeContext], bool | Awaitable[bool]] | None = None,
    ) -> None:
        """
        Args:
            max_resumes: The most times to resume one turn. Required unless you pass `should_resume`.

            should_resume: Decides whether to resume a turn that stopped early. Return `True` to resume it, or `False`
                to get it as it is. With an async client, it can be async. Required unless you pass `max_resumes`.
        """
        if max_resumes is None and should_resume is None:
            raise TypeError("Expected at least one of `max_resumes` or `should_resume`")
        self._max_resumes = max_resumes
        self._should_resume = should_resume

    @override
    def handle(self, request: APIRequest, call_next: CallNext) -> APIResponse[Any]:
        sent, resumable = prepare_request(request)
        first = call_next(sent)
        if not resumable or not first.http_response.is_success or is_handled(first.http_response):
            return first

        turn = self._start_turn(request, first)
        if request.stream:
            resume = partial(turn.send_resume, sent, call_next)
            body = JoinedStream(turn, read=lambda _: turn.read_events(), resume=resume)
            return turn.respond(body, SSEStream)

        while turn.start_resume(joined := turn.join(turn.response.json())):
            turn.send_resume(sent, call_next)
        return turn.respond_with_message(joined)

    @override
    async def handle_async(self, request: APIRequest, call_next: AsyncCallNext) -> AsyncAPIResponse[Any]:
        sent, resumable = prepare_request(request)
        first = await call_next(sent)
        if not resumable or not first.http_response.is_success or is_handled(first.http_response):
            return first

        turn = self._start_turn(request, first)
        if request.stream:
            resume = partial(turn.async_send_resume, sent, call_next)
            body = AsyncJoinedStream(turn, read=lambda _: turn.async_read_events(), resume=resume)
            return turn.respond(body, AsyncSSEStream)

        while await turn.async_start_resume(joined := turn.join(await turn.response.json())):
            await turn.async_send_resume(sent, call_next)
        return turn.respond_with_message(joined)

    @override
    def _validate_for_sync_client(self) -> None:
        if _is_async_callable(self._should_resume):
            raise TypeError("`should_resume` is an async function. It can only be async with an async client.")

    def _start_turn(self, request: APIRequest, first: _ResponseT) -> ResumedTurn[_ResponseT]:
        return ResumedTurn(
            request=request,
            first=first,
            max_resumes=self._max_resumes,
            should_resume=self._should_resume,
        )


def prepare_request(request: APIRequest) -> tuple[APIRequest, bool]:
    """The request to send first, and whether the middleware resumes it."""
    if request.path != "/v1/messages" or (request.options.qualifiers or {}).get("beta") != "true":
        return request, False

    sent = with_middleware_headers(request, betas=("resumption-2026-10-08",), helper="auto-resume-middleware")
    body = cast("dict[str, Any]", sent.json)
    from_thread_helper = has_helper(sent.headers, "message-thread")
    if body.get("thread") and not from_thread_helper:
        return request, False

    if "resumption" not in body and not continues_paused_turn(body["messages"]):
        body["resumption"] = {"type": "enabled"}
    if not enables_resumption(body):
        return sent, False

    if has_helper(sent.headers, "fallback-refusal-middleware"):
        raise ResumptionWithFallbackMiddlewareError()
    return sent, not from_thread_helper


def continues_paused_turn(messages: list[dict[str, Any]]) -> bool:
    """Whether `messages` end in a server tool's block, or are empty, as they can be in a thread. With resumption
    enabled, the API only continues a paused turn from a token."""
    if not messages:
        return True
    content = messages[-1].get("content")
    if isinstance(content, str) or not content:
        return False
    return content[-1]["type"].endswith(("_tool_use", "_tool_result"))
