from typing import Union
from typing_extensions import Annotated, TypeAlias

from ....._models import UnionDiscriminator
from .beta_academy_enrollment_enrolled_status import BetaAcademyEnrollmentEnrolledStatus
from .beta_academy_enrollment_completed_status import BetaAcademyEnrollmentCompletedStatus
from .beta_academy_enrollment_withdrawn_status import BetaAcademyEnrollmentWithdrawnStatus
from .beta_academy_enrollment_in_progress_status import BetaAcademyEnrollmentInProgressStatus

__all__ = ["BetaAcademyEnrollmentStatus"]

BetaAcademyEnrollmentStatus: TypeAlias = Annotated[
    Union[
        BetaAcademyEnrollmentEnrolledStatus,
        BetaAcademyEnrollmentInProgressStatus,
        BetaAcademyEnrollmentCompletedStatus,
        BetaAcademyEnrollmentWithdrawnStatus,
    ],
    UnionDiscriminator("type"),
]
