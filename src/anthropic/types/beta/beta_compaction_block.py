from typing import List, Union, Optional
from typing_extensions import Literal, Annotated, TypeAlias

from ..._models import BaseModel, UnionDiscriminator
from .beta_response_tool_removal_block import BetaResponseToolRemovalBlock
from .beta_response_tool_addition_block import BetaResponseToolAdditionBlock

__all__ = ["BetaCompactionBlock", "ToolChange"]

ToolChange: TypeAlias = Annotated[
    Union[BetaResponseToolAdditionBlock, BetaResponseToolRemovalBlock], UnionDiscriminator("type")
]


class BetaCompactionBlock(BaseModel):
    """A summary that stands in for the messages it summarizes.

    A block that carries a `signature` (the compact-2026-09-04 beta) never has
    null content. A block without a `signature` has null content when no
    summary was produced. A block with null content can be sent back as
    returned, and the server ignores it.
    """

    content: Optional[str] = None
    """The summary text, or null when no summary was produced.

    Never null on a block that carries a `signature`.
    """

    encrypted_content: Optional[str] = None
    """Opaque metadata from prior compaction, to be round-tripped verbatim"""

    type: Literal["compaction"]

    signature: Optional[str] = None
    """Signature over the summary, to be sent back with the block verbatim"""

    tool_changes: Optional[List[ToolChange]] = None
    """
    Under compact-2026-09-04, the `tool_addition` and `tool_removal` blocks that
    take the request's `tools` to the tool set in effect when the summarized
    messages end. Absent, never `[]`, when those messages held no tool block or the
    server did not record the changes. The request's `tools` then apply after the
    summary, and a caller that still needs the changes sends them itself in a
    `role: "system"` message after the block. Send the block back unchanged. `null`
    and `[]` sent back mean absent.
    """
