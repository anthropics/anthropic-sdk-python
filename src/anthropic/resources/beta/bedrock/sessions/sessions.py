from __future__ import annotations

from typing import Dict, List, Union, Iterable, Optional
from datetime import datetime
from itertools import chain
from typing_extensions import Literal

import httpx2

from .events import (
    BedrockEvents,
    AsyncBedrockEvents,
    BedrockEventsWithRawResponse,
    AsyncBedrockEventsWithRawResponse,
    BedrockEventsWithStreamingResponse,
    AsyncBedrockEventsWithStreamingResponse,
)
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
from .....pagination import SyncBidirectionalPageCursor, AsyncBidirectionalPageCursor
from .....types.beta import BetaManagedAgentsAWSRoleExecutionIdentityParams
from .threads.threads import (
    BedrockThreads,
    AsyncBedrockThreads,
    BedrockThreadsWithRawResponse,
    AsyncBedrockThreadsWithRawResponse,
    BedrockThreadsWithStreamingResponse,
    AsyncBedrockThreadsWithStreamingResponse,
)
from ....._base_client import AsyncPaginator, make_request_options
from .....types.beta.bedrock import (
    bedrock_session_create_params,
)
from .....types.anthropic_beta_param import AnthropicBetaParam
from .....types.beta.beta_managed_agents_deleted_session import BetaManagedAgentsDeletedSession
from .....types.beta.beta_managed_agents_budget_limit_param import BetaManagedAgentsBudgetLimitParam
from .....types.beta.bedrock.beta_managed_agents_bedrock_session import BetaManagedAgentsBedrockSession
from .....types.beta.bedrock.beta_managed_agents_bedrock_session_list_item import (
    BetaManagedAgentsBedrockSessionListItem,
)
from .....types.beta.beta_managed_agents_aws_role_execution_identity_params import (
    BetaManagedAgentsAWSRoleExecutionIdentityParams,
)
from .....types.beta.bedrock.beta_managed_agents_bedrock_session_resource_params import (
    BetaManagedAgentsBedrockSessionResourceParams,
)
from .....types.beta.bedrock.beta_managed_agents_bedrock_session_agent_update_param import (
    BetaManagedAgentsBedrockSessionAgentUpdateParam,
)
from .....types.beta.bedrock.sessions.beta_managed_agents_bedrock_user_message_event_params import (
    BetaManagedAgentsBedrockUserMessageEventParams,
)

__all__ = ["BedrockSessions", "AsyncBedrockSessions"]


