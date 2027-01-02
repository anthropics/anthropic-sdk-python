from __future__ import annotations

from typing import List
from typing_extensions import Required, TypedDict

from ...._types import SequenceNotStr
from ...anthropic_beta_param import AnthropicBetaParam

__all__ = ["IPAllowlistUpdateParams"]


class IPAllowlistUpdateParams(TypedDict, total=False):
    ip_ranges: Required[SequenceNotStr[str]]
    """
    Every range the list should hold, each an IPv4 or IPv6 range in CIDR notation or
    a single address. The response returns each range in a normalized form, so
    `10.0.0.5/24` becomes `10.0.0.0/24`.
    """

    ip_ranges_version: Required[str]
    """The `ip_ranges_version` from the read or replace this change is based on."""

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `admin-ip-allowlist-2026-10-22` in
    this header.
    """
