from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsRootUserActor"]


class BetaManagedAgentsRootUserActor(BaseModel):
    """The root user of an AWS account."""

    arn: str
    """The root user's ARN."""

    type: Literal["root_user_actor"]
