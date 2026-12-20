from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["ExternalKeyDeleteResponse"]


class ExternalKeyDeleteResponse(BaseModel):
    id: str
    """Deprecated: Use `external_key_id` instead; `id` always has the same value.

    ID of the deleted External Key.
    """

    external_key_id: str
    """ID of the deleted External Key."""

    type: Literal["external_key_deleted"]
