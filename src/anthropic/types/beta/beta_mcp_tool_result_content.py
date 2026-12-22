from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .beta_text_block import BetaTextBlock
from .beta_mcp_tool_result_image_block import BetaMCPToolResultImageBlock

__all__ = ["BetaMCPToolResultContent"]

BetaMCPToolResultContent: TypeAlias = Annotated[
    Union[BetaTextBlock, BetaMCPToolResultImageBlock], UnionDiscriminator("type")
]
