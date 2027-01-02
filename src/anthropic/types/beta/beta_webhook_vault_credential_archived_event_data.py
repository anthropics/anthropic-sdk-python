from typing_extensions import Literal

from ..._models import BaseModel

__all__ = ["BetaWebhookVaultCredentialArchivedEventData"]


class BetaWebhookVaultCredentialArchivedEventData(BaseModel):
    id: str
    """
    Deprecated: Use the field named for the event's resource instead, such as
    `session_id` on a session event. ID of the resource named by the prefix of
    `type`.
    """

    organization_id: str

    type: Literal["vault_credential.archived"]

    vault_credential_id: str
    """ID of the vault credential that triggered the event."""

    vault_id: str
    """ID of the vault that owns this credential."""

    workspace_id: str
