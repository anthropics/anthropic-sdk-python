from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaManagedAgentsDeletedVault"]


class BetaManagedAgentsDeletedVault(BaseModel):
    """Confirmation of a deleted vault."""

    id: str
    """Deprecated: Use `vault_id` instead; `id` always has the same value.

    The unique ID of the deleted vault (`vlt_...`).
    """

    type: Literal["vault_deleted"]

    vault_id: str
    """The unique ID of the deleted vault (`vlt_...`)."""
