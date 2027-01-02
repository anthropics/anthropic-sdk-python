from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ....._models import BaseModel
from .beta_academy_enrollment_status import BetaAcademyEnrollmentStatus
from .beta_academy_enrollment_user_actor import BetaAcademyEnrollmentUserActor

__all__ = ["BetaAcademyEnrollment"]


class BetaAcademyEnrollment(BaseModel):
    """One member's record in one Claude Academy course."""

    id: str
    """Tagged ID of the enrollment (`acen_` prefix)."""

    actor: BetaAcademyEnrollmentUserActor
    """The member whose enrollment this is.

    Check `type` before reading the other fields, because other types can be added.
    """

    badge_issued_at: Optional[datetime] = None
    """
    RFC 3339 timestamp of when the member's badge for the course was issued; null
    while the member has no badge.
    """

    course_id: str
    """ID of the course (`acco_` prefix)."""

    course_title: Optional[str] = None
    """
    The course's current title, in English; null when the course is no longer
    offered to the organization.
    """

    created_at: datetime
    """RFC 3339 timestamp of when the member first enrolled."""

    status: BetaAcademyEnrollmentStatus
    """How far the member got.

    Treat a `type` that you do not recognize as not completed.
    """

    type: Literal["academy_enrollment"]

    updated_at: datetime
    """
    RFC 3339 timestamp of the latest of: when Claude Academy recorded the
    enrollment, the last change to `status` or `badge_issued_at`, and when the
    member moved the enrollment to this organization.
    """
