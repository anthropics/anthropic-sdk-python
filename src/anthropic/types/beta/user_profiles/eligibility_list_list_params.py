from __future__ import annotations

from typing import List
from typing_extensions import Required, TypedDict

from ...anthropic_beta_param import AnthropicBetaParam

__all__ = ["EligibilityListListParams"]


class EligibilityListListParams(TypedDict, total=False):
    policy: Required[str]
    """The policy attestation key that names the list.

    A value that names no list returns no versions.
    """

    limit: int
    """The maximum number of versions to return, from 1 to 1000. Defaults to 20."""

    page: str
    """
    The cursor for the page to return, taken from `next_page` in a previous
    response.

    Leave it out to get the first page.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send
    `platform-efs-attestation-2026-11-05` in this header.
    """

    workspace_id: str
    """Optional header to select the Workspace for this request.

    The value is a Workspace ID (for example, `wrkspc_011CZkZaBF1tNoB5wlCeusgy`).

    Only needed for credentials that can act on more than one Workspace. A
    credential that belongs to a specific Workspace may omit it; if sent, it must
    match that Workspace.
    """
