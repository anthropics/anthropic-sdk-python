from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsS3MountResource"]


class BetaManagedAgentsS3MountResource(BaseModel):
    """An S3 folder mounted into the session's sandbox."""

    id: str
    """Unique identifier of the resource."""

    created_at: datetime
    """When the resource was created."""

    description: Optional[str] = None
    """What the folder holds. Null if unset."""

    instructions: Optional[str] = None
    """How the agent should use the folder. Null if unset."""

    is_output: bool
    """Whether the agent writes finished work here."""

    mount_as: Literal["read_write", "read_only"]
    """
    The mode the folder is mounted in each time the sandbox starts, as set when the
    session was created. It does not report the folder's current mode.
    """

    mount_path: str
    """Where the folder is mounted in the sandbox."""

    region: str
    """AWS Region of the bucket."""

    s3_uri: str
    """The S3 folder, with `{session_id}` filled in and exactly one trailing `/`."""

    type: Literal["s3_mount"]

    updated_at: datetime
    """When the resource was last updated."""
