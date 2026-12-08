from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaComplianceReviewAPIActor"]


class BetaComplianceReviewAPIActor(BaseModel):
    """An API key, when the message is attributed to no user or service account."""

    api_key_id: str
    """The ID of the API key (`apikey_...`)."""

    type: Literal["api_actor"]
