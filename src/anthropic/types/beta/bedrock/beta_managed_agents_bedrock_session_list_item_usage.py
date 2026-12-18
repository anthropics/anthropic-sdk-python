from typing import Optional

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsBedrockSessionListItemUsage"]


class BetaManagedAgentsBedrockSessionListItemUsage(BaseModel):
    """
    Cumulative token usage for a `session` in the list of sessions on Amazon Bedrock: the input and output token counts only. Retrieve the session to read the other counts.
    """

    input_tokens: Optional[int] = None
    """Total input tokens consumed across all turns."""

    output_tokens: Optional[int] = None
    """Total output tokens generated across all turns."""
