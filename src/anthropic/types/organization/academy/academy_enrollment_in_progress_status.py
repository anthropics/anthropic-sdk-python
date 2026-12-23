from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["AcademyEnrollmentInProgressStatus"]


class AcademyEnrollmentInProgressStatus(BaseModel):
    """The member has started a lesson."""

    type: Literal["in_progress"]
