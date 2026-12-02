from typing_extensions import Literal

from ....._models import BaseModel

__all__ = ["BetaManagedAgentsBedrockSessionActor"]


class BetaManagedAgentsBedrockSessionActor(BaseModel):
    """A write that an agent made through a memory tool."""

    session_id: str
    """ID of the session (`sesn_...`)."""

    session_thread_id: str
    """ID of the thread whose agent made the call (`sthr_...`)."""

    tool_use_id: str
    """The `id` of the call's `agent.tool_use` event (`sevt_...`)."""

    type: Literal["session_actor"]
