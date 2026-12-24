from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaClaudeTagDeletedSlackChannel"]


class BetaClaudeTagDeletedSlackChannel(BaseModel):
    """Confirms that a Slack channel was removed from Claude Tag."""

    id: str
    """Deprecated: Use `slack_channel_id` instead.

    It always has the same value as `id`. The removed channel's identifier.
    """

    slack_channel_id: str
    """The removed channel's identifier, starting with `slch_`."""

    type: Literal["slack_channel_deleted"]
