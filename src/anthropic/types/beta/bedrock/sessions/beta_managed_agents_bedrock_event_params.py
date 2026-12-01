from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .beta_managed_agents_bedrock_user_message_event_params import BetaManagedAgentsBedrockUserMessageEventParams
from ...sessions.beta_managed_agents_system_message_event_params import BetaManagedAgentsSystemMessageEventParams
from ...sessions.beta_managed_agents_user_interrupt_event_params import BetaManagedAgentsUserInterruptEventParams
from ...sessions.beta_managed_agents_user_tool_confirmation_event_params import (
    BetaManagedAgentsUserToolConfirmationEventParams,
)
from ...sessions.beta_managed_agents_user_custom_tool_result_event_params import (
    BetaManagedAgentsUserCustomToolResultEventParams,
)
from .beta_managed_agents_bedrock_user_mcp_elicitation_response_event_params import (
    BetaManagedAgentsBedrockUserMCPElicitationResponseEventParams,
)

__all__ = ["BetaManagedAgentsBedrockEventParams"]

BetaManagedAgentsBedrockEventParams: TypeAlias = Union[
    BetaManagedAgentsBedrockUserMessageEventParams,
    BetaManagedAgentsUserInterruptEventParams,
    BetaManagedAgentsUserToolConfirmationEventParams,
    BetaManagedAgentsUserCustomToolResultEventParams,
    BetaManagedAgentsSystemMessageEventParams,
    BetaManagedAgentsBedrockUserMCPElicitationResponseEventParams,
]
"""
Union type for event parameters that can be sent to a session on Amazon Bedrock.
"""
