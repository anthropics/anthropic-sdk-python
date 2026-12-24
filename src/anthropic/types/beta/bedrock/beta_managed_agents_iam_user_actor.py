from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsIAMUserActor"]


class BetaManagedAgentsIAMUserActor(BaseModel):
    """An IAM user."""

    arn: str
    """The IAM user's ARN at the time of the request.

    Renaming the user changes its ARN and not its ID.
    """

    iam_user_id: str
    """The IAM user's unique ID."""

    type: Literal["iam_user_actor"]
