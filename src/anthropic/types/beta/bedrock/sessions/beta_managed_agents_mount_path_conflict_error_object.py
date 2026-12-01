from typing import Union, Optional
from typing_extensions import Literal, Annotated, TypeAlias

from ....._models import BaseModel, UnionDiscriminator
from ...sessions.beta_managed_agents_retry_status_retrying import BetaManagedAgentsRetryStatusRetrying
from ...sessions.beta_managed_agents_retry_status_terminal import BetaManagedAgentsRetryStatusTerminal
from ...sessions.beta_managed_agents_retry_status_exhausted import BetaManagedAgentsRetryStatusExhausted

__all__ = ["BetaManagedAgentsMountPathConflictErrorObject", "RetryStatus"]

RetryStatus: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsRetryStatusRetrying,
        BetaManagedAgentsRetryStatusExhausted,
        BetaManagedAgentsRetryStatusTerminal,
    ],
    UnionDiscriminator("type"),
]
"""What the client should do next.

Always `exhausted`. Create a new session with another path, or change the sandbox. This error can end a running turn with the stop reason `retries_exhausted`. If the session is already idle, it keeps its stop reason, and no `session.status_idle` event follows.
"""


class BetaManagedAgentsMountPathConflictErrorObject(BaseModel):
    """
    The `mount_path` of an `s3_mount` or `s3_object` is at, above, or under a mount the sandbox already holds. An `s3_object` under storage kept for this session alone, such as AgentCore session storage, is not a conflict. A retry cannot clear the conflict: create a new session with another path, or change the sandbox.
    """

    message: str
    """Human-readable error description."""

    path: Optional[str] = None
    """The `mount_path` of the entry that failed.

    Null when it could not be identified.
    """

    retry_status: RetryStatus
    """What the client should do next.

    Always `exhausted`. Create a new session with another path, or change the
    sandbox. This error can end a running turn with the stop reason
    `retries_exhausted`. If the session is already idle, it keeps its stop reason,
    and no `session.status_idle` event follows.
    """

    type: Literal["mount_path_conflict_error"]
