from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .beta_managed_agents_s3_mount_resource_params import BetaManagedAgentsS3MountResourceParams
from .beta_managed_agents_s3_object_resource_params import BetaManagedAgentsS3ObjectResourceParams
from ..beta_managed_agents_memory_store_resource_param import BetaManagedAgentsMemoryStoreResourceParam
from .beta_managed_agents_sandbox_path_resource_params import BetaManagedAgentsSandboxPathResourceParams

__all__ = ["BetaManagedAgentsBedrockSessionResourceParams"]

BetaManagedAgentsBedrockSessionResourceParams: TypeAlias = Union[
    BetaManagedAgentsMemoryStoreResourceParam,
    BetaManagedAgentsS3MountResourceParams,
    BetaManagedAgentsS3ObjectResourceParams,
    BetaManagedAgentsSandboxPathResourceParams,
]
"""A resource for a session's sandbox on Amazon Bedrock.

With any type but `memory_store`, the session's agent must have the `read` tool enabled, or the create-session request fails with a 400 error.
"""
