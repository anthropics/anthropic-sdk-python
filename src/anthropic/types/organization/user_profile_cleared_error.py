from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .user_profile_cleared_error_details import UserProfileClearedErrorDetails

__all__ = ["UserProfileClearedError"]


class UserProfileClearedError(BadRequestError):
    """
    An earlier delete of a user profile removed it from the Workspace, and a user profile can't be attached to that Workspace again. Create a new Workspace for the user profile.
    """

    error_code: Literal["user_profile_cleared"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: UserProfileClearedErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
