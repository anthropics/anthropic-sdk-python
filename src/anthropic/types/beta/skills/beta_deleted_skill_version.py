from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaDeletedSkillVersion"]


class BetaDeletedSkillVersion(BaseModel):
    id: str
    """Deprecated: Use `skill_version_id` instead; `id` always has the same value.

    Unique identifier for this Skill Version. The id addresses the version in paths
    and pins it in references.
    """

    skill_version_id: str
    """ID of the deleted Skill Version."""

    type: Literal["skill_version_deleted"]
    """Deleted object type.

    For Skill Versions, this is always `"skill_version_deleted"`.
    """
