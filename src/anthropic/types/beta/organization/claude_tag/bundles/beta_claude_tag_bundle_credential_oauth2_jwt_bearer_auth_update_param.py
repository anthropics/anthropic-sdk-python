from __future__ import annotations

from typing import Optional
from typing_extensions import Literal, Required, TypedDict

__all__ = ["BetaClaudeTagBundleCredentialOAuth2JWTBearerAuthUpdateParam"]


class BetaClaudeTagBundleCredentialOAuth2JWTBearerAuthUpdateParam(TypedDict, total=False):
    """Send an access token that Claude Tag gets with a signed JWT (RFC 7523).

    A field left out is unchanged.
    """

    type: Required[Literal["oauth2_jwt_bearer"]]

    audience: str
    """The JWT's `aud` claim."""

    issuer: str
    """The JWT's `iss` claim."""

    jwt_lifetime_seconds: Optional[int]
    """How many seconds each JWT is valid, 1 to 3,600. Null resets it to 300."""

    private_key: str
    """An unencrypted RSA private key in PEM format.

    Required when the update changes another field of `auth` or lets the credential
    match requests that it did not match before. A new key sent alone keeps the
    current `token_endpoint`, so check that URL first. Never returned.
    """

    scope: Optional[str]
    """The JWT's `scope` claim. Null sends none."""

    subject: Optional[str]
    """The JWT's `sub` claim. Null sends none."""

    token_endpoint: str
    """The HTTPS URL that exchanges the JWT for an access token."""
