from typing import Optional
from typing_extensions import Literal, Annotated

from ......_models import BaseModel, Sensitive

__all__ = ["BetaClaudeTagBundleCredentialOAuth2JWTBearerAuth"]


class BetaClaudeTagBundleCredentialOAuth2JWTBearerAuth(BaseModel):
    """An access token that Claude Tag gets with a signed JWT (RFC 7523)."""

    audience: str
    """The JWT's `aud` claim."""

    issuer: str
    """The JWT's `iss` claim."""

    jwt_lifetime_seconds: int
    """How many seconds each JWT is valid."""

    scope: Optional[str] = None
    """The JWT's `scope` claim. Null when it has none."""

    subject: Optional[str] = None
    """The JWT's `sub` claim. Null when it has none."""

    token_endpoint: Annotated[str, Sensitive()]
    """The URL that exchanges the JWT for an access token."""

    type: Literal["oauth2_jwt_bearer"]
