from typing import Union
from typing_extensions import Annotated, TypeAlias

from ..._models import UnionDiscriminator
from .beta_user_profile_enforcement_action_ban import BetaUserProfileEnforcementActionBan
from .beta_user_profile_enforcement_action_restriction import BetaUserProfileEnforcementActionRestriction

__all__ = ["BetaUserProfileEnforcementAction"]

BetaUserProfileEnforcementAction: TypeAlias = Annotated[
    Union[BetaUserProfileEnforcementActionRestriction, BetaUserProfileEnforcementActionBan], UnionDiscriminator("type")
]
"""
A limit Anthropic has placed on the entity this profile represents and not yet resolved, discriminated by `type`: `restriction` or `ban`. More types may be added; read a `type` you do not recognize as `restriction`.
"""
