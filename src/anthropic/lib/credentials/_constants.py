from __future__ import annotations

import os
import sys
from typing import Optional
from pathlib import Path

import httpx2

from ..._secure_fs import TrustedPath, SecureFSError, read_config_file
from ..._exceptions import AnthropicError, CredentialsError

GRANT_TYPE_JWT_BEARER = "urn:ietf:params:oauth:grant-type:jwt-bearer"
GRANT_TYPE_REFRESH_TOKEN = "refresh_token"
TOKEN_ENDPOINT = "/v1/oauth/token"

# Seconds to wait on the /v1/oauth/token POST before giving up.
TOKEN_EXCHANGE_TIMEOUT = 30.0

# Beta header required on any authenticated API request that uses a Bearer
# token obtained via OAuth/federation (unlocks `Authorization: Bearer` auth
# at all), and on refresh_token grants against /v1/oauth/token.
OAUTH_API_BETA_HEADER = "oauth-2025-04-20"

# Beta header for /v1/oauth/token jwt-bearer grants. MUST only be sent on
# jwt-bearer exchanges, never on refresh_token grants.
FEDERATION_BETA_HEADER = "oidc-federation-2026-04-01"

# Proactive refresh thresholds (seconds before expiry). Tuned for ≤10min token TTL.
ADVISORY_REFRESH_SECONDS = 120
MANDATORY_REFRESH_SECONDS = 30

DEFAULT_PROFILE = "default"
DEFAULT_BASE_URL = "https://api.anthropic.com"

# Env vars — explicit auth
ENV_API_KEY = "ANTHROPIC_API_KEY"
ENV_AUTH_TOKEN = "ANTHROPIC_AUTH_TOKEN"

# Env vars — config dir + profile selection
ENV_CONFIG_DIR = "ANTHROPIC_CONFIG_DIR"
ENV_PROFILE = "ANTHROPIC_PROFILE"

# Env vars — direct workload identity, bypassing config files
ENV_IDENTITY_TOKEN = "ANTHROPIC_IDENTITY_TOKEN"
ENV_IDENTITY_TOKEN_FILE = "ANTHROPIC_IDENTITY_TOKEN_FILE"
ENV_FEDERATION_RULE_ID = "ANTHROPIC_FEDERATION_RULE_ID"
ENV_ORGANIZATION_ID = "ANTHROPIC_ORGANIZATION_ID"
ENV_SERVICE_ACCOUNT_ID = "ANTHROPIC_SERVICE_ACCOUNT_ID"
ENV_WORKSPACE_ID = "ANTHROPIC_WORKSPACE_ID"
ENV_SCOPE = "ANTHROPIC_SCOPE"
ENV_BASE_URL = "ANTHROPIC_BASE_URL"


def _user_agent() -> str:  # pyright: ignore[reportUnusedFunction] — used by _workload/_providers
    """`User-Agent` value sent on token-endpoint POSTs.

    Computed lazily so this module doesn't need to import `_version` at
    module load time (the credentials package is otherwise import-light).
    """
    from ..._version import __version__

    return f"anthropic-python/{__version__}"


def _config_dir() -> Path:
    """Resolve the config directory.

    `ANTHROPIC_CONFIG_DIR` env var → platform default.

    Platform defaults:
      * Linux & macOS: `~/.config/anthropic/` — XDG-style on both platforms
        for consistency across SDKs (macOS does **not** use
        `~/Library/Application Support/`).
      * Windows: `%APPDATA%\\Anthropic\\`
    """
    env = os.environ.get(ENV_CONFIG_DIR)
    if env:
        return Path(env)
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
        return base / "Anthropic"
    return Path.home() / ".config" / "anthropic"


def _read_active_config_pointer() -> Optional[str]:
    """Return the stripped contents of `<config_dir>/active_config`, or `None`
    if the pointer file is missing or empty. Raises `CredentialsError` if other users can change it."""
    try:
        pointer = read_config_file(TrustedPath.trust(_config_dir()).child("active_config"))
    except SecureFSError as err:
        if err.code == "insecure-permissions":
            raise CredentialsError(f"Config file could not be read: {err}") from err
        return None
    return (pointer or b"").decode("utf-8").strip() or None


def _active_profile() -> str:  # pyright: ignore[reportUnusedFunction] — used by _providers
    """Resolve the active profile name.

    `ANTHROPIC_PROFILE` env var → `<config_dir>/active_config` pointer file
    → `"default"` literal.
    """
    return os.environ.get(ENV_PROFILE) or _read_active_config_pointer() or DEFAULT_PROFILE


