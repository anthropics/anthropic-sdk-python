from typing import Union
from typing_extensions import Annotated, TypeAlias

from ....._models import UnionDiscriminator
from .beta_managed_agents_bedrock_user_message_event import BetaManagedAgentsBedrockUserMessageEvent
from .beta_managed_agents_bedrock_user_interrupt_event import BetaManagedAgentsBedrockUserInterruptEvent
from ..beta_managed_agents_bedrock_system_message_event import BetaManagedAgentsBedrockSystemMessageEvent
from .beta_managed_agents_bedrock_user_tool_confirmation_event import BetaManagedAgentsBedrockUserToolConfirmationEvent
from .beta_managed_agents_bedrock_user_custom_tool_result_event import BetaManagedAgentsBedrockUserCustomToolResultEvent
from .beta_managed_agents_bedrock_user_mcp_elicitation_response_event import (
    BetaManagedAgentsBedrockUserMCPElicitationResponseEvent,
)

__all__ = ["BetaManagedAgentsBedrockInputEvent"]

BetaManagedAgentsBedrockInputEvent: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsBedrockUserMessageEvent,
        BetaManagedAgentsBedrockUserInterruptEvent,
        BetaManagedAgentsBedrockUserToolConfirmationEvent,
        BetaManagedAgentsBedrockUserCustomToolResultEvent,
        BetaManagedAgentsBedrockSystemMessageEvent,
        BetaManagedAgentsBedrockUserMCPElicitationResponseEvent,
    ],
    UnionDiscriminator("type"),
]
"""
Union type for events that can be sent to a session on Amazon Bedrock, as the server returns them.
"""
