from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsS3ObjectResource"]


class BetaManagedAgentsS3ObjectResource(BaseModel):
    """One S3 object copied into the session's sandbox."""

    id: str
    """Unique identifier of the resource."""

    created_at: datetime
    """When the resource was created."""

    description: Optional[str] = None
    """What the file holds. Null if unset."""

    instructions: Optional[str] = None
    """How the agent should use the file. Null if unset."""

    mount_path: str
    """Full path of the copied file in the sandbox."""

    region: str
    """AWS Region of the bucket."""

    s3_uri: str
    """The S3 object, with `{session_id}` filled in."""

    type: Literal["s3_object"]

    updated_at: datetime
    """When the resource was last updated."""
