from __future__ import annotations

from typing import List
from typing_extensions import TypedDict

from ...anthropic_beta_param import AnthropicBetaParam

__all__ = ["ConnectorRequestDenyParams"]


class ConnectorRequestDenyParams(TypedDict, total=False):
    block: bool
    """
    Also set a Connector Request Block on the connector, so that members can no
    longer ask for it. Defaults to `false`.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send `ce-connectors-2026-09-16` in this
    header.
    """
