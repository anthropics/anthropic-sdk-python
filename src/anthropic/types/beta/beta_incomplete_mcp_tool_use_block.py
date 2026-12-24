from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaIncompleteMCPToolUseBlock"]


class BetaIncompleteMCPToolUseBlock(BaseModel):
    name: str

    partial_json: str
    """The input so far. It can be empty, and it can be invalid JSON."""

    server_name: str

    tool_use_id: str

    type: Literal["incomplete_mcp_tool_use"]
