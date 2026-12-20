from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaNoStorage"]


class BetaNoStorage(BaseModel):
    """The organization's zero data retention applies. For `safeguards_storage` only."""

    type: Literal["none"]
