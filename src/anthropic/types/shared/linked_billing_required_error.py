from typing_extensions import Literal

from ..._exceptions import PermissionDeniedError
from .linked_billing_required_error_details import LinkedBillingRequiredErrorDetails

__all__ = ["LinkedBillingRequiredError"]


class LinkedBillingRequiredError(PermissionDeniedError):
    """
    The organization can only send requests that are billed to a customer through Linked billing. This request doesn't bill a user profile, or it bills one that's linked to the organization itself. Set `billing_policy.bill_to` to `"user_profile"` and name the customer's user profile in the `anthropic-user-profile-id` header.
    """

    error_code: Literal["linked_billing_required"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: LinkedBillingRequiredErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
