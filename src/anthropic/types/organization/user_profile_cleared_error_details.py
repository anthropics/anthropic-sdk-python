from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["UserProfileClearedErrorDetails"]


class UserProfileClearedErrorDetails(BaseModel):
    """
    An earlier delete of a user profile removed it from the Workspace, and a user profile can't be attached to that Workspace again. Create a new Workspace for the user profile.
    """

    error_code: Literal["user_profile_cleared"]
