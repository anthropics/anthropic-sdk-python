from __future__ import annotations

from typing import List, Union, Optional
from datetime import datetime
from typing_extensions import Literal, TypedDict

from ...._types import SequenceNotStr
from ...anthropic_beta_param import AnthropicBetaParam

__all__ = ["ConnectorListParams"]


class ConnectorListParams(TypedDict, total=False):
    created_at_gt: Union[str, datetime, None]
    """RFC 3339 timestamp bound; combine [gte], [gt], [lte], [lt]."""

    created_at_gte: Union[str, datetime, None]
    """RFC 3339 timestamp bound; combine [gte], [gt], [lte], [lt]."""

    created_at_lt: Union[str, datetime, None]
    """RFC 3339 timestamp bound; combine [gte], [gt], [lte], [lt]."""

    created_at_lte: Union[str, datetime, None]
    """RFC 3339 timestamp bound; combine [gte], [gt], [lte], [lt]."""

    directory_connector_ids: Optional[SequenceNotStr[str]]
    """
    Only connectors added from these directory listings (prefixed `mcpd_`); at
    most 100.
    """

    enabled: Optional[bool]
    """Only connectors whose `enabled` switch has this value."""

    installation_source: Optional[Literal["custom", "directory"]]
    """Only connectors added this way: `directory` or `custom`."""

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

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `ce-connectors-2026-09-16` in this
    header.
    """
