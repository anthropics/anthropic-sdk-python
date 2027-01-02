from __future__ import annotations

from typing import Any, List, cast
from itertools import chain

import httpx2

from ......_types import Body, Omit, Query, Headers, NotGiven, omit, not_given
from ......_utils import is_given, path_template, strip_not_given
from ......_compat import cached_property
from ......_resource import SyncAPIResource, AsyncAPIResource
from ......_response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ......_streaming import Stream, AsyncStream
from ......pagination import SyncPageCursor, AsyncPageCursor
from ......_base_client import AsyncPaginator, make_request_options
from ......types.anthropic_beta_param import AnthropicBetaParam
from ......types.beta.bedrock.beta_managed_agents_bedrock_delta_type import BetaManagedAgentsBedrockDeltaType
from ......types.beta.bedrock.sessions.beta_managed_agents_bedrock_session_event import (
    BetaManagedAgentsBedrockSessionEvent,
)
from ......types.beta.bedrock.sessions.beta_managed_agents_stream_bedrock_session_thread_events import (
    BetaManagedAgentsStreamBedrockSessionThreadEvents,
)

__all__ = ["BedrockEvents", "AsyncBedrockEvents"]


class BedrockEvents(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> BedrockEventsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BedrockEventsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> BedrockEventsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BedrockEventsWithStreamingResponse(self)

    def list(
        self,
        thread_id: str,
        *,
        session_id: str,
        limit: int | Omit = omit,
        page: str | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaManagedAgentsBedrockSessionEvent]:
        """Lists the thread's events.

        The result of a built-in tool call can be a
        `user.tool_result` event or an `agent.tool_result` event, so handle both.

        Args:
          session_id: Unique identifier of the session the thread belongs to.

          thread_id: Thread ID to list events for.

          limit: Maximum results per page. Default 1000, maximum 1000.

          page: Opaque pagination cursor from a previous response's `next_page`. Forward-only.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not session_id:
            raise ValueError(f"Expected a non-empty value for `session_id` but received {session_id!r}")
        if not thread_id:
            raise ValueError(f"Expected a non-empty value for `thread_id` but received {thread_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return self._get_api_list(
            path_template(
                "/v1/sessions/{session_id}/threads/{thread_id}/events", session_id=session_id, thread_id=thread_id
            ),
            page=SyncPageCursor[BetaManagedAgentsBedrockSessionEvent],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "limit": limit,
                    "page": page,
                },
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.threads.events.list",
                span_route="/v1/sessions/{session_id}/threads/{thread_id}/events",
                span_attributes={"anthropic.session.id": session_id, "anthropic.session.thread.id": thread_id},
            ),
            model=cast(
                Any, BetaManagedAgentsBedrockSessionEvent
            ),  # Union types cannot be passed in as arguments in the type system
        )

    def stream(
        self,
        thread_id: str,
        *,
        session_id: str,
        event_deltas: List[BetaManagedAgentsBedrockDeltaType] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> Stream[BetaManagedAgentsStreamBedrockSessionThreadEvents]:
        """Streams the thread's events.

        The result of a built-in tool call can be a
        `user.tool_result` event or an `agent.tool_result` event, so handle both.

        Args:
          session_id: Unique identifier of the session the thread belongs to.

          thread_id: Thread ID to stream events from.

          event_deltas: When set, this connection also receives streaming deltas (`event_start`,
              `event_delta`) while an event is being produced, before the event itself
              arrives. Deltas are best-effort; when the final event is produced it carries the
              complete content. A model request that ends early (an error or interrupt)
              produces no final event — its terminal `span.model_request_end` closes the
              preview. Accepts one or more event types to preview and may be repeated:
              `agent.message` streams `content_delta` fragments; `agent.thinking` is
              start-only — a signal that the agent has begun extended thinking, concluded by
              the `agent.thinking` event itself. Only previews of the requested event types
              are sent.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not session_id:
            raise ValueError(f"Expected a non-empty value for `session_id` but received {session_id!r}")
        if not thread_id:
            raise ValueError(f"Expected a non-empty value for `thread_id` but received {thread_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return self._get(
            path_template(
                "/v1/sessions/{session_id}/threads/{thread_id}/stream", session_id=session_id, thread_id=thread_id
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={"event_deltas": event_deltas},
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.threads.events.stream",
                span_route="/v1/sessions/{session_id}/threads/{thread_id}/stream",
                span_attributes={"anthropic.session.id": session_id, "anthropic.session.thread.id": thread_id},
            ),
            cast_to=cast(
                Any, BetaManagedAgentsStreamBedrockSessionThreadEvents
            ),  # Union types cannot be passed in as arguments in the type system
            stream=True,
            stream_cls=Stream[BetaManagedAgentsStreamBedrockSessionThreadEvents],
        )


class AsyncBedrockEvents(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncBedrockEventsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBedrockEventsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncBedrockEventsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBedrockEventsWithStreamingResponse(self)

    def list(
        self,
        thread_id: str,
        *,
        session_id: str,
        limit: int | Omit = omit,
        page: str | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaManagedAgentsBedrockSessionEvent, AsyncPageCursor[BetaManagedAgentsBedrockSessionEvent]]:
        """Lists the thread's events.

        The result of a built-in tool call can be a
        `user.tool_result` event or an `agent.tool_result` event, so handle both.

        Args:
          session_id: Unique identifier of the session the thread belongs to.

          thread_id: Thread ID to list events for.

          limit: Maximum results per page. Default 1000, maximum 1000.

          page: Opaque pagination cursor from a previous response's `next_page`. Forward-only.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not session_id:
            raise ValueError(f"Expected a non-empty value for `session_id` but received {session_id!r}")
        if not thread_id:
            raise ValueError(f"Expected a non-empty value for `thread_id` but received {thread_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return self._get_api_list(
            path_template(
                "/v1/sessions/{session_id}/threads/{thread_id}/events", session_id=session_id, thread_id=thread_id
            ),
            page=AsyncPageCursor[BetaManagedAgentsBedrockSessionEvent],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "limit": limit,
                    "page": page,
                },
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.threads.events.list",
                span_route="/v1/sessions/{session_id}/threads/{thread_id}/events",
                span_attributes={"anthropic.session.id": session_id, "anthropic.session.thread.id": thread_id},
            ),
            model=cast(
                Any, BetaManagedAgentsBedrockSessionEvent
            ),  # Union types cannot be passed in as arguments in the type system
        )

    async def stream(
        self,
        thread_id: str,
        *,
        session_id: str,
        event_deltas: List[BetaManagedAgentsBedrockDeltaType] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncStream[BetaManagedAgentsStreamBedrockSessionThreadEvents]:
        """Streams the thread's events.

        The result of a built-in tool call can be a
        `user.tool_result` event or an `agent.tool_result` event, so handle both.

        Args:
          session_id: Unique identifier of the session the thread belongs to.

          thread_id: Thread ID to stream events from.

          event_deltas: When set, this connection also receives streaming deltas (`event_start`,
              `event_delta`) while an event is being produced, before the event itself
              arrives. Deltas are best-effort; when the final event is produced it carries the
              complete content. A model request that ends early (an error or interrupt)
              produces no final event — its terminal `span.model_request_end` closes the
              preview. Accepts one or more event types to preview and may be repeated:
              `agent.message` streams `content_delta` fragments; `agent.thinking` is
              start-only — a signal that the agent has begun extended thinking, concluded by
              the `agent.thinking` event itself. Only previews of the requested event types
              are sent.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not session_id:
            raise ValueError(f"Expected a non-empty value for `session_id` but received {session_id!r}")
        if not thread_id:
            raise ValueError(f"Expected a non-empty value for `thread_id` but received {thread_id!r}")
        extra_headers = {
            **strip_not_given(
                {
                    "anthropic-beta": ",".join(chain((str(e) for e in betas), ["managed-agents-2026-04-01"]))
                    if is_given(betas)
                    else not_given
                }
            ),
            **(extra_headers or {}),
        }
        extra_headers = {"anthropic-beta": "managed-agents-2026-04-01", **(extra_headers or {})}
        return await self._get(
            path_template(
                "/v1/sessions/{session_id}/threads/{thread_id}/stream", session_id=session_id, thread_id=thread_id
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={"event_deltas": event_deltas},
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.threads.events.stream",
                span_route="/v1/sessions/{session_id}/threads/{thread_id}/stream",
                span_attributes={"anthropic.session.id": session_id, "anthropic.session.thread.id": thread_id},
            ),
            cast_to=cast(
                Any, BetaManagedAgentsStreamBedrockSessionThreadEvents
            ),  # Union types cannot be passed in as arguments in the type system
            stream=True,
            stream_cls=AsyncStream[BetaManagedAgentsStreamBedrockSessionThreadEvents],
        )


class BedrockEventsWithRawResponse:
    def __init__(self, events: BedrockEvents) -> None:
        self._events = events

        self.list = to_raw_response_wrapper(
            events.list,
        )
        self.stream = to_raw_response_wrapper(
            events.stream,
        )


class AsyncBedrockEventsWithRawResponse:
    def __init__(self, events: AsyncBedrockEvents) -> None:
        self._events = events

        self.list = async_to_raw_response_wrapper(
            events.list,
        )
        self.stream = async_to_raw_response_wrapper(
            events.stream,
        )


class BedrockEventsWithStreamingResponse:
    def __init__(self, events: BedrockEvents) -> None:
        self._events = events

        self.list = to_streamed_response_wrapper(
            events.list,
        )
        self.stream = to_streamed_response_wrapper(
            events.stream,
        )


class AsyncBedrockEventsWithStreamingResponse:
    def __init__(self, events: AsyncBedrockEvents) -> None:
        self._events = events

        self.list = async_to_streamed_response_wrapper(
            events.list,
        )
        self.stream = async_to_streamed_response_wrapper(
            events.stream,
        )