class BedrockSessions(SyncAPIResource):
    @cached_property
    def events(self) -> BedrockEvents:
        return BedrockEvents(self._client)

    @cached_property
    def threads(self) -> BedrockThreads:
        return BedrockThreads(self._client)

    @cached_property
    def with_raw_response(self) -> BedrockSessionsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BedrockSessionsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> BedrockSessionsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return BedrockSessionsWithStreamingResponse(self)

    def create(
        self,
        *,
        agent: bedrock_session_create_params.Agent,
        environment_id: str,
        budget: BetaManagedAgentsBudgetLimitParam | Omit = omit,
        execution_identity: BetaManagedAgentsAWSRoleExecutionIdentityParams | Omit = omit,
        initial_events: Optional[Iterable[BetaManagedAgentsBedrockUserMessageEventParams]] | Omit = omit,
        metadata: Dict[str, str] | Omit = omit,
        resources: Optional[Iterable[BetaManagedAgentsBedrockSessionResourceParams]] | Omit = omit,
        role_arn: str | Omit = omit,
        title: Optional[str] | Omit = omit,
        working_directory: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockSession:
        """Creates a session.

        In a session that has an `s3_mount` or `s3_object` resource,
        `initial_events` start the sandbox, and the request does not wait for it: if the
        sandbox does not start, the session is still created. In such a session,
        `session.error` events report a failed mount or copy, or a `working_directory`
        that cannot be created, and can report other causes. Messages the session
        accepted in `initial_events` are kept if the sandbox does not start, so do not
        send them again. In a session with no S3 resource and no S3 skills folder, a
        request with `initial_events` can wait for the sandbox and fail if it does not
        start.

        Args:
          agent: Agent identifier. Accepts the `agent` ID string, which pins the latest version
              for the session, or an `agent` object with both id and version specified.

          environment_id: ARN of the sandbox where the session's built-in tools run. Up to 2048 printable
              ASCII characters, with no space and no `#`.

          budget: Enforced spend ceiling for the session. Omit to create an uncapped session.
              Every model the session can run (the agent's model and the model of each agent
              in its `multiagent` roster) must have a list price, or the request fails with a
              400 error. If the service does not support this field, the request fails with a
              400 error that says `budget` is an unknown field, and the session is not
              created. A retry does not help. A session created without this field has no
              spend ceiling, so send the request again without it only if you accept that.

          execution_identity:
              The IAM role that the session runs as, in your account, as an object:
              `{"type": "aws_role", "role_arn": "<role ARN>"}`. It is not the execution role
              of the sandbox that `environment_id` names. `role_arn` is the older name for
              this field. New code uses this field. A request with both fails with a 400
              error. If the agent has a list of allowed roles, which no response shows, the
              role must be in that list, also when the session takes the agent's role, or the
              request fails with a 400 error. If that happens, use a new agent, which has no
              list.

              If you sign in as an IAM role, name the role here. If you leave out this field
              and `role_arn`, Amazon Bedrock can add a role, the session can take the agent's
              `execution_identity`, or the request can fail with a 400 error. To be sure of
              the role, name it.

              If you signed in through an identity provider (`person_actor`), you cannot name
              a role: a request that holds this field or `role_arn` fails. Amazon Bedrock can
              also refuse every agent operation, such as create agent and list agents. Leave
              out this field and `role_arn`, and send in `agent` only the ID of an agent that
              has an `execution_identity`. Only a caller that signs in as an IAM role can
              create that agent and give you its ID. The session runs as the agent's role. A
              create-session request on an agent with no role fails with a 400 error.

          initial_events: Initial events to send to the `session` at creation, processed in order.
              Supports only `user.message` events. Maximum 50 events. Null is treated as
              absent.

          metadata: Arbitrary key-value metadata attached to the session. Maximum 16 pairs, keys up
              to 64 chars, values up to 512 chars.

          resources: Resources for the session's sandbox. Maximum 8 `memory_store` entries, and 20 of
              the other types together. Null is treated as absent.

          role_arn: IAM role the session runs as, in your account. Up to 2048 characters. This is
              the older name for `execution_identity`, and every rule in that field's text
              applies to it. A request with both fields fails with a 400 error. An empty
              string does not leave this field out: the request fails with a 400 error.

          title: Human-readable session title.

          working_directory: Absolute path in the sandbox where the session's built-in tools start. Up to
              1024 printable ASCII characters, with no ".." segment. Defaults to
              `/mnt/workspace`, which null and an empty string also select.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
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
            "/v1/sessions",
            body={
                "agent": agent,
                "environment_id": environment_id,
                "budget": budget,
                "execution_identity": execution_identity,
                "initial_events": initial_events,
                "metadata": metadata,
                "resources": resources,
                "role_arn": role_arn,
                "title": title,
                "working_directory": working_directory,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.create",
                span_route="/v1/sessions",
                span_created_id="anthropic.session.id",
            ),
            cast_to=BetaManagedAgentsBedrockSession,
        )

    def retrieve(
        self,
        session_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockSession:
        """
        Get Session

        Args:
          session_id: Unique identifier of the session to retrieve.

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
            path_template("/v1/sessions/{session_id}", session_id=session_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.retrieve",
                span_route="/v1/sessions/{session_id}",
                span_attributes={"anthropic.session.id": session_id},
            ),
            cast_to=BetaManagedAgentsBedrockSession,
        )

    def update(
        self,
        session_id: str,
        *,
        agent: Optional[BetaManagedAgentsBedrockSessionAgentUpdateParam] | Omit = omit,
        budget: Optional[BetaManagedAgentsBudgetLimitParam] | Omit = omit,
        metadata: Optional[Dict[str, Optional[str]]] | Omit = omit,
        title: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockSession:
        """
        Update Session

        Args:
          session_id: Unique identifier of the session to update.

          agent: Agent configuration update. Only `tools` and `mcp_servers` are updatable
              mid-session. The session must not be running. Null is treated as absent.

          budget: Enforced spend ceiling for the session. Set an object to replace the budget of a
              session that was created with one, or `null` to remove it; omit this field to
              keep the budget. A budget cannot be added to a session created without one, and
              a removed budget cannot be re-added. You can change the budget until the session
              is terminated. An object fails with a 400 error if its `max_list_cost` is at or
              below the session's consumed list cost, or if the session has used a model that
              has no list price. `null` skips those two checks, and changes nothing on a
              session that has no budget. A change restarts the work that the budget stopped,
              with no new event from the client. In a session that has an `s3_mount` or
              `s3_object` resource, restarting the work also starts the sandbox if none is
              running. If the sandbox does not start, the update still succeeds. In such a
              session, `session.error` events report a failed mount or copy, or a
              `working_directory` that cannot be created, and can report other causes. If the
              service does not support this field, the request fails, even with `null`, with a
              400 error that says `budget` is an unknown field, and nothing is saved. A retry
              does not help. To make the other changes, send the request again without this
              field. The session's budget then stays as it was.

          metadata: Changes to the metadata. Set a key to a string to add or replace it, or to null
              to delete it. Omit this field to keep the metadata as it is. Do not set the
              whole field to null. It does not clear the metadata: the service either ignores
              the null or fails the request with a 400 error and saves nothing. To clear the
              metadata, set each key to null.

          title: Human-readable session title.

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
            path_template("/v1/sessions/{session_id}", session_id=session_id),
            body={
                "agent": agent,
                "budget": budget,
                "metadata": metadata,
                "title": title,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.update",
                span_route="/v1/sessions/{session_id}",
                span_attributes={"anthropic.session.id": session_id},
            ),
            cast_to=BetaManagedAgentsBedrockSession,
        )

    def list(
        self,
        *,
        agent_id: str | Omit = omit,
        agent_version: int | Omit = omit,
        created_at_gt: Union[str, datetime] | Omit = omit,
        created_at_gte: Union[str, datetime] | Omit = omit,
        created_at_lt: Union[str, datetime] | Omit = omit,
        created_at_lte: Union[str, datetime] | Omit = omit,
        created_by_me: bool | Omit = omit,
        include_archived: bool | Omit = omit,
        limit: int | Omit = omit,
        memory_store_id: str | Omit = omit,
        order: Literal["asc", "desc"] | Omit = omit,
        page: str | Omit = omit,
        statuses: List[Literal["rescheduling", "running", "idle", "terminated"]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> SyncBidirectionalPageCursor[BetaManagedAgentsBedrockSessionListItem]:
        """
        List Sessions

        Args:
          agent_id: Filter sessions created with this agent ID.

          agent_version: Filter by agent version. Only applies when `agent_id` is also set.

          created_at_gt: Return sessions created after this time (exclusive).

          created_at_gte: Return sessions created at or after this time (inclusive).

          created_at_lt: Return sessions created before this time (exclusive).

          created_at_lte: Return sessions created at or before this time (inclusive).

          created_by_me: When true, returns only sessions that the caller created. Default: false.

          include_archived: When true, includes archived sessions. Default: false (exclude archived).

          limit: Maximum results per page. Default 100, maximum 100.

          memory_store_id: Filter sessions whose resources contain a `memory_store` with this memory store
              ID.

          order: Sort direction for results, ordered by `created_at`. Defaults to `desc` (newest
              first).

          page: Opaque pagination cursor from a previous response.

          statuses: Filter by session status. Repeat the parameter to match any of multiple
              statuses.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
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
            "/v1/sessions",
            page=SyncBidirectionalPageCursor[BetaManagedAgentsBedrockSessionListItem],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "agent_id": agent_id,
                    "agent_version": agent_version,
                    "created_at[gt]": created_at_gt,
                    "created_at[gte]": created_at_gte,
                    "created_at[lt]": created_at_lt,
                    "created_at[lte]": created_at_lte,
                    "created_by_me": created_by_me,
                    "include_archived": include_archived,
                    "limit": limit,
                    "memory_store_id": memory_store_id,
                    "order": order,
                    "page": page,
                    "statuses": statuses,
                },
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.list",
                span_route="/v1/sessions",
            ),
            model=BetaManagedAgentsBedrockSessionListItem,
        )

    def delete(
        self,
        session_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsDeletedSession:
        """
        Delete Session

        Args:
          session_id: Unique identifier of the session to delete.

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
        return self._delete(
            path_template("/v1/sessions/{session_id}", session_id=session_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.delete",
                span_route="/v1/sessions/{session_id}",
                span_attributes={"anthropic.session.id": session_id},
            ),
            cast_to=BetaManagedAgentsDeletedSession,
        )

    def archive(
        self,
        session_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockSession:
        """
        Archive Session

        Args:
          session_id: Unique identifier of the session to archive.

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
            path_template("/v1/sessions/{session_id}/archive", session_id=session_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.archive",
                span_route="/v1/sessions/{session_id}/archive",
                span_attributes={"anthropic.session.id": session_id},
            ),
            cast_to=BetaManagedAgentsBedrockSession,
        )


