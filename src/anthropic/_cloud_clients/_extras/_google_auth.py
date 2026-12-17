from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast
from typing_extensions import ClassVar, override

import httpx2

from ._common import MissingDependencyError
from ..._utils import LazyProxy
from ..._exceptions import APIConnectionError

if TYPE_CHECKING:
    import google.auth  # type: ignore
    from google.auth.credentials import Credentials as GoogleCredentials  # type: ignore

    google_auth = google.auth

# pyright: reportMissingTypeStubs=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
# google libraries don't ship type stubs.

CLOUD_PLATFORM_SCOPE = "https://www.googleapis.com/auth/cloud-platform"


class GoogleAuthProxy(LazyProxy[Any]):
    should_cache: ClassVar[bool] = True

    @override
    def __load__(self) -> Any:
        try:
            import google.auth  # type: ignore
        except ImportError as err:
            raise MissingDependencyError(extra="vertex", library="google-auth") from err

        return google.auth


if not TYPE_CHECKING:
    google_auth = GoogleAuthProxy()


def _request(*, extra: str = "vertex") -> Any:
    try:
        from google.auth.exceptions import TransportError  # type: ignore[import-untyped]
        from google.auth.transport.requests import Request  # type: ignore[import-untyped]
    except ImportError as err:
        raise MissingDependencyError(extra=extra, library="google-auth") from err

    class TrackingRequest(Request):
        failed: httpx2.Request | None = None
        """The last request, if its connection failed."""

        @override
        def __call__(self, url: str, method: str = "GET", *args: Any, **kwargs: Any) -> Any:
            try:
                response = super().__call__(url, method, *args, **kwargs)
            except TransportError:
                try:
                    # The user info may hold a password.
                    self.failed = httpx2.Request(method, httpx2.URL(url).copy_with(userinfo=b""))
                except httpx2.InvalidURL:
                    self.failed = None

                raise

            self.failed = None
            return response

    return TrackingRequest()


def load_default_credentials(*, extra: str = "vertex") -> tuple[GoogleCredentials, str | None]:
    """Load Application Default Credentials with the `cloud-platform` scope and
    mint an initial access token.

    Returns the credentials object and the project they resolve to (`None` for
    plain user ADC). Blocking — async callers wrap with `anthropic._utils.asyncify`.

    `extra` names the pip extra that the install hint in `MissingDependencyError`
    points at when `google-auth` isn't installed; callers pass the extra for their client.
    """
    try:
        import google.auth  # type: ignore
    except ImportError as err:
        raise MissingDependencyError(extra=extra, library="google-auth") from err

    credentials, project = google.auth.default(scopes=[CLOUD_PLATFORM_SCOPE])
    refresh_credentials(cast("GoogleCredentials", credentials), extra=extra)
    return cast("GoogleCredentials", credentials), project


def refresh_credentials(credentials: GoogleCredentials, *, extra: str = "vertex") -> None:
    """Refresh `credentials` in place via `google.auth.transport.requests`.

    Blocking — async callers wrap with `anthropic._utils.asyncify`.
    """
    request = _request(extra=extra)
    try:
        cast(Any, credentials).refresh(request)
    except Exception as err:
        # The type of `err` can't tell: `google-auth` raises `TransportError` for some refusals too,
        # and wraps the one of a failed connection in `RefreshError` for some credentials.
        if request.failed is None:
            raise

        # The text of `err` can quote the URL.
        raise APIConnectionError(
            message=f"Could not reach {request.failed.url.host} for an access token", request=request.failed
        ) from err
