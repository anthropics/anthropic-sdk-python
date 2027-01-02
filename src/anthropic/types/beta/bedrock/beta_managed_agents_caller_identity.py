from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .beta_managed_agents_role_actor import BetaManagedAgentsRoleActor
from .beta_managed_agents_person_actor import BetaManagedAgentsPersonActor
from .beta_managed_agents_iam_user_actor import BetaManagedAgentsIAMUserActor
from .beta_managed_agents_root_user_actor import BetaManagedAgentsRootUserActor

__all__ = ["BetaManagedAgentsCallerIdentity"]

BetaManagedAgentsCallerIdentity: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsPersonActor,
        BetaManagedAgentsRoleActor,
        BetaManagedAgentsIAMUserActor,
        BetaManagedAgentsRootUserActor,
    ],
    UnionDiscriminator("type"),
]
"""
The caller that made a request: a person, an IAM role, an IAM user or an AWS account's root user. Treat a `type` you don't know as an unknown caller.
"""
