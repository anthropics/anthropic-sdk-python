from typing import Optional
from datetime import datetime
from typing_extensions import Literal

from ...._models import BaseModel
from .beta_managed_agents_bedrock_agent_list_item_model import BetaManagedAgentsBedrockAgentListItemModel

__all__ = ["BetaManagedAgentsBedrockAgentListItem"]


class BetaManagedAgentsBedrockAgentListItem(BaseModel):
    """
    A Managed Agents `agent` on Amazon Bedrock, as a list returns it, with only these fields. To read the other fields, such as `system`, `tools` and `metadata`, retrieve the agent by its `id`, with `version` for a version that is not the current one.
    """

    id: str
    """Unique identifier of the agent."""

    archived_at: Optional[datetime] = None
    """When the agent was archived. Null if not archived."""

    created_at: datetime
    """When version 1 was created. The same on every version."""

    model: BetaManagedAgentsBedrockAgentListItemModel
    """Model the agent uses. A list returns only the model's `id`."""

    name: str
    """Human-readable name of the agent."""

    resource_arn: Optional[str] = None
    """ARN of the agent itself, not of an IAM role.

    It never changes. Null for an agent that was created without one.
    """

    type: Literal["agent"]

    updated_at: datetime
    """When this version was written."""

    version: int
    """The version of the agent that this item shows.

    In the list of agents, it is the agent's current version. In the list of an
    agent's versions, each item shows a different version. Starts at 1 and
    increments when an update changes the agent.
    """
