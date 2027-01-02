from ...._models import BaseModel

__all__ = ["BetaEligibilityListFile"]


class BetaEligibilityListFile(BaseModel):
    """
    The length and hash of a version's file: of the file itself, not of a compressed transfer.
    """

    sha256: str
    """The SHA-256 of the file's bytes, as 64 lowercase hexadecimal characters."""

    size_bytes: int
    """The file's length in bytes."""
