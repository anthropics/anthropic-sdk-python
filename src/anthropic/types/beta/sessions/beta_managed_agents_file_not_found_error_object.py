from typing import Union, Optional
from typing_extensions import Literal, Annotated, TypeAlias

from ...._models import BaseModel, UnionDiscriminator
from .beta_managed_agents_retry_status_retrying import BetaManagedAgentsRetryStatusRetrying
from .beta_managed_agents_retry_status_terminal import BetaManagedAgentsRetryStatusTerminal
from .beta_managed_agents_retry_status_exhausted import BetaManagedAgentsRetryStatusExhausted

__all__ = ["BetaManagedAgentsFileNotFoundErrorObject", "RetryStatus"]

RetryStatus: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsRetryStatusRetrying,
        BetaManagedAgentsRetryStatusExhausted,
        BetaManagedAgentsRetryStatusTerminal,
    ],
    UnionDiscriminator("type"),
]
"""What the client should do next.

Always `retrying`: the session keeps running without the content block.
"""


class BetaManagedAgentsFileNotFoundErrorObject(BaseModel):
    """
    The agent went on without an image or document, because its File no longer exists or the session cannot access it.
    """

    content_index: Optional[int] = None
    """The block's zero-based position in that event's `content`.

    Null when the position is not known.
    """

    event_id: Optional[str] = None
    """The `id` of the event whose `content` holds the block.

    Null when the event is not known.
    """

    message: str
    """Human-readable error description."""

    retry_status: RetryStatus
    """What the client should do next.

    Always `retrying`: the session keeps running without the content block.
    """

    type: Literal["file_not_found_error"]
