from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaConnectorAPIActor"]


class BetaConnectorAPIActor(BaseModel):
    """The Admin API key that acted, identified by its ID."""

    api_key_id: str
    """Tagged ID of the API key (`apikey_` prefix)."""

    type: Literal["api_actor"]
    """Actor type. Always `api_actor`."""
