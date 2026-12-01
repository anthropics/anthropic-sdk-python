from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsSandboxPathSkillParams"]


class BetaManagedAgentsSandboxPathSkillParams(TypedDict, total=False):
    """A folder in the session's sandbox that contains skills.

    The session's agent must have the `read` tool enabled.
    """

    path: Required[str]
    """Absolute path of the folder.

    Up to 1024 printable ASCII characters, with no ".." segment and no template
    variable. Not `/mnt/memory` or anything under it, because sessions write there.
    """

    type: Required[Literal["sandbox_path"]]
