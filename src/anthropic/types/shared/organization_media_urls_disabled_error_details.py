from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["OrganizationMediaURLsDisabledErrorDetails"]


class OrganizationMediaURLsDisabledErrorDetails(BaseModel):
    """
    An admin of the organization has turned off URL sources in the Console, so the request cannot give an image or document by URL.
    """

    error_code: Literal["organization_media_urls_disabled"]
