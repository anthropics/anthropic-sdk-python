from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsBedrockSessionListItemMemoryStoreResource"]


class BetaManagedAgentsBedrockSessionListItemMemoryStoreResource(BaseModel):
    """
    A memory store attached to a `session`, as the list of sessions on Amazon Bedrock returns it: the type tag and the two IDs only. Retrieve the session to read the resource's other fields.
    """

    id: str
    """Unique identifier of the resource."""

    memory_store_id: str
    """ID of the attached memory store (`memstore_...`)."""

    type: Literal["memory_store"]
