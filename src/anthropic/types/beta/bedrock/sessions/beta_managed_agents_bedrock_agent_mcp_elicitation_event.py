from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ....._models import BaseModel
from .beta_managed_agents_bedrock_mcp_elicitation_url_request import BetaManagedAgentsBedrockMCPElicitationURLRequest

__all__ = ["BetaManagedAgentsBedrockAgentMCPElicitationEvent"]


class BetaManagedAgentsBedrockAgentMCPElicitationEvent(BaseModel):
    """
    An MCP server needs a person to act before it can finish a tool call, for example to sign in or give consent at a link. MCP calls this an elicitation. The person is the one who signed in through an identity provider and created the session: the `person_actor` in the session's `created_by`. The service sends this event only on a session that a person created and whose agent names a gateway that takes the person's token. On any other session, for example one whose `created_by` is a `role_actor`, a tool call whose MCP server asks ends with an error result.

    Show the request to the person, then send a `user.mcp_elicitation_response` event. Until then, or until a `user.interrupt` reaches the thread, the call waits. Such an interrupt ends the tool call with an error result, and the service applies no answer after it. The wait has no default answer and no time limit, but you can answer only while the session accepts events: a terminated or archived session accepts none. If the person needs a new link, send `accept`. A new link comes only if the MCP server asks again.

    Act on this event when it arrives. Do not wait for `session.status_idle`, which comes only when every thread is idle. The `session.thread_status_idle` event of the waiting thread has `stop_reason.type` `requires_action`, and its `stop_reason.event_ids` holds this event's id.
    """

    id: str
    """Identifier for this event.

    A child thread's event has two copies, one in each stream, with the same id. A
    `user.mcp_elicitation_response` names it in `mcp_elicitation_id`.
    """

    mcp_server_name: str
    """Name of the MCP server that asks.

    It is the same name as on the `agent.mcp_tool_use` event of the waiting call,
    and it names an entry of `mcp_servers` on the agent whose thread made the call.
    """

    mcp_tool_use_id: str
    """The id of the `agent.mcp_tool_use` event of the waiting call.

    That event has the tool's name. If a child thread made the call, that event may
    be in the child thread's stream and not in the primary thread's stream. On the
    primary thread's copy of this event, `session_thread_id` names that thread.
    """

    processed_at: datetime
    """Timestamp when this event was processed."""

    request: BetaManagedAgentsBedrockMCPElicitationURLRequest
    """What the MCP server asks the person to do."""

    session_thread_id: Optional[str] = None
    """The id of the child thread that made the call.

    It has a value only on the copy of this event in the primary thread's stream.
    Null on the child thread's own stream, and when the primary thread made the
    call. Both copies have the same `id`, so answer once.
    """

    type: Literal["agent.mcp_elicitation"]
