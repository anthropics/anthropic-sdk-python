from typing import Dict
from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaProjectTags"]


class BetaProjectTags(BaseModel):
    """A project's tags."""

    claude_project_id: str
    """The project's ID. Treat it as an opaque string."""

    tags: Dict[str, str]
    """The project's tags.

    Each name is a tag key's `key`, and each value is the project's value for that
    key. Archived keys are included. A key with no value is absent, and the object
    is empty when the project has no tags.
    """

    type: Literal["project_tags"]
    """Object type. Always `project_tags`."""
