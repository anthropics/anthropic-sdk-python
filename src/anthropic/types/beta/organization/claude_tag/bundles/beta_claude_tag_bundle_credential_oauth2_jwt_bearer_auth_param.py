from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaClaudeTagBundleCredentialOAuth2JWTBearerAuthParam"]


class BetaClaudeTagBundleCredentialOAuth2JWTBearerAuthParam(TypedDict, total=False):
    """Send an access token that Claude Tag gets with a signed JWT (RFC 7523)."""

    audience: Required[str]
    """The JWT's `aud` claim."""

    issuer: Required[str]
    """The JWT's `iss` claim."""

    private_key: Required[str]
    """An unencrypted RSA private key in PEM format. Never returned."""

    token_endpoint: Required[str]
    """The HTTPS URL that exchanges the JWT for an access token."""

    type: Required[Literal["oauth2_jwt_bearer"]]

    jwt_lifetime_seconds: Optional[int]
    """How many seconds each JWT is valid, 1 to 3,600. Defaults to 300."""

    scope: Optional[str]
    """The JWT's `scope` claim. Null sends none."""

    subject: Optional[str]
    """The JWT's `sub` claim. Null sends none."""
