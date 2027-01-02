from typing import Optional
from typing_extensions import Literal

from ..._models import BaseModel
from .beta_tool_use_caller import BetaToolUseCaller

__all__ = ["BetaIncompleteServerToolUseBlock"]


class BetaIncompleteServerToolUseBlock(BaseModel):
    name: str

    partial_json: str
    """The input so far. It can be empty, and it can be invalid JSON."""

    tool_use_id: str

    type: Literal["incomplete_server_tool_use"]

    caller: Optional[BetaToolUseCaller] = None
    """
    Which party invoked the tool call: the model directly, or a server tool on its
    behalf.
    """
