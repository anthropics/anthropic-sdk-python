from __future__ import annotations

from typing import List
from itertools import chain

import httpx2

from .events import (
    BedrockEvents,
    AsyncBedrockEvents,
    BedrockEventsWithRawResponse,
    AsyncBedrockEventsWithRawResponse,
    BedrockEventsWithStreamingResponse,
    AsyncBedrockEventsWithStreamingResponse,
)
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
from ......pagination import SyncPageCursor, AsyncPageCursor
from ......_base_client import AsyncPaginator, make_request_options
from ......types.anthropic_beta_param import AnthropicBetaParam
from ......types.beta.bedrock.sessions.beta_managed_agents_bedrock_session_thread import (
    BetaManagedAgentsBedrockSessionThread,
)

__all__ = ["BedrockThreads", "AsyncBedrockThreads"]


class BedrockThreads(SyncAPIResource):
    @cached_property
    def events(self) -> BedrockEvents:
        return BedrockEvents(self._client)

    @cached_property
    def with_raw_response(self) -> BedrockThreadsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BedrockThreadsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> BedrockThreadsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BedrockThreadsWithStreamingResponse(self)

    def retrieve(
        self,
        thread_id: str,
        *,
        session_id: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockSessionThread:
        """
        Get Session Thread

        Args:
          session_id: Unique identifier of the session the thread belongs to.

          thread_id: Unique identifier of the thread to retrieve.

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
            path_template("/v1/sessions/{session_id}/threads/{thread_id}", session_id=session_id, thread_id=thread_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.threads.retrieve",
                span_route="/v1/sessions/{session_id}/threads/{thread_id}",
                span_attributes={"anthropic.session.id": session_id, "anthropic.session.thread.id": thread_id},
            ),
            cast_to=BetaManagedAgentsBedrockSessionThread,
        )

    def list(
        self,
        session_id: str,
        *,
        limit: int | Omit = omit,
        page: str | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncPageCursor[BetaManagedAgentsBedrockSessionThread]:
        """
        List Session Threads

        Args:
          session_id: Session ID to list threads for.

          limit: Maximum results per page, from 1 to 1000. The default is not fixed, so send this
              field if you need a known page size.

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
            path_template("/v1/sessions/{session_id}/threads", session_id=session_id),
            page=SyncPageCursor[BetaManagedAgentsBedrockSessionThread],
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
                span_name="anthropic.sessions.threads.list",
                span_route="/v1/sessions/{session_id}/threads",
                span_attributes={"anthropic.session.id": session_id},
            ),
            model=BetaManagedAgentsBedrockSessionThread,
        )

    def archive(
        self,
        thread_id: str,
        *,
        session_id: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockSessionThread:
        """
        Archive Session Thread

        Args:
          session_id: Unique identifier of the session the thread belongs to.

          thread_id: Unique identifier of the thread to archive.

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
        return self._post(
            path_template(
                "/v1/sessions/{session_id}/threads/{thread_id}/archive", session_id=session_id, thread_id=thread_id
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.threads.archive",
                span_route="/v1/sessions/{session_id}/threads/{thread_id}/archive",
                span_attributes={"anthropic.session.id": session_id, "anthropic.session.thread.id": thread_id},
            ),
            cast_to=BetaManagedAgentsBedrockSessionThread,
        )


class AsyncBedrockThreads(AsyncAPIResource):
    @cached_property
    def events(self) -> AsyncBedrockEvents:
        return AsyncBedrockEvents(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncBedrockThreadsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBedrockThreadsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncBedrockThreadsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBedrockThreadsWithStreamingResponse(self)

    async def retrieve(
        self,
        thread_id: str,
        *,
        session_id: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockSessionThread:
        """
        Get Session Thread

        Args:
          session_id: Unique identifier of the session the thread belongs to.

          thread_id: Unique identifier of the thread to retrieve.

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
            path_template("/v1/sessions/{session_id}/threads/{thread_id}", session_id=session_id, thread_id=thread_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.threads.retrieve",
                span_route="/v1/sessions/{session_id}/threads/{thread_id}",
                span_attributes={"anthropic.session.id": session_id, "anthropic.session.thread.id": thread_id},
            ),
            cast_to=BetaManagedAgentsBedrockSessionThread,
        )

    def list(
        self,
        session_id: str,
        *,
        limit: int | Omit = omit,
        page: str | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[BetaManagedAgentsBedrockSessionThread, AsyncPageCursor[BetaManagedAgentsBedrockSessionThread]]:
        """
        List Session Threads

        Args:
          session_id: Session ID to list threads for.

          limit: Maximum results per page, from 1 to 1000. The default is not fixed, so send this
              field if you need a known page size.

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
            path_template("/v1/sessions/{session_id}/threads", session_id=session_id),
            page=AsyncPageCursor[BetaManagedAgentsBedrockSessionThread],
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
                span_name="anthropic.sessions.threads.list",
                span_route="/v1/sessions/{session_id}/threads",
                span_attributes={"anthropic.session.id": session_id},
            ),
            model=BetaManagedAgentsBedrockSessionThread,
        )

    async def archive(
        self,
        thread_id: str,
        *,
        session_id: str,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockSessionThread:
        """
        Archive Session Thread

        Args:
          session_id: Unique identifier of the session the thread belongs to.

          thread_id: Unique identifier of the thread to archive.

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
        return await self._post(
            path_template(
                "/v1/sessions/{session_id}/threads/{thread_id}/archive", session_id=session_id, thread_id=thread_id
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.threads.archive",
                span_route="/v1/sessions/{session_id}/threads/{thread_id}/archive",
                span_attributes={"anthropic.session.id": session_id, "anthropic.session.thread.id": thread_id},
            ),
            cast_to=BetaManagedAgentsBedrockSessionThread,
        )


class BedrockThreadsWithRawResponse:
    def __init__(self, threads: BedrockThreads) -> None:
        self._threads = threads

        self.retrieve = to_raw_response_wrapper(
            threads.retrieve,
        )
        self.list = to_raw_response_wrapper(
            threads.list,
        )
        self.archive = to_raw_response_wrapper(
            threads.archive,
        )

    @cached_property
    def events(self) -> BedrockEventsWithRawResponse:
        return BedrockEventsWithRawResponse(self._threads.events)


class AsyncBedrockThreadsWithRawResponse:
    def __init__(self, threads: AsyncBedrockThreads) -> None:
        self._threads = threads

        self.retrieve = async_to_raw_response_wrapper(
            threads.retrieve,
        )
        self.list = async_to_raw_response_wrapper(
            threads.list,
        )
        self.archive = async_to_raw_response_wrapper(
            threads.archive,
        )

    @cached_property
    def events(self) -> AsyncBedrockEventsWithRawResponse:
        return AsyncBedrockEventsWithRawResponse(self._threads.events)


class BedrockThreadsWithStreamingResponse:
    def __init__(self, threads: BedrockThreads) -> None:
        self._threads = threads

        self.retrieve = to_streamed_response_wrapper(
            threads.retrieve,
        )
        self.list = to_streamed_response_wrapper(
            threads.list,
        )
        self.archive = to_streamed_response_wrapper(
            threads.archive,
        )

    @cached_property
    def events(self) -> BedrockEventsWithStreamingResponse:
        return BedrockEventsWithStreamingResponse(self._threads.events)


class AsyncBedrockThreadsWithStreamingResponse:
    def __init__(self, threads: AsyncBedrockThreads) -> None:
        self._threads = threads

        self.retrieve = async_to_streamed_response_wrapper(
            threads.retrieve,
        )
        self.list = async_to_streamed_response_wrapper(
            threads.list,
        )
        self.archive = async_to_streamed_response_wrapper(
            threads.archive,
        )

    @cached_property
    def events(self) -> AsyncBedrockEventsWithStreamingResponse:
        return AsyncBedrockEventsWithStreamingResponse(self._threads.events)
