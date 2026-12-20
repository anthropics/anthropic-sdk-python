from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaWebhookExternalKeyRecoveredEventData"]


class BetaWebhookExternalKeyRecoveredEventData(BaseModel):
    id: str
    """
    Deprecated: Use the field named for the event's resource instead, such as
    `session_id` on a session event. ID of the resource named by the prefix of
    `type`.
    """

    external_key_id: str
    """ID (`ekey_...`) of the external key that stopped working or works again."""

    organization_id: str

    type: Literal["external_key.recovered"]
