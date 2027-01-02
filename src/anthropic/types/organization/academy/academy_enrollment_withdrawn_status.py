from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["AcademyEnrollmentWithdrawnStatus"]


class AcademyEnrollmentWithdrawnStatus(BaseModel):
    """The member has withdrawn from the course."""

    type: Literal["withdrawn"]
