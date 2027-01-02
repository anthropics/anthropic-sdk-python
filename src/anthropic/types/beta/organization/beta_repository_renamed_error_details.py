from typing import Dict
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaRepositoryRenamedErrorDetails"]


class BetaRepositoryRenamedErrorDetails(BaseModel):
    """
    An added entry is a former name of a repository that is available to the organization.
    """

    current_names: Dict[str, str]
    """Each such entry as sent, mapped to the repository's current entry."""

    error_code: Literal["repository_renamed"]
