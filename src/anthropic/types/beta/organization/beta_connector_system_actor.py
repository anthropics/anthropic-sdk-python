from typing import Optional
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaConnectorSystemActor"]


class BetaConnectorSystemActor(BaseModel):
    """An automated Anthropic process, acting without a member or an API key."""

    service: Optional[str] = None
    """
    Which Anthropic process acted: `default-connectors`, which adds an
    organization's default connectors, or `connector-migration`, which turned the
    organization's earlier Google integrations (Gmail, Google Calendar, Google
    Drive) into connectors. Always set on a Connector.
    """

    type: Literal["system_actor"]
    """Actor type. Always `system_actor`."""
