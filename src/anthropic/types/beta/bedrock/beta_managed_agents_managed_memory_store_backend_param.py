from __future__ import annotations

from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaManagedAgentsManagedMemoryStoreBackendParam"]


class BetaManagedAgentsManagedMemoryStoreBackendParam(TypedDict, total=False):
    """The service manages the memories.

    You supply no S3 bucket, and nothing is mounted in the sandbox.
    """

    type: Required[Literal["managed"]]
