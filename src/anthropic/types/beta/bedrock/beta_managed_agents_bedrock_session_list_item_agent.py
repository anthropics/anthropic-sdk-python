from ...._models import BaseModel

__all__ = ["BetaManagedAgentsBedrockSessionListItemAgent"]


class BetaManagedAgentsBedrockSessionListItemAgent(BaseModel):
    """
    The agent of a `session` in the list of sessions on Amazon Bedrock: its ID and version only.
    """

    id: str
    """Unique identifier of the agent."""

    version: int
    """Version of the agent the session was created from."""
