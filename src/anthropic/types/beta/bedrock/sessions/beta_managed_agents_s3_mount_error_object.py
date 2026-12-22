from typing import Union, Optional
from typing_extensions import Literal, Annotated, TypeAlias

from ....._models import BaseModel, UnionDiscriminator
from ...sessions.beta_managed_agents_retry_status_retrying import BetaManagedAgentsRetryStatusRetrying
from ...sessions.beta_managed_agents_retry_status_terminal import BetaManagedAgentsRetryStatusTerminal
from ...sessions.beta_managed_agents_retry_status_exhausted import BetaManagedAgentsRetryStatusExhausted

__all__ = ["BetaManagedAgentsS3MountErrorObject", "RetryStatus"]

RetryStatus: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsRetryStatusRetrying,
        BetaManagedAgentsRetryStatusExhausted,
        BetaManagedAgentsRetryStatusTerminal,
    ],
    UnionDiscriminator("type"),
]
"""What the client should do next.

Always `exhausted`. Fix the cause, if there is one, before trying again. This error can end a running turn with the stop reason `retries_exhausted`. To retry, send a new message, which tries the mounts and copies again. Messages the session already accepted are kept, so do not send them again. If the session is already idle, it keeps its stop reason, and no `session.status_idle` event follows. If the sandbox stopped while a tool call was running and the retry fails too, create a new session.
"""


class BetaManagedAgentsS3MountErrorObject(BaseModel):
    """A mount failed, and no more specific error type describes the cause.

    It can also be sent, with a null `path`, when the sandbox is not ready in time. No tool runs in the sandbox until it starts successfully.
    """

    message: str
    """Human-readable error description."""

    path: Optional[str] = None
    """The `mount_path` of the entry that failed.

    Null when it could not be identified.
    """

    retry_status: RetryStatus
    """What the client should do next.

    Always `exhausted`. Fix the cause, if there is one, before trying again. This
    error can end a running turn with the stop reason `retries_exhausted`. To retry,
    send a new message, which tries the mounts and copies again. Messages the
    session already accepted are kept, so do not send them again. If the session is
    already idle, it keeps its stop reason, and no `session.status_idle` event
    follows. If the sandbox stopped while a tool call was running and the retry
    fails too, create a new session.
    """

    type: Literal["s3_mount_error"]
