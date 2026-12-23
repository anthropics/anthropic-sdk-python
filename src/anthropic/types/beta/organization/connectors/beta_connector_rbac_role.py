from typing import Optional
from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaConnectorRBACRole"]


class BetaConnectorRBACRole(BaseModel):
    """
    One of the organization's RBAC Roles paired with what it grants for the connector.
    RBAC Roles limit only members whose organization role is `managed`, who can use the
    connector when any RBAC Role they hold grants it, and the connector's `enabled`
    switch and `tool_policies` still apply.
    """

    connector_id: str
    """Tagged ID of the connector (`mcpsrv_` prefix)."""

    granted_via: Optional[Literal["all_connectors", "connector"]] = None
    """
    null when `permission` is `blocked` or `unknown`; otherwise `connector` when a
    tool-access grant of the role is on this connector or one of its tools, and
    `all_connectors` when only the role's grant on all connectors grants it. It says
    where a grant exists, not which grant set the level.
    """

    permission: Literal["allow", "ask", "blocked", "custom", "unknown"]
    """
    `allow` (members need not approve each tool call), `ask` (members approve tool
    calls), `blocked` (the role does not grant the connector), `custom` (the role
    grants some of the connector's tools individually) or `unknown` (this endpoint
    did not read the role's grants, because the role holds more permissions than
    this endpoint reads or was no longer found when its grants were read; list them
    with the List RBAC Role Permissions endpoint).
    """

    rbac_role_id: str
    """
    Tagged ID of the RBAC Role (`rbac_role_` prefix), as the RBAC Roles endpoints
    list it.
    """

    type: Literal["connector_rbac_role"]
    """Object type. Always `connector_rbac_role`."""
