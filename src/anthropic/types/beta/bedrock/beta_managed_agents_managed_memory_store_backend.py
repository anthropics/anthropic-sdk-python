from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsManagedMemoryStoreBackend"]


class BetaManagedAgentsManagedMemoryStoreBackend(BaseModel):
    """The service manages the memories.

    You supply no S3 bucket, and nothing is mounted in the sandbox.
    """

    type: Literal["managed"]
