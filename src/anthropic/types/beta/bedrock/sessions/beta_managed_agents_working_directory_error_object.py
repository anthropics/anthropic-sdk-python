from typing import Union, Optional
from typing_extensions import Literal, Annotated, TypeAlias

from ....._models import BaseModel, UnionDiscriminator
from ...sessions.beta_managed_agents_retry_status_retrying import BetaManagedAgentsRetryStatusRetrying
from ...sessions.beta_managed_agents_retry_status_terminal import BetaManagedAgentsRetryStatusTerminal
from ...sessions.beta_managed_agents_retry_status_exhausted import BetaManagedAgentsRetryStatusExhausted

__all__ = ["BetaManagedAgentsWorkingDirectoryErrorObject", "RetryStatus"]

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


class BetaManagedAgentsWorkingDirectoryErrorObject(BaseModel):
    """
    `working_directory` does not exist, and the user the session's tools run as may not create it. A retry cannot clear it: create a new session with another path, or change the sandbox.
    """

    message: str
    """Human-readable error description."""

    path: Optional[str] = None
    """The session's `working_directory`. Null when it could not be identified."""

    retry_status: RetryStatus
    """What the client should do next.

    Always `exhausted`. Create a new session with another path, or change the
    sandbox. This error can end a running turn with the stop reason
    `retries_exhausted`. If the session is already idle, it keeps its stop reason,
    and no `session.status_idle` event follows.
    """

    type: Literal["working_directory_error"]
