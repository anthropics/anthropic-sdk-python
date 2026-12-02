from typing import List, Union, Optional
from datetime import datetime
from typing_extensions import Literal, Annotated, TypeAlias

from ....._models import BaseModel, UnionDiscriminator
from ...sessions.beta_managed_agents_text_block import BetaManagedAgentsTextBlock
from ...sessions.beta_managed_agents_image_block import BetaManagedAgentsImageBlock
from ...sessions.beta_managed_agents_document_block import BetaManagedAgentsDocumentBlock
from ...sessions.beta_managed_agents_search_result_block import BetaManagedAgentsSearchResultBlock

__all__ = ["BetaManagedAgentsBedrockAgentMCPToolResultEvent", "Content"]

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


class BetaManagedAgentsBedrockAgentMCPToolResultEvent(BaseModel):
    """Event representing the result of an MCP tool execution."""

    id: str
    """Unique identifier for this event."""

    content: List[Content]
    """The result content returned by the tool."""

    is_error: bool
    """Whether the tool execution resulted in an error."""

    mcp_tool_use_id: str
    """The id of the `agent.mcp_tool_use` event this result corresponds to."""

    processed_at: Optional[datetime] = None
    """Timestamp when this event was processed. Null while the result is queued."""

    type: Literal["agent.mcp_tool_result"]
