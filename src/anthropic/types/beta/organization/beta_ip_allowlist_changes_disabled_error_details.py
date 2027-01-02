from typing_extensions import Literal

from ...._models import BaseModel

__all__ = ["BetaIPAllowlistChangesDisabledErrorDetails"]


class BetaIPAllowlistChangesDisabledErrorDetails(BaseModel):
    """
    Anthropic sets this organization's IP allowlist, so only Anthropic support can change it.
    """

    error_code: Literal["ip_allowlist_changes_disabled"]
