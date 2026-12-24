from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaClaudeTagBundle"]


class BetaClaudeTagBundle(BaseModel):
    """
    A named set of access that Claude can use in a Slack channel or a Slack workspace: connectors, Plugins, repositories, credentials, and domains. You can create and edit a Bundle in claude.ai or through this API. You can change its connectors or delete the Bundle only in claude.ai.
    """

    id: str
    """The Bundle's identifier. Starts with `capp_`."""

    created_at: datetime
    """Time the Bundle was created."""

    description: Optional[str] = None
    """What the Bundle is for. Null when it has none."""

    display_name: str
    """The Bundle's name. Always set."""

    instructions: Optional[str] = None
    """
    Instructions for Claude, added to the instructions of every session that can use
    the Bundle. Null when it has none.
    """

    type: Literal["bundle"]

    updated_at: datetime
    """Time of the last change to the Bundle."""
