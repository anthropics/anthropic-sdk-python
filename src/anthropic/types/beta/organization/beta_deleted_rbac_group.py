from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaDeletedRBACGroup"]


class BetaDeletedRBACGroup(BaseModel):
    id: str
    """Deprecated: Use `rbac_group_id` instead; `id` always has the same value.

    ID of the RBAC Group.
    """

    rbac_group_id: str
    """ID of the RBAC Group."""

    type: Literal["rbac_group_deleted"]
    """Deleted object type.

    For RBAC Groups, this is always `"rbac_group_deleted"`.
    """
