from typing_extensions import Literal

from ..._exceptions import BadRequestError
from .organization_media_urls_disabled_error_details import OrganizationMediaURLsDisabledErrorDetails

__all__ = ["OrganizationMediaURLsDisabledError"]


class OrganizationMediaURLsDisabledError(BadRequestError):
    """
    An admin of the organization has turned off URL sources in the Console, so the request cannot give an image or document by URL.
    """

    error_code: Literal["organization_media_urls_disabled"]  # pyright: ignore[reportIncompatibleVariableOverride]
    details: OrganizationMediaURLsDisabledErrorDetails  # pyright: ignore[reportIncompatibleVariableOverride]
