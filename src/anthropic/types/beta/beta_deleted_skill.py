from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaDeletedSkill"]


class BetaDeletedSkill(BaseModel):
    id: str
    """Deprecated: Use `skill_id` instead; `id` always has the same value.

    Unique identifier for the skill.

    The format and length of IDs may change over time.
    """

    skill_id: str
    """ID of the deleted Skill."""

    type: Literal["skill_deleted"]
    """Deleted object type.

    For Skills, this is always `"skill_deleted"`.
    """
