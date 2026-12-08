from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsRoleActor"]


class BetaManagedAgentsRoleActor(BaseModel):
    """An IAM role."""

    arn: str
    """The IAM role's ARN."""

    role_id: str
    """The IAM role's unique ID."""

    type: Literal["role_actor"]
