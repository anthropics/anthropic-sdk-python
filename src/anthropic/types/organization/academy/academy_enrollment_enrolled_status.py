from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["AcademyEnrollmentEnrolledStatus"]


class AcademyEnrollmentEnrolledStatus(BaseModel):
    """The member has enrolled."""

    type: Literal["enrolled"]
