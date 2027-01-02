from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaAcademyEnrollmentCompletedStatus"]


class BetaAcademyEnrollmentCompletedStatus(BaseModel):
    """The member has completed the course."""

    completed_at: Optional[datetime] = None
    """
    RFC 3339 timestamp of when the member completed the course; null when the date
    is not known.
    """

    type: Literal["completed"]
