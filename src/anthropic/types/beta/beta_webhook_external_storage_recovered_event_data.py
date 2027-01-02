from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaWebhookExternalStorageRecoveredEventData"]


class BetaWebhookExternalStorageRecoveredEventData(BaseModel):
    id: str
    """
    Deprecated: Use the field named for the event's resource instead, such as
    `session_id` on a session event. ID of the resource named by the prefix of
    `type`.
    """

    external_storage_id: str
    """
    ID (`estrg_...`) of the External Storage whose bucket failed Anthropic's check
    or passes it again.
    """

    organization_id: str

    type: Literal["external_storage.recovered"]
