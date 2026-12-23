from typing_extensions import Literal

from ..._exceptions import ConflictError
from .skill_name_taken_error_details import SkillNameTakenErrorDetails

__all__ = ["SkillNameTakenError"]


class SkillNameTakenError(ConflictError):
    """
    One of the Plugin's skills has the name of an organization skill that this API does not list. `skill_name` is that name.
    """

    error_code: Literal["skill_name_taken"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: SkillNameTakenErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
