from typing import List, Union, Optional
from datetime import datetime
from typing_extensions import Literal, Annotated, TypeAlias

from ..._models import BaseModel, UnionDiscriminator
from .sessions.beta_managed_agents_text_block import BetaManagedAgentsTextBlock
from .sessions.beta_managed_agents_image_block import BetaManagedAgentsImageBlock
from .sessions.beta_managed_agents_document_block import BetaManagedAgentsDocumentBlock
from .sessions.beta_managed_agents_search_result_block import BetaManagedAgentsSearchResultBlock

__all__ = ["BetaManagedAgentsUserToolResultEvent", "Content"]

Content: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsTextBlock,
        BetaManagedAgentsImageBlock,
        BetaManagedAgentsDocumentBlock,
        BetaManagedAgentsSearchResultBlock,
    ],
    UnionDiscriminator("type"),
]
"""Content block in a tool result.

Can be `text`, `image`, `document`, or `search_result`.
"""


class BetaManagedAgentsUserToolResultEvent(BaseModel):
    """Event sent by the client providing the result of an agent-toolset tool execution.

    Only valid on `self_hosted` environments, where sandbox-routed tools are executed by the client rather than the server.
    """

    id: str
    """Unique identifier for this event."""

    tool_use_id: str
    """
    The id of the `agent.tool_use` event this result corresponds to, which can be
    found in the last `session.status_idle`
    [event's](https://platform.claude.com/docs/en/api/beta/sessions/events/list#beta_managed_agents_session_requires_action.event_ids)
    `stop_reason.event_ids` field. If the session has `async_tools` enabled, the
    session may never enter the idle state, so watch for `agent.tool_use` events and
    not session status. Run a call only if its `evaluated_permission` is `allow`, or
    after a `user.tool_confirmation` allows it.
    """

    type: Literal["user.tool_result"]

    content: Optional[List[Content]] = None
    """The result content returned by the tool."""

    is_error: Optional[bool] = None
    """Whether the tool execution resulted in an error."""

    processed_at: Optional[datetime] = None
    """Timestamp when this result was processed."""

    session_thread_id: Optional[str] = None
    """Set by the server to the subagent thread this result was routed to.

    Omitted when it was routed to the primary thread.
    """
