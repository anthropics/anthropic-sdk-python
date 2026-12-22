from typing import List, Union, Optional
from datetime import datetime
from typing_extensions import Literal, Annotated, TypeAlias

from ....._models import BaseModel, UnionDiscriminator
from ...sessions.beta_managed_agents_text_block import BetaManagedAgentsTextBlock
from ...sessions.beta_managed_agents_image_block import BetaManagedAgentsImageBlock
from ...sessions.beta_managed_agents_document_block import BetaManagedAgentsDocumentBlock
from ...sessions.beta_managed_agents_search_result_block import BetaManagedAgentsSearchResultBlock

__all__ = ["BetaManagedAgentsBedrockAgentToolResultEvent", "Content"]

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


class BetaManagedAgentsBedrockAgentToolResultEvent(BaseModel):
    """
    The result of a tool call that the service ran or ended itself, such as a memory tool call, or a built-in tool call that was interrupted or denied. A call that goes to the sandbox normally gets a `user.tool_result` event instead, even when the sandbox does not start or stops answering. Clients cannot send either event.
    """

    id: str
    """Unique identifier for this event."""

    content: List[Content]
    """The result content returned by the tool."""

    is_error: bool
    """Whether the tool execution resulted in an error."""

    processed_at: Optional[datetime] = None
    """Timestamp when this event was processed. Null while the result is queued."""

    tool_use_id: str
    """The id of the `agent.tool_use` event this result corresponds to."""

    type: Literal["agent.tool_result"]
