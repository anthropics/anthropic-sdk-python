from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .beta_managed_agents_role_actor import BetaManagedAgentsRoleActor
from .beta_managed_agents_person_actor import BetaManagedAgentsPersonActor

__all__ = ["BetaManagedAgentsCallerIdentity"]

BetaManagedAgentsCallerIdentity: TypeAlias = Annotated[
    Union[BetaManagedAgentsPersonActor, BetaManagedAgentsRoleActor], UnionDiscriminator("type")
]
"""The caller that made a request: a person or an IAM role."""
