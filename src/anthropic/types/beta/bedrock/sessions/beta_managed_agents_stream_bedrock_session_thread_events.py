from typing import Union
from typing_extensions import Annotated, TypeAlias

from ....._models import UnionDiscriminator
from ...beta_managed_agents_delta_event import BetaManagedAgentsDeltaEvent
from ...beta_managed_agents_start_event import BetaManagedAgentsStartEvent
from ...beta_managed_agents_session_usage_event import BetaManagedAgentsSessionUsageEvent
from ...beta_managed_agents_user_tool_result_event import BetaManagedAgentsUserToolResultEvent
from .beta_managed_agents_bedrock_user_message_event import BetaManagedAgentsBedrockUserMessageEvent
from .beta_managed_agents_bedrock_session_error_event import BetaManagedAgentsBedrockSessionErrorEvent
from .beta_managed_agents_bedrock_user_interrupt_event import BetaManagedAgentsBedrockUserInterruptEvent
from ..beta_managed_agents_bedrock_system_message_event import BetaManagedAgentsBedrockSystemMessageEvent
from ...sessions.beta_managed_agents_agent_message_event import BetaManagedAgentsAgentMessageEvent
from ..beta_managed_agents_bedrock_session_updated_event import BetaManagedAgentsBedrockSessionUpdatedEvent
from ...sessions.beta_managed_agents_agent_thinking_event import BetaManagedAgentsAgentThinkingEvent
from ...sessions.beta_managed_agents_agent_tool_use_event import BetaManagedAgentsAgentToolUseEvent
from .beta_managed_agents_bedrock_agent_tool_result_event import BetaManagedAgentsBedrockAgentToolResultEvent
from ...sessions.beta_managed_agents_session_deleted_event import BetaManagedAgentsSessionDeletedEvent
from .beta_managed_agents_bedrock_user_define_outcome_event import BetaManagedAgentsBedrockUserDefineOutcomeEvent
from ...sessions.beta_managed_agents_agent_mcp_tool_use_event import BetaManagedAgentsAgentMCPToolUseEvent
from .beta_managed_agents_bedrock_agent_mcp_elicitation_event import BetaManagedAgentsBedrockAgentMCPElicitationEvent
from .beta_managed_agents_bedrock_agent_mcp_tool_result_event import BetaManagedAgentsBedrockAgentMCPToolResultEvent
from ...sessions.beta_managed_agents_session_status_idle_event import BetaManagedAgentsSessionStatusIdleEvent
from .beta_managed_agents_bedrock_user_tool_confirmation_event import BetaManagedAgentsBedrockUserToolConfirmationEvent
from .beta_managed_agents_bedrock_user_custom_tool_result_event import BetaManagedAgentsBedrockUserCustomToolResultEvent
from ...sessions.beta_managed_agents_agent_custom_tool_use_event import BetaManagedAgentsAgentCustomToolUseEvent
from ...sessions.beta_managed_agents_session_status_running_event import BetaManagedAgentsSessionStatusRunningEvent
from ...sessions.beta_managed_agents_session_thread_created_event import BetaManagedAgentsSessionThreadCreatedEvent
from ...sessions.beta_managed_agents_span_model_request_end_event import BetaManagedAgentsSpanModelRequestEndEvent
from ...sessions.beta_managed_agents_span_model_request_start_event import BetaManagedAgentsSpanModelRequestStartEvent
from ...sessions.beta_managed_agents_agent_thread_message_sent_event import BetaManagedAgentsAgentThreadMessageSentEvent
from ...sessions.beta_managed_agents_session_status_terminated_event import (
    BetaManagedAgentsSessionStatusTerminatedEvent,
)
from ...sessions.beta_managed_agents_session_status_rescheduled_event import (
    BetaManagedAgentsSessionStatusRescheduledEvent,
)
from ...sessions.beta_managed_agents_session_thread_status_idle_event import (
    BetaManagedAgentsSessionThreadStatusIdleEvent,
)
from .beta_managed_agents_bedrock_user_mcp_elicitation_response_event import (
    BetaManagedAgentsBedrockUserMCPElicitationResponseEvent,
)
from ...sessions.beta_managed_agents_span_outcome_evaluation_end_event import (
    BetaManagedAgentsSpanOutcomeEvaluationEndEvent,
)
from ...sessions.beta_managed_agents_agent_thread_message_received_event import (
    BetaManagedAgentsAgentThreadMessageReceivedEvent,
)
from ...sessions.beta_managed_agents_session_thread_status_running_event import (
    BetaManagedAgentsSessionThreadStatusRunningEvent,
)
from ...sessions.beta_managed_agents_span_outcome_evaluation_start_event import (
    BetaManagedAgentsSpanOutcomeEvaluationStartEvent,
)
from ...sessions.beta_managed_agents_agent_thread_context_compacted_event import (
    BetaManagedAgentsAgentThreadContextCompactedEvent,
)
from ...sessions.beta_managed_agents_span_outcome_evaluation_ongoing_event import (
    BetaManagedAgentsSpanOutcomeEvaluationOngoingEvent,
)
from ...sessions.beta_managed_agents_session_thread_status_terminated_event import (
    BetaManagedAgentsSessionThreadStatusTerminatedEvent,
)
from ...sessions.beta_managed_agents_session_thread_status_rescheduled_event import (
    BetaManagedAgentsSessionThreadStatusRescheduledEvent,
)

