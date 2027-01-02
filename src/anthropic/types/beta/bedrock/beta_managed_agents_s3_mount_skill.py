from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsS3MountSkill"]


class BetaManagedAgentsS3MountSkill(BaseModel):
    """An S3 folder that contains skills, as returned in API responses."""

    mount_path: str
    """Where the folder is mounted in the sandbox."""

    region: str
    """AWS Region of the bucket."""

    s3_uri: str
    """The S3 folder, with exactly one trailing `/`.

    `{session_id}` is returned as written.
    """

    type: Literal["s3_mount"]
