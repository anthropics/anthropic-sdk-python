from __future__ import annotations

from typing import Any, List, Union, Iterable, cast
from datetime import datetime
from itertools import chain
from typing_extensions import Literal

import httpx2

from ....._types import Body, Omit, Query, Headers, NotGiven, omit, not_given
from ....._utils import is_given, path_template, strip_not_given
from ....._compat import cached_property
from ....._resource import SyncAPIResource, AsyncAPIResource
from ....._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ....._streaming import Stream, AsyncStream
from .....pagination import SyncPageCursor, AsyncPageCursor
from ....._base_client import AsyncPaginator, make_request_options
from .....types.anthropic_beta_param import AnthropicBetaParam
from .....types.beta.bedrock.beta_managed_agents_bedrock_delta_type import BetaManagedAgentsBedrockDeltaType
from .....types.beta.bedrock.sessions.beta_managed_agents_bedrock_event_params import (
    BetaManagedAgentsBedrockEventParams,
)
from .....types.beta.bedrock.sessions.beta_managed_agents_bedrock_session_event import (
    BetaManagedAgentsBedrockSessionEvent,
)
from .....types.beta.bedrock.sessions.beta_managed_agents_bedrock_session_event_type import (
    BetaManagedAgentsBedrockSessionEventType,
)
from .....types.beta.bedrock.sessions.beta_managed_agents_send_bedrock_session_events import (
    BetaManagedAgentsSendBedrockSessionEvents,
)
from .....types.beta.bedrock.sessions.beta_managed_agents_stream_bedrock_session_events import (
    BetaManagedAgentsStreamBedrockSessionEvents,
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
        session_id: str,
        *,
        created_at_gt: Union[str, datetime] | Omit = omit,
        created_at_gte: Union[str, datetime] | Omit = omit,
        created_at_lt: Union[str, datetime] | Omit = omit,
        created_at_lte: Union[str, datetime] | Omit = omit,
        limit: int | Omit = omit,
        order: Literal["asc", "desc"] | Omit = omit,
        page: str | Omit = omit,
        types: List[BetaManagedAgentsBedrockSessionEventType] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaManagedAgentsBedrockSessionEvent]:
        """Lists the session's events.

        The result of a built-in tool call can be a
        `user.tool_result` event or an `agent.tool_result` event, so handle both.

        Args:
          session_id: Session ID to list events for.

          created_at_gt: Return events created after this time (exclusive). Compared against the event's
              `processed_at` value.

          created_at_gte: Return events created at or after this time (inclusive). Compared against the
              event's `processed_at` value.

          created_at_lt: Return events created before this time (exclusive). Compared against the event's
              `processed_at` value.

          created_at_lte: Return events created at or before this time (inclusive). Compared against the
              event's `processed_at` value.

          limit: Maximum results per page. Default 1000, maximum 1000.

          order: Sort direction for results, ordered by the event's `processed_at`. Defaults to
              `asc` (chronological).

          page: Opaque pagination cursor from a previous response's `next_page`.

          types: Filter by event type. Values match the `type` field on returned events (for
              example, `user.message` or `agent.tool_use`). Omit to return all event types. If
              the service does not support MCP elicitation, a request that names
              `agent.mcp_elicitation` or `user.mcp_elicitation_response` fails with a 400
              error. Send the request again without those types.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not session_id:
            raise ValueError(f"Expected a non-empty value for `session_id` but received {session_id!r}")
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
            path_template("/v1/sessions/{session_id}/events", session_id=session_id),
            page=SyncPageCursor[BetaManagedAgentsBedrockSessionEvent],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "created_at[gt]": created_at_gt,
                    "created_at[gte]": created_at_gte,
                    "created_at[lt]": created_at_lt,
                    "created_at[lte]": created_at_lte,
                    "limit": limit,
                    "order": order,
                    "page": page,
                    "types": types,
                },
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.events.list",
                span_route="/v1/sessions/{session_id}/events",
                span_attributes={"anthropic.session.id": session_id},
            ),
            model=cast(
                Any, BetaManagedAgentsBedrockSessionEvent
            ),  # Union types cannot be passed in as arguments in the type system
        )

    def send(
        self,
        session_id: str,
        *,
        events: Iterable[BetaManagedAgentsBedrockEventParams],
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsSendBedrockSessionEvents:
        """Sends events to the session.

        Unless it holds only `user.interrupt` events, the
        request tries to start the session's sandbox if none is running. In a session
        that has an `s3_mount` or `s3_object` resource, the request does not wait for
        the sandbox: if the sandbox does not start, the request still succeeds. In such
        a session, `session.error` events report a failed mount or copy, or a
        `working_directory` that cannot be created, and can report other causes.
        Messages the session accepted are kept if the sandbox does not start, so do not
        send them again. In a session with no S3 resource and no S3 skills folder, the
        request can wait for the sandbox and fail if it does not start.

        Args:
          session_id: Session ID to send events to.

          events: Events to send to the `session`, applied in order. Maximum 1000 events.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not session_id:
            raise ValueError(f"Expected a non-empty value for `session_id` but received {session_id!r}")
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
        return self._post(
            path_template("/v1/sessions/{session_id}/events", session_id=session_id),
            body={"events": events},
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.events.send",
                span_route="/v1/sessions/{session_id}/events",
                span_attributes={"anthropic.session.id": session_id},
            ),
            cast_to=BetaManagedAgentsSendBedrockSessionEvents,
        )

    def stream(
        self,
        session_id: str,
        *,
        event_deltas: List[BetaManagedAgentsBedrockDeltaType] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> Stream[BetaManagedAgentsStreamBedrockSessionEvents]:
        """Streams the session's events.

        The result of a built-in tool call can be a
        `user.tool_result` event or an `agent.tool_result` event, so handle both.

        Args:
          session_id: Session ID to stream events from.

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
            path_template("/v1/sessions/{session_id}/events/stream", session_id=session_id),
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
                span_name="anthropic.sessions.events.stream",
                span_route="/v1/sessions/{session_id}/events/stream",
                span_attributes={"anthropic.session.id": session_id},
            ),
            cast_to=cast(
                Any, BetaManagedAgentsStreamBedrockSessionEvents
            ),  # Union types cannot be passed in as arguments in the type system
            stream=True,
            stream_cls=Stream[BetaManagedAgentsStreamBedrockSessionEvents],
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
        session_id: str,
        *,
        created_at_gt: Union[str, datetime] | Omit = omit,
        created_at_gte: Union[str, datetime] | Omit = omit,
        created_at_lt: Union[str, datetime] | Omit = omit,
        created_at_lte: Union[str, datetime] | Omit = omit,
        limit: int | Omit = omit,
        order: Literal["asc", "desc"] | Omit = omit,
        page: str | Omit = omit,
        types: List[BetaManagedAgentsBedrockSessionEventType] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaManagedAgentsBedrockSessionEvent, AsyncPageCursor[BetaManagedAgentsBedrockSessionEvent]]:
        """Lists the session's events.

        The result of a built-in tool call can be a
        `user.tool_result` event or an `agent.tool_result` event, so handle both.

        Args:
          session_id: Session ID to list events for.

          created_at_gt: Return events created after this time (exclusive). Compared against the event's
              `processed_at` value.

          created_at_gte: Return events created at or after this time (inclusive). Compared against the
              event's `processed_at` value.

          created_at_lt: Return events created before this time (exclusive). Compared against the event's
              `processed_at` value.

          created_at_lte: Return events created at or before this time (inclusive). Compared against the
              event's `processed_at` value.

          limit: Maximum results per page. Default 1000, maximum 1000.

          order: Sort direction for results, ordered by the event's `processed_at`. Defaults to
              `asc` (chronological).

          page: Opaque pagination cursor from a previous response's `next_page`.

          types: Filter by event type. Values match the `type` field on returned events (for
              example, `user.message` or `agent.tool_use`). Omit to return all event types. If
              the service does not support MCP elicitation, a request that names
              `agent.mcp_elicitation` or `user.mcp_elicitation_response` fails with a 400
              error. Send the request again without those types.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not session_id:
            raise ValueError(f"Expected a non-empty value for `session_id` but received {session_id!r}")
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
            path_template("/v1/sessions/{session_id}/events", session_id=session_id),
            page=AsyncPageCursor[BetaManagedAgentsBedrockSessionEvent],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "created_at[gt]": created_at_gt,
                    "created_at[gte]": created_at_gte,
                    "created_at[lt]": created_at_lt,
                    "created_at[lte]": created_at_lte,
                    "limit": limit,
                    "order": order,
                    "page": page,
                    "types": types,
                },
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.events.list",
                span_route="/v1/sessions/{session_id}/events",
                span_attributes={"anthropic.session.id": session_id},
            ),
            model=cast(
                Any, BetaManagedAgentsBedrockSessionEvent
            ),  # Union types cannot be passed in as arguments in the type system
        )

    async def send(
        self,
        session_id: str,
        *,
        events: Iterable[BetaManagedAgentsBedrockEventParams],
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsSendBedrockSessionEvents:
        """Sends events to the session.

        Unless it holds only `user.interrupt` events, the
        request tries to start the session's sandbox if none is running. In a session
        that has an `s3_mount` or `s3_object` resource, the request does not wait for
        the sandbox: if the sandbox does not start, the request still succeeds. In such
        a session, `session.error` events report a failed mount or copy, or a
        `working_directory` that cannot be created, and can report other causes.
        Messages the session accepted are kept if the sandbox does not start, so do not
        send them again. In a session with no S3 resource and no S3 skills folder, the
        request can wait for the sandbox and fail if it does not start.

        Args:
          session_id: Session ID to send events to.

          events: Events to send to the `session`, applied in order. Maximum 1000 events.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if not session_id:
            raise ValueError(f"Expected a non-empty value for `session_id` but received {session_id!r}")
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
        return await self._post(
            path_template("/v1/sessions/{session_id}/events", session_id=session_id),
            body={"events": events},
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.events.send",
                span_route="/v1/sessions/{session_id}/events",
                span_attributes={"anthropic.session.id": session_id},
            ),
            cast_to=BetaManagedAgentsSendBedrockSessionEvents,
        )

    async def stream(
        self,
        session_id: str,
        *,
        event_deltas: List[BetaManagedAgentsBedrockDeltaType] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncStream[BetaManagedAgentsStreamBedrockSessionEvents]:
        """Streams the session's events.

        The result of a built-in tool call can be a
        `user.tool_result` event or an `agent.tool_result` event, so handle both.

        Args:
          session_id: Session ID to stream events from.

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
            path_template("/v1/sessions/{session_id}/events/stream", session_id=session_id),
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
                span_name="anthropic.sessions.events.stream",
                span_route="/v1/sessions/{session_id}/events/stream",
                span_attributes={"anthropic.session.id": session_id},
            ),
            cast_to=cast(
                Any, BetaManagedAgentsStreamBedrockSessionEvents
            ),  # Union types cannot be passed in as arguments in the type system
            stream=True,
            stream_cls=AsyncStream[BetaManagedAgentsStreamBedrockSessionEvents],
        )


class BedrockEventsWithRawResponse:
    def __init__(self, events: BedrockEvents) -> None:
        self._events = events

        self.list = to_raw_response_wrapper(
            events.list,
        )
        self.send = to_raw_response_wrapper(
            events.send,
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
        self.send = async_to_raw_response_wrapper(
            events.send,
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
        self.send = to_streamed_response_wrapper(
            events.send,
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
        self.send = async_to_streamed_response_wrapper(
            events.send,
        )
        self.stream = async_to_streamed_response_wrapper(
            events.stream,
        )
