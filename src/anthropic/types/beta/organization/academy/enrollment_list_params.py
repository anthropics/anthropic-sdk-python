from __future__ import annotations

from typing import List, Union, Optional
from datetime import datetime
from typing_extensions import Literal, TypedDict

from ....anthropic_beta_param import AnthropicBetaParam

__all__ = ["EnrollmentListParams"]


class EnrollmentListParams(TypedDict, total=False):
    limit: int
    """Number of items to return per page.

    Defaults to `20`. Ranges from `1` to `1000`.
    """

    order: Literal["asc", "desc"]
    """Sort direction. Defaults to `desc`, newest first."""

    order_by: Literal["created_at", "updated_at"]
    """Timestamp field to sort by.

    Defaults to `created_at`. Enrollments with the same timestamp are sorted by
    `id`.
    """

    page: Optional[str]
    """Optionally set to the `next_page` token from the previous response."""

    updated_at_gt: Union[str, datetime, None]
    """Filter by `updated_at`, as an RFC 3339 timestamp.

    Set `order_by=updated_at` too. You can combine [gte], [gt], [lte] and [lt].
    [gte] and [gt] also return enrollments updated slightly before the timestamp.
    """

    updated_at_gte: Union[str, datetime, None]
    """Filter by `updated_at`, as an RFC 3339 timestamp.

    Set `order_by=updated_at` too. You can combine [gte], [gt], [lte] and [lt].
    [gte] and [gt] also return enrollments updated slightly before the timestamp.
    """

    updated_at_lt: Union[str, datetime, None]
    """Filter by `updated_at`, as an RFC 3339 timestamp.

    Set `order_by=updated_at` too. You can combine [gte], [gt], [lte] and [lt].
    [gte] and [gt] also return enrollments updated slightly before the timestamp.
    """

    updated_at_lte: Union[str, datetime, None]
    """Filter by `updated_at`, as an RFC 3339 timestamp.

    Set `order_by=updated_at` too. You can combine [gte], [gt], [lte] and [lt].
    [gte] and [gt] also return enrollments updated slightly before the timestamp.
    """

    betas: List[AnthropicBetaParam]
    """Optional header to specify the beta version(s) you want to use."""
