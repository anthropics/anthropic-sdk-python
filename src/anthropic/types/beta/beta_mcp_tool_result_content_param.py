from __future__ import annotations

from typing import Union
from typing_extensions import TypeAlias

from .beta_text_block_param import BetaTextBlockParam
from .beta_mcp_tool_result_image_block_param import BetaMCPToolResultImageBlockParam

__all__ = ["BetaMCPToolResultContentParam"]

BetaMCPToolResultContentParam: TypeAlias = Union[BetaTextBlockParam, BetaMCPToolResultImageBlockParam]
