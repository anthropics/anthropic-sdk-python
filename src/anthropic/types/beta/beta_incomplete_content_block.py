from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .beta_incomplete_text_block import BetaIncompleteTextBlock
from .beta_incomplete_thinking_block import BetaIncompleteThinkingBlock
from .beta_incomplete_tool_use_block import BetaIncompleteToolUseBlock
from .beta_incomplete_mcp_tool_use_block import BetaIncompleteMCPToolUseBlock
from .beta_incomplete_server_tool_use_block import BetaIncompleteServerToolUseBlock

__all__ = ["BetaIncompleteContentBlock"]

BetaIncompleteContentBlock: TypeAlias = Annotated[
    Union[
        BetaIncompleteTextBlock,
        BetaIncompleteThinkingBlock,
        BetaIncompleteToolUseBlock,
        BetaIncompleteServerToolUseBlock,
        BetaIncompleteMCPToolUseBlock,
    ],
    UnionDiscriminator("type"),
]
