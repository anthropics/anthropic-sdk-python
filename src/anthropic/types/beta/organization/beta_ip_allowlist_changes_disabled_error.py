from typing_extensions import Literal

from ...._exceptions import PermissionDeniedError
from .beta_ip_allowlist_changes_disabled_error_details import BetaIPAllowlistChangesDisabledErrorDetails

__all__ = ["BetaIPAllowlistChangesDisabledError"]


class BetaIPAllowlistChangesDisabledError(PermissionDeniedError):
    """
    Anthropic sets this organization's IP allowlist, so only Anthropic support can change it.
    """

    error_code: Literal["ip_allowlist_changes_disabled"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: BetaIPAllowlistChangesDisabledErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
