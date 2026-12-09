from __future__ import annotations

from typing import List, Optional
from typing_extensions import TypedDict

from ...._types import SequenceNotStr
from ...anthropic_beta_param import AnthropicBetaParam
from .beta_connector_request_status import BetaConnectorRequestStatus

__all__ = ["ConnectorRequestListParams"]


class ConnectorRequestListParams(TypedDict, total=False):
    actor_ids: Optional[SequenceNotStr[str]]
    """
    Only the Connector Requests these members asked for (user IDs, prefixed
    `user_`); at most 100.
    """

    directory_connector_ids: Optional[SequenceNotStr[str]]
    """
    Only the Connector Requests for these directory connectors (prefixed `mcpd_`);
    at most 100.
    """

    limit: int
    """Page size; default 20, max 100."""

    organization_id: Optional[str]
    """
    For a `read:compliance_org_data` or `read:org_audit` key created for all of a
    parent organization's linked organizations: a child organization of that parent
    to read instead of the organization the key was created in, given as the
    organization's UUID or its `org_`-prefixed ID. A value that is neither returns a
    400; an organization that is not a child of the key's parent, or where the
    Connectors API is not available, returns a 404. Any other key may pass only its
    own organization's ID here; another organization returns a 404. A key with no
    organization of its own must always pass `organization_id`.
    """

    page: Optional[str]
    """Opaque cursor from a previous response's `next_page`."""

    status: Optional[List[BetaConnectorRequestStatus]]
    """Only Connector Requests with these statuses. Omit for all."""

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `ce-connectors-2026-09-16` in this
    header.
    """
