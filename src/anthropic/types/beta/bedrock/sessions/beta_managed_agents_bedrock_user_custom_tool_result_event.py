from typing import List, Union, Optional
from datetime import datetime
from typing_extensions import Literal, Annotated, TypeAlias

from ....._models import BaseModel, UnionDiscriminator
from ..beta_managed_agents_caller_identity import BetaManagedAgentsCallerIdentity
from ...sessions.beta_managed_agents_text_block import BetaManagedAgentsTextBlock
from ...sessions.beta_managed_agents_image_block import BetaManagedAgentsImageBlock
from ...sessions.beta_managed_agents_document_block import BetaManagedAgentsDocumentBlock
from ...sessions.beta_managed_agents_search_result_block import BetaManagedAgentsSearchResultBlock

__all__ = ["BetaManagedAgentsBedrockUserCustomToolResultEvent", "Content"]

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


class BetaManagedAgentsBedrockUserCustomToolResultEvent(BaseModel):
    """Event sent by the client providing the result of a custom tool execution."""

    id: str
    """Unique identifier for this event."""

    custom_tool_use_id: str
    """The id of the `agent.custom_tool_use` event this result corresponds to.

    A `session.status_idle` event's `stop_reason.event_ids` field can also list the
    id, but that event can come much later, or never.
    """

    sent_by: Optional[BetaManagedAgentsCallerIdentity] = None
    """The caller that sent this event. Null when no sender was recorded."""

    type: Literal["user.custom_tool_result"]

    content: Optional[List[Content]] = None
    """The result content returned by the tool."""

    is_error: Optional[bool] = None
    """Whether the tool execution resulted in an error."""

    processed_at: Optional[datetime] = None
    """Timestamp when this result was processed. Omitted while the event is queued."""

    session_thread_id: Optional[str] = None
    """Set by the server to the subagent thread this result was routed to.

    Omitted when it was routed to the primary thread.
    """
