from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaWebhookMemoryStoreArchivedEventData"]


class BetaWebhookMemoryStoreArchivedEventData(BaseModel):
    id: str
    """
    Deprecated: Use the field named for the event's resource instead, such as
    `session_id` on a session event. ID of the resource named by the prefix of
    `type`.
    """

    memory_store_id: str
    """ID of the memory store that triggered the event."""

    organization_id: str

    type: Literal["memory_store.archived"]

    workspace_id: str
