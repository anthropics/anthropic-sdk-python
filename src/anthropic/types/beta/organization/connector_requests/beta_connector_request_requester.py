from typing import Union, Optional
from datetime import datetime
from typing_extensions import Literal, Annotated, TypeAlias

from ....._models import BaseModel, UnionDiscriminator
from ..beta_connector_api_actor import BetaConnectorAPIActor
from ..beta_connector_user_actor import BetaConnectorUserActor
from ..beta_connector_request_status import BetaConnectorRequestStatus
from ..beta_connector_request_resolved_by import BetaConnectorRequestResolvedBy

__all__ = ["BetaConnectorRequestRequester", "Actor"]

Actor: TypeAlias = Annotated[Union[BetaConnectorUserActor, BetaConnectorAPIActor], UnionDiscriminator("type")]
"""The member who asked, as a `user_actor`."""


class BetaConnectorRequestRequester(BaseModel):
    """One member's request for the connector, listed under its Connector Request.

    A
    member who asked again after a decision appears once per request. It has no ID.
    """

    actor: Actor
    """The member who asked, as a `user_actor`."""

    created_at: datetime
    """RFC 3339 datetime string: when the member asked."""

    directory_connector_id: str
    """
    The Connector Request this entry belongs to: the directory connector's ID
    (prefixed `mcpd_`).
    """

    resolution_id: Optional[str] = None
    """
    Identifies the decision that answered this request (prefixed `rsln_`), as on a
    Connector Request's `resolution_id`, and null in the same cases.
    """

    resolved_at: Optional[datetime] = None
    """RFC 3339 datetime string: when this request was decided; null while `pending`."""

    resolved_by: Optional[BetaConnectorRequestResolvedBy] = None
    """
    Who decided this request, as on a Connector Request's `resolved_by`, and null in
    the same cases.
    """

    status: BetaConnectorRequestStatus
    """`pending` until this request is decided, then `approved` or `denied`."""

    type: Literal["connector_request_requester"]
    """Object type. Always `connector_request_requester`."""
