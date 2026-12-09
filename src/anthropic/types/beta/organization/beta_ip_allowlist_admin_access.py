from typing import Union
from typing_extensions import Annotated, TypeAlias

from ...._models import UnionDiscriminator
from .beta_ip_allowlist_admin_access_any_address import BetaIPAllowlistAdminAccessAnyAddress
from .beta_ip_allowlist_admin_access_listed_addresses_only import BetaIPAllowlistAdminAccessListedAddressesOnly

__all__ = ["BetaIPAllowlistAdminAccess"]

BetaIPAllowlistAdminAccess: TypeAlias = Annotated[
    Union[BetaIPAllowlistAdminAccessAnyAddress, BetaIPAllowlistAdminAccessListedAddressesOnly],
    UnionDiscriminator("type"),
]
