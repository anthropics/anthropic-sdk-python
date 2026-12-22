from typing import Optional
from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaAnalyticsReportUserActor"]


class BetaAnalyticsReportUserActor(BaseModel):
    deleted: bool
    """
    True when the account has been deleted, or when the user is no longer a member
    of the organization or its associated organizations (for example, their
    membership was removed or they were deprovisioned via your identity provider).
    `email_address` and `name` follow the rules described on those fields. The
    `user_id` is still populated for reconciliation.
    """

    email_address: Optional[str] = None
    """
    The user's current email address, including for most users who are no longer
    members of the organization. Null when the account has been deleted and for
    system-minted service accounts. Can also be withheld (null) for a user who is no
    longer a member.
    """

    name: Optional[str] = None
    """The user's current full name.

    `"Deleted User"` when the account has been deleted, or when the user is no
    longer a member and the organization hides removed users' names. Otherwise null
    when the user has not set one, or when `email_address` is withheld.
    """

    type: Literal["user_actor"]
    """Actor type. Always `"user_actor"`."""

    user_id: str
    """Tagged user ID."""
