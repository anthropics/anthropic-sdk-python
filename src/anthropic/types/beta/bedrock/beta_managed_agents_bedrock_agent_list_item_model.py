from ...._models import BaseModel
from ..beta_managed_agents_model import BetaManagedAgentsModel

__all__ = ["BetaManagedAgentsBedrockAgentListItemModel"]


class BetaManagedAgentsBedrockAgentListItemModel(BaseModel):
    """The model of an `agent` in a list on Amazon Bedrock: its ID only.

    Retrieve the agent to read the model's other settings.
    """

    id: BetaManagedAgentsModel
    """The model that will power your agent.

    See [models](https://docs.anthropic.com/en/docs/models-overview) for additional
    details and options.
    """
