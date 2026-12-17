from __future__ import annotations

from typing import Dict, List, Optional
from typing_extensions import Required, TypedDict

from .....anthropic_beta_param import AnthropicBetaParam

__all__ = ["RBACGroupDefaultUpdateParams"]


class RBACGroupDefaultUpdateParams(TypedDict, total=False):
    settings: Required[Optional[Dict[str, object]]]
    """The whole settings document, a JSON object of Claude Code managed settings.

    It replaces any stored document, or `null` clears the default settings. At most
    1 MiB, measured as compact JSON with non-ASCII characters written as Unicode
    escapes.
    """

    betas: List[AnthropicBetaParam]
    """
    This endpoint is in beta: requests must send
    `ce-claude-code-managed-settings-2026-10-06` in this header.
    """
