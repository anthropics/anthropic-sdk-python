from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["TelemetryDestinationWorkspacesInclude"]


class TelemetryDestinationWorkspacesInclude(BaseModel):
    """The destination covers the workspaces on its list, and no others."""

    type: Literal["include"]
