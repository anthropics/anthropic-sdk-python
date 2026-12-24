from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsSandboxPathResourceParams"]


class BetaManagedAgentsSandboxPathResourceParams(TypedDict, total=False):
    """A folder or file that the session's sandbox already holds.

    Nothing is mounted, and the path is not checked to exist. The session's agent must have the `read` tool enabled.
    """

    path: Required[str]
    """Absolute path of the folder or file.

    Up to 1024 printable ASCII characters, with no ".." segment and no template
    variable.
    """

    type: Required[Literal["sandbox_path"]]

    description: Optional[str]
    """What the path holds. Given to the model as context. Up to 1024 characters."""

    instructions: Optional[str]
    """How the agent should use the path.

    Given to the model as context. Up to 4096 characters.
    """

    is_output: Optional[bool]
    """Whether the agent writes finished work here.

    If true, the model is told to put finished work there. Defaults to false, which
    null also selects.
    """
