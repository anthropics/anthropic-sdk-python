from __future__ import annotations

from typing import List, Optional
from typing_extensions import Literal, TypedDict

from ...._types import SequenceNotStr
from .beta_api_key_type import BetaAPIKeyType

__all__ = ["APIKeyListParams"]


class APIKeyListParams(TypedDict, total=False):
    after_id: str
    """ID of the object to use as a cursor for pagination.

    When provided, returns the page of results immediately after this object.
    """

    before_id: str
    """ID of the object to use as a cursor for pagination.

    When provided, returns the page of results immediately before this object.
    """

    created_by_user_id: Optional[str]
    """Filter by the ID of the User who created the object."""

    key_types: List[BetaAPIKeyType]
    """Filter by type of API key. Admin API keys are listed only if you ask for them."""

    limit: int
    """Number of items to return per page.

    Defaults to `20`. Ranges from `1` to `1000`.
    """

    principal_ids: SequenceNotStr[str]
    """
    Filter by the ID of the user or service account that the API key acts as. An
    empty value matches the API keys that act as neither.
    """

    status: Optional[Literal["active", "archived", "expired", "inactive"]]
    """Filter by API key status."""

    workspace_id: Optional[str]
    """Filter by Workspace ID."""
