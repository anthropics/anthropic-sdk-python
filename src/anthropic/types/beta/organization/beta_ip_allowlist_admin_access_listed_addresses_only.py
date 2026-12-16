from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaIPAllowlistAdminAccessListedAddressesOnly"]


class BetaIPAllowlistAdminAccessListedAddressesOnly(BaseModel):
    """People who manage the list must open its settings page from a listed address."""

    type: Literal["listed_addresses_only"]
