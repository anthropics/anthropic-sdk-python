from typing_extensions import Literal

from ......_models import BaseModel

__all__ = ["BetaClaudeTagDeletedBundleDomain"]


class BetaClaudeTagDeletedBundleDomain(BaseModel):
    """Confirms that a Bundle Domain was deleted."""

    bundle_domain_id: str
    """The identifier the Bundle Domain had."""

    type: Literal["bundle_domain_deleted"]
