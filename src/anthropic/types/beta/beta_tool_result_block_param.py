from __future__ import annotations

from typing import Union, Iterable, Optional
from typing_extensions import Literal, Required, TypeAlias, TypedDict

from .beta_text_block_param import BetaTextBlockParam
from .beta_image_block_param import BetaImageBlockParam
from .beta_browser_state_block_param import BetaBrowserStateBlockParam
from .beta_search_result_block_param import BetaSearchResultBlockParam
from .beta_tool_reference_block_param import BetaToolReferenceBlockParam
from .beta_request_document_block_param import BetaRequestDocumentBlockParam
from .beta_cache_control_ephemeral_param import BetaCacheControlEphemeralParam

__all__ = ["BetaToolResultBlockParam", "Content"]

Content: TypeAlias = Union[
    BetaTextBlockParam,
    BetaImageBlockParam,
    BetaSearchResultBlockParam,
    BetaRequestDocumentBlockParam,
    BetaToolReferenceBlockParam,
    BetaBrowserStateBlockParam,
]


class BetaToolResultBlockParam(TypedDict, total=False):
    tool_use_id: Required[str]

    type: Required[Literal["tool_result"]]

    cache_control: Optional[BetaCacheControlEphemeralParam]
    """Create a cache control breakpoint at this content block."""

    content: Union[str, Iterable[Content]]

    is_error: bool

    status: Literal["running", "completed", "failed"]
    """The state of the tool call after this result.

    `running` keeps the call open, so that later `user` messages can send more
    results for it. `running` works only for a call to a custom tool that the
    request defines, and only when the model made that call directly, not from code
    execution. The request must then declare the `wait_20261101` tool. `completed`
    and `failed` end the call, and `failed` means the same as `is_error: true`.
    `status` and `is_error` cannot be sent together. Without `status`, the call ends
    as `failed` if `is_error` is true, and as `completed` otherwise.
    """

    toolset_name: Optional[str]
    """For a toolset member tool_result, the toolset family of the paired tool_use."""
