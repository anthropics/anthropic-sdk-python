from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaAcademyEnrollmentInProgressStatus"]


class BetaAcademyEnrollmentInProgressStatus(BaseModel):
    """The member has started a lesson."""

    type: Literal["in_progress"]
