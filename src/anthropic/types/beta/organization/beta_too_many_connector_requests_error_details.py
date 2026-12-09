from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaTooManyConnectorRequestsErrorDetails"]


class BetaTooManyConnectorRequestsErrorDetails(BaseModel):
    """
    There are more connector requests than this endpoint can read in one call, and retrying will not help. The message says which filter, if any, narrows the call.
    """

    error_code: Literal["too_many_connector_requests"]
