from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .beta_pause_stop_details import BetaPauseStopDetails
from .beta_refusal_stop_details import BetaRefusalStopDetails
from .beta_end_turn_stop_details import BetaEndTurnStopDetails
from .beta_tool_use_stop_details import BetaToolUseStopDetails
from .beta_compaction_stop_details import BetaCompactionStopDetails
from .beta_max_tokens_stop_details import BetaMaxTokensStopDetails
from .beta_stop_sequence_stop_details import BetaStopSequenceStopDetails
from .beta_server_timeout_stop_details import BetaServerTimeoutStopDetails
from .beta_schema_enforcement_failed_stop_details import BetaSchemaEnforcementFailedStopDetails
from .beta_model_context_window_exceeded_stop_details import BetaModelContextWindowExceededStopDetails

__all__ = ["BetaStopDetails"]

BetaStopDetails: TypeAlias = Annotated[
    Union[
        BetaRefusalStopDetails,
        BetaPauseStopDetails,
        BetaMaxTokensStopDetails,
        BetaServerTimeoutStopDetails,
        BetaEndTurnStopDetails,
        BetaToolUseStopDetails,
        BetaStopSequenceStopDetails,
        BetaCompactionStopDetails,
        BetaModelContextWindowExceededStopDetails,
        BetaSchemaEnforcementFailedStopDetails,
    ],
    UnionDiscriminator("type"),
]
