from typing import Union
from typing_extensions import Annotated, TypeAlias

from ....._models import UnionDiscriminator
from ..beta_managed_agents_role_actor import BetaManagedAgentsRoleActor
from ..beta_managed_agents_person_actor import BetaManagedAgentsPersonActor
from ..beta_managed_agents_iam_user_actor import BetaManagedAgentsIAMUserActor
from ..beta_managed_agents_root_user_actor import BetaManagedAgentsRootUserActor
from .beta_managed_agents_bedrock_session_actor import BetaManagedAgentsBedrockSessionActor

__all__ = ["BetaManagedAgentsBedrockMemoryActor"]

BetaManagedAgentsBedrockMemoryActor: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsBedrockSessionActor,
        BetaManagedAgentsPersonActor,
        BetaManagedAgentsRoleActor,
        BetaManagedAgentsIAMUserActor,
        BetaManagedAgentsRootUserActor,
    ],
    UnionDiscriminator("type"),
]
"""Who wrote a memory version.

A write through a memory tool is a `session_actor`. A write through the API is the caller, with the fields `created_by` has on a memory store. Treat a `type` you don't know as an unknown writer.
"""
