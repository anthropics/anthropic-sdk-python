from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaBlockNotRecordedErrorDetails"]


class BetaBlockNotRecordedErrorDetails(BaseModel):
    """
    The members waiting on the connector were denied, but the Connector Request Block could not be recorded. Repeat the request to finish.
    """

    error_code: Literal["block_not_recorded"]
