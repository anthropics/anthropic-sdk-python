from typing import List, Union, Optional
from datetime import datetime
from typing_extensions import Literal, Annotated, TypeAlias

from ....._models import BaseModel, UnionDiscriminator
from ..beta_managed_agents_caller_identity import BetaManagedAgentsCallerIdentity
from ...sessions.beta_managed_agents_text_block import BetaManagedAgentsTextBlock
from ...sessions.beta_managed_agents_image_block import BetaManagedAgentsImageBlock
from ...sessions.beta_managed_agents_document_block import BetaManagedAgentsDocumentBlock
from ...sessions.beta_managed_agents_redacted_block import BetaManagedAgentsRedactedBlock

__all__ = ["BetaManagedAgentsBedrockUserMessageEvent", "Content"]

Content: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsTextBlock,
        BetaManagedAgentsImageBlock,
        BetaManagedAgentsDocumentBlock,
        BetaManagedAgentsRedactedBlock,
    ],
    UnionDiscriminator("type"),
]
"""Content block in a user message. Can be `text`, `image`, or `document`."""


class BetaManagedAgentsBedrockUserMessageEvent(BaseModel):
    """A user message event in the session conversation."""

    id: str
    """Unique identifier for this event."""

    content: List[Content]
    """Array of content blocks comprising the user message."""

    sent_by: Optional[BetaManagedAgentsCallerIdentity] = None
    """The caller that sent this event. Null when no sender was recorded."""

    type: Literal["user.message"]

    processed_at: Optional[datetime] = None
    """Timestamp when the agent finished processing this message.

    Omitted while the event is queued.
    """
