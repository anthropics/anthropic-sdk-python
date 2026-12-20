from __future__ import annotations

from typing import Iterable
from typing_extensions import Literal, Required, TypedDict

from .beta_managed_agents_bedrock_user_content_block_param import BetaManagedAgentsBedrockUserContentBlockParam

__all__ = ["BetaManagedAgentsBedrockUserMessageEventParams"]


class BetaManagedAgentsBedrockUserMessageEventParams(TypedDict, total=False):
    """Parameters for sending a user message to the session."""

    content: Required[Iterable[BetaManagedAgentsBedrockUserContentBlockParam]]
    """Array of content blocks for the user message."""

    type: Required[Literal["user.message"]]
