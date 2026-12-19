from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaDeletedAPIKey"]


class BetaDeletedAPIKey(BaseModel):
    """A deleted Admin API key."""

    api_key_id: str
    """ID of the deleted API key."""

    type: Literal["api_key_deleted"]
    """Deleted object type. Always `"api_key_deleted"`."""
