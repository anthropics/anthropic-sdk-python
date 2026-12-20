from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["SpendLimitDeleteResponse"]


class SpendLimitDeleteResponse(BaseModel):
    id: str
    """Deprecated: Use `spend_limit_id` instead; `id` always has the same value."""

    spend_limit_id: str
    """ID of the deleted spend limit."""

    type: Literal["spend_limit_deleted"]
