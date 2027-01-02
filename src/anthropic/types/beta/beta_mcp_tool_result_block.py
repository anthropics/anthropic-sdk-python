from typing import List, Union
from typing_extensions import Literal

from ..._models import BaseModel
from .beta_mcp_tool_result_content import BetaMCPToolResultContent

__all__ = ["BetaMCPToolResultBlock"]


class BetaMCPToolResultBlock(BaseModel):
    content: Union[str, List[BetaMCPToolResultContent]]

    is_error: bool

    tool_use_id: str

    type: Literal["mcp_tool_result"]
