from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaDeletedMessageBatch"]


class BetaDeletedMessageBatch(BaseModel):
    id: str
    """Deprecated: Use `message_batch_id` instead; `id` always has the same value.

    ID of the Message Batch.
    """

    message_batch_id: str
    """ID of the Message Batch."""

    type: Literal["message_batch_deleted"]
    """Deleted object type.

    For Message Batches, this is always `"message_batch_deleted"`.
    """
