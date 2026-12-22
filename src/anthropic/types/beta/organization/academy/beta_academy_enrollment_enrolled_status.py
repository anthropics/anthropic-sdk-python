from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaAcademyEnrollmentEnrolledStatus"]


class BetaAcademyEnrollmentEnrolledStatus(BaseModel):
    """The member has enrolled."""

    type: Literal["enrolled"]
