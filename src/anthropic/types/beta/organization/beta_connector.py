from typing import List, Union, Optional
from datetime import datetime
from typing_extensions import Literal, Annotated, TypeAlias

from ...._models import BaseModel, UnionDiscriminator
from .beta_connector_api_actor import BetaConnectorAPIActor
from .beta_directory_connector import BetaDirectoryConnector
from .beta_connector_user_actor import BetaConnectorUserActor
from .beta_connector_tool_policy import BetaConnectorToolPolicy
from .beta_connector_system_actor import BetaConnectorSystemActor

__all__ = ["BetaConnector", "CreatedBy", "UpdatedBy"]

CreatedBy: TypeAlias = Annotated[
    Union[BetaConnectorUserActor, BetaConnectorAPIActor, BetaConnectorSystemActor, None], UnionDiscriminator("type")
]
"""
Who added the connector: a `user_actor` for a member, an `api_actor` for an Admin API key, or a `system_actor` for an automated Anthropic process (see its `service`). null when this is not known: a connector at the URL of one of the default connectors Anthropic adds to organizations, added before 2026-07-01 UTC, when either Anthropic or a member may have added it; or, rarely, one added by an account that no longer exists. A `user_actor`'s `name` and `email_address` are null once the person has left the organization or deleted their account.
"""

UpdatedBy: TypeAlias = Annotated[Union[BetaConnectorUserActor, BetaConnectorAPIActor, None], UnionDiscriminator("type")]
"""
Who last changed the connector's own settings; null until someone has, or when the last change was Anthropic's. A `user_actor`'s `name` and `email_address` follow the same rule as on `created_by`.
"""


class BetaConnector(BaseModel):
    """A remote MCP server the organization has added.

    `enabled` is false exactly when
    `tool_policies` has a `*` entry of `blocked`, and `installation_source` is
    `directory` exactly when `directory_connector` is set.
    """

    id: str
    """Tagged ID of the connector (`mcpsrv_` prefix)."""

    created_at: datetime
    """RFC 3339 datetime string: when the organization added the connector."""

    created_by: Optional[CreatedBy] = None
    """
    Who added the connector: a `user_actor` for a member, an `api_actor` for an
    Admin API key, or a `system_actor` for an automated Anthropic process (see its
    `service`). null when this is not known: a connector at the URL of one of the
    default connectors Anthropic adds to organizations, added before 2026-07-01 UTC,
    when either Anthropic or a member may have added it; or, rarely, one added by an
    account that no longer exists. A `user_actor`'s `name` and `email_address` are
    null once the person has left the organization or deleted their account.
    """

    directory_connector: Optional[BetaDirectoryConnector] = None
    """
    The directory listing the connector was added from; null for a custom connector.
    """

    enabled: bool
    """
    The owner's on/off switch: false exactly when `tool_policies` has a `*` entry of
    `blocked`.
    """

    installation_source: Literal["custom", "directory"]
    """`directory` when added from a directory listing, otherwise `custom`."""

    managed_auth: bool
    """Whether managed sign-in through the organization's identity provider is on."""

    name: Optional[str] = None
    """Display name; null when it cannot currently be read."""

    tool_policies: List[BetaConnectorToolPolicy]
    """The most the owner lets members allow for each tool.

    A tool without an entry is unrestricted; `*` comes first, then entries by
    `tool_name`, each name once.
    """

    type: Literal["connector"]
    """Object type. Always `connector`."""

    updated_at: datetime
    """
    RFC 3339 datetime string: when the connector's name, URL or other settings last
    changed. Setting a tool restriction alone does not change it.
    """

    updated_by: Optional[UpdatedBy] = None
    """
    Who last changed the connector's own settings; null until someone has, or when
    the last change was Anthropic's. A `user_actor`'s `name` and `email_address`
    follow the same rule as on `created_by`.
    """

    url: Optional[str] = None
    """
    The origin (scheme://host[:port]) of the connector's URL, never its path or
    query; null when the stored URL has no publishable origin.
    """
