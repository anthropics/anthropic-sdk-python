from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaResumptionTokenUnusableErrorDetails"]


class BetaResumptionTokenUnusableErrorDetails(BaseModel):
    """The request could not continue from `resumption.token`.

    To start a new turn, remove the token and the blocks you appended, or on a Thread, create a new Thread.
    """

    error_code: Literal["resumption_token_unusable"]
