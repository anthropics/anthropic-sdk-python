from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .beta_managed_agents_s3_mount_resource import BetaManagedAgentsS3MountResource
from .beta_managed_agents_s3_object_resource import BetaManagedAgentsS3ObjectResource
from .beta_managed_agents_sandbox_path_resource import BetaManagedAgentsSandboxPathResource
from .beta_managed_agents_bedrock_memory_store_resource import BetaManagedAgentsBedrockMemoryStoreResource

__all__ = ["BetaManagedAgentsBedrockSessionResource"]

BetaManagedAgentsBedrockSessionResource: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsBedrockMemoryStoreResource,
        BetaManagedAgentsS3MountResource,
        BetaManagedAgentsS3ObjectResource,
        BetaManagedAgentsSandboxPathResource,
    ],
    UnionDiscriminator("type"),
]
"""
A resource of a session's sandbox on Amazon Bedrock, as returned in API responses.
"""
