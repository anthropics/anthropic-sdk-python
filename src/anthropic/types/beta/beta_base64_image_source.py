from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaBase64ImageSource"]


class BetaBase64ImageSource(BaseModel):
    data: str

    media_type: Literal["image/jpeg", "image/png", "image/gif", "image/webp"]

    type: Literal["base64"]
