from typing import Union
from datetime import datetime
from typing_extensions import Literal, Annotated, TypeAlias

from ....._models import BaseModel, UnionDiscriminator
from .beta_managed_agents_s3_copy_error_object import BetaManagedAgentsS3CopyErrorObject
from .beta_managed_agents_s3_mount_error_object import BetaManagedAgentsS3MountErrorObject
from .beta_managed_agents_s3_not_found_error_object import BetaManagedAgentsS3NotFoundErrorObject
from .beta_managed_agents_s3_access_denied_error_object import BetaManagedAgentsS3AccessDeniedErrorObject
from .beta_managed_agents_working_directory_error_object import BetaManagedAgentsWorkingDirectoryErrorObject
from ...sessions.beta_managed_agents_unknown_error_object import BetaManagedAgentsUnknownErrorObject
from .beta_managed_agents_mount_path_conflict_error_object import BetaManagedAgentsMountPathConflictErrorObject
from ...sessions.beta_managed_agents_model_overloaded_error_object import BetaManagedAgentsModelOverloadedErrorObject
from ...sessions.beta_managed_agents_model_rate_limited_error_object import BetaManagedAgentsModelRateLimitedErrorObject
from ...sessions.beta_managed_agents_model_request_failed_error_object import (
    BetaManagedAgentsModelRequestFailedErrorObject,
)
from ...sessions.beta_managed_agents_mcp_connection_failed_error_object import (
    BetaManagedAgentsMCPConnectionFailedErrorObject,
)
from ...sessions.beta_managed_agents_tool_use_limit_reached_error_object import (
    BetaManagedAgentsToolUseLimitReachedErrorObject,
)
from ...sessions.beta_managed_agents_compaction_limit_reached_error_object import (
    BetaManagedAgentsCompactionLimitReachedErrorObject,
)
from ...sessions.beta_managed_agents_mcp_authentication_failed_error_object import (
    BetaManagedAgentsMCPAuthenticationFailedErrorObject,
)

__all__ = ["BetaManagedAgentsBedrockSessionErrorEvent", "Error"]

Error: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsUnknownErrorObject,
        BetaManagedAgentsModelOverloadedErrorObject,
        BetaManagedAgentsModelRateLimitedErrorObject,
        BetaManagedAgentsModelRequestFailedErrorObject,
        BetaManagedAgentsMCPConnectionFailedErrorObject,
        BetaManagedAgentsMCPAuthenticationFailedErrorObject,
        BetaManagedAgentsToolUseLimitReachedErrorObject,
        BetaManagedAgentsCompactionLimitReachedErrorObject,
        BetaManagedAgentsS3AccessDeniedErrorObject,
        BetaManagedAgentsS3NotFoundErrorObject,
        BetaManagedAgentsS3MountErrorObject,
        BetaManagedAgentsS3CopyErrorObject,
        BetaManagedAgentsMountPathConflictErrorObject,
        BetaManagedAgentsWorkingDirectoryErrorObject,
    ],
    UnionDiscriminator("type"),
]


class BetaManagedAgentsBedrockSessionErrorEvent(BaseModel):
    """An error event indicating a problem occurred during session execution."""

    id: str
    """Unique identifier for this event."""

    error: Error

    processed_at: datetime
    """Timestamp when the error occurred."""

    type: Literal["session.error"]
