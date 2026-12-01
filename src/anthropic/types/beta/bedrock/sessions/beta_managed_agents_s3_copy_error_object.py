from typing import Union, Optional
from typing_extensions import Literal, Annotated, TypeAlias

from ....._models import BaseModel, UnionDiscriminator
from ...sessions.beta_managed_agents_retry_status_retrying import BetaManagedAgentsRetryStatusRetrying
from ...sessions.beta_managed_agents_retry_status_terminal import BetaManagedAgentsRetryStatusTerminal
from ...sessions.beta_managed_agents_retry_status_exhausted import BetaManagedAgentsRetryStatusExhausted

__all__ = ["BetaManagedAgentsS3CopyErrorObject", "RetryStatus"]

RetryStatus: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsRetryStatusRetrying,
        BetaManagedAgentsRetryStatusExhausted,
        BetaManagedAgentsRetryStatusTerminal,
    ],
    UnionDiscriminator("type"),
]
"""What the client should do next.

Always `exhausted`. Fix the cause before trying again. This error can end a running turn with the stop reason `retries_exhausted`. To retry, send a new message, which tries the mounts and copies again. Messages the session already accepted are kept, so do not send them again. If the session is already idle, it keeps its stop reason, and no `session.status_idle` event follows.
"""


class BetaManagedAgentsS3CopyErrorObject(BaseModel):
    """A copy failed, and no more specific error type describes the cause.

    An object over the `s3_object` size limits is one such cause. No tool runs in the sandbox until it starts successfully.
    """

    message: str
    """Human-readable error description."""

    path: Optional[str] = None
    """The `mount_path` of the entry that failed.

    Null when it could not be identified.
    """

    retry_status: RetryStatus
    """What the client should do next.

    Always `exhausted`. Fix the cause before trying again. This error can end a
    running turn with the stop reason `retries_exhausted`. To retry, send a new
    message, which tries the mounts and copies again. Messages the session already
    accepted are kept, so do not send them again. If the session is already idle, it
    keeps its stop reason, and no `session.status_idle` event follows.
    """

    type: Literal["s3_copy_error"]
