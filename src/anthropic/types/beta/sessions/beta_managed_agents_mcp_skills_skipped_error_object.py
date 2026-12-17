from typing import Union
from typing_extensions import Literal, Annotated, TypeAlias

from ...._models import BaseModel, UnionDiscriminator
from .beta_managed_agents_retry_status_retrying import BetaManagedAgentsRetryStatusRetrying
from .beta_managed_agents_retry_status_terminal import BetaManagedAgentsRetryStatusTerminal
from .beta_managed_agents_retry_status_exhausted import BetaManagedAgentsRetryStatusExhausted

__all__ = ["BetaManagedAgentsMCPSkillsSkippedErrorObject", "RetryStatus"]

RetryStatus: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsRetryStatusRetrying,
        BetaManagedAgentsRetryStatusExhausted,
        BetaManagedAgentsRetryStatusTerminal,
    ],
    UnionDiscriminator("type"),
]
"""What the client should do next."""


class BetaManagedAgentsMCPSkillsSkippedErrorObject(BaseModel):
    """The agent is missing some or all of an MCP server's skills.

    The server's tools aren't affected.
    """

    mcp_server_name: str
    """Name of the MCP server whose skills were skipped."""

    message: str
    """Human-readable error description."""

    retry_status: RetryStatus
    """What the client should do next."""

    type: Literal["mcp_skills_skipped_error"]
