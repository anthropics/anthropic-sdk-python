from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .beta_managed_agents_s3_mount_skill import BetaManagedAgentsS3MountSkill
from .beta_managed_agents_sandbox_path_skill import BetaManagedAgentsSandboxPathSkill

__all__ = ["BetaManagedAgentsSandboxSkill"]

BetaManagedAgentsSandboxSkill: TypeAlias = Annotated[
    Union[BetaManagedAgentsSandboxPathSkill, BetaManagedAgentsS3MountSkill], UnionDiscriminator("type")
]
"""A folder of skills for the session's sandbox, as returned in API responses."""