__all__ = ["BetaManagedAgentsStreamBedrockSessionThreadEvents"]

BetaManagedAgentsStreamBedrockSessionThreadEvents: TypeAlias = Annotated[
    Union[
        BetaManagedAgentsBedrockUserMessageEvent,
        BetaManagedAgentsBedrockUserInterruptEvent,
        BetaManagedAgentsBedrockUserToolConfirmationEvent,
        BetaManagedAgentsBedrockUserCustomToolResultEvent,
        BetaManagedAgentsBedrockUserDefineOutcomeEvent,
        BetaManagedAgentsUserToolResultEvent,
        BetaManagedAgentsBedrockSystemMessageEvent,
        BetaManagedAgentsAgentCustomToolUseEvent,
        BetaManagedAgentsAgentMessageEvent,
        BetaManagedAgentsAgentThinkingEvent,
        BetaManagedAgentsAgentMCPToolUseEvent,
        BetaManagedAgentsBedrockAgentMCPToolResultEvent,
        BetaManagedAgentsAgentToolUseEvent,
        BetaManagedAgentsBedrockAgentToolResultEvent,
        BetaManagedAgentsAgentThreadMessageReceivedEvent,
        BetaManagedAgentsAgentThreadMessageSentEvent,
        BetaManagedAgentsAgentThreadContextCompactedEvent,
        BetaManagedAgentsBedrockSessionErrorEvent,
        BetaManagedAgentsSessionStatusRescheduledEvent,
        BetaManagedAgentsSessionStatusRunningEvent,
        BetaManagedAgentsSessionStatusIdleEvent,
        BetaManagedAgentsSessionStatusTerminatedEvent,
        BetaManagedAgentsSessionThreadCreatedEvent,
        BetaManagedAgentsSessionThreadStatusRunningEvent,
        BetaManagedAgentsSessionThreadStatusIdleEvent,
        BetaManagedAgentsSessionThreadStatusTerminatedEvent,
        BetaManagedAgentsSessionThreadStatusRescheduledEvent,
        BetaManagedAgentsBedrockSessionUpdatedEvent,
        BetaManagedAgentsSessionDeletedEvent,
        BetaManagedAgentsSessionUsageEvent,
        BetaManagedAgentsBedrockAgentMCPElicitationEvent,
        BetaManagedAgentsBedrockUserMCPElicitationResponseEvent,
        BetaManagedAgentsSpanModelRequestStartEvent,
        BetaManagedAgentsSpanModelRequestEndEvent,
        BetaManagedAgentsSpanOutcomeEvaluationStartEvent,
        BetaManagedAgentsSpanOutcomeEvaluationOngoingEvent,
        BetaManagedAgentsSpanOutcomeEvaluationEndEvent,
        BetaManagedAgentsStartEvent,
        BetaManagedAgentsDeltaEvent,
    ],
    UnionDiscriminator("type"),
]
"""Server-sent event in a single thread's stream."""