class AsyncBedrockSessions(AsyncAPIResource):
    @cached_property
    def events(self) -> AsyncBedrockEvents:
        return AsyncBedrockEvents(self._client)

    @cached_property
    def threads(self) -> AsyncBedrockThreads:
        return AsyncBedrockThreads(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncBedrockSessionsWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBedrockSessionsWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncBedrockSessionsWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://platform.claude.com/docs/en/api/sdks/python
        """
        return AsyncBedrockSessionsWithStreamingResponse(self)

    async def create(
        self,
        *,
        agent: bedrock_session_create_params.Agent,
        environment_id: str,
        budget: BetaManagedAgentsBudgetLimitParam | Omit = omit,
        execution_identity: BetaManagedAgentsAWSRoleExecutionIdentityParams | Omit = omit,
        initial_events: Optional[Iterable[BetaManagedAgentsBedrockUserMessageEventParams]] | Omit = omit,
        metadata: Dict[str, str] | Omit = omit,
        resources: Optional[Iterable[BetaManagedAgentsBedrockSessionResourceParams]] | Omit = omit,
        role_arn: str | Omit = omit,
        title: Optional[str] | Omit = omit,
        working_directory: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockSession:
        """Creates a session.

        In a session that has an `s3_mount` or `s3_object` resource,
        `initial_events` start the sandbox, and the request does not wait for it: if the
        sandbox does not start, the session is still created. In such a session,
        `session.error` events report a failed mount or copy, or a `working_directory`
        that cannot be created, and can report other causes. Messages the session
        accepted in `initial_events` are kept if the sandbox does not start, so do not
        send them again. In a session with no S3 resource and no S3 skills folder, a
        request with `initial_events` can wait for the sandbox and fail if it does not
        start.

        Args:
          agent: Agent identifier. Accepts the `agent` ID string, which pins the latest version
              for the session, or an `agent` object with both id and version specified.

          environment_id: ARN of the sandbox where the session's built-in tools run. Up to 2048 printable
              ASCII characters, with no space and no `#`.

          budget: Enforced spend ceiling for the session. Omit to create an uncapped session.
              Every model the session can run (the agent's model and the model of each agent
              in its `multiagent` roster) must have a list price, or the request fails with a
              400 error. If the service does not support this field, the request fails with a
              400 error that says `budget` is an unknown field, and the session is not
              created. A retry does not help. A session created without this field has no
              spend ceiling, so send the request again without it only if you accept that.

          execution_identity:
              The IAM role that the session runs as, in your account, as an object:
              `{"type": "aws_role", "role_arn": "<role ARN>"}`. It is not the execution role
              of the sandbox that `environment_id` names. `role_arn` is the older name for
              this field. New code uses this field. A request with both fails with a 400
              error. If the agent has a list of allowed roles, which no response shows, the
              role must be in that list, also when the session takes the agent's role, or the
              request fails with a 400 error. If that happens, use a new agent, which has no
              list.

              If you sign in as an IAM role, name the role here. If you leave out this field
              and `role_arn`, Amazon Bedrock can add a role, the session can take the agent's
              `execution_identity`, or the request can fail with a 400 error. To be sure of
              the role, name it.

              If you signed in through an identity provider (`person_actor`), you cannot name
              a role: a request that holds this field or `role_arn` fails. Amazon Bedrock can
              also refuse every agent operation, such as create agent and list agents. Leave
              out this field and `role_arn`, and send in `agent` only the ID of an agent that
              has an `execution_identity`. Only a caller that signs in as an IAM role can
              create that agent and give you its ID. The session runs as the agent's role. A
              create-session request on an agent with no role fails with a 400 error.

          initial_events: Initial events to send to the `session` at creation, processed in order.
              Supports only `user.message` events. Maximum 50 events. Null is treated as
              absent.

          metadata: Arbitrary key-value metadata attached to the session. Maximum 16 pairs, keys up
              to 64 chars, values up to 512 chars.

          resources: Resources for the session's sandbox. Maximum 8 `memory_store` entries, and 20 of
              the other types together. Null is treated as absent.

          role_arn: IAM role the session runs as, in your account. Up to 2048 characters. This is
              the older name for `execution_identity`, and every rule in that field's text
              applies to it. A request with both fields fails with a 400 error. An empty
              string does not leave this field out: the request fails with a 400 error.

          title: Human-readable session title.

          working_directory: Absolute path in the sandbox where the session's built-in tools start. Up to
              1024 printable ASCII characters, with no ".." segment. Defaults to
              `/mnt/workspace`, which null and an empty string also select.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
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
            "/v1/sessions",
            body={
                "agent": agent,
                "environment_id": environment_id,
                "budget": budget,
                "execution_identity": execution_identity,
                "initial_events": initial_events,
                "metadata": metadata,
                "resources": resources,
                "role_arn": role_arn,
                "title": title,
                "working_directory": working_directory,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.create",
                span_route="/v1/sessions",
                span_created_id="anthropic.session.id",
            ),
            cast_to=BetaManagedAgentsBedrockSession,
        )

    async def retrieve(
        self,
        session_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockSession:
        """
        Get Session

        Args:
          session_id: Unique identifier of the session to retrieve.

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
            path_template("/v1/sessions/{session_id}", session_id=session_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.retrieve",
                span_route="/v1/sessions/{session_id}",
                span_attributes={"anthropic.session.id": session_id},
            ),
            cast_to=BetaManagedAgentsBedrockSession,
        )

    async def update(
        self,
        session_id: str,
        *,
        agent: Optional[BetaManagedAgentsBedrockSessionAgentUpdateParam] | Omit = omit,
        budget: Optional[BetaManagedAgentsBudgetLimitParam] | Omit = omit,
        metadata: Optional[Dict[str, Optional[str]]] | Omit = omit,
        title: Optional[str] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockSession:
        """
        Update Session

        Args:
          session_id: Unique identifier of the session to update.

          agent: Agent configuration update. Only `tools` and `mcp_servers` are updatable
              mid-session. The session must not be running. Null is treated as absent.

          budget: Enforced spend ceiling for the session. Set an object to replace the budget of a
              session that was created with one, or `null` to remove it; omit this field to
              keep the budget. A budget cannot be added to a session created without one, and
              a removed budget cannot be re-added. You can change the budget until the session
              is terminated. An object fails with a 400 error if its `max_list_cost` is at or
              below the session's consumed list cost, or if the session has used a model that
              has no list price. `null` skips those two checks, and changes nothing on a
              session that has no budget. A change restarts the work that the budget stopped,
              with no new event from the client. In a session that has an `s3_mount` or
              `s3_object` resource, restarting the work also starts the sandbox if none is
              running. If the sandbox does not start, the update still succeeds. In such a
              session, `session.error` events report a failed mount or copy, or a
              `working_directory` that cannot be created, and can report other causes. If the
              service does not support this field, the request fails, even with `null`, with a
              400 error that says `budget` is an unknown field, and nothing is saved. A retry
              does not help. To make the other changes, send the request again without this
              field. The session's budget then stays as it was.

          metadata: Changes to the metadata. Set a key to a string to add or replace it, or to null
              to delete it. Omit this field to keep the metadata as it is. Do not set the
              whole field to null. It does not clear the metadata: the service either ignores
              the null or fails the request with a 400 error and saves nothing. To clear the
              metadata, set each key to null.

          title: Human-readable session title.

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
            path_template("/v1/sessions/{session_id}", session_id=session_id),
            body={
                "agent": agent,
                "budget": budget,
                "metadata": metadata,
                "title": title,
            },
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.update",
                span_route="/v1/sessions/{session_id}",
                span_attributes={"anthropic.session.id": session_id},
            ),
            cast_to=BetaManagedAgentsBedrockSession,
        )

    def list(
        self,
        *,
        agent_id: str | Omit = omit,
        agent_version: int | Omit = omit,
        created_at_gt: Union[str, datetime] | Omit = omit,
        created_at_gte: Union[str, datetime] | Omit = omit,
        created_at_lt: Union[str, datetime] | Omit = omit,
        created_at_lte: Union[str, datetime] | Omit = omit,
        created_by_me: bool | Omit = omit,
        include_archived: bool | Omit = omit,
        limit: int | Omit = omit,
        memory_store_id: str | Omit = omit,
        order: Literal["asc", "desc"] | Omit = omit,
        page: str | Omit = omit,
        statuses: List[Literal["rescheduling", "running", "idle", "terminated"]] | Omit = omit,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> AsyncPaginator[
        BetaManagedAgentsBedrockSessionListItem, AsyncBidirectionalPageCursor[BetaManagedAgentsBedrockSessionListItem]
    ]:
        """
        List Sessions

        Args:
          agent_id: Filter sessions created with this agent ID.

          agent_version: Filter by agent version. Only applies when `agent_id` is also set.

          created_at_gt: Return sessions created after this time (exclusive).

          created_at_gte: Return sessions created at or after this time (inclusive).

          created_at_lt: Return sessions created before this time (exclusive).

          created_at_lte: Return sessions created at or before this time (inclusive).

          created_by_me: When true, returns only sessions that the caller created. Default: false.

          include_archived: When true, includes archived sessions. Default: false (exclude archived).

          limit: Maximum results per page. Default 100, maximum 100.

          memory_store_id: Filter sessions whose resources contain a `memory_store` with this memory store
              ID.

          order: Sort direction for results, ordered by `created_at`. Defaults to `desc` (newest
              first).

          page: Opaque pagination cursor from a previous response.

          statuses: Filter by session status. Repeat the parameter to match any of multiple
              statuses.

          betas: This endpoint is in beta: requests must send `managed-agents-2026-04-01` in this
              header.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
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
            "/v1/sessions",
            page=AsyncBidirectionalPageCursor[BetaManagedAgentsBedrockSessionListItem],
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query={
                    "agent_id": agent_id,
                    "agent_version": agent_version,
                    "created_at[gt]": created_at_gt,
                    "created_at[gte]": created_at_gte,
                    "created_at[lt]": created_at_lt,
                    "created_at[lte]": created_at_lte,
                    "created_by_me": created_by_me,
                    "include_archived": include_archived,
                    "limit": limit,
                    "memory_store_id": memory_store_id,
                    "order": order,
                    "page": page,
                    "statuses": statuses,
                },
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.list",
                span_route="/v1/sessions",
            ),
            model=BetaManagedAgentsBedrockSessionListItem,
        )

    async def delete(
        self,
        session_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsDeletedSession:
        """
        Delete Session

        Args:
          session_id: Unique identifier of the session to delete.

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
        return await self._delete(
            path_template("/v1/sessions/{session_id}", session_id=session_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.delete",
                span_route="/v1/sessions/{session_id}",
                span_attributes={"anthropic.session.id": session_id},
            ),
            cast_to=BetaManagedAgentsDeletedSession,
        )

    async def archive(
        self,
        session_id: str,
        *,
        betas: List[AnthropicBetaParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx2.Timeout | None | NotGiven = not_given,
    ) -> BetaManagedAgentsBedrockSession:
        """
        Archive Session

        Args:
          session_id: Unique identifier of the session to archive.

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
            path_template("/v1/sessions/{session_id}/archive", session_id=session_id),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                qualifiers={
                    "beta": "true",
                    "bedrock": "true",
                },
                span_name="anthropic.sessions.archive",
                span_route="/v1/sessions/{session_id}/archive",
                span_attributes={"anthropic.session.id": session_id},
            ),
            cast_to=BetaManagedAgentsBedrockSession,
        )


class BedrockSessionsWithRawResponse:
    def __init__(self, sessions: BedrockSessions) -> None:
        self._sessions = sessions

        self.create = to_raw_response_wrapper(
            sessions.create,
        )
        self.retrieve = to_raw_response_wrapper(
            sessions.retrieve,
        )
        self.update = to_raw_response_wrapper(
            sessions.update,
        )
        self.list = to_raw_response_wrapper(
            sessions.list,
        )
        self.delete = to_raw_response_wrapper(
            sessions.delete,
        )
        self.archive = to_raw_response_wrapper(
            sessions.archive,
        )

    @cached_property
    def events(self) -> BedrockEventsWithRawResponse:
        return BedrockEventsWithRawResponse(self._sessions.events)

    @cached_property
    def threads(self) -> BedrockThreadsWithRawResponse:
        return BedrockThreadsWithRawResponse(self._sessions.threads)


class AsyncBedrockSessionsWithRawResponse:
    def __init__(self, sessions: AsyncBedrockSessions) -> None:
        self._sessions = sessions

        self.create = async_to_raw_response_wrapper(
            sessions.create,
        )
        self.retrieve = async_to_raw_response_wrapper(
            sessions.retrieve,
        )
        self.update = async_to_raw_response_wrapper(
            sessions.update,
        )
        self.list = async_to_raw_response_wrapper(
            sessions.list,
        )
        self.delete = async_to_raw_response_wrapper(
            sessions.delete,
        )
        self.archive = async_to_raw_response_wrapper(
            sessions.archive,
        )

    @cached_property
    def events(self) -> AsyncBedrockEventsWithRawResponse:
        return AsyncBedrockEventsWithRawResponse(self._sessions.events)

    @cached_property
    def threads(self) -> AsyncBedrockThreadsWithRawResponse:
        return AsyncBedrockThreadsWithRawResponse(self._sessions.threads)


class BedrockSessionsWithStreamingResponse:
    def __init__(self, sessions: BedrockSessions) -> None:
        self._sessions = sessions

        self.create = to_streamed_response_wrapper(
            sessions.create,
        )
        self.retrieve = to_streamed_response_wrapper(
            sessions.retrieve,
        )
        self.update = to_streamed_response_wrapper(
            sessions.update,
        )
        self.list = to_streamed_response_wrapper(
            sessions.list,
        )
        self.delete = to_streamed_response_wrapper(
            sessions.delete,
        )
        self.archive = to_streamed_response_wrapper(
            sessions.archive,
        )

    @cached_property
    def events(self) -> BedrockEventsWithStreamingResponse:
        return BedrockEventsWithStreamingResponse(self._sessions.events)

    @cached_property
    def threads(self) -> BedrockThreadsWithStreamingResponse:
        return BedrockThreadsWithStreamingResponse(self._sessions.threads)


class AsyncBedrockSessionsWithStreamingResponse:
    def __init__(self, sessions: AsyncBedrockSessions) -> None:
        self._sessions = sessions

        self.create = async_to_streamed_response_wrapper(
            sessions.create,
        )
        self.retrieve = async_to_streamed_response_wrapper(
            sessions.retrieve,
        )
        self.update = async_to_streamed_response_wrapper(
            sessions.update,
        )
        self.list = async_to_streamed_response_wrapper(
            sessions.list,
        )
        self.delete = async_to_streamed_response_wrapper(
            sessions.delete,
        )
        self.archive = async_to_streamed_response_wrapper(
            sessions.archive,
        )

    @cached_property
    def events(self) -> AsyncBedrockEventsWithStreamingResponse:
        return AsyncBedrockEventsWithStreamingResponse(self._sessions.events)

    @cached_property
    def threads(self) -> AsyncBedrockThreadsWithStreamingResponse:
        return AsyncBedrockThreadsWithStreamingResponse(self._sessions.threads)
