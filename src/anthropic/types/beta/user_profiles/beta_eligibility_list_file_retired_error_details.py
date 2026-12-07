from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaEligibilityListFileRetiredErrorDetails"]


class BetaEligibilityListFileRetiredErrorDetails(BaseModel):
    """The version's file has been retired.

    List the versions again and download the newest.
    """

    error_code: Literal["eligibility_list_file_retired"]
