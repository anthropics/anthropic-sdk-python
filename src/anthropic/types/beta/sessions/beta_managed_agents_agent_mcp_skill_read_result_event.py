from typing import List, Union
from datetime import datetime
from typing_extensions import Literal, Annotated, TypeAlias

from ...._models import BaseModel, UnionDiscriminator
from .beta_managed_agents_text_block import BetaManagedAgentsTextBlock
from .beta_managed_agents_image_block import BetaManagedAgentsImageBlock
from .beta_managed_agents_document_block import BetaManagedAgentsDocumentBlock
from .beta_managed_agents_search_result_block import BetaManagedAgentsSearchResultBlock

__all__ = ["BetaManagedAgentsAgentMCPSkillReadResultEvent", "Content"]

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


class BetaManagedAgentsAgentMCPSkillReadResultEvent(BaseModel):
    """
    Event representing the result of reading one file of a skill from an MCP server.
    """

    id: str
    """Unique identifier for this event."""

    content: List[Content]
    """What the model received from the read, or why the read failed or was denied."""

    is_error: bool
    """True if the read failed or was denied."""

    mcp_skill_read_id: str
    """The id of the `agent.mcp_skill_read` event this result corresponds to."""

    processed_at: datetime
    """Timestamp when this event was processed."""

    type: Literal["agent.mcp_skill_read_result"]
