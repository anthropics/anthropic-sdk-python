from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["InferenceGeoRequiredErrorDetails"]


class InferenceGeoRequiredErrorDetails(BaseModel):
    """
    The request sets no `inference_geo`, and its workspace has no default inference geo that the request can use. Set `inference_geo` on the request, or set the workspace's default.
    """

    error_code: Literal["inference_geo_required"]
