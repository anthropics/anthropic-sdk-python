from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .academy_enrollment_enrolled_status import AcademyEnrollmentEnrolledStatus
from .academy_enrollment_completed_status import AcademyEnrollmentCompletedStatus
from .academy_enrollment_withdrawn_status import AcademyEnrollmentWithdrawnStatus
from .academy_enrollment_in_progress_status import AcademyEnrollmentInProgressStatus

__all__ = ["AcademyEnrollmentStatus"]

AcademyEnrollmentStatus: TypeAlias = Annotated[
    Union[
        AcademyEnrollmentEnrolledStatus,
        AcademyEnrollmentInProgressStatus,
        AcademyEnrollmentCompletedStatus,
        AcademyEnrollmentWithdrawnStatus,
    ],
    UnionDiscriminator("type"),
]
