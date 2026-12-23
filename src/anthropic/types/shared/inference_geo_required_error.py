from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .inference_geo_required_error_details import InferenceGeoRequiredErrorDetails

__all__ = ["InferenceGeoRequiredError"]


class InferenceGeoRequiredError(BadRequestError):
    """
    The request sets no `inference_geo`, and its workspace has no default inference geo that the request can use. Set `inference_geo` on the request, or set the workspace's default.
    """

    error_code: Literal["inference_geo_required"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: InferenceGeoRequiredErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
