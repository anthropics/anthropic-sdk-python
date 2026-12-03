from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaManagedAgentsPersonActor"]


class BetaManagedAgentsPersonActor(BaseModel):
    """A person who signed in through an identity provider."""

    issuer: str
    """The person's identity provider."""

    subject: str
    """The person's subject at that identity provider."""

    type: Literal["person_actor"]
