from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel
from .beta_directory_connector import BetaDirectoryConnector
from .beta_connector_request_status import BetaConnectorRequestStatus
from .beta_connector_request_resolved_by import BetaConnectorRequestResolvedBy

__all__ = ["BetaConnectorRequest"]


class BetaConnectorRequest(BaseModel):
    """
    The requests the organization's current members made for one directory connector,
    gathered into one object. It has no ID of its own and is addressed by
    `directory_connector.id`.
    """

    blocked: bool
    """
    Whether a Connector Request Block is set on the connector, so that members
    cannot ask for it.
    """

    connector_id: Optional[str] = None
    """
    ID of the organization's Connector for this listing (prefixed `mcpsrv_`),
    however it was added. null while the organization has none, including after it
    removed one.
    """

    created_at: datetime
    """RFC 3339 datetime string: when the earliest of its current requesters asked."""

    directory_connector: BetaDirectoryConnector
    """The directory connector the members asked for."""

    latest_requested_at: datetime
    """RFC 3339 datetime string: when a member most recently asked."""

    resolution_id: Optional[str] = None
    """
    Identifies the decision that `status` reports (prefixed `rsln_`); the same on
    every requester that decision answered. null while `pending`, or when that
    decision was made before decisions had identifiers.
    """

    resolved_at: Optional[datetime] = None
    """
    RFC 3339 datetime string: when the decision that `status` reports was made; null
    while `pending`.
    """

    resolved_by: Optional[BetaConnectorRequestResolvedBy] = None
    """
    Who made the decision that `status` reports: an `api_actor` for an Admin API
    key, named even after the key is deleted, or a `user_actor` for an owner in
    claude.ai. null while `pending`, when the deciding owner has left the
    organization or deleted their account, or when Anthropic enabled the connector.
    """

    status: BetaConnectorRequestStatus
    """
    `pending` while any member is waiting for a decision; otherwise the most recent
    decision, `approved` or `denied`, whether made through this API or in claude.ai.
    It reports the requests, not whether the connector is enabled now.
    """

    type: Literal["connector_request"]
    """Object type. Always `connector_request`."""
