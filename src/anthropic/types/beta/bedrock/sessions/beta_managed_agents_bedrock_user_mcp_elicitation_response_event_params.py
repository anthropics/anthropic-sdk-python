from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

from .beta_managed_agents_bedrock_mcp_elicitation_response_param import (
    BetaManagedAgentsBedrockMCPElicitationResponseParam,
)

__all__ = ["BetaManagedAgentsBedrockUserMCPElicitationResponseEventParams"]


class BetaManagedAgentsBedrockUserMCPElicitationResponseEventParams(TypedDict, total=False):
    """Parameters for answering an `agent.mcp_elicitation` event.

    Your application must send it while signed in as the person who created the session. Signing in at the link does not complete a consent: after it, the browser returns to your application, and your application reports that return on a route that AWS defines, with the credentials of whoever is signed in to your application in that browser.

    Send `accept` after that step, or in the other cases that `accept` lists. Amazon Bedrock can also send `accept` after that step, as the person. A second answer has no effect, so your application can always send its own. Send `decline` if the person says no, and `cancel` if the person leaves without choosing. An answer, an interrupt, an archive or a delete does not disable the link or take back a consent.

    The service applies only the first answer. A 200 response does not show that the service applied your answer. On a session that accepts events, a repeated answer gets a 200 response, and so does an answer after the call has ended. To find the applied answer, look in the session's event list, not a child thread's, for an event with this `mcp_elicitation_id`. If there is none, the elicitation still waits only if its id is in `stop_reason.event_ids` of the latest status event of a thread that is not `terminated`.

    A send-events request that holds this event can also hold other `user.mcp_elicitation_response` events and `user.interrupt` events, and fails with a 400 error if it holds any other type. Events apply in the order sent, so an `accept` followed by a `user.interrupt` that reaches the thread makes no tool call. If the service does not support MCP elicitation, a request that holds this event fails with a 400 error.
    """

    mcp_elicitation_id: Required[str]
    """The id of the `agent.mcp_elicitation` event to answer.

    1-128 characters, starting with `sevt_`. An id that matches no such event in the
    session fails with a 400 error. When the error has details,
    `error.details.error_code` is `mcp_elicitation_not_found`.
    """

    response: Required[BetaManagedAgentsBedrockMCPElicitationResponseParam]
    """
    The answer, as an object with `type` set to `accept`, `decline` or `cancel`, for
    example `{"type": "accept"}`.
    """

    type: Required[Literal["user.mcp_elicitation_response"]]
