from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaConnectorToolPolicy"]


class BetaConnectorToolPolicy(BaseModel):
    """The most that members may allow for one tool, set by an owner.

    The `*` entry
    applies to tools without their own entry.
    """

    max_permission: Literal["allow", "ask", "blocked"]
    """
    The most a member may choose for the tool: `allow` (Claude calls it without
    asking), `ask` (the member approves each call) or `blocked` (the tool cannot be
    used).
    """

    tool_name: str
    """The tool's name, or `*` for the connector-wide default."""