def _require_https(url: str, *, field: str) -> None:  # pyright: ignore[reportUnusedFunction] — used by _workload/_providers
    """Reject non-`https://` token-endpoint URLs.

    Localhost is allowed for testing so `base_url="http://localhost:8080"`
    works against a local server; everything else must be
    TLS-encrypted because the body of these POSTs carries the assertion JWT
    or a long-lived refresh token.
    """
    lowered = url.lower().rstrip("/")
    if lowered.startswith("https://"):
        return
    try:
        parsed = httpx2.URL(url)
    except httpx2.InvalidURL:
        pass
    else:
        if parsed.scheme == "http" and parsed.raw_host in (b"localhost", b"127.0.0.1", b"::1"):
            return
    shown = "the URL is left out because it may hold a password" if "@" in url else f"got {url!r}"
    raise CredentialsError(
        f"{field} must use https ({shown}); the token-exchange endpoint "
        f"carries secret material and cannot be used over cleartext HTTP."
    )


def _config_file_path(profile: str) -> Path:  # pyright: ignore[reportUnusedFunction] — used by _providers
    """Path to `<config_dir>/configs/<profile>.json` (non-secret, 0644)."""
    return profile_file("configs", profile)


def _credentials_file_path(profile: str) -> Path:  # pyright: ignore[reportUnusedFunction] — used by _providers
    """Path to `<config_dir>/credentials/<profile>.json` (secret, 0600)."""
    return profile_file("credentials", profile)


def profile_file(directory: str, profile: str) -> Path:
    try:
        return Path(TrustedPath.trust(_config_dir()).child(directory).child(f"{profile}.json").value)
    except SecureFSError as err:
        raise CredentialsError(
            f"{profile!r} cannot be the name of a profile. The name comes from the `profile` argument, "
            f"{ENV_PROFILE}, or the active_config pointer file: {err}"
        ) from err


def _has_active_profile_config() -> bool:  # pyright: ignore[reportUnusedFunction] — used by _chain
    """Tighter auto-discover check for the active-profile step of the credential chain.

    Returns `True` only if the *active* profile's config file can be read. The
    previous version returned `True` for any `.json` under `configs/`,
    which meant a stray `configs/work.json` on disk was enough to steer
    `default_credentials()` into reading `configs/default.json` and
    failing because `default.json` wasn't there.
    """
    try:
        return read_config_file(TrustedPath.trust(_config_file_path(_active_profile()))) is not None
    except (SecureFSError, AnthropicError):
        return False


def _has_explicit_active_config() -> bool:  # pyright: ignore[reportUnusedFunction] — used by _chain
    """True if the user wrote a non-empty `active_config` pointer file, or one that is refused.

    The user has told us which profile is active. If the chain gets as far as
    the active profile and the target config file is missing or malformed, it
    should surface that error rather than silently falling through.
    """
    try:
        return _read_active_config_pointer() is not None
    except CredentialsError:
        return True


def resolve_identity_token_path(path: str | os.PathLike[str] | None = None) -> Path | None:
    """ctor arg → `ANTHROPIC_IDENTITY_TOKEN_FILE` → `None`."""
    if path is not None:
        return Path(path)
    env = os.environ.get(ENV_IDENTITY_TOKEN_FILE)
    if env:
        return Path(env)
    return None


def _has_auto_discoverable_credentials() -> bool:  # pyright: ignore[reportUnusedFunction] — used by _client
    """True if the environment / filesystem contains signals that would
    normally drive the profile or env federation paths of
    `default_credentials`.

    Used by the shadow-warning detection in the client constructor: if a
    static `ANTHROPIC_API_KEY` / `ANTHROPIC_AUTH_TOKEN` is set alongside
    any of these signals, the auto-discovery would have yielded a credential
    but got silently shadowed — and the user should know.
    """
    if os.environ.get(ENV_PROFILE) or os.environ.get(ENV_CONFIG_DIR):
        return True
    if _has_explicit_active_config():
        return True
    if os.environ.get(ENV_FEDERATION_RULE_ID) and os.environ.get(ENV_ORGANIZATION_ID):
        if os.environ.get(ENV_IDENTITY_TOKEN_FILE) or os.environ.get(ENV_IDENTITY_TOKEN):
            return True
    return False
